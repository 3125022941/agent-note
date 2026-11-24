"""
Demo 14: WASD 遥控 + 机器人手提红色木块前进
=============================================
在 Demo 13 基础上, 木块不再是放在地面的独立刚体, 而是作为一个固定 child body
"焊"在左手末端 LINK_WRIST_END_L 上, 随机械臂被机器人"提"着走:

  <body  wrist child:none, we inject as>
    放在 LINK_WRIST_END_L 下:
    <body name="red_block" pos="0 0 -0.06">
      <geom name="red_block_geom" type="box" size="0.05 0.05 0.05"
            mass="0.2" rgba="0.85 0.1 0.08 1"/>
    </body>

木块为 0.1m×0.1m×0.1m 红色正方体, 与左手固连(无关节), 属于机器人的运动链:
因与机器人其他连杆共享关节链, mujoco 自动排除"木块 vs 自身连杆"的自碰撞,
只可能与地面/环境碰撞——所以行走时不会产生与机器人的内部碰撞。

同样不修改 t800.xml, 而是读原文用 re 把木块 body 注入到手腕刚体内部后整串编译。

控制键与 Demo 12/13 相同(W/S 前后 | A/D 左右 | SPACE 停 | X/ESC 退出)。

运行:  python 14_t800_mnn_carry_block.py
"""

import os
import re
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

# ---- 手提木块参数 ----
BLOCK_HALF = 0.05            # 0.1m 边长的一半
WRIST_BODY = "LINK_WRIST_END_L"   # 木块挂载的左手末端刚体
WRIST_OFFSET = (0.02, -0.01, -0.10)  # 木块相对手腕的位置偏移(置于掌心稍下方, 呈"提"状)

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


def _inline_xml(path, seen):
    """把一个带 <include> 的 xml 递归展开成单个 xml 字符串.

    关键点: 每个 <include file="rel"> 相对"当前文件所在目录"展开;
    其余 mesh/texture 等 file="rel" 资源路径也相对当前文件目录,
    统一改写成绝对路径, 使整串经 from_xml_string 编译时仍能定位到 .obj/.png。
    path: 绝对路径文本文件; seen: 防止循环包含。
    """
    path = os.path.abspath(path)
    if path in seen:
        raise RuntimeError(f"xml 循环 include: {path}")
    seen = seen | {path}
    base = os.path.dirname(path)
    xml = Path(path).read_text(encoding="utf-8")

    # 被 include 的文件通常带 <mujoco> 根节点, MuJoCo 在 <include> 时会剔除它;
    # 手工内联也要一并剔除, 否则拼接出的字符串会出现嵌套根元素而报错。
    def strip_root(s):
        mo = re.match(r"\s*<mujoco\b[^>]*>", s)
        if mo and re.search(r"</mujoco>\s*$", s):
            s = re.sub(r"</mujoco>\s*$", "", s)
            return s[mo.end():]
        return s

    # 1) 先把 <include file="X"/> 换成临时标记, 规避后面资源路径改写(net资源属于本文件)
    xml = re.sub(r"<include\s+file=\"([^\"]+)\"\s*/>",
                 lambda m: f"@@INC::{m.group(1)}::@@", xml)
    # 2) 改写本文件自己的 mesh/texture 等 file="..." 资源为相对 cwd(resource) 的路径,
    #    与 MuJoCo 原生 <include> 从各文件自身目录解析 .obj/.png 的行为保持一致。
    def sub_asset(m):
        rel = os.path.relpath(os.path.join(base, m.group(1)))
        return f'file="{rel}"'
    xml = re.sub(r'file=\"([^\"]+)\"', sub_asset, xml)
    # 3) 再展开 include: 被包含文件用其自身目录作为 base 递归内联
    def sub_inc(m):
        child = os.path.join(base, m.group(1))
        return strip_root(_inline_xml(child, seen))
    xml = re.sub(r"@@INC::([^:]+)::@@", sub_inc, xml)
    return xml


def load_model_with_carried_block():
    """读 t800.xml, 把红色木块作为 LINK_WRIST_END_L 的固定子 body 注入后编译.

    思路: t800.xml 通过 <include> 层层引入 serial_links.xml 等,
    手腕刚体不在 t800.xml 的直线文本里, 因此先把全部 include 内联成单个
    xml 字符串(资源路径改绝对, 保证 .obj/.png 可加载), 再用正则把木块
    body 塞进左手末端刚体内, 最后 from_xml_string 编译。全程不修改 xml 文件。
    """
    entry = str(RESOURCE_DIR / "t800.xml")
    src = _inline_xml(entry, frozenset())
    block = f"""
    <body name="red_block" pos="{WRIST_OFFSET[0]} {WRIST_OFFSET[1]} {WRIST_OFFSET[2]}">
      <geom name="red_block_geom" type="box"
            size="{BLOCK_HALF} {BLOCK_HALF} {BLOCK_HALF}"
            mass="0.2" rgba="0.85 0.1 0.08 1"/>
    </body>"""
    # 把木块 body 作为左手末端刚体的第一个子节点注入
    pattern = re.compile(r"(<body name=\"" + re.escape(WRIST_BODY) + r"\"[^>]*>)")
    xml = pattern.sub(lambda m: m.group(1) + block, src)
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
    model = load_model_with_carried_block()
    data = mujoco.MjData(model)
    data.qpos[2] = BASE_Z
    mujoco.mj_forward(model, data)

    bid = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, "red_block")
    wid = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, WRIST_BODY)
    print(f"红色木块已挂在左手 {WRIST_BODY} 下: body_id={bid} 手腕_id={wid} "
          f"尺寸={BLOCK_HALF*2*100:.0f}cm 见方")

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
    command = np.array([0.0, 0.0, 0.0], dtype=np.float32)   # 初始静止

    lo = model.actuator_ctrlrange[aa, 0]
    hi = model.actuator_ctrlrange[aa, 1]

    print("keys: W/S 前后 | A/D 左右 | SPACE 停止 | X/ESC 退出")
    print("策略已就绪, 打开 viewer 后按 W 手提木块向前走")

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