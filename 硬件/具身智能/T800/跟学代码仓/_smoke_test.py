import os
import numpy as np
import mujoco

RESOURCE_DIR = r"f:\obsidian_agent\agent\硬件\具身智能\T800\跟学代码仓\resource"
os.chdir(RESOURCE_DIR)
model = mujoco.MjModel.from_xml_path("t800.xml")
data = mujoco.MjData(model)
mujoco.mj_resetData(model, data)
data.qpos[2] = 1.03

# qfrc_bias = torque needed at each dof to keep the current pose (zero vel/acc)
mujoco.mj_forward(model, data)
names = {}
for j in range(model.njnt):
    nm = mujoco.mj_id2name(model, mujoco.mjtObj.mjOBJ_JOINT, j)
    if nm:
        names[nm] = model.jnt_dofadr[j]

for nm in ["J17_ELBOW_YAW_L", "J22_ELBOW_YAW_R", "J16_ELBOW_PITCH_L",
           "J13_SHOULDER_PITCH_L", "J24_HEAD_YAW", "J03_KNEE_PITCH_L",
           "J00_HIP_PITCH_L", "J23_HEAD_PITCH"]:
    d = names[nm]
    print(f"{nm:<22s} bias_torque={data.qfrc_bias[d]:9.3f} N·m")

# also total system mass / coarse sanity
print("total mass:", sum(model.body_mass))
print("dof(hinge) qpos:", [ (j, int(model.jnt_type[j])) for j in range(model.njnt) if model.jnt_type[j]==3][:4])
