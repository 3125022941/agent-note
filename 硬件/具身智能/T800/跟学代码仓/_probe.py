import os
import numpy as np
import mujoco

RESOURCE_DIR = r"f:\obsidian_agent\agent\硬件\具身智能\T800\跟学代码仓\resource"
os.chdir(RESOURCE_DIR)
model = mujoco.MjModel.from_xml_path("t800.xml")
data = mujoco.MjData(model)

# pick small-range motor (±52) and big-range motor (±415)
for want in ("motor_J24_HEAD_YAW", "motor_J00_HIP_PITCH_L"):
    a = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_ACTUATOR, want)
    jid = int(model.actuator(a).trnid[0])
    print(f"\n== {want}: ctrlrange={model.actuator(a).ctrlrange} "
          f"ctrllimited={model.actuator(a).ctrllimited}")
    mujoco.mj_resetData(model, data)
    data.ctrl[:] = 0.0
    data.ctrl[a] = 1000.0          # 故意超限
    print(f"step 前 data.ctrl = {data.ctrl[a]:.1f}")
    mujoco.mj_step(model, data)     # 一步
    print(f"step 后 data.ctrl = {data.ctrl[a]:.1f}")
    print(f"data.actuator_force = {data.actuator_force[a]:.3f}")
    print(f"qfrc_actuator[该关节dof] = {data.qfrc_actuator[model.jnt_dofadr[jid]]:.3f}")
    mujoco.mj_forward(model, data)  # 再 forward 一次
    print(f"forward后 data.ctrl = {data.ctrl[a]:.1f}, actuator_force = {data.actuator_force[a]:.3f}")
