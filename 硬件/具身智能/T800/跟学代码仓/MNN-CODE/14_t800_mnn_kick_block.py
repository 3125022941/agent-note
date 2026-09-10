"""
Demo 14: 机器人跟着木块方向, 踢着红色木块前进
=============================================
木块是放在地面上、带 freejoint 的独立刚体, 紧贴机器人正前方;
机器人不手动走, 而是自动"追木块": 木块在前方较远就全速向前冲,
接近后减速, 贴着木块后侧把它一路**踢着/顶着往前带**。

木块参数: 0.1m×0.1m×0.1m 红色正方体, 质量 0.2kg, 与地面摩擦很低(易被推着前滑)。

不改 t800.xml: 读原文, 把木块 <worldbody> 注入场景字符串后 from_xml_string 编译。

控制键:
  W/S : 加速/减速踢(在前向自动追的速度上叠加)    A/D : 左右
  SPACE: 停       X/ESC: 退出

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
BLOCK_FRICTION = 0.02      # 木块与地面摩擦很小, 被推后顺滑前滑, 机器人能贴着它一路踢走
CHASE_MAX_VX = 0.5         # 追木块的最大前向速度(命令绝对值上限)
CHASE_DIST = 0.25          # 木块相对机器人此距离以内开始减速(避免跑过头把木块甩下)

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


def drive(signed_dist):
    """根据到目标的带符号距离(signed_dist)给出朝向该方向的速度命令:
    距离越远冲得越猛, 接近时减速; 目标在反方向(负距离)则反向走。"""
    d = max(abs(signed_dist), 0.0)
    return np.sign(signed_dist) * (CHASE_MAX_VX if d > CHASE_DIST
                                   else CHASE_MAX_VX * d / CHASE_DIST)


def handle_keys(command, bias, block_x):
    """轮询键盘; command[1] 横向、bias[0] 前向按键增量; 返回 True 表示要退出"""
    if msvcrt is None:
        return False
    changed = False
    while msvcrt.kbhit():
        key = msvcrt.getwch().lower()
        if key in ("\x1b", "x"):
            return True
        if key == "w":
            bias[0] = clamp_cmd(bias[0] + CMD_STEP)
            changed = True
        elif key == "s":
            bias[0] = clamp_cmd(bias[0] - CMD_STEP)
            changed = True
        elif key == "a":
            command[1] = clamp_cmd(command[1] + CMD_STEP)
            changed = True
        elif key == "d":
            command[1] = clamp_cmd(command[1] - CMD_STEP)
            changed = True
        elif key == " ":
            bias[0] = -CMD_MAX      # 暂停前向(追速被压到 0 附近)
            command[1] = 0.0
    if changed:
        print("追着踢 forward_push=", round(bias[0], 3),
              "lateral=", round(command[1], 3), "block_x=", round(block_x, 3))
    return False


def main():
    os.chdir(RESOURCE_DIR)
    model = load_model_with_block()
    data = mujoco.MjData(model)
    data.qpos[2] = BASE_Z
    mujoco.mj_forward(model, data)

    bid = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, "red_block")
    gid = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_GEOM, "red_block_geom")
    qb = model.jnt_qposadr[model.body_jntadr[bid]]   # 木块 freejoint 的 qpos 地址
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
    command = np.array([0.0, 0.0, 0.0], dtype=np.float32)
    bias = np.array([0.0], dtype=np.float32)   # 前向按键增量(W/S)

    lo = model.actuator_ctrlrange[aa, 0]
    hi = model.actuator_ctrlrange[aa, 1]

    print("keys: W 加速踢 | S 减速 | A/D 左右 | SPACE 停 | X/ESC 退出")
    print("策略已就绪: 机器人会朝木块所在方向追着踢(前/后/左/右都能跟)")

    next_ctrl = 0.0
    with mujoco.viewer.launch_passive(model, data) as viewer:
        while viewer.is_running():
            block_x = data.qpos[qb]                 # 木块前向位置
            if handle_keys(command, bias, block_x):
                break

            # 二维追击: 把木块位置换算到机器人自身坐标系,
            # 前方距离驱动 vx(向前/向后), 侧向距离驱动 vy(左/右侧移)。
            rot = quat_to_rot_wxyz(data.qpos[3:7])          # 机器人姿态旋转矩阵
            dx = block_x - data.qpos[0]
            dy = data.qpos[qb + 1] - data.qpos[1]
            fwd = rot[:, 0]                                 # 机器人前方轴(世界系)
            right = rot[:, 1]                               # 机器人右方轴(世界系)
            rel_fwd = dx * fwd[0] + dy * fwd[1]             # 木块在前的带符号距离
            rel_rt = dx * right[0] + dy * right[1]          # 木块在右(正)/左(负)距离
            command[0] = clamp_cmd(drive(rel_fwd) + bias[0])
            command[1] = clamp_cmd(drive(rel_rt))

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