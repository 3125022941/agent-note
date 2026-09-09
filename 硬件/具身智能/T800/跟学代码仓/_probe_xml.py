import os
import mujoco

RES = r"F:\obsidian_agent\agent\硬件\具身智能\T800\跟学代码仓\resource"
os.chdir(RES)
src = open("t800.xml", encoding="utf-8").read()
block = """
  <worldbody>
    <body name="red_block" pos="0.6 0 0.04">
      <geom name="red_block_geom" type="box" size="0.04 0.04 0.04"
            mass="0.4" rgba="0.9 0.15 0.1 1"/>
      <freejoint/>
    </body>
  </worldbody>
"""
xml = src.replace("</mujoco>", block + "</mujoco>")
m = mujoco.MjModel.from_xml_string(xml)
d = mujoco.MjData(m)
d.qpos[2] = 1.02
mujoco.mj_forward(m, d)
bid = mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_BODY, "red_block")
gid = mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_GEOM, "red_block_geom")
print("OK nbody", m.nbody, "ngeom", m.ngeom, "block body id", bid, "geom id", gid)
for _ in range(50):
    mujoco.mj_step(m, d)
print("step ok t=", round(d.time, 4), "block z=", round(d.qpos[2 + bid - 1], 4))
