"""
Demo 04: 让 T800 所有关节保持初始位置
=====================================
知识点:
  - 力控电机(motor)输出的是力矩, 想让关节“定住”, 必须自己在控制循环里算力矩
  - 最常用的关节位置控制 = PD 位置控制器:
        torque = kp * (target - qpos) - kd * qvel
    kp 把关节拉向目标角, kd 抑制速度震荡
  - 期望位置 target 取复位(mj_resetData)后的初始关节角 -> “保持初始位置”
  - T800 底部是浮动基座(freejoint), 为了让观察聚焦在关节控制上,
    这里把基座“虚拟固定”在初始位姿(每步锁回 qpos/qvel), 等价于固定基座实验
  - 定时给手臂/头部一个速度脉冲(模拟外力), 观察关节被 PD 拉回初始位置
  - model.jnt_qposadr / model.jnt_dofadr 把关节 id 映射到 qpos / qvel 下标

操作说明 (窗口内):
  鼠标左键拖动     旋转视角
  鼠标右键拖动     平移视角
  滚轮             缩放
  Ctrl + 左键拖动  拖拽部件施加外力, 松手后关节自动回到初始位置
  关闭 viewer 窗口退出程序
"""

import os
import time

import mujoco
import mujoco.viewer
import numpy as np

RESOURCE_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "resource")

# MuJoCo 在 Windows 上无法直接打开含中文的绝对路径, 因此先切到模型目录, 用相对文件名加载
os.chdir(RESOURCE_DIR)

KP = 500.0   # 位置增益 (N·m/rad)
KD = 20.0    # 速度增益 (N·m·s/rad)

model = mujoco.MjModel.from_xml_path("t800.xml")
data = mujoco.MjData(model)

# 1) 复位到初始状态
mujoco.mj_resetData(model, data)

# 让基座略降, 使双脚贴近地面(默认起止高度悬空几厘米, 纯视觉调整)
data.qpos[2] = 0.98
base_ref = data.qpos[:7].copy()  # 浮动基座的初始位姿(将被锁住)

# 2) 收集所有被电机驱动的关节, 记录各自初始关节角
joint_ids = []
ctrl_ids = []
ctrl_low = []
ctrl_high = []
target = []
for a in range(model.nu):
    jid = model.actuator(a).trnid[0]  # 电机驱动的关节 id
    joint_ids.append(jid)
    ctrl_ids.append(a)
    ctrl_low.append(model.actuator(a).ctrlrange[0])
    ctrl_high.append(model.actuator(a).ctrlrange[1])
    target.append(float(data.qpos[model.jnt_qposadr[jid]]))

joint_ids = np.array(joint_ids)
ctrl_ids = np.array(ctrl_ids)
qpos_idx = np.array([model.jnt_qposadr[j] for j in joint_ids])  # 关节角在 qpos 中的下标
dof_idx = np.array([model.jnt_dofadr[j] for j in joint_ids])    # 关节速度在 qvel 中的下标
ctrl_low = np.array(ctrl_low)
ctrl_high = np.array(ctrl_high)
target = np.array(target)

# 3) 打印初始关节角(单位: 度)
print("T800 关节初始位置(单位: °)")
print("-" * 60)
for i in range(len(joint_ids)):
    name = mujoco.mj_id2name(model, mujoco.mjtObj.mjOBJ_JOINT, joint_ids[i])
    print(f"  {name:<28s} {np.degrees(target[i]):8.2f}")
print("-" * 60)

# 4) 扰动时刻表: (时刻, 关节名列表, 速度脉冲大小 rad/s)
events = [
    (2.0, ["J13_SHOULDER_PITCH_L", "J16_ELBOW_PITCH_L",
            "J18_SHOULDER_PITCH_R", "J21_ELBOW_PITCH_R"], 6.0),
    (4.0, ["J24_HEAD_YAW"], 8.0),
]
fired = {t: False for t, _, _ in events}


def joint_dof(name):
    jid = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_JOINT, name)
    return model.jnt_dofadr[jid]


# 5) 仿真主循环
print("所有关节将被锁定在初始位置")
print("2s 时手臂会被速度脉冲敲一下, 4s 时头部被敲一下, 观察它们回到初始位置")
print("关闭 viewer 窗口即可退出程序")

sim_time = 0.0
last_report = 0.0
with mujoco.viewer.launch_passive(model, data) as viewer:
    while viewer.is_running():
        # 5.1) PD 位置控制: 把每个关节钉在初始角度
        err = target - data.qpos[qpos_idx]
        data.ctrl[ctrl_ids] = np.clip(
            KP * err - KD * data.qvel[dof_idx], ctrl_low, ctrl_high
        )

        # 5.2) 施加预定扰动(模拟外力), 检验控制器能否拉回
        for t, names, dv in events:
            if sim_time >= t and not fired[t]:
                fired[t] = True
                for name in names:
                    data.qvel[joint_dof(name)] += dv
                print(f"[t={t:.1f}s] 施加扰动 -> 关节将被拉回初始位置")

        # 5.3) 步进仿真
        mujoco.mj_step(model, data)

        # 5.4) 虚拟固定浮动基座(保持初始位姿, 速度清零)
        data.qpos[:7] = base_ref
        data.qvel[:6] = 0.0

        # 5.5) 周期性打印控制效果
        if sim_time - last_report >= 1.0:
            last_report = sim_time
            max_err = np.degrees(np.abs(err)).max()
            max_ctrl = np.abs(data.ctrl[ctrl_ids]).max()
            print(f"t={sim_time:5.1f}s  最大角度偏差={max_err:6.3f}°  "
                  f"最大输出力矩={max_ctrl:7.1f}N·m")

        viewer.sync()
        sim_time += model.opt.timestep
        time.sleep(model.opt.timestep)
