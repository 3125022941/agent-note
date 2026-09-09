import os
import numpy as np
import mujoco

RESOURCE_DIR = r"f:\obsidian_agent\agent\硬件\具身智能\T800\跟学代码仓\resource"
os.chdir(RESOURCE_DIR)
model = mujoco.MjModel.from_xml_path("t800.xml")
data = mujoco.MjData(model)
base_ref = np.array([0, 0, 1.03, 1, 0, 0, 0])
J = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_JOINT, "J17_ELBOW_YAW_L")
names = [mujoco.mj_id2name(model, mujoco.mjtObj.mjOBJ_JOINT, j) for j in range(model.njnt)]

def run(kp, kd, integrator="implicitfast", dur=4.0):
    mujoco.mj_resetData(model, data)
    model.opt.integrator = mujoco.mjtIntegrator.__members__["mjINT_" + integrator.upper()]
    model.opt.gravity[:] = [0, 0, -9.81]
    data.qpos[2] = 1.03
    data.qpos[:7] = base_ref
    data.qvel[:6] = 0.0
    t = 0.0
    while t < dur:
        data.qpos[:7] = base_ref
        data.qvel[:6] = 0.0
        for a in range(model.nu):
            jid = int(model.actuator(a).trnid[0])
            lo, hi = model.actuator(a).ctrlrange
            e = 0.0 - data.qpos[model.jnt_qposadr[jid]]
            data.ctrl[a] = np.clip(kp * e - kd * data.qvel[model.jnt_dofadr[jid]], lo, hi)
        mujoco.mj_step(model, data)
        t += model.opt.timestep
    errs = [abs(0.0 - data.qpos[model.jnt_qposadr[j]]) for j in range(model.njnt) if model.jnt_type[j] == 3]
    i = int(np.argmax(errs))
    top = max(range(model.njnt), key=lambda j: abs(0.0-data.qpos[model.jnt_qposadr[j]]) if model.jnt_type[j]==3 else 0)
    print(f"int={integrator:<12} kp={kp:<5} kd={kd:<3} "
          f"J17v={data.qvel[model.jnt_dofadr[J]]:8.3f}  max|qvel|={np.abs(data.qvel).max():8.3f}  "
          f"max|err|={np.degrees(max(errs)):7.2f}°@{names[top]}")

for intg in ("implicitfast", "implicit", "euler"):
    for kp, kd in ((500, 20), (1000, 20), (1000, 5), (300, 10)):
        run(kp, kd, intg)
