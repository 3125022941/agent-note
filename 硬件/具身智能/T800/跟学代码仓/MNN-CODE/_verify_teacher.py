"""临时验证: 按老师 20/21 的实现(常量完全照抄), 用我们 resource/t800.xml + policy 跑, 扫初始 z。"""
import os, time
from pathlib import Path

import mujoco
import numpy as np

HERE = Path(__file__).resolve().parent
RES = HERE.parent / "resource"
os.chdir(RES)

import MNN  # installed globally
import shutil, tempfile

# 老师常量(来自 20/21)
ACTIVE_JOINT_NAMES = [
    "J00_HIP_PITCH_L","J01_HIP_ROLL_L","J02_HIP_YAW_L","J03_KNEE_PITCH_L",
    "J04_ANKLE_PITCH_L","J05_ANKLE_ROLL_L","J06_HIP_PITCH_R","J07_HIP_ROLL_R",
    "J08_HIP_YAW_R","J09_KNEE_PITCH_R","J10_ANKLE_PITCH_R","J11_ANKLE_ROLL_R",
    "J13_SHOULDER_PITCH_L","J14_SHOULDER_ROLL_L","J15_SHOULDER_YAW_L",
    "J16_ELBOW_PITCH_L","J17_ELBOW_YAW_L","J18_SHOULDER_PITCH_R",
    "J19_SHOULDER_ROLL_R","J20_SHOULDER_YAW_R","J21_ELBOW_PITCH_R","J22_ELBOW_YAW_R",
]
DEFAULT_Q = np.array([-0.06,0,0,0.12,-0.06,0, -0.06,0,0,0.12,-0.06,0,
                      0,0.15,0,-0.25,0, 0,-0.15,0,-0.25,0], np.float32)
HOMING_Q = np.array([0,0,-0.12,0.24,-0.12,0, 0,0,-0.12,0.24,-0.12,0] + [0]*10, np.float32)
ACTION_SCALE = np.array([0.5,0.2,0.2,0.5,0.5,0.2,0.5,0.2,0.2,0.5,0.5,0.2,
                         0.2,0.2,0.05,0.2,0.05,0.2,0.2,0.05,0.2,0.05], np.float32)
KP = np.array([180,100,100,180,40,40,180,100,100,180,40,40,
               60,50,50,60,50,60,50,50,60,50], np.float32)
KD = np.array([5,3,3,5,0.3,0.3,5,3,3,5,0.3,0.3,0.3,0.3,0.3,0.3,0.3,0.3,0.3,0.3,0.3,0.3], np.float32)
COMMAND_SCALE = np.array([2.0,2.0,1.0], np.float32)

def run(z0, dur=12.0):
    model = mujoco.MjModel.from_xml_path("t800.xml")
    data = mujoco.MjData(model)
    data.qpos[0]=0; data.qpos[1]=0; data.qpos[2]=z0
    mujoco.mj_forward(model, data)

    qa = np.array([model.jnt_qposadr[mujoco.mj_name2id(model,mujoco.mjtObj.mjOBJ_JOINT,n)] for n in ACTIVE_JOINT_NAMES])
    va = np.array([model.jnt_dofadr[mujoco.mj_name2id(model,mujoco.mjtObj.mjOBJ_JOINT,n)] for n in ACTIVE_JOINT_NAMES])
    aa = np.array([mujoco.mj_name2id(model,mujoco.mjtObj.mjOBJ_ACTUATOR,"motor_"+n) for n in ACTIVE_JOINT_NAMES])

    def R(q):
        w,x,y,z=q/np.linalg.norm(q)
        return np.array([[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],
                         [2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],
                         [2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]],np.float32)
    def obs1(la):
        q=data.qpos[qa]; qd=data.qvel[va]
        ang=data.qvel[3:6]
        g=-R(data.qpos[3:7]).T@np.array([0,0,1.0],np.float32)
        return np.concatenate([q-DEFAULT_Q,qd*0.05,la,ang,g]).astype(np.float32)

    mp=str(HERE/"policy"/"t800_260318_150533_60000.mnn")
    c=Path(tempfile.gettempdir())/"t800_mnn_cache"; c.mkdir(exist_ok=True)
    mpt=str(c/"p.mnn"); shutil.copy2(mp,mpt)
    net=MNN.Interpreter(mpt); sess=net.createSession()
    tin=net.getSessionInput(sess); tout=net.getSessionOutput(sess)
    def infer(obs):
        hi=MNN.Tensor(tin.getShape(),MNN.Halide_Type_Float,obs.reshape(1,-1).astype(np.float32),MNN.Tensor_DimensionType_Caffe)
        tin.copyFrom(hi); net.runSession(sess)
        sh=tout.getShape(); ho=MNN.Tensor(sh,MNN.Halide_Type_Float,np.zeros(sh,np.float32),MNN.Tensor_DimensionType_Caffe)
        tout.copyToHostTensor(ho)
        return np.asarray(ho.getData(),np.float32).reshape(-1)

    hist=np.zeros((15,72),np.float32); la=np.zeros(22,np.float32)
    hist[:]=obs1(la)
    cmd=np.array([0.4,0,0],np.float32)
    x0=0.0; nextc=0.0; t=0.0; fell=False
    lo=model.actuator_ctrlrange[aa,0]; hi=model.actuator_ctrlrange[aa,1]
    while t<dur:
        if t>=nextc-1e-9:
            hist[:-1]=hist[1:]; hist[-1]=obs1(la)
            obs=np.concatenate([hist.reshape(-1),cmd*COMMAND_SCALE]).astype(np.float32)
            a=infer(obs)
            qd=DEFAULT_Q+a*ACTION_SCALE
            if t<0.5:
                w=max(0,min(1,t/0.5)); w=w*w*(3-2*w)
                qd=HOMING_Q*(1-w)+qd*w
            q=data.qpos[qa]; qv=data.qvel[va]
            tau=KP*(qd-q)-KD*qv
            data.ctrl[aa]=np.clip(tau,lo,hi)
            la=a.copy(); nextc+=0.01
        mujoco.mj_step(model,data)
        t=data.time
        if data.qpos[2]<0.30:
            fell=True; break
    return t, data.qpos[0]-x0, float(data.qpos[2]), fell

for z in (1.04,1.02,1.00,0.98):
    tt=time.perf_counter()
    surv,dx,zend,fell=run(z)
    print(f"z0={z:5.2f}  surv={surv:5.2f}s  dx={dx:+6.2f}m  z_end={zend:5.2f}  fell={fell}  [{time.perf_counter()-tt:.1f}s]")
