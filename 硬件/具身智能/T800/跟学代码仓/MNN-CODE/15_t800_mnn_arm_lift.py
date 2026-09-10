"""
Demo 15: T800 右臂抬起/放下(固定底座, 机器人保持直立)
=====================================================
与之前用 MNN 策略闭环行走不同, 本 demo 只做右臂的单纯 PD 控制:
  - 固定机器人的底座(base 的 freejoint), 机体整体悬停原地、保持直立;
  - 腿部 + 左臂 + 躯干全部锁在 HOMING_Q(直立姿态) 不变;
  - 只驱动右臂的主抬升关节 J18_SHOULDER_PITCH_R(22 维命令里索引 17)。

按键(与 msvcrt 轮询):
  W : 提起右臂(每次步进 +ARM_STEP)
  S : 放下右臂(每次步进 -ARM_STEP)
  X/ESC: 退出

运行:  python 15_t800_mnn_arm_lift.py
"""

import os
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

# ---- 右臂抬升参数 ----
ARM_JOINT = 17             # 22 维命令里 J18_SHOULDER_PITCH_R 的索引(从 0 数)
ARM_MIN, ARM_MAX = -1.2, 2.0   # 肩俯仰目标角范围(rad)
ARM_STEP = 0.08            # 每次按键的步进量
BASE_Z = 1.02
CONTROL_DT = 0.01

# ---- 右臂动作插补/阻尼参数 ----
ARM_SMOOTH_TAU = 0.25      # 目标角平滑时间常数(秒): 键控目标经指数滤波逼近, 消除骤变
ARM_KD_GAIN = 6.0          # 右肩阻尼倍增(抑制抬放时的振荡/机身抖动)

# ---- 老师代码常量(同前): 关节名/姿态/PD ----
ACTIVE_JOINT_NAMES = [
    "J00_HIP_PITCH_L", "J01_HIP_ROLL_L", "J02_HIP_YAW_L", "J03_KNEE_PITCH_L",
    "J04_ANKLE_PITCH_L", "J05_ANKLE_ROLL_L", "J06_HIP_PITCH_R", "J07_HIP_ROLL_R",
    "J08_HIP_YAW_R", "J09_KNEE_PITCH_R", "J10_ANKLE_PITCH_R", "J11_ANKLE_ROLL_R",
    "J13_SHOULDER_PITCH_L", "J14_SHOULDER_ROLL_L", "J15_SHOULDER_YAW_L",
    "J16_ELBOW_PITCH_L", "J17_ELBOW_YAW_L", "J18_SHOULDER_PITCH_R",
    "J19_SHOULDER_ROLL_R", "J20_SHOULDER_YAW_R", "J21_ELBOW_PITCH_R", "J22_ELBOW_YAW_R",
]
HOMING_Q = np.array([
    0.0, 0.0, -0.12, 0.24, -0.12, 0.0,
    0.0, 0.0, -0.12, 0.24, -0.12, 0.0,
    0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0,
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


def main():
    os.chdir(RESOURCE_DIR)
    model = mujoco.MjModel.from_xml_path("t800.xml")
    data = mujoco.MjData(model)

    # 底座固定在一个位置 & 姿态(直立朝 +x)
    data.qpos[0] = 0.0
    data.qpos[1] = 0.0
    data.qpos[2] = BASE_Z
    data.qpos[3:7] = np.array([1.0, 0.0, 0.0, 0.0], np.float32)
    mujoco.mj_forward(model, data)

    qa = np.array([model.jnt_qposadr[mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_JOINT, n)]
                   for n in ACTIVE_JOINT_NAMES], dtype=np.int32)
    va = np.array([model.jnt_dofadr[mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_JOINT, n)]
                   for n in ACTIVE_JOINT_NAMES], dtype=np.int32)
    aa = np.array([mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_ACTUATOR, "motor_" + n)
                   for n in ACTIVE_JOINT_NAMES], dtype=np.int32)
    lo = model.actuator_ctrlrange[aa, 0]
    hi = model.actuator_ctrlrange[aa, 1]

    # 右肩阻尼增强(抑制抬放动作的振荡/抖动)
    kd = KD.copy()
    kd[ARM_JOINT] *= ARM_KD_GAIN

    arm_cmd = 0.0                   # 键控期望角
    arm_now = 0.0                   # 实际喂给 PD 的角(经平滑插补)

    def handle_keys():
        nonlocal arm_cmd
        if msvcrt is None:
            return False
        changed = False
        while msvcrt.kbhit():
            key = msvcrt.getwch().lower()
            if key in ("\x1b", "x"):
                return True
            if key == "w":
                arm_cmd = max(ARM_MIN, min(ARM_MAX, arm_cmd + ARM_STEP))
                changed = True
            elif key == "s":
                arm_cmd = max(ARM_MIN, min(ARM_MAX, arm_cmd - ARM_STEP))
                changed = True
        if changed:
            print("right_shoulder_pitch_cmd =", round(arm_cmd, 3))
        return False

    # 右手腕末端刚体(用于显示抬升高度)
    wid = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, "LINK_WRIST_END_R")

    print("keys: W 提起右臂 | S 放下右臂 | X/ESC 退出")
    print("底座已固定, 机器人保持直立, 只动右臂(带平滑插补)")

    next_ctrl = 0.0
    with mujoco.viewer.launch_passive(model, data) as viewer:
        while viewer.is_running():
            if handle_keys():
                break

            # 目标角平滑插补: 逐控制帧地朝键控期望角指数逼近, 不走突然
            arm_now += (arm_cmd - arm_now) * (1.0 - np.exp(-CONTROL_DT / ARM_SMOOTH_TAU))

            # 目标: 全身锁 HOMING_Q 保持直立, 仅右肩俯仰跟随平滑后的角
            target = HOMING_Q.copy()
            target[ARM_JOINT] = arm_now

            if data.time >= next_ctrl - 1e-9:
                tau = KP * (target - data.qpos[qa]) - kd * data.qvel[va]
                data.ctrl[aa] = np.clip(tau, lo, hi)
                next_ctrl += CONTROL_DT

            mujoco.mj_step(model, data)

            # 固定底座: 位置/姿态/速度全部清零
            data.qpos[0] = 0.0
            data.qpos[1] = 0.0
            data.qpos[2] = BASE_Z
            data.qpos[3:7] = np.array([1.0, 0.0, 0.0, 0.0], np.float32)
            data.qvel[0:6] = 0.0
            mujoco.mj_forward(model, data)

            viewer.sync()
            time.sleep(model.opt.timestep)


if __name__ == "__main__":
    main()