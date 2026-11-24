"""
Demo 02: 加载 T800 模型并打印结构信息
=======================================
知识点:
  - mujoco.MjModel.from_xml_path() 加载 XML 模型
  - model.nbody / model.njnt / model.nu 等属性获取模型规模
  - model.body() / model.jnt() / model.actuator() 遍历模型组件
  - MuJoCo 通过 MUJOCO_MJCF 环境变量解析 <include> 引用
  - joint.type / actuator.dyntype 返回 numpy 数组，需用 int() 转换
"""

import mujoco
import os

RESOURCE_DIR = os.path.join(os.path.dirname(__file__), "resource")
XML_PATH = os.path.join(RESOURCE_DIR, "t800.xml")

os.environ["MUJOCO_MJCF"] = RESOURCE_DIR

model = mujoco.MjModel.from_xml_path(XML_PATH)

print("=" * 60)
raw_names = model.names
null_idx = raw_names.find(b"\x00")
model_name = raw_names[:null_idx].decode() if null_idx > 0 else "unknown"
print(f"模型名称: {model_name}")
print("=" * 60)

print(f"\n{'类别':<12} {'数量':>6}")
print("-" * 20)
print(f"{'刚体(body)':<12} {model.nbody:>6}")
print(f"{'关节(joint)':<12} {model.njnt:>6}")
print(f"{'执行器(电机)':<12} {model.nu:>6}")
print(f"{'几何体(geom)':<12} {model.ngeom:>6}")
print(f"{'传感器(sensor)':<12} {model.nsensor:>6}")
print(f"{'场地(site)':<12} {model.nsite:>6}")

print("\n" + "=" * 60)
print("【刚体列表】")
print("-" * 60)
for i in range(model.nbody):
    name = mujoco.mj_id2name(model, mujoco.mjtObj.mjOBJ_BODY, i)
    print(f"  body[{i:2d}]: {name}")

print("\n" + "=" * 60)
print("【关节列表】")
print("-" * 60)
type_names = {0: "free", 1: "ball", 2: "slide", 3: "hinge"}
for i in range(model.njnt):
    name = mujoco.mj_id2name(model, mujoco.mjtObj.mjOBJ_JOINT, i) or "(unnamed)"
    jtype_val = int(model.jnt_type[i].item())
    jtype = type_names.get(jtype_val, f"type_{jtype_val}")
    print(f"  joint[{i:2d}]: {name:<30s} type={jtype}")

print("\n" + "=" * 60)
print("【电机列表】")
print("-" * 60)
for i in range(model.nu):
    name = mujoco.mj_id2name(model, mujoco.mjtObj.mjOBJ_ACTUATOR, i) or "(unnamed)"
    act = model.actuator(i)
    low, high = act.ctrlrange
    print(f"  motor[{i:2d}]: {name:<35s}  ctrl=[{low:>7.1f}, {high:>7.1f}]")

print("\n" + "=" * 60)
print("模型加载完成 ✓")
print("=" * 60)