"""
Demo 09: MNN 神经网络闭环控制 T800 向前走(最小教学版)
====================================================
参考 8_t800_mnn.py 的 MNN 推理写法, 把它接进 MuJoCo 仿真形成闭环:

    仿真状态 -> build_obs() 拼成 1083 维 obs
             -> MNN 推理(策略网络) -> 22 维 action
             -> 22 个关节做 PD 位置跟踪 -> 写入电机 ctrl
             -> mj_step 步进 -> 回到开头

说明(教学占位):
  - 策略是在真实训练环境里学出来的, obs 的编码方式和 action->关节
    的映射必须与训练时完全一致才可能走出标准步态。这里因为拿不到
    训练环境定义, obs 布局是"先放含义清晰的状态段 + 补零到 1083"的
    占位实现, 保证闭环管线可跑; 对齐真实定义后替换 build_obs() 与
    ACTION_JOINTS 即可。
  - 22 个被控关节 = 25 个电机减去 2 个头 + 1 个躯干偏航(占位约定)。
  - action 被当作"相对默认姿态的关节角度偏移"(弧度)来用。

运行:
  python 9_t800_mnn_walk.py          # 打开 viewer 观察
  HEADLESS=1 python 9_t800_mnn_walk.py   # 无窗口跑 10 秒打印位移
"""

import os
import shutil
import tempfile
import time
from pathlib import Path

import mujoco
import mujoco.viewer
import numpy as np

ROOT = Path(__file__).resolve().parent
POLICY_FILE = ROOT / "policy" / "t800_260318_150533_60000.mnn"
OBS_SIZE = 1083
ACTION_SIZE = 22

# ---------- MNN 推理桥(与 8 相同, 含中文路径修复) ----------

class MnnBridge:
    def __init__(self):
        import MNN  # type: ignore
        self.MNN = MNN
        model_path = str(POLICY_FILE)
        if not model_path.isascii():  # Windows 上 MNN 打不开中文路径, 复制到临时目录
            cache = Path(tempfile.gettempdir()) / "t800_mnn_cache"
            cache.mkdir(exist_ok=True)
            model_path = str(cache / POLICY_FILE.name)
            shutil.copy2(POLICY_FILE, model_path)
        self.net = MNN.Interpreter(model_path)
        self.session = self.net.createSession()
        self.inp = self.net.getSessionInput(self.session)
        self.out = self.net.getSessionOutput(self.session)

    def infer(self, obs):
        MNN = self.MNN
        obs = np.asarray(obs, dtype=np.float32).reshape(1, -1)
        host_in = MNN.Tensor(self.inp.getShape(), MNN.Halide_Type_Float, obs,
                             MNN.Tensor_DimensionType_Caffe)
        self.inp.copyFrom(host_in)
        self.net.runSession(self.session)
        shape = self.out.getShape()
        host_out = MNN.Tensor(shape, MNN.Halide_Type_Float,
                              np.zeros(shape, np.float32),
                              MNN.Tensor_DimensionType_Caffe)
        self.out.copyToHostTensor(host_out)
        return np.asarray(host_out.getData(), dtype=np.float32).reshape(-1)


# ---------- MuJoCo 模型与控制器 ----------

# 加载模型(先切到模型目录解决中文路径问题)
SCRIPT_DIR = Path(__file__).resolve().parent
RESOURCE_DIR = SCRIPT_DIR.parent / "resource"
os.chdir(RESOURCE_DIR)

model = mujoco.MjModel.from_xml_path("t800.xml")
data = mujoco.MjData(model)

# 被控制的 22 个关节: 25 个电机去掉头/躯干偏航(占位约定, 可按训练定义改)
SKIP = {"J12_TORSO_YAW", "J23_HEAD_PITCH", "J24_HEAD_YAW"}
joint_name, act_id, def_angle = [], [], []
for a in range(model.nu):
    jid = model.actuator(a).trnid[0]
    nm = mujoco.mj_id2name(model, mujoco.mjtObj.mjOBJ_JOINT, jid)
    if nm in SKIP:
        continue
    joint_name.append(nm)
    act_id.append(a)
    def_angle.append(float(data.qpos[model.jnt_qposadr[jid]]))
act_id = np.array(act_id)
qpos_i = np.array([model.jnt_qposadr[mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_JOINT, n)] for n in joint_name])
qvel_i = np.array([model.jnt_dofadr[mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_JOINT, n)] for n in joint_name])
def_angle = np.array(def_angle)
KP, KD = 400.0, 10.0   # 关节 PD 增益(位置跟踪用)


def build_obs(data, cmd, last_action):
    """把仿真状态拼成 1083 维 obs(占位布局, 对齐真实训练后可替换)。

    结构: 指令3 + 基座状态 + 关节状态 + 上次动作 + 其余补零
    """
    q = data.qpos
    # 基座: 线速度(qvel 前3) + 角速度(qvel 3:6) + 世界位置
    base_state = np.concatenate([q[0:3], q[3:7], data.qvel[0:3], data.qvel[3:6]])
    joint_pos = data.qpos[7:].copy()   # 25 个关节角(与 XML 顺序一致)
    joint_vel = data.qvel[6:].copy()   # 25 个关节速度
    core = np.concatenate([cmd, base_state, joint_pos, joint_vel, last_action])
    obs = np.zeros(OBS_SIZE, dtype=np.float32)
    obs[: core.size] = core            # 前段放有意义状态, 后面补零(占位)
    return obs


def set_action(action):
    """22 维 action(弧度偏移) -> 关节 PD -> 写入电机 ctrl"""
    target = def_angle + np.asarray(action, dtype=np.float32)
    err = target - data.qpos[qpos_i]
    # PD 位置控制; 夹取无需手写, mj_step 会按各电机 ctrlrange 自动 clamp(见 Demo 06)
    data.ctrl[act_id] = KP * err - KD * data.qvel[qvel_i]


# ---------- 闭环主循环 ----------

def main():
    bridge = MnnBridge()
    mujoco.mj_resetData(model, data)
    cmd = np.array([0.5, 0.0, 0.0], dtype=np.float32)  # 前向速度指令 vx=0.5 m/s
    last_action = np.zeros(ACTION_SIZE, dtype=np.float32)
    x0 = data.qpos[0]

    print(f"策略: {POLICY_FILE.name}")
    print(f"被控关节 {len(act_id)} 个, 前向指令 vx={cmd[0]:.2f} m/s")
    print("obs=1083 -> MNN -> action=22 -> 关节PD -> 步进")

    headless = os.environ.get("HEADLESS") == "1"
    if headless:
        _loop(bridge, cmd, last_action, x0, None)
        return

    with mujoco.viewer.launch_passive(model, data) as viewer:
        print("关闭 viewer 窗口即可退出")
        _loop(bridge, cmd, last_action, x0, viewer)


def _loop(bridge, cmd, last_action, x0, viewer):
    t = last_report = 0.0
    while viewer is None or viewer.is_running():
        obs = build_obs(data, cmd, last_action)
        action = bridge.infer(obs)          # 神经网络推理
        set_action(action)                  # action -> 电机力矩
        last_action = action.copy()

        mujoco.mj_step(model, data)
        t += model.opt.timestep

        if t - last_report >= 1.0:
            last_report = t
            print(f"t={t:5.1f}s  x位移={data.qpos[0]-x0:+6.2f}m  "
                  f"vx={data.qvel[0]:+5.2f}m/s  |action|max={np.abs(action).max():.2f}")
        if viewer is not None:
            viewer.sync()
            time.sleep(model.opt.timestep)


if __name__ == "__main__":
    main()
