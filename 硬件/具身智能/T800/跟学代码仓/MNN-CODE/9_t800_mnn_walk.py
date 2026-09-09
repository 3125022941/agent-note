"""
Demo 09(修正版): MNN 策略闭环控制 T800 稳定向前走
==================================================
对照老师代码 20/21_t800_mnn_walk_forward_stable(_base_z) 修正:
之前 Demo 09/10 用的是"占位 obs", 策略拿不到训练时的状态布局, 机器人才会乱跳。
本文件按老师的真实实现接入, 关键要素:

  1) 22 个被控关节: 腿 J00-J11 + 手臂 J13-J22 (去掉躯干 J12 与 2 个头部)
  2) 单帧 obs(72) = [关节角误差 q-DEFAULT_Q(22), 关节速*0.05(22),
                     上次action(22), 基座角速度(3), 投影重力(3)]
  3) 记忆库: 最近 15 帧, obs=1080+3命令 = 1083; 命令带缩放 COMMAND_SCALE
  4) action 不做 tanh, 直接 q_des = DEFAULT_Q + action*ACTION_SCALE(逐关节)
  5) 力矩: tau = KP*(q_des - q) - KD*qd, 夹取到 ctrlrange; 每 10ms 更新一次
  6) 前 0.5s 用 HOMING_Q 平滑起步, 避免启动猛跳

运行:  python 9_t800_mnn_walk.py    (打开 viewer, 机器人向前走)
"""

import os
import shutil
import tempfile
import time
from pathlib import Path

import mujoco
import mujoco.viewer
import numpy as np

ROOT = Path(__file__).resolve().parent
POLICY_FILE = ROOT / "policy" / "t800_260318_150533_60000.mnn"

# ---- 老师代码里的常量(20/21) ----
ACTIVE_JOINT_NAMES = [
    "J00_HIP_PITCH_L", "J01_HIP_ROLL_L", "J02_HIP_YAW_L", "J03_KNEE_PITCH_L",
    "J04_ANKLE_PITCH_L", "J05_ANKLE_ROLL_L", "J06_HIP_PITCH_R", "J07_HIP_ROLL_R",
    "J08_HIP_YAW_R", "J09_KNEE_PITCH_R", "J10_ANKLE_PITCH_R", "J11_ANKLE_ROLL_R",
    "J13_SHOULDER_PITCH_L", "J14_SHOULDER_ROLL_L", "J15_SHOULDER_YAW_L",
    "J16_ELBOW_PITCH_L", "J17_ELBOW_YAW_L", "J18_SHOULDER_PITCH_R",
    "J19_SHOULDER_ROLL_R", "J20_SHOULDER_YAW_R", "J21_ELBOW_PITCH_R", "J22_ELBOW_YAW_R",
]
DEFAULT_Q = np.array([
    -0.06, 0.0, 0.0, 0.12, -0.06, 0.0,          # 左腿
    -0.06, 0.0, 0.0, 0.12, -0.06, 0.0,          # 右腿
    0.0, 0.15, 0.0, -0.25, 0.0,                 # 左臂
    0.0, -0.15, 0.0, -0.25, 0.0,                # 右臂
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
BASE_Z = 1.02            # 初始基座高度
SIM_DURATION = 60.0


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


def main():
    # 加载模型(切目录解决中文路径问题)
    RESOURCE_DIR = ROOT.parent / "resource"
    os.chdir(RESOURCE_DIR)
    model = mujoco.MjModel.from_xml_path("t800.xml")
    data = mujoco.MjData(model)
    data.qpos[0] = 0.0
    data.qpos[1] = 0.0
    data.qpos[2] = BASE_Z
    mujoco.mj_forward(model, data)

    # 关节/执行器下标
    qa = np.array([model.jnt_qposadr[mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_JOINT, n)]
                   for n in ACTIVE_JOINT_NAMES], dtype=np.int32)
    va = np.array([model.jnt_dofadr[mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_JOINT, n)]
                   for n in ACTIVE_JOINT_NAMES], dtype=np.int32)
    aa = np.array([mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_ACTUATOR, "motor_" + n)
                   for n in ACTIVE_JOINT_NAMES], dtype=np.int32)

    # MNN 加载(中文路径复制到临时目录)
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
    command = np.array([0.4, 0.0, 0.0], np.float32)   # 前向指令

    lo = model.actuator_ctrlrange[aa, 0]
    hi = model.actuator_ctrlrange[aa, 1]
    x0 = float(data.qpos[0])

    print(f"策略: {POLICY_FILE.name}  -> 向前走, 指令 vx={command[0]:.2f}")
    with mujoco.viewer.launch_passive(model, data) as viewer:
        next_ctrl = 0.0
        while viewer.is_running() and data.time < SIM_DURATION:
            if data.time >= next_ctrl - 1e-9:          # 每 10ms 更新一次控制
                history[:-1] = history[1:]
                history[-1] = build_obs(last_action)
                obs = np.concatenate([history.reshape(-1), command * COMMAND_SCALE]).astype(np.float32)

                action = infer(obs)
                q_des = DEFAULT_Q + action * ACTION_SCALE
                if data.time < 0.5:                    # 0.5s 内平滑起步
                    w = smoothstep(data.time / 0.5)
                    q_des = HOMING_Q * (1 - w) + q_des * w

                tau = KP * (q_des - data.qpos[qa]) - KD * data.qvel[va]
                data.ctrl[aa] = np.clip(tau, lo, hi)
                last_action = action.copy()
                next_ctrl += 0.01

            mujoco.mj_step(model, data)
            viewer.sync()
            time.sleep(model.opt.timestep)

    print(f"结束: x位移 = {data.qpos[0] - x0:+.2f} m")


if __name__ == "__main__":
    main()
