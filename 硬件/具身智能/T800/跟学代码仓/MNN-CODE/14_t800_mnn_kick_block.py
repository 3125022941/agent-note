"""
Demo 14: WASD 遥控 + 机器人踢着红色木块前进
=============================================
木块是放在地面上、带 freejoint 的独立刚体(与 Demo 13 相同), 位于机器人正前方;
机器人用 W 持续向前走时, 脚步/机身会撞到木块, 把它一路**踢着/顶着往前带**,
而不是用手去提。

木块参数: 0.1m×0.1m×0.1m 红色正方体, 质量 0.2kg, 中心高 z=0.05(半边长, 底面贴地)。

不改 t800.xml: 读原文, 把木块 <worldbody> 注入场景字符串后 from_xml_string 编译。

控制键与 Demo 12/13/14 相同(W/S 前后 | A/D 左右 | SPACE 停 | X/ESC 退出)。

运行:  python 14_t800_mnn_kick_block.py
"""

import os
import shutil
import tempfile
import time
from pathlib import Path

import mujoco
import mujoco.viewer
import numpy as np

try:
    import msvcrt          # Windows: 轮询键盘
except ImportError:        # 非 Windows(如 Linux/macOS)时退化为无键盘
    msvcrt = None

ROOT = Path(__file__).resolve().parent
RESOURCE_DIR = ROOT.parent / "resource"
POLICY_FILE = ROOT / "policy" / "t800_260318_150533_60000.mnn"

# ---- 地面木块参数 ----
BLOCK_HALF = 0.05          # 0.1m 边长的一半
BLOCK_X, BLOCK_Y = 0.35, 0.0   # 木块紧贴机器人正前方地面(太远会被脚跨过去够不到)
BLOCK_FRICTION = 0.3       # 木块与地面的摩擦系数(调小, 被推后易前滑, 机器人能一直追着踢)
INITIAL_CMD = np.array([0.35, 0.0, 0.0], dtype=np.float32)  # 初始即向前, 自动踢着走(可用 W/S 改)

# ---- 老师代码常量(同 10/12/13) ----
ACTIVE_JOINT_NAMES = [
    "J00_HIP_PITCH_L", "J01_HIP_ROLL_L", "J02_HIP_YAW_L", "J03_KNEE_PITCH_L",
    "J04_ANKLE_PITCH_L", "J05_ANKLE_ROLL_L", "J06_HIP_PITCH_R", "J07_HIP_ROLL_R",
    "J08_HIP_YAW_R", "J09_KNEE_PITCH_R", "J10_ANKLE_PITCH_R", "J11_ANKLE_ROLL_R",
    "J13_SHOULDER_PITCH_L", "J14_SHOULDER_ROLL_L", "J15_SHOULDER_YAW_L",
    "J16_ELBOW_PITCH_L", "J17_ELBOW_YAW_L", "J18_SHOULDER_PITCH_R",
    "J19_SHOULDER_ROLL_R", "J20_SHOULDER_YAW_R", "J21_ELBOW_PITCH_R", "J22_ELBOW_YAW_R",
]
DEFAULT_Q = np.array([
    -0.06, 0.0, 0.0, 0.12, -0.06, 0.0,
    -0.06, 0.0, 0.0, 0.12, -0.06, 0.0,
    0.0, 0.15, 0.0, -0.25, 0.0,
    0.0, -0.15, 0.0, -0.25, 0.0,
], dtype=np.float32)
HOMING_Q = np.array([
    0.0, 0.0, -0.12, 0.24, -0.12, 0.0,
    0.0, 0.0, -0.12, 0.24, -0.12, 0.0,
    0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0,
], dtype=np.float32)
ACTION_SCALE = np.array([
    0.5, 0.2, 0.2, 0.5, 0.5, 0.2,
    0.5, 0.2, 0.2, 0.5, 0.5, 0.2,
    0.2, 0.2, 0.05, 0.2, 0.05, 0.2, 0.2, 0.05, 0.2, 0.05,
], dtype=np.float32)
KP = np.array([
    180, 100, 100, 180, 40, 40,
    180, 100, 100, 180, 40, 40,
    60, 50, 50, 60, 50, 60, 50, 50, 60, 50,
], dtype=np.float32)
KD = np.array([
    5.0, 3.0, 3.0, 5.0, 0.3, 0.3,
    5.0, 3.0, 3.0, 5.0, 0.3, 0.3,
    0.3, 0.3, 0.3, 0.3, 0.3, 0.3, 0.3, 0.3, 0.3, 0.3,
], dtype=np.float32)
COMMAND_SCALE = np.array([2.0, 2.0, 1.0], dtype=np.float32)
BASE_Z = 1.02
CONTROL_DT = 0.01
CMD_STEP = 0.05
CMD_MAX = 0.6


def load_model_with_block():
    """读 t800.xml 原文 -> 注入地面木块 -> 从字符串编译, 全程不修改 xml 文件.

    注意: 必须已 os.chdir(RESOURCE_DIR), from_xml_string 里的
    <include> 相对路径(robot/... ground.xml)才能解析到。
    """
    src = Path("t800.xml").read_text(encoding="utf-8")
    block = f"""
  <!-- 0.1m 红色木块(Demo 14, 踢着走, 未写入 t800.xml) -->
  <worldbody>
    <body name="red_block" pos="{BLOCK_X} {BLOCK_Y} {BLOCK_HALF}">
      <geom name="red_block_geom" type="box"
            size="{BLOCK_HALF} {BLOCK_HALF} {BLOCK_HALF}"
            mass="0.2" friction="{BLOCK_FRICTION}" rgba="0.85 0.1 0.08 1"/>
      <freejoint/>
    </body>
  </worldbody>"""
    xml = src.replace("</mujoco>", block + "</mujoco>")
    return mujoco.MjModel.from_xml_string(xml)


def quat_to_rot_wxyz(quat):
    w, x, y, z = quat / max(np.linalg.norm(quat), 1e-9)
    return np.array([
        [1 - 2 * (y*y + z*z), 2 * (x*y - z*w), 2 * (x*z + y*w)],
        [2 * (x*y + z*w), 1 - 2 * (x*x + z*z), 2 * (y*z - x*w)],
        [2 * (x*z - y*w), 2 * (y*z + x*w), 1 - 2 * (x*x + y*y)],
    ], dtype=np.float32)


def smoothstep(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3.0 - 2.0 * x)


def clamp_cmd(x):
    return max(-CMD_MAX, min(CMD_MAX, x))


def handle_keys(command):
    """轮询键盘, 就地修改 command; 返回 True 表示要退出"""
    if msvcrt is None:
        return False
    changed = False
    while msvcrt.kbhit():
        key = msvcrt.getwch().lower()
        if key in ("\x1b", "x"):
            return True
        if key == "w":
            command[0] = clamp_cmd(command[0] + CMD_STEP)
            changed = True
        elif key == "s":
            command[0] = clamp_cmd(command[0] - CMD_STEP)
            changed = True
        elif key == "a":
            command[1] = clamp_cmd(command[1] + CMD_STEP)
            changed = True
        elif key == "d":
            command[1] = clamp_cmd(command[1] - CMD_STEP)
            changed = True
        elif key == " ":
            command[:] = 0.0
            changed = True
    if changed:
        print("command:", command.round(3).tolist(),
              "scaled:", (command * COMMAND_SCALE).round(3).tolist())
    return False


def main():
    os.chdir(RESOURCE_DIR)
    model = load_model_with_block()
    data = mujoco.MjData(model)
    data.qpos[2] = BASE_Z
    mujoco.mj_forward(model, data)

    bid = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, "red_block")
    gid = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_GEOM, "red_block_geom")
    print(f"红色木块已置于地面: body_id={bid} geom_id={gid} "
          f"位置=({BLOCK_X}, {BLOCK_Y})m 尺寸={BLOCK_HALF*2*100:.0f}cm 见方")

    qa = np.array([model.jnt_qposadr[mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_JOINT, n)]
                   for n in ACTIVE_JOINT_NAMES], dtype=np.int32)
    va = np.array([model.jnt_dofadr[mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_JOINT, n)]
                   for n in ACTIVE_JOINT_NAMES], dtype=np.int32)
    aa = np.array([mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_ACTUATOR, "motor_" + n)
                   for n in ACTIVE_JOINT_NAMES], dtype=np.int32)

    mp = str(POLICY_FILE)
    if not mp.isascii():
        cache = Path(tempfile.gettempdir()) / "t800_mnn_cache"
        cache.mkdir(exist_ok=True)
        mp = str(cache / POLICY_FILE.name)
        shutil.copy2(POLICY_FILE, mp)
    import MNN  # type: ignore
    net = MNN.Interpreter(mp)
    session = net.createSession()
    tin = net.getSessionInput(session)
    tout = net.getSessionOutput(session)

    def build_obs(last_action):
        q = data.qpos[qa].astype(np.float32)
        qd = data.qvel[va].astype(np.float32)
        ang = data.qvel[3:6].astype(np.float32)
        g = -quat_to_rot_wxyz(data.qpos[3:7]).T @ np.array([0.0, 0.0, 1.0], np.float32)
        return np.concatenate([q - DEFAULT_Q, qd * 0.05, last_action, ang, g]).astype(np.float32)

    def infer(obs):
        host_in = MNN.Tensor(tin.getShape(), MNN.Halide_Type_Float,
                             obs.reshape(1, -1).astype(np.float32),
                             MNN.Tensor_DimensionType_Caffe)
        tin.copyFrom(host_in)
        net.runSession(session)
        shp = tout.getShape()
        host_out = MNN.Tensor(shp, MNN.Halide_Type_Float, np.zeros(shp, np.float32),
                              MNN.Tensor_DimensionType_Caffe)
        tout.copyToHostTensor(host_out)
        return np.asarray(host_out.getData(), np.float32).reshape(-1)

    history = np.zeros((15, 72), np.float32)
    last_action = np.zeros(22, np.float32)
    history[:] = build_obs(last_action)
    command = INITIAL_CMD.copy()   # 初始即向前, 自动追着木块踢; 按键可继续修改

    lo = model.actuator_ctrlrange[aa, 0]
    hi = model.actuator_ctrlrange[aa, 1]

    print("keys: W/S 前后 | A/D 左右 | SPACE 停止 | X/ESC 退出")
    print("策略已就绪, 会自动向前追着木块踢着走; 按 W 可加速")

    next_ctrl = 0.0
    with mujoco.viewer.launch_passive(model, data) as viewer:
        while viewer.is_running():
            if handle_keys(command):
                break

            if data.time >= next_ctrl - 1e-9:
                history[:-1] = history[1:]
                history[-1] = build_obs(last_action)
                obs = np.concatenate([history.reshape(-1), command * COMMAND_SCALE]).astype(np.float32)

                action = infer(obs)
                q_des = DEFAULT_Q + action * ACTION_SCALE
                if data.time < 0.5:
                    w = smoothstep(data.time / 0.5)
                    q_des = HOMING_Q * (1 - w) + q_des * w

                tau = KP * (q_des - data.qpos[qa]) - KD * data.qvel[va]
                data.ctrl[aa] = np.clip(tau, lo, hi)
                last_action = action.copy()
                next_ctrl += CONTROL_DT

            mujoco.mj_step(model, data)
            viewer.sync()
            time.sleep(model.opt.timestep)


if __name__ == "__main__":
    main()