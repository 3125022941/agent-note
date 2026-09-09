"""
Demo 07: 用 MuJoCo 自带电机滑块手动驱动 T800 关节
==================================================
最简单教学版: 不做任何控制器, 只加载模型 + 打开 viewer + 步进仿真。
T800 的 25 个关节都带电机(motor), MuJoCo viewer 右侧 Control 面板
会为每个电机自动生成一个滑块(上限 = ctrlrange):
    勾选电机 -> 拖动滑块 -> 该关节按给定力矩转动

操作说明 (窗口内):
  右侧 Control 面板: 逐个勾选电机, 拖动滑块设置力矩, 观察对应关节运动
  空格             暂停 / 继续仿真
  F1 等            切换面板显示
  关闭窗口退出
"""

import time

import mujoco
import mujoco.viewer
import os

RESOURCE_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "resource")

# MuJoCo 在 Windows 上无法直接打开含中文的绝对路径, 因此先切到模型目录, 用相对文件名加载
os.chdir(RESOURCE_DIR)

model = mujoco.MjModel.from_xml_path("t800.xml")
data = mujoco.MjData(model)
mujoco.mj_resetData(model, data)

# 浮动基座 "虚拟固定": 每步把基座锁回初始位姿, 让机器人悬停原地,
# 这样滑块驱动的关节运动清晰可见(整机不会砸到地面)
base_ref = data.qpos[:7].copy()

print(f"T800 已加载: {model.nbody} 刚体, {model.njnt} 关节, {model.nu} 电机")
print("在 viewer 右侧 Control 面板勾选并拖动电机滑块, 手动驱动各个关节")
print("关闭 viewer 窗口即可退出程序")

with mujoco.viewer.launch_passive(model, data) as viewer:
    while viewer.is_running():
        mujoco.mj_step(model, data)          # 步进仿真(滑块写入的 ctrl 在此生效)
        data.qpos[:7] = base_ref             # 虚拟固定基座位置/姿态
        data.qvel[:6] = 0.0                  # 基座速度清零
        viewer.sync()                        # 刷新画面
        time.sleep(model.opt.timestep)       # 贴近实时
