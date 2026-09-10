import importlib.util, os, time, shutil, tempfile
import numpy as np
import mujoco

p = r"F:\obsidian_agent\agent\硬件\具身智能\T800\跟学代码仓\MNN-CODE\14_t800_mnn_kick_block.py"
s = importlib.util.spec_from_file_location("d14", p)
m = importlib.util.module_from_spec(s)
s.loader.exec_module(m)
os.chdir(m.RESOURCE_DIR)

model = m.load_model_with_block()
data = mujoco.MjData(model)
data.qpos[2] = m.BASE_Z
# place block at given y and forward-ish; keep z same
import sys
BLOCK_Y = float(sys.argv[1]) if len(sys.argv) > 1 else 0.0
CMD_VX = float(sys.argv[2]) if len(sys.argv) > 2 else 0.5
mujoco.mj_forward(model, data)
bid = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, "red_block")
gid = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_GEOM, "red_block_geom")
qb = model.jnt_qposadr[model.body_jntadr[bid]]
data.qpos[qb] = 0.35; data.qpos[qb+1] = BLOCK_Y; data.qpos[qb+2] = m.BLOCK_HALF
mujoco.mj_forward(model, data)
qa = np.array([model.jnt_qposadr[mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_JOINT, n)]
               for n in m.ACTIVE_JOINT_NAMES], dtype=np.int32)
va = np.array([model.jnt_dofadr[mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_JOINT, n)]
               for n in m.ACTIVE_JOINT_NAMES], dtype=np.int32)
aa = np.array([mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_ACTUATOR, "motor_" + n)
               for n in m.ACTIVE_JOINT_NAMES], dtype=np.int32)

mp = str(m.POLICY_FILE)
if not mp.isascii():
    cache = Path = tempfile.gettempdir() and os.path.join(tempfile.gettempdir(), "t800_mnn_cache")
    os.makedirs(cache, exist_ok=True)
    mp = os.path.join(cache, os.path.basename(str(m.POLICY_FILE)))
    shutil.copy2(m.POLICY_FILE, mp)
import MNN
net = MNN.Interpreter(mp); session = net.createSession()
tin = net.getSessionInput(session); tout = net.getSessionOutput(session)

def build_obs(la):
    q = data.qpos[qa]; qd = data.qvel[va]; ang = data.qvel[3:6]
    g = -m.quat_to_rot_wxyz(data.qpos[3:7]).T @ np.array([0,0,1],np.float32)
    return np.concatenate([q-m.DEFAULT_Q, qd*0.05, la, ang, g]).astype(np.float32)
def infer(o):
    hi = MNN.Tensor(tin.getShape(), MNN.Halide_Type_Float, o.reshape(1,-1).astype(np.float32), MNN.Tensor_DimensionType_Caffe)
    tin.copyFrom(hi); net.runSession(session)
    hp = MNN.Tensor(tout.getShape(), MNN.Halide_Type_Float, np.zeros(tout.getShape(),np.float32), MNN.Tensor_DimensionType_Caffe)
    tout.copyToHostTensor(hp); return np.asarray(hp.getData(),np.float32).reshape(-1)

history = np.zeros((15,72),np.float32); la = np.zeros(22,np.float32)
history[:] = build_obs(la)
command = np.array([CMD_VX,0,0],np.float32)   # 自主向前
lo = model.actuator_ctrlrange[aa,0]; hi = model.actuator_ctrlrange[aa,1]
next_ctrl=0.0
start=data.time
print("t robot_x block_x contacts_with_block robot_z")
while data.time < 5.0:
    # chase: 木块越远越冲, 越近越缓, 让机器人始终贴在木块后侧踢
    rel = data.qpos[qb] - data.qpos[0]   # 木块相对机器人的前向距离
    cmd_vx = 0.5 if rel > 0.25 else 0.5 * max(rel, 0.0) / 0.25
    command[0] = cmd_vx
    if data.time >= next_ctrl-1e-9:
        history[:-1]=history[1:]; history[-1]=build_obs(la)
        obs=np.concatenate([history.reshape(-1), command*m.COMMAND_SCALE]).astype(np.float32)
        action=infer(obs); q_des=m.DEFAULT_Q+action*m.ACTION_SCALE
        if data.time<0.5:
            w=m.smoothstep(data.time/0.5); q_des=m.HOMING_Q*(1-w)+q_des*w
        data.ctrl[aa]=np.clip(m.KP*(q_des-data.qpos[qa])-m.KD*data.qvel[va], lo, hi)
        la=action.copy(); next_ctrl+=m.CONTROL_DT
    mujoco.mj_step(model,data)
    ncon = sum(1 for i in range(data.ncon) if data.contact[i].geom[0]==gid or data.contact[i].geom[1]==gid)
    dt=data.time-start
    if int(dt*10)%2==0:
        print(f"{dt:4.1f} {data.qpos[0]:7.3f} {data.qpos[qb]:7.3f} {ncon:4d} {data.qpos[2]:6.3f}")
    if data.qpos[0] > 2.5 or data.qpos[2] < 0.6:
        print("finished/fallen early"); break
print("final block x", round(data.qpos[qb],3), "robot x", round(data.qpos[0],3))