"""
MuJoCo 木块自由落体 — 最简 Demo
===================================
单文件即可运行，内嵌 XML 模型字符串。
"""

import mujoco

XML = """
<mujoco model="block_fall">
  <compiler angle="radian"/>
  <option timestep="0.005" gravity="0 0 -9.81"/>
  <worldbody>
    <light pos="0 0 3" dir="0 0 -1" diffuse="0.6 0.6 0.6"/>
    <geom name="ground" type="plane" size="5 5 0.1" rgba="0.8 0.9 0.8 1" condim="3"/>
    <body name="block" pos="0 0 2">
      <freejoint name="block_joint"/>
      <geom name="block_geom" type="box" size="0.2 0.2 0.2"
            rgba="0.8 0.2 0.2 1" mass="1" friction="1.0 0.005 0.001"/>
    </body>
  </worldbody>
  <default>
    <joint damping="0.1" armature="0.01"/>
    <geom condim="3" solref="0.02 1" solimp="0.95 0.99 0.001"/>
  </default>
</mujoco>
"""

model = mujoco.MjModel.from_xml_string(XML)
data = mujoco.MjData(model)

print(" MuJoCo 木块自由落体 ")
print(f"dt={model.opt.timestep}s  g={-model.opt.gravity[2]}m/s²  初始z=2m")
print(f"{'t':>6}  {'z':>8}  {'vz':>8}")
print("-" * 28)

for step in range(1001):
    if step % 50 == 0:
        t = step * model.opt.timestep
        z = data.qpos[2]
        vz = data.qvel[2]
        print(f"{t:6.3f}  {z:8.3f}  {vz:8.3f}")
    mujoco.mj_step(model, data)

print("-" * 28)
print(f"最终: z={data.qpos[2]:.4f}m,  vz={data.qvel[2]:.4f}m/s")