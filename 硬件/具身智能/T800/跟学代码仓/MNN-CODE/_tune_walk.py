"""临时工具: 按 T800.md 结构(15帧x72 + 3命令)快速扫 obs 布局, 找能站立/前走的配置。
headless 试跑, 单次最多 RUN_T 秒, 摔倒(机身z<0.25)提前中止。
"""
import os, shutil, tempfile, time
from pathlib import Path
from collections import deque

import mujoco
import numpy as np

ROOT = Path(__file__).resolve().parent
POLICY = ROOT / "policy" / "t800_260318_150533_60000.mnn"
RES = ROOT.parent / "resource"

# ---- MNN bridge(复制自 8) ----
import MNN
mp = str(POLICY)
if not mp.isascii():
    c = Path(tempfile.gettempdir()) / "t800_mnn_cache"; c.mkdir(exist_ok=True)
    mp = str(c / POLICY.name); shutil.copy2(POLICY, mp)
net = MNN.Interpreter(mp); sess = net.createSession()
INP = net.getSessionInput(sess); OUT = net.getSessionOutput(sess)

def infer(obs):
    hi = MNN.Tensor(INP.getShape(), MNN.Halide_Type_Float,
                    np.asarray(obs, np.float32).reshape(1, -1),
                    MNN.Tensor_DimensionType_Caffe)
    INP.copyFrom(hi); net.runSession(sess)
    sh = OUT.getShape()
    ho = MNN.Tensor(sh, MNN.Halide_Type_Float, np.zeros(sh, np.float32),
                    MNN.Tensor_DimensionType_Caffe)
    OUT.copyToHostTensor(ho)
    return np.asarray(ho.getData(), np.float32).reshape(-1)

# ---- 模型 ----
os.chdir(RES)
model = mujoco.MjModel.from_xml_path("t800.xml")
data = mujoco.MjData(model)
NU = model.nu

# 22 关节候选1: 去掉 2 头 + 躯干偏航
SKIP = {"J12_TORSO_YAW", "J23_HEAD_PITCH", "J24_HEAD_YAW"}

def rot_body_to_world(q):
    w, x, y, z = q
    return np.array([[1-2*(y*y+z*z), 2*(x*y-w*z), 2*(x*z+w*y)],
                     [2*(x*y+w*z), 1-2*(x*x+z*z), 2*(y*z-w*x)],
                     [2*(x*z-w*y), 2*(y*z+w*x), 1-2*(x*x+y*y)]])

def trial(layout, act_scale, use_body_ang, dur=6.0):
    mujoco.mj_resetData(model, data)
    jn, act, dfl = [], [], []
    for a in range(model.nu):
        j = model.actuator(a).trnid[0]
        nm = mujoco.mj_id2name(model, mujoco.mjtObj.mjOBJ_JOINT, j)
        if nm in SKIP: continue
        jn.append(nm); act.append(a)
        dfl.append(float(data.qpos[model.jnt_qposadr[j]]))
    act = np.array(act); dfl = np.array(dfl)
    qp = np.array([model.jnt_qposadr[mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_JOINT, n)] for n in jn])
    qv = np.array([model.jnt_dofadr[mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_JOINT, n)] for n in jn])

    def frame():
        p = data.qpos[qp]
        v = data.qvel[qv]
        la = last_action
        w = data.qvel[3:6]
        if use_body_ang:
            w = rot_body_to_world(data.qpos[3:7]).T @ w
        g = rot_body_to_world(data.qpos[3:7]).T @ np.array([0, 0, -1.0])
        if layout == "pos-vel-act-ang-grav":
            return np.concatenate([p, v, la, w, g])
        if layout == "ang-grav-pos-vel-act":
            return np.concatenate([w, g, p, v, la])
        if layout == "pos-vel-act-ang-lin":
            lin = data.qvel[0:3]
            if use_body_ang:
                lin = rot_body_to_world(data.qpos[3:7]).T @ lin
            return np.concatenate([p, v, la, w, lin])
        raise ValueError(layout)

    buf = deque([np.zeros(72, np.float32)] * 15, maxlen=15)
    last_action = np.zeros(22, np.float32)
    x0 = float(data.qpos[0]); t = 0.0
    Kp, Kd = 400.0, 10.0
    while t < dur:
        f = frame(); buf.append(f)
        obs = np.zeros(1083, np.float32)
        obs[:1080] = np.asarray(buf).reshape(-1)
        obs[1080:] = np.array([0.5, 0.0, 0.0], np.float32)   # 命令
        a = infer(obs)
        last_action = a.copy()
        data.ctrl[act] = Kp * (dfl + act_scale * a - data.qpos[qp]) - Kd * data.qvel[qv]
        mujoco.mj_step(model, data)
        t += model.opt.timestep
        if data.qpos[2] < 0.25:   # 已摔倒
            break
    return t, float(data.qpos[0] - x0), float(data.qpos[2])

print("trial layout                          scale ang_body  surv_s    dx       z_end")
best = None
for layout in ["pos-vel-act-ang-grav", "ang-grav-pos-vel-act", "pos-vel-act-ang-lin"]:
    for sc in (0.5, 1.0):
        for body in (True, False):
            t0 = time.perf_counter()
            surv, dx, z = trial(layout, sc, body)
            tag = f"{layout:<28} {sc:<4.1f} {str(body):<8} {surv:5.1f}  {dx:+6.2f}  {z:6.2f}"
            print(f"{tag}  [{time.perf_counter()-t0:4.1f}s]")
            if best is None or (surv, dx) > (best[0], best[1]):   # 存活更久者胜, 其次前移更远
                best = (surv, dx, layout, sc, body)
print("BEST:", best)
