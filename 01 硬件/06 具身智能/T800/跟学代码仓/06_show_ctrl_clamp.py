"""
Demo 06: 输入 1000 控制值, 观察 clamp 是否生效
==============================================
知识点:
  - data.ctrl 存的是“你请求的”控制值, MuJoCo 不会回写修改它
  - 若电机 ctrllimited=true, mj_step/mj_forward 内部会先把 ctrl
    夹取(clamp)到 ctrlrange 范围内, 再用于计算力矩
  - 夹取后的“真实控制值”从 data.actuator_force 读取
    (gear=1 时它就等于被 clamp 后的力矩, 单位 N·m)
  - actuator.ctrllimited  是否启用范围限制
  - actuator.ctrlrange    允许的范围 [low, high]

结论预期: 输入 1000 后, 真实值=夹取后的边界值, 如 415 / 52 等
"""

import os

import mujoco

RESOURCE_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "resource")

# MuJoCo 在 Windows 上无法直接打开含中文的绝对路径, 因此先切到模型目录, 用相对文件名加载
os.chdir(RESOURCE_DIR)

model = mujoco.MjModel.from_xml_path("t800.xml")
data = mujoco.MjData(model)

INPUT_CTRL = 1000.0  # 故意输入一个远超所有电机上限的值

# 1) 给每个电机输入 1000
data.ctrl[:] = INPUT_CTRL

# 2) forward: 只计算状态/受力, 不推进仿真; 内部会执行 clamp
mujoco.mj_forward(model, data)

# 3) 对比“请求值”和“真实施加值”
print(f"共 {model.nu} 个电机, 输入控制值 = {INPUT_CTRL:.1f} N·m")
print("=" * 74)
print(f"{'电机名':<28s} {'ctrllimited':<11s} {'ctrlrange':<18s} {'真实控制值(已clamp)':>15s}")
print("-" * 74)

for i in range(model.nu):
    act = model.actuator(i)
    name = mujoco.mj_id2name(model, mujoco.mjtObj.mjOBJ_ACTUATOR, i)
    low, high = act.ctrlrange
    actual = data.actuator_force[i]  # 夹取后真实施加的力矩
    limited = bool(act.ctrllimited)
    marker = "  ✓被夹取" if abs(actual - INPUT_CTRL) > 1e-6 else ""
    print(f"{name:<28s} {str(limited):<11s} [{low:8.1f},{high:8.1f}] "
          f"{actual:15.3f}{marker}")

print("-" * 74)
print("说明: 输入 1000 超出上限, 真实控制值被 clamp 到各电机的 ctrlrange 上边界")
