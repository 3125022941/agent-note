"""
Demo 05: 遍历 T800 的每个关节电机, 打印 ctrlrange
==================================================
知识点:
  - model.nu                执行器(电机)总数
  - model.actuator(i)       按序号访问电机, 返回 MjActuator
  - actuator.ctrlrange      电机力矩上下限 [ctrl_low, ctrl_high] (单位: N·m)
  - actuator.trnid[0]       电机驱动的关节 id, 可反查关节名
  - mujoco.mj_id2name()     把 id 翻译成名字
"""

import os

import mujoco

RESOURCE_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "resource")

# MuJoCo 在 Windows 上无法直接打开含中文的绝对路径, 因此先切到模型目录, 用相对文件名加载
os.chdir(RESOURCE_DIR)

model = mujoco.MjModel.from_xml_path("t800.xml")

print(f"T800 共 {model.nu} 个关节电机, ctrlrange 单位: N·m")
print("=" * 60)
print(f"{'电机名':<30s} {'驱动的关节':<26s} ctrlrange(N·m)")
print("-" * 60)

for i in range(model.nu):
    act = model.actuator(i)
    act_name = mujoco.mj_id2name(model, mujoco.mjtObj.mjOBJ_ACTUATOR, i)
    jid = act.trnid[0]  # 该电机驱动的关节 id
    jnt_name = mujoco.mj_id2name(model, mujoco.mjtObj.mjOBJ_JOINT, jid) or "(unnamed)"
    low, high = act.ctrlrange
    print(f"{act_name:<30s} {jnt_name:<26s} [{low:8.1f}, {high:8.1f}]")

print("-" * 60)
print("遍历完成")
