import os
import numpy as np
import mujoco

RESOURCE_DIR = r"f:\obsidian_agent\agent\硬件\具身智能\T800\跟学代码仓\resource"
os.chdir(RESOURCE_DIR)
model = mujoco.MjModel.from_xml_path("t800.xml")
data = mujoco.MjData(model)
mujoco.mj_resetData(model, data)
data.qpos[2] = 0.98
base_ref = data.qpos[:7].copy()

jids, ctrl_ids, low, high, target = [], [], [], [], []
for a in range(model.nu):
    jid = model.actuator(a).trnid[0]
    jids.append(jid); ctrl_ids.append(a)
    low.append(model.actuator(a).ctrlrange[0]); high.append(model.actuator(a).ctrlrange[1])
    target.append(float(data.qpos[model.jnt_qposadr[jid]]))

jids = np.array(jids); ctrl_ids = np.array(ctrl_ids)
qp = np.array([model.jnt_qposadr[j] for j in jids])
qv = np.array([model.jnt_dofadr[j] for j in jids])
low = np.array(low); high = np.array(high); target = np.array(target)

KP, KD = 500.0, 20.0

def dof(name):
    jid = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_JOINT, name)
    return model.jnt_dofadr[jid]

events = [(2.0, ["J13_SHOULDER_PITCH_L", "J16_ELBOW_PITCH_L",
                 "J18_SHOULDER_PITCH_R", "J21_ELBOW_PITCH_R"], 6.0),
          (4.0, ["J24_HEAD_YAW"], 8.0)]
fired = {t: False for t, _, _ in events}
t = 0.0
peak = 0.0
print("joints:", len(jids))
while t < 6.0:
    err = target - data.qpos[qp]
    data.ctrl[ctrl_ids] = np.clip(KP * err - KD * data.qvel[qv], low, high)
    for tt, names, dv in events:
        if t >= tt and not fired[tt]:
            fired[tt] = True
            for name in names:
                data.qvel[dof(name)] += dv
    mujoco.mj_step(model, data)
    data.qpos[:7] = base_ref
    data.qvel[:6] = 0.0
    peak = max(peak, float(np.abs(err).max()))
    t += model.opt.timestep
    if round(t, 2) in (1.0, 2.0, 3.0, 4.0, 5.0, 6.0):
        print(f"t={t:4.1f}s err_deg_max={np.degrees(np.abs(err)).max():6.3f} "
              f"ctrl_max={np.abs(data.ctrl[ctrl_ids]).max():7.1f}")
print("peak_err_deg:", round(np.degrees(peak), 3))
print("SMOKE OK")
