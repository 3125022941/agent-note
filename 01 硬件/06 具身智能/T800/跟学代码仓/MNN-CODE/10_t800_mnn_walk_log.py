"""
Demo 10(修正版): MNN 闭环稳定向前走 + 100ms 步态分析日志
=========================================================
与 Demo 09 相同, 使用老师 20/21 的真实 obs/PD/常数(机器人稳定向前走),
额外每 100ms 输出便于分析步态的日志:

  [POSE ] 机身位置 pos(x,y,z) 与姿态 rpy(°)
  [INFER] MNN 推理耗时(ms)、|action|max、action 前 4 项
  [PD   ] 22 关节最大位置误差(°)@关节名、输出力矩均值/最大(N·m)
  结束   打印总位移与平均前向速度

HEADLESS=1 时不弹窗口, 跑 TIME_LIMIT(默认15s)后自动结束并汇总。

运行:
  python 10_t800_mnn_walk_log.py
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

# ---- 老师代码常量(20/21): 与 Demo 09 相同 ----
ACTIVE_JOINT_NAMES = [
    "J00_HIP_PITCH_L", "J01_HIP_ROLL_L", "J02_HIP_YAW_L", "J03_KNEE_PITCH_L",
    "J04_ANKLE_PITCH_L", "J05_ANKLE_ROLL_L", "J06_HIP_PITCH_R", "J07_HIP_ROLL_R",
    "J08_HIP_YAW_R", "J09_KNEE_PITCH_R", "J10_ANKLE_PITCH_R", "J11_ANKLE_ROLL_R",
    "J13_SHOULDER_PITCH_L", "J14_SHOULDER_ROLL_L", "J15_SHOULDER_YAW_L",
    "J16_ELBOW_PITCH_L", "J17_ELBOW_YAW_L", "J18_SHOULDER_PITCH_R",
    "J19_SHOULDER_ROLL_R", "J20_SHOULDER_YAW_R", "J21_ELBOW_PITCH_R", "J22_ELBOW_YAW_R",
]
DEFAULT_Q = np.array([
    -0.06, 0.0, 0.0, 0.12, -0.06, 0.0,
    -0.06, 0.0, 0.0, 0.12, -0.06, 0.0,
    0.0, 0.15, 0.0, -0.25, 0.0,
    0.0, -0.15, 0.0, -0.25, 0.0,
], dtype=np.float32)
HOMING_Q = np.array([
    0.0, 0.0, -0.12, 0.24, -0.12, 0.0,
    0.0, 0.0, -0.12, 0.24, -0.12, 0.0,
    0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0,
], dtype=np.float32)
ACTION_SCALE = np.array([
    0.5, 0.2, 0.2, 0.5, 0.5, 0.2,
    0.5, 0.2, 0.2, 0.5, 0.5, 0.2,
    0.2, 0.2, 0.05, 0.2, 0.05, 0.2, 0.2, 0.05, 0.2, 0.05,
], dtype=np.float32)
KP = np.array([
    180, 100, 100, 180, 40, 40,
    180, 100, 100, 180, 40, 40,
    60, 50, 50, 60, 50, 60, 50, 50, 60, 50,
], dtype=np.float32)
KD = np.array([
    5.0, 3.0, 3.0, 5.0, 0.3, 0.3,
    5.0, 3.0, 3.0, 5.0, 0.3, 0.3,
    0.3, 0.3, 0.3, 0.3, 0.3, 0.3, 0.3, 0.3, 0.3, 0.3,
], dtype=np.float32)
COMMAND_SCALE = np.array([2.0, 2.0, 1.0], dtype=np.float32)
BASE_Z = 1.02


def quat_to_rot_wxyz(quat):
    w, x, y, z = quat / max(np.linalg.norm(quat), 1e-9)
    return np.array([
        [1 - 2 * (y*y + z*z), 2 * (x*y - z*w), 2 * (x*z + y*w)],
        [2 * (x*y + z*w), 1 - 2 * (x*x + z*z), 2 * (y*z - x*w)],
        [2 * (x*z - y*w), 2 * (y*z + x*w), 1 - 2 * (x*x + y*y)],
    ], dtype=np.float32)


def quat_to_rpy_deg(quat):
    import math
    w, x, y, z = quat
    roll = math.atan2(2 * (w * x + y * z), 1 - 2 * (x * x + y * y))
    sinp = 2 * (w * y - z * x)
    pitch = math.copysign(math.pi / 2, sinp) if abs(sinp) >= 1 else math.asin(sinp)
    yaw = math.atan2(2 * (w * z + x * y), 1 - 2 * (y * y + z * z))
    return [math.degrees(v) for v in (roll, pitch, yaw)]


def smoothstep(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3.0 - 2.0 * x)


def main():
    RESOURCE_DIR = ROOT.parent / "resource"
    os.chdir(RESOURCE_DIR)
    model = mujoco.MjModel.from_xml_path("t800.xml")
    data = mujoco.MjData(model)
    data.qpos[0] = 0.0
    data.qpos[1] = 0.0
    data.qpos[2] = BASE_Z
    mujoco.mj_forward(model, data)

    qa = np.array([model.jnt_qposadr[mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_JOINT, n)]
                   for n in ACTIVE_JOINT_NAMES], dtype=np.int32)
    va = np.array([model.jnt_dofadr[mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_JOINT, n)]
                   for n in ACTIVE_JOINT_NAMES], dtype=np.int32)
    aa = np.array([mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_ACTUATOR, "motor_" + n)
                   for n in ACTIVE_JOINT_NAMES], dtype=np.int32)

    mp = str(POLICY_FILE)
    if not mp.isascii():
        cache = Path(tempfile.gettempdir()) / "t800_mnn_cache"
        cache.mkdir(exist_ok=True)
        mp = str(cache / POLICY_FILE.name)
        shutil.copy2(POLICY_FILE, mp)
    import MNN  # type: ignore
    net = MNN.Interpreter(mp)
    session = net.createSession()
    tin = net.getSessionInput(session)
    tout = net.getSessionOutput(session)

    def build_obs(last_action):
        q = data.qpos[qa].astype(np.float32)
        qd = data.qvel[va].astype(np.float32)
        ang = data.qvel[3:6].astype(np.float32)
        g = -quat_to_rot_wxyz(data.qpos[3:7]).T @ np.array([0.0, 0.0, 1.0], np.float32)
        return np.concatenate([q - DEFAULT_Q, qd * 0.05, last_action, ang, g]).astype(np.float32)

    def infer(obs):
        host_in = MNN.Tensor(tin.getShape(), MNN.Halide_Type_Float,
                             obs.reshape(1, -1).astype(np.float32),
                             MNN.Tensor_DimensionType_Caffe)
        tin.copyFrom(host_in)
        net.runSession(session)
        shp = tout.getShape()
        host_out = MNN.Tensor(shp, MNN.Halide_Type_Float, np.zeros(shp, np.float32),
                              MNN.Tensor_DimensionType_Caffe)
        tout.copyToHostTensor(host_out)
        return np.asarray(host_out.getData(), np.float32).reshape(-1)

    history = np.zeros((15, 72), np.float32)
    last_action = np.zeros(22, np.float32)
    history[:] = build_obs(last_action)
    command = np.array([0.4, 0.0, 0.0], np.float32)

    lo = model.actuator_ctrlrange[aa, 0]
    hi = model.actuator_ctrlrange[aa, 1]
    x0 = float(data.qpos[0])

    print(f"策略: {POLICY_FILE.name}  被控关节 {len(ACTIVE_JOINT_NAMES)} 个, 指令 vx={command[0]:.2f}")
    print("日志: 每 100ms 输出 POSE/INFER/PD 三行(修正版: 与老师 20/21 同款 obs/PD)")

    headless = os.environ.get("HEADLESS") == "1"
    time_limit = float(os.environ.get("TIME_LIMIT", "15")) if headless else float("inf")
    samples = []          # (t, x) 用于汇总
    last_log = 0.0
    next_ctrl = 0.0
    t0 = time.perf_counter()

    with mujoco.viewer.launch_passive(model, data) if not headless else _null_cm() as viewer:
        while (viewer is None or viewer.is_running()) and data.time < time_limit:
            if data.time >= next_ctrl - 1e-9:
                history[:-1] = history[1:]
                history[-1] = build_obs(last_action)
                obs = np.concatenate([history.reshape(-1), command * COMMAND_SCALE]).astype(np.float32)

                tm = time.perf_counter()
                action = infer(obs)
                infer_ms = (time.perf_counter() - tm) * 1e3

                q_des = DEFAULT_Q + action * ACTION_SCALE
                if data.time < 0.5:
                    w = smoothstep(data.time / 0.5)
                    q_des = HOMING_Q * (1 - w) + q_des * w

                tau = KP * (q_des - data.qpos[qa]) - KD * data.qvel[va]
                data.ctrl[aa] = np.clip(tau, lo, hi)
                last_action = action.copy()
                next_ctrl += 0.01

                if data.time >= last_log:      # 100ms 日志节拍(在控制更新后打印)
                    last_log = data.time + 0.1
                    pos = data.qpos[:3]
                    rpy = quat_to_rpy_deg(data.qpos[3:7])
                    err_deg = np.degrees(np.abs(q_des - data.qpos[qa]))
                    k = int(np.argmax(err_deg))
                    print(f"[POSE ] t={data.time:6.2f}s pos=({pos[0]:+6.3f},{pos[1]:+6.3f},{pos[2]:6.3f})m "
                          f"rpy=({rpy[0]:+6.1f},{rpy[1]:+6.1f},{rpy[2]:+6.1f})°")
                    print(f"[INFER] t={data.time:6.2f}s 推理={infer_ms:7.2f}ms "
                          f"|action|max={np.abs(action).max():.3f} action[:4]={action[:4].round(3).tolist()}")
                    print(f"[PD   ] t={data.time:6.2f}s max|err|={err_deg.max():6.2f}°@{ACTIVE_JOINT_NAMES[k]:<22s} "
                          f"|tau| mean={np.abs(tau).mean():6.1f} max={np.abs(tau).max():7.1f} N·m")
                    samples.append((float(data.time), float(pos[0] - x0)))

            mujoco.mj_step(model, data)
            if viewer is not None:
                viewer.sync()
                time.sleep(model.opt.timestep)

    if samples:
        ts, xs = zip(*samples)
        vx = (xs[-1] - xs[0]) / max(ts[-1] - ts[0], 1e-6)
        print(f"汇总: 总位移={xs[-1]:+.2f}m  平均前向速度={vx:+.2f} m/s")


class _null_cm:
    """headless 模式: 模拟 with ... as viewer(None)"""
    def __enter__(self):
        return None

    def __exit__(self, *exc):
        return False


if __name__ == "__main__":
    main()
