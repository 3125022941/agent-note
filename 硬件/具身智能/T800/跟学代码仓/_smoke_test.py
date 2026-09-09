import os
import numpy as np
import mujoco

RESOURCE_DIR = r"f:\obsidian_agent\agent\硬件\具身智能\T800\跟学代码仓\resource"
os.chdir(RESOURCE_DIR)
model = mujoco.MjModel.from_xml_path("t800.xml")
data = mujoco.MjData(model)

def trace(mode, z0=1.03, kp=0.0, kd=0.0, dur=3.0, gravity=True):
    mujoco.mj_resetData(model, data)
    if not gravity:
        model.opt.gravity[:] = 0.0
    data.qpos[2] = z0
    base_ref = data.qpos[:7].copy()
    J = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_JOINT, "J17_ELBOW_YAW_L")
    qp_i = model.jnt_qposadr[J]; qv_i = model.jnt_dofadr[J]
    t = 0.0
    while t < dur:
        data.qpos[:7] = base_ref
        data.qvel[:6] = 0.0
        if kp:
            for a in range(model.nu):
                jid = int(model.actuator(a).trnid[0])
                lo, hi = model.actuator(a).ctrlrange
                e = 0.0 - data.qpos[model.jnt_qposadr[jid]]
                data.ctrl[a] = np.clip(kp * e - kd * data.qvel[model.jnt_dofadr[jid]], lo, hi)
        else:
            data.ctrl[:] = 0.0
        mujoco.mj_step(model, data)
        t += model.opt.timestep
    print(f"{mode:<34s} err_J17={np.degrees(0-data.qpos[qp_i]):8.3f}°  "
          f"vel_J17={data.qvel[qv_i]:8.4f}  ncon={data.ncon}  "
          f"max|qvel_all|={np.abs(data.qvel).max():8.4f}")

trace("ctrl=0, gravity on, pinned")
trace("ctrl=0, gravity off, pinned")
trace("PD kp2000 kd20, gravity on, pinned")
# not pinned: pure free fall of whole robot
mujoco.mj_resetData(model, data)
model.opt.gravity[:] = [0, 0, -9.81]
data.qpos[2] = 1.03
t = 0.0
while t < 3.0:
    data.ctrl[:] = 0.0
    mujoco.mj_step(model, data)
    t += model.opt.timestep
J = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_JOINT, "J17_ELBOW_YAW_L")
print(f"{'ctrl=0, gravity on, FREE (no pin)':<34s} err_J17={np.degrees(0-data.qpos[model.jnt_qposadr[J]]):8.3f}°  "
      f"vel_J17={data.qvel[model.jnt_dofadr[J]]:8.4f}  ncon={data.ncon}")
