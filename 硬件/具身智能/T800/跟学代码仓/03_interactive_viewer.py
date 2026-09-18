"""
Demo 03: 交互式控制 T800 机器人
================================
知识点:
  - mujoco.viewer.launch_passive() 启动交互式 3D 查看窗口
  - 在 viewer 中可以手动控制 25 个电机:
    * Control 面板拖动滑块 → 设置电机力矩/位置
    * Ctrl + 左键拖动刚体 → 施加扰动力拖拽机器人
  - viewer.is_running() 判断窗口是否开启
  - viewer.sync() 将物理状态同步到渲染画面
  - while 循环 + mj_step 构成实时仿真主循环

操作说明 (窗口内):
  鼠标左键拖动     旋转视角
  鼠标右键拖动     平移视角
  滚轮             缩放
  双击刚体         选中该部件
  Ctrl + 左键拖动  拖拽机器人身体部件
  Control 面板     拖动滑块控制 25 个电机
  空格             暂停 / 继续物理仿真
"""

import mujoco
import mujoco.viewer
import os
import time

RESOURCE_DIR = os.path.join(os.path.dirname(__file__), "resource")

# 路径含中文时, MuJoCo 的 C 层按绝对路径打开非 ASCII 文件名会失败,
# 因此先切到 resource 目录, 再用相对文件名加载(与 15 号做法一致)。
os.chdir(RESOURCE_DIR)
os.environ["MUJOCO_MJCF"] = RESOURCE_DIR

model = mujoco.MjModel.from_xml_path("t800.xml")
data = mujoco.MjData(model)

print("T800 交互式查看器已启动")
print("=" * 50)
print(f"刚体: {model.nbody}  关节: {model.njnt}  电机: {model.nu}")
print("关闭 viewer 窗口即可退出程序")
print("=" * 50)

with mujoco.viewer.launch_passive(model, data) as viewer:
    while viewer.is_running():
        mujoco.mj_step(model, data)
        viewer.sync()
        time.sleep(model.opt.timestep)
