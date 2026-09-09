"""
Demo 11: 扫描基座高度 z, 统计机器人-地面接触数量
==================================================
用途: 找一个合适的 BASE_Z ——
  - 太高: 机器人悬空, 落下时砸地;
  - 太低: 脚底陷入地面(穿透);
  我们遍历 z ∈ [0.5, 1.5]m 步长 2cm, 对每个 z 把基座摆到该高度,
  只做一次 mj_forward(不步进), 数“机器人几何体与世界/地面”的接触对数量。
  count>0 说明脚已接触地面; 脚刚好接地的那段 z 就是最合适的初始高度。

运行:  python 11_t800_scan_base_z_contacts.py
"""

import os
from pathlib import Path

import mujoco
import numpy as np

ROOT = Path(__file__).resolve().parent
RESOURCE_DIR = ROOT.parent / "resource"
os.chdir(RESOURCE_DIR)  # 解决中文路径加载问题

Z_START = 0.50
Z_END = 1.50
DZ = 0.02

model = mujoco.MjModel.from_xml_path("t800.xml")
data = mujoco.MjData(model)


def count_world_contacts():
    """统计机器人与世界(world body)发生接触的接触对数量"""
    n = 0
    for i in range(int(data.ncon)):
        c = data.contact[i]
        b1 = int(model.geom_bodyid[int(c.geom1)])
        b2 = int(model.geom_bodyid[int(c.geom2)])
        if (b1 == 0) ^ (b2 == 0):   # 恰好一个属于世界 → 机器人与地面接触
            n += 1
    return n


zs = np.arange(Z_START, Z_END + 0.5 * DZ, DZ, dtype=np.float32)
print(f"模型: {model.ngeom} 个 geom; 扫描 z ∈ [{Z_START},{Z_END}]m, 步长 {DZ}m, 共 {zs.size} 点")
print(f"{'z(m)':>6}  {'机器人-地面接触数':>12}  {'总接触 ncon':>8}")
print("-" * 36)

max_contact_z = None
for z in zs:
    mujoco.mj_resetData(model, data)     # 清空, 关节归零(直腿)
    data.qpos[2] = float(z)              # 基座高度
    data.qpos[3] = 1.0                   # 姿态四元数 = 单位(正立)
    mujoco.mj_forward(model, data)

    cnt = count_world_contacts()
    if cnt > 0:
        max_contact_z = float(z)         # 有接触的最高 z = 临界高度
    print(f"{float(z):6.2f}  {cnt:12d}  {int(data.ncon):8d}")

print("-" * 36)
print(f"接地临界(从高处下降刚接触地面)的基座高度 z ≈ {max_contact_z:.2f}m")
print(f"  z > {max_contact_z:.2f}m : 悬空(会下坠砸地)")
print(f"  明显低于 {max_contact_z:.2f}m : 脚部穿地")
print(f"  → 初始 BASE_Z 取 {max_contact_z:.2f} m 附近最合适(接近但不穿透)")
