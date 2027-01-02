# A sheet of expressions, to choose from. blender -b --factory-startup <who>.blend --python faces.py -- <out folder> <who> <turn> "A=0.5,Down=0.3" ...
import math, os, sys, time
import bpy
from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import corridor as c

out, who, look, *sets = sys.argv[sys.argv.index("--") + 1:]
s = bpy.context.scene
names = [e.identifier for e in type(s.render).bl_rna.properties["engine"].enum_items]
s.render.engine = next(e for e in names if "EEVEE" in e)
s.view_settings.view_transform = "Standard"
s.eevee.use_raytracing = False
s.world = s.world or bpy.data.worlds.new("air")
s.world.use_nodes = True
s.world.node_tree.nodes["Background"].inputs[0].default_value = c.rgb("#8fa89f")
s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage, s.eevee.taa_render_samples = 480, 560, 100, 12
sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
sun.data.energy, sun.data.angle, sun.rotation_euler = 3.2, 0.05, (math.radians(50), 0, math.radians(40))
s.collection.objects.link(sun)
arm, face = bpy.data.objects[f"{who} bones"], bpy.data.objects[f"{who} face"]
arm.rotation_mode = "XYZ"
arm.rotation_euler.z = math.radians(float(look))
h = arm.data.bones["J_Bip_C_Head"].head_local
cam = bpy.data.objects.new("camera", bpy.data.cameras.new("camera"))
cam.location, cam.rotation_euler, cam.data.lens = (0, -1.7, h.z + 0.055), (math.pi / 2, 0, 0), 150
s.collection.objects.link(cam)
s.camera = cam
for m in bpy.data.materials:
    if m.name.startswith("ink"): m.use_backface_culling_shadow = True
for i, q in enumerate(sets):
    v = dict(p.split("=") for p in q.split(",") if p)
    for b in face.data.shape_keys.key_blocks: b.value = float(v.get(b.name.split("Fcl_")[-1], 0))
    s.render.filepath = os.path.join(out, f"face-{who}-{i}.png")
    bpy.ops.render.render(write_still=True)
print("RESULT faces", len(sets), flush=True)
