"""
Demo 10: MNN 闭环控制 T800 + 步态分析日志(100ms)
=================================================
在 Demo 09 的最小闭环基础上加入便于分析步态的日志:

  - 每 100ms 打印一行 [POSE]   机身位置 pos(x,y,z) 与姿态 rpy(°, 绕 z-y-x)
  - 每 100ms 打印一行 [INFER]  MNN 推理耗时(ms)、action 的最大幅值与前 4 个
  - 每 100ms 打印一行 [PD]     关节位置误差最大项(度数/关节名)、输出力矩均值/最大
  - 无窗口(HEADLESS=1)时默认跑 TIME_LIMIT 秒(默认10s)后打印步态汇总

日志字段含义
  pos     = 浮动基座在世界系的位置 x,y,z(m), 向前走时 x 应持续增大
  rpy     = 基座姿态欧拉角 roll,pitch,yaw(°), 用于看是否前倾/侧倾/转向
  推理耗时 = bridge.infer 单次推理耗时(ms), 太小说明策略很轻
  |action|max = 策略输出最大幅度, 观察输出是否饱和或震荡
  PD 误差  = 目标角与实际关节角偏差(°), 过大说明关节跟不上或策略指令突变

运行:
  python 10_t800_mnn_walk_log.py             # 打开 viewer 观察+实时日志
  $env:HEADLESS="1"; $env:TIME_LIMIT="15"; python 10_t800_mnn_walk_log.py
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


# ---------- MNN 推理桥(与 8/9 相同, 含中文路径修复) ----------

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

SCRIPT_DIR = Path(__file__).resolve().parent
RESOURCE_DIR = SCRIPT_DIR.parent / "resource"
os.chdir(RESOURCE_DIR)  # 解决中文路径加载问题

model = mujoco.MjModel.from_xml_path("t800.xml")
data = mujoco.MjData(model)

# 被控 22 关节: 25 电机去掉 2 头 + 1 躯干偏航(占位约定)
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
qpos_i = np.array([model.jnt_qposadr[mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_JOINT, n)]
                   for n in joint_name])
qvel_i = np.array([model.jnt_dofadr[mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_JOINT, n)]
                   for n in joint_name])
def_angle = np.array(def_angle)
KP, KD = 400.0, 10.0

last_pd = {}  # set_action() 写入, 供日志打印


def quat_to_rpy(q):
    """freejoint 四元数(wxyz) -> (roll, pitch, yaw) 单位°, ZYX 顺序"""
    w, x, y, z = q
    m00, m01, m02 = 1 - 2*(y*y+z*z), 2*(x*y-w*z), 2*(x*z+w*y)
    m10, m11, m12 = 2*(x*y+w*z), 1 - 2*(x*x+z*z), 2*(y*z-w*x)
    m20, m21, m22 = 2*(x*z-w*y), 2*(y*z+w*x), 1 - 2*(x*x+y*y)
    roll = np.arctan2(m21, m22)
    pitch = np.arctan2(-m20, np.hypot(m00, m10))
    yaw = np.arctan2(m10, m00)
    return np.degrees([roll, pitch, yaw])


def build_obs(cmd, last_action):
    """占位 obs 布局(同 Demo 09): 指令+基座+关节角/速+上次动作, 不足补零"""
    core = np.concatenate([
        cmd,
        data.qpos[0:3], data.qpos[3:7], data.qvel[0:3], data.qvel[3:6],
        data.qpos[7:].copy(), data.qvel[6:].copy(),
        last_action,
    ])
    obs = np.zeros(OBS_SIZE, dtype=np.float32)
    obs[: core.size] = core
    return obs


def set_action(action):
    """22 维 action -> 关节 PD -> ctrl, 并记录 PD 统计供日志"""
    global last_pd
    target = def_angle + np.asarray(action, dtype=np.float32)
    err = target - data.qpos[qpos_i]          # 弧度误差(>0: 关节落后于目标)
    torque = KP * err - KD * data.qvel[qvel_i]
    data.ctrl[act_id] = torque                # 夹取交给 mj_step(见 Demo 06)

    err_deg = np.degrees(err)
    k = int(np.argmax(np.abs(err_deg)))
    last_pd = dict(
        err_deg_max=float(np.abs(err_deg).max()),
        worst_joint=joint_name[k],
        torque_mean=float(np.abs(torque).mean()),
        torque_max=float(np.abs(torque).max()),
    )


# ---------- 日志与主循环 ----------

LOG_HZ = 10            # 日志频率: 100ms 一次
SUMMARY_STATE = []     # 记录 (t, x) 用于最后汇总


def log_pose(t):
    pos = data.qpos[0:3]
    r, p, y = quat_to_rpy(data.qpos[3:7])
    print(f"[POSE ] t={t:6.2f}s pos=({pos[0]:+6.3f},{pos[1]:+6.3f},{pos[2]:6.3f})m "
          f"rpy=({r:+6.1f},{p:+6.1f},{y:+6.1f})°")


def log_infer(t, infer_ms, action):
    print(f"[INFER] t={t:6.2f}s 推理={infer_ms:6.2f}ms |action|max={np.abs(action).max():.3f} "
          f"action[:4]={action[:4].round(3).tolist()}")


def log_pd(t):
    print(f"[PD   ] t={t:6.2f}s max|err|={last_pd['err_deg_max']:6.2f}°@{last_pd['worst_joint']:<22s} "
          f"|torque| mean={last_pd['torque_mean']:6.1f} max={last_pd['torque_max']:7.1f} N·m")


def main():
    bridge = MnnBridge()
    mujoco.mj_resetData(model, data)
    cmd = np.array([0.5, 0.0, 0.0], dtype=np.float32)   # 前向指令 vx=0.5 m/s
    last_action = np.zeros(ACTION_SIZE, dtype=np.float32)
    x0 = float(data.qpos[0])

    print(f"策略: {POLICY_FILE.name}  被控关节 {len(act_id)} 个")
    print(f"日志: 每 {1000/LOG_HZ:.0f}ms 输出 POSE/INFER/PD 三行, 前向指令 vx={cmd[0]:.2f} m/s")

    headless = os.environ.get("HEADLESS") == "1"
    time_limit = float(os.environ.get("TIME_LIMIT", "10")) if headless else float("inf")

    if headless:
        _loop(bridge, cmd, last_action, x0, None, time_limit)
    else:
        with mujoco.viewer.launch_passive(model, data) as viewer:
            print("关闭 viewer 窗口即可退出")
            _loop(bridge, cmd, last_action, x0, viewer, time_limit)

    # 汇总
    if SUMMARY_STATE:
        ts, xs = zip(*SUMMARY_STATE)
        vx = (xs[-1] - xs[0]) / max(ts[-1] - ts[0], 1e-6)
        print(f"汇总: 总位移={xs[-1]:+.2f}m  平均前向速度={vx:+.2f} m/s")
    bridge.close() if hasattr(bridge, "close") else None


def _loop(bridge, cmd, last_action, x0, viewer, time_limit):
    global SUMMARY_STATE
    t = next_log = 0.0
    SUMMARY_STATE = []
    while (viewer is None or viewer.is_running()) and t < time_limit:
        obs = build_obs(cmd, last_action)

        t0 = time.perf_counter()
        action = bridge.infer(obs)              # 神经网络推理
        infer_ms = (time.perf_counter() - t0) * 1e3

        set_action(action)                      # action -> 电机力矩(记录PD统计)
        last_action = action.copy()

        mujoco.mj_step(model, data)
        t += model.opt.timestep

        if t >= next_log:                       # 100ms 日志节拍
            next_log = t + 1.0 / LOG_HZ
            log_pose(t)
            log_infer(t, infer_ms, action)
            log_pd(t)
            SUMMARY_STATE.append((t, float(data.qpos[0] - x0)))

        if viewer is not None:
            viewer.sync()
            time.sleep(model.opt.timestep)


if __name__ == "__main__":
    main()
