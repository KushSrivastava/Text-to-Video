# Looks at one person: whole figure from two sides, the head from three. blender -b --factory-startup --gpu-backend vulkan <who>.blend --python figure.py -- <out folder> <who> ["A=0.5,Down=0.3"]
import math, os, sys
import bpy
from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import corridor as c
from act import *

out, who, *sets = sys.argv[sys.argv.index("--") + 1:]
s = bpy.context.scene
s.render.engine = next(e.identifier for e in type(s.render).bl_rna.properties["engine"].enum_items if "EEVEE" in e.identifier)
s.view_settings.view_transform, s.eevee.use_raytracing, s.eevee.taa_render_samples = "Standard", False, 10
s.world = s.world or bpy.data.worlds.new("air")
s.world.use_nodes = True
s.world.node_tree.nodes["Background"].inputs[0].default_value = c.rgb("#a8b5b3")
sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
sun.data.energy, sun.data.angle, sun.rotation_euler = 3.2, 0.05, (math.radians(50), 0, math.radians(38))
s.collection.objects.link(sun)
for m in bpy.data.materials:
    if m.name.startswith("ink"): m.use_backface_culling_shadow = True
b = Body(bpy.data.objects[f"{who} bones"], bpy.data.objects[f"{who} face"])
clips = Clips(os.path.join(os.path.dirname(os.path.abspath(__file__)), "moves.npz"))
D, _ = clips.at("Idle_Loop", 0.1)
D = dict(D)
for side in "LR": b.fingers(D, side, 13)
keys_ = dict(p.split("=") for p in sets[0].split(",")) if sets else {}
for k in b.face.data.shape_keys.key_blocks: k.value = float(keys_.get(k.name.split("Fcl_")[-1], 0))
cam = bpy.data.objects.new("camera", bpy.data.cameras.new("camera"))
s.collection.objects.link(cam)
s.camera = cam
for i, (turn, high, lens, far, w, h) in enumerate(((20, 0.86, 85, 5.2, 420, 860), (165, 0.86, 85, 5.2, 420, 860), (0, 1.56, 150, 2.0, 520, 860), (35, 1.56, 150, 2.0, 520, 860), (88, 1.56, 150, 2.0, 520, 860))):
    b.key(i, D, Vector((0, 0, -0.012)), (0, 0, 0), turn)
    s.frame_set(i)
    s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = w, h, 100
    cam.location, cam.rotation_euler, cam.data.lens, cam.data.sensor_fit, cam.data.sensor_height = (0, -far, high), (math.pi / 2, 0, 0), lens, "VERTICAL", 30
    s.render.filepath = os.path.join(out, f"figure-{i}.png")
    bpy.ops.render.render(write_still=True)
print("RESULT figure", who, flush=True)
