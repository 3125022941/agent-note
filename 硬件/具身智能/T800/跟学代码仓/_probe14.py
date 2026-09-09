import importlib.util, os
import numpy as np
import mujoco

p = r"F:\obsidian_agent\agent\硬件\具身智能\T800\跟学代码仓\MNN-CODE\14_t800_mnn_carry_block.py"
s = importlib.util.spec_from_file_location("d14", p)
m = importlib.util.module_from_spec(s)
s.loader.exec_module(m)
os.chdir(m.RESOURCE_DIR)
model = m.load_model_with_carried_block()
d = mujoco.MjData(model)
d.qpos[2] = m.BASE_Z
mujoco.mj_forward(model, d)
bid = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, "red_block")
wid = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, m.WRIST_BODY)
print("block id", bid, "wrist id", wid, "nbody", model.nbody,
      "block parent is wrist:", model.body_parentid[bid] == wid)
w0 = d.xpos[wid].copy(); b0 = d.xpos[bid].copy()
d.qpos[0] += 0.2
mujoco.mj_forward(model, d)
dw = d.xpos[wid] - w0; db = d.xpos[bid] - b0
print("robot moved fwd, wrist delta", np.round(dw, 4), "block delta", np.round(db, 4))
print("carried (move together):", np.allclose(dw, db, atol=1e-6))