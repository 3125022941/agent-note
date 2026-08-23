"""
MuJoCo 木块自由落体仿真
========================
在重力作用下，一个木块从高处自由下落，与地面发生碰撞反弹。

依赖: mujoco, numpy
运行: python block_fall.py
"""

import mujoco
import numpy as np
import time
import os

MODEL_XML = os.path.join(os.path.dirname(__file__), "block_fall.xml")
OUTPUT_VIDEO = os.path.join(os.path.dirname(__file__), "block_fall.mp4")


def run_simulation():
    model = mujoco.MjModel.from_xml_path(MODEL_XML)
    data = mujoco.MjData(model)

    renderer = mujoco.Renderer(model, height=480, width=640)

    print("=" * 50)
    print("MuJoCo 木块自由落体仿真")
    print("=" * 50)
    print(f"重力加速度: g = -{model.opt.gravity[2]:.2f} m/s²")
    print(f"时间步长:   dt = {model.opt.timestep:.4f} s")
    print(f"仿真总时长: 5.0 s")
    print(f"初始位置:   (0, 0, 2) m")
    print("-" * 50)
    print(f"{'时间(s)':>10} {'x(m)':>8} {'y(m)':>8} {'z(m)':>8} {'vz(m/s)':>10}")
    print("-" * 50)

    duration = 5.0
    dt = model.opt.timestep
    steps = int(duration / dt)

    frames = []

    for step in range(steps + 1):
        t = step * dt

        if step % 10 == 0:
            pos = data.qpos[:3].copy()
            vel = data.qvel[:3].copy()
            print(f"{t:10.3f} {pos[0]:8.3f} {pos[1]:8.3f} {pos[2]:8.3f} {vel[2]:10.3f}")

            renderer.update_scene(data)
            pixels = renderer.render()
            frames.append(pixels)

        mujoco.mj_step(model, data)

    print("-" * 50)
    print(f"仿真结束。最终位置: z = {data.qpos[2]:.4f} m")
    print(f"最终速度: vz = {data.qvel[2]:.4f} m/s")

    if frames:
        try:
            import imageio
            imageio.mimsave(OUTPUT_VIDEO, frames, fps=30)
            print(f"\n视频已保存至: {OUTPUT_VIDEO}")
        except ImportError:
            print("\n[提示] 安装 imageio 可生成视频: pip install imageio")
            print(f"      当前已捕获 {len(frames)} 帧画面，可用如下方式查看:")
            print(f"      python -c \"import imageio; imageio.mimsave('{OUTPUT_VIDEO}', frames, fps=30)\"")

    renderer.close()


if __name__ == "__main__":
    run_simulation()