# Paints the things that are used as pictures inside the scenes: the traffic (seen from the side), the photo of the new car, Aarav's face in the dark phone screen.
# blender -b --factory-startup --gpu-backend vulkan [aarav.blend] --python traffic.py -- <pictures folder> sprites|photo|face
import math, os, sys
import bpy
from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import corridor as c
from corridor import box, paint, rgb

HERE = os.path.dirname(os.path.abspath(__file__))
# name: (width of the picture, height, in metres); the wheels stand on z = 0, the picture begins 0.3 below
SIZE = {"car1": (4.8, 2.3), "car2": (4.8, 2.3), "auto": (3.7, 2.5), "bus": (9.0, 3.9), "tempo": (5.4, 3.1), "scooter": (2.8, 2.4)}
LOW = 0.3


def hull(name, side, w0, w1, mat, z0, z1, round_=0.05, y=0.0):
    """A body from its side view: w0, w1 = half width at the height z0 and z1."""
    wide = lambda z: w0 + (w1 - w0) * min(1, max(0, (z - z0) / (z1 - z0)))
    n = len(side)
    v = [(x, y + s * wide(z), z) for s in (-1, 1) for x, z in side]
    f = [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))] + [(i, n + i, n + (i + 1) % n, (i + 1) % n) for i in range(n)]
    me = bpy.data.meshes.new(name)
    me.from_pydata(v, [], f)
    me.materials.append(mat)
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    import bmesh
    b = bmesh.new()
    b.from_mesh(me)
    bmesh.ops.recalc_face_normals(b, faces=b.faces)
    b.to_mesh(me)
    b.free()
    if round_:
        m = o.modifiers.new("round", "BEVEL")
        m.width, m.segments = round_, 3
    return o


def wheel(x, y, r, wide=0.17):
    for rr, w, m in ((r, wide, paint("tyre", "#2b2b2c", 0.9)), (r * 0.62, wide + 0.012, paint("hub", "#aeb3b3", 0.4)), (r * 0.18, wide + 0.02, paint("hub dark", "#6b6f70", 0.5))): c.disc(x, y, r, rr, m, (math.pi / 2, 0, 0), w)


def ball(x, y, z, r, mat, sx=1, sy=1, sz=1):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=14, radius=r, location=(x, y, z), scale=(sx, sy, sz))
    o = bpy.context.object
    for p in o.data.polygons: p.use_smooth = True
    o.data.materials.append(mat)
    return o


def stick(a, b, r, mat):
    a, b = Vector(a), Vector(b)
    bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=r, depth=(b - a).length, location=(a + b) / 2, rotation=(b - a).to_track_quat("Z", "Y").to_euler())
    bpy.context.object.data.materials.append(mat)
    for q in (a, b): ball(*q, r, mat)


def car(colour, glass="#4b5c66", chrome=False):
    body, pane, dark = paint("car " + colour, colour, 0.35), paint("car glass", glass, 0.2), paint("car dark", "#2e3032", 0.7)
    hull("car body", [(-1.78, 0.30), (-1.88, 0.55), (-1.84, 0.88), (-1.70, 0.97), (0.95, 0.97), (1.55, 0.88), (1.82, 0.72), (1.88, 0.48), (1.80, 0.30)], 0.80, 0.78, body, 0.3, 1.0, 0.07)
    hull("car top", [(-1.74, 0.94), (-1.50, 1.36), (-1.28, 1.47), (0.02, 1.49), (0.34, 1.42), (1.02, 0.94)], 0.76, 0.60, body, 0.94, 1.48, 0.06)
    for s in (-1, 1):                                       # side windows
        for q in ([(-1.46, 1.00), (-1.30, 1.34), (-0.56, 1.40), (-0.50, 1.00)], [(-0.42, 1.00), (-0.46, 1.40), (0.06, 1.40), (0.30, 1.33), (0.76, 1.00)]):
            w = lambda z: 0.767 - 0.16 * (z - 0.94) / 0.54
            me = bpy.data.meshes.new("pane")
            me.from_pydata([(x, s * (w(z) + 0.006), z) for x, z in q], [], [(0, 1, 2, 3)])
            me.materials.append(pane)
            bpy.context.scene.collection.objects.link(bpy.data.objects.new("pane", me))
    for x0, z0, x1, z1 in ((0.40, 1.42, 1.00, 0.98), (-1.53, 1.36, -1.76, 0.99)):  # front and back window
        me = bpy.data.meshes.new("pane")
        k = 0.02 if x0 > 0 else -0.02
        me.from_pydata([(x0 + k, -0.54, z0), (x0 + k, 0.54, z0), (x1 + k, 0.68, z1), (x1 + k, -0.68, z1)], [], [(0, 1, 2, 3)])
        me.materials.append(pane)
        bpy.context.scene.collection.objects.link(bpy.data.objects.new("pane", me))
    for s in (-1, 1):
        box(1.70, 1.87, s * 0.72 - 0.10, s * 0.72 + 0.075, 0.62, 0.76, paint("headlight", "#eef2ee", 0.2), 0.03)
        box(-1.885, -1.76, s * 0.72 - 0.10, s * 0.72 + 0.075, 0.68, 0.86, paint("tail light", "#a8322a", 0.3), 0.02)
        box(-1.5, 1.5, s * 0.79 - 0.01, s * 0.79 + 0.012, 0.40, 0.47, dark, 0.008)
        for x in (-0.62, 0.20): box(x, x + 0.16, s * 0.80 - 0.012, s * 0.80 + 0.012, 0.84, 0.865, paint("hub", "#aeb3b3", 0.4), 0.005)
        box(-0.462, -0.455, s * 0.79 - 0.01, s * 0.79 + 0.012, 0.45, 0.95, dark)
        box(0.52, 0.70, s * 0.90 - 0.06, s * 0.90 + 0.04, 0.98, 1.10, body, 0.02)
        for x in (-1.15, 1.18):
            c.disc(x, s * 0.72, 0.32, 0.37, dark, (math.pi / 2, 0, 0), 0.17)
            wheel(x, s * 0.73, 0.30)
    box(1.84, 1.90, -0.45, 0.45, 0.40, 0.56, dark, 0.02)
    box(1.89, 1.905, -0.20, 0.20, 0.44, 0.53, paint("plate", "#e9e6da", 0.6))


def rider(x, shirt, legs, helmet, lean=0.18):
    """Somebody on two wheels with a closed helmet."""
    sh, le, he = paint("rider " + shirt, shirt, 0.9), paint("legs " + legs, legs, 0.9), paint("helmet " + helmet, helmet, 0.35)
    hip, neck = Vector((x, 0, 0.82)), Vector((x + lean, 0, 1.33))
    stick(hip, neck - Vector((0, 0, 0.10)), 0.155, sh)
    ball(neck.x + 0.03, 0, neck.z + 0.17, 0.145, he)
    ball(neck.x + 0.085, 0, neck.z + 0.16, 0.105, paint("visor", "#2b3238", 0.2), 1, 1, 0.55)
    for s in (-1, 1):
        stick(hip + Vector((0, s * 0.08, 0)), (x + 0.42, s * 0.17, 0.72), 0.075, le)
        stick((x + 0.42, s * 0.17, 0.72), (x + 0.34, s * 0.17, 0.34), 0.060, le)
        box(x + 0.28, x + 0.52, s * 0.17 - 0.05, s * 0.17 + 0.05, 0.25, 0.34, paint("rider shoe", "#3a302b", 0.8), 0.03)
        stick(neck + Vector((0, s * 0.17, -0.08)), (x + 0.33, s * 0.24, 1.02), 0.052, sh)
        stick((x + 0.33, s * 0.24, 1.02), (x + 0.58, s * 0.25, 1.02), 0.040, paint("rider skin", "#a8734f", 0.9))


def vehicle(name):
    dark, metal = paint("car dark", "#2e3032", 0.7), paint("hub", "#aeb3b3", 0.4)
    if name == "car1": car("#c9ccca")
    if name == "car2": car("#7c3b38")
    if name == "auto":
        green, yellow = paint("auto green", "#4f7a4c", 0.5), paint("auto yellow", "#d6ad3f", 0.6)
        hull("auto body", [(-1.22, 0.32), (-1.28, 1.00), (0.55, 1.00), (0.86, 0.94), (1.16, 0.52), (0.95, 0.32)], 0.62, 0.62, green, 0.3, 1, 0.05)
        hull("auto roof", [(-1.26, 0.98), (-1.22, 1.58), (-1.10, 1.68), (0.36, 1.70), (0.52, 1.62), (0.84, 0.98)], 0.62, 0.55, yellow, 1, 1.7, 0.05)
        for s in (-1, 1):
            me = bpy.data.meshes.new("opening")
            me.from_pydata([(x, s * (0.632 - 0.07 * max(0, z - 1) / 0.7), z) for x, z in ((-0.66, 0.62), (-0.62, 1.52), (0.34, 1.54), (0.62, 1.00), (0.52, 0.62))], [], [(0, 1, 2, 3, 4)])
            me.materials.append(paint("auto inside", "#3a3d3a", 0.95))
            bpy.context.scene.collection.objects.link(bpy.data.objects.new("opening", me))
        me = bpy.data.meshes.new("auto window")
        me.from_pydata([(0.565, -0.46, 1.56), (0.565, 0.46, 1.56), (0.87, 0.52, 1.00), (0.87, -0.52, 1.00)], [], [(0, 1, 2, 3)])
        me.materials.append(paint("car glass", "#4b5c66", 0.2))
        bpy.context.scene.collection.objects.link(bpy.data.objects.new("auto window", me))
        box(-0.62, -0.1, -0.645, -0.60, 0.62, 0.84, paint("auto seat", "#7d3b34", 0.9), 0.03)
        khaki = paint("driver shirt", "#8f7c59", 0.9)
        stick((0.02, -0.54, 0.82), (0.07, -0.54, 1.14), 0.135, khaki)
        stick((0.02, -0.60, 0.74), (0.38, -0.60, 0.76), 0.075, paint("driver legs", "#3d4047", 0.9))
        stick((0.10, -0.64, 1.17), (0.24, -0.66, 0.97), 0.050, khaki); stick((0.24, -0.66, 0.97), (0.50, -0.60, 1.02), 0.036, paint("rider skin", "#a8734f", 0.9))
        ball(0.16, -0.60, 1.40, 0.10, paint("rider skin", "#a8734f", 0.9)); ball(0.145, -0.60, 1.435, 0.103, paint("driver hair", "#2a2422", 0.9))
        for x, y in ((-0.82, -0.52), (-0.82, 0.52), (0.92, 0)): wheel(x, y, 0.23, 0.12)
        ball(1.10, -0.12, 0.74, 0.08, paint("headlight", "#eef2ee", 0.2))
    if name == "bus":
        red, cream = paint("bus red", "#a04a3b", 0.5), paint("bus cream", "#ded3b8", 0.6)
        hull("bus", [(-4.0, 0.42), (-4.05, 2.75), (-3.9, 2.92), (3.85, 2.92), (4.02, 2.70), (4.08, 0.95), (4.0, 0.42)], 1.15, 1.10, red, 0.4, 2.9, 0.08)
        box(-4.03, 4.03, -1.165, 1.165, 1.28, 1.42, cream, 0.01)
        for i in range(7): box(-3.75 + i * 0.94, -2.93 + i * 0.94, -1.17, 1.17, 1.55, 2.30, paint("car glass", "#4b5c66", 0.2), 0.03)
        box(2.90, 3.62, -1.17, 1.17, 0.62, 2.35, paint("bus door", "#57666e", 0.3), 0.03)
        box(3.98, 4.10, -0.98, 0.98, 1.45, 2.45, paint("car glass", "#4b5c66", 0.2), 0.03)
        for k in range(5): ball(-3.1 + 0.94 * k + 0.1 * (k % 2), -1.10, 1.78, 0.13, paint("driver hair", "#2a2422", 0.9), 1, 0.4, 1.2)
        for x in (-2.5, 2.35):
            for s in (-1, 1): c.disc(x, s * 1.05, 0.46, 0.56, dark, (math.pi / 2, 0, 0), 0.24); wheel(x, s * 1.06, 0.46, 0.25)
    if name == "tempo":
        blue, cargo = paint("tempo blue", "#4d6c86", 0.5), paint("tempo box", "#b7b3a6", 0.7)
        hull("cab", [(0.75, 0.42), (0.75, 1.85), (0.95, 1.95), (1.55, 1.92), (1.95, 1.18), (2.02, 0.80), (2.0, 0.42)], 0.82, 0.76, blue, 0.4, 1.9, 0.06)
        box(-2.1, 0.66, -0.88, 0.88, 0.72, 2.25, cargo, 0.03)
        for i in range(8): box(-1.95 + i * 0.33, -1.93 + i * 0.33, -0.89, 0.89, 0.80, 2.18, paint("tempo rib", "#98948a", 0.8))
        box(-2.1, 0.75, -0.5, 0.5, 0.45, 0.72, dark)
        for s in (-1, 1):
            me = bpy.data.meshes.new("pane")
            me.from_pydata([(x, s * (0.822 - 0.04 * (z - 1.1)), z) for x, z in ((0.92, 1.18), (0.95, 1.78), (1.50, 1.78), (1.80, 1.18))], [], [(0, 1, 2, 3)])
            me.materials.append(paint("car glass", "#4b5c66", 0.2))
            bpy.context.scene.collection.objects.link(bpy.data.objects.new("pane", me))
            for x in (-1.35, 1.35): c.disc(x, s * 0.76, 0.36, 0.43, dark, (math.pi / 2, 0, 0), 0.17); wheel(x, s * 0.77, 0.34)
        ball(1.97, -0.60, 0.78, 0.09, paint("headlight", "#eef2ee", 0.2))
    if name == "scooter":
        body = paint("scooter", "#4f7f86", 0.4)
        for x in (-0.58, 0.66): wheel(x, 0, 0.245, 0.10)
        hull("rear", [(-0.90, 0.42), (-0.95, 0.66), (-0.60, 0.76), (0.02, 0.72), (0.06, 0.36), (-0.35, 0.28)], 0.16, 0.14, body, 0.3, 0.8, 0.05)
        hull("floor", [(0.0, 0.26), (0.0, 0.34), (0.42, 0.34), (0.42, 0.26)], 0.15, 0.15, body, 0.2, 0.4, 0.02)
        hull("shield", [(0.40, 0.28), (0.34, 0.60), (0.46, 0.98), (0.56, 0.98), (0.60, 0.55), (0.54, 0.28)], 0.20, 0.12, body, 0.3, 1.0, 0.04)
        box(-0.72, 0.04, -0.13, 0.13, 0.74, 0.82, paint("saddle", "#2f2a29", 0.8), 0.04)
        box(0.44, 0.60, -0.10, 0.10, 0.96, 1.08, body, 0.03); ball(0.60, 0, 1.00, 0.06, paint("headlight", "#eef2ee", 0.2))
        stick((0.50, -0.28, 1.05), (0.50, 0.28, 1.05), 0.018, dark)
        stick((0.56, 0, 0.60), (0.66, 0, 0.25), 0.035, metal)
        rider(-0.14, "#8e5a4a", "#434a57", "#33373c")


def light(sun=2.5):
    w = bpy.context.scene.world.node_tree.nodes["Background"].inputs
    w[0].default_value, w[1].default_value = rgb("#cdd7da"), 0.62
    d = bpy.data.lights.new("day sun", "SUN")
    d.energy, d.angle, d.color = sun, 0.06, (1.0, 0.95, 0.86)
    o = bpy.data.objects.new("day sun", d)
    o.rotation_euler = (math.radians(44), 0, math.radians(-34))
    bpy.context.scene.collection.objects.link(o)


def sprites(out):
    for name, (w, h) in SIZE.items():
        if os.environ.get("ONLY", name) != name: continue
        s = c.scene()
        light()
        vehicle(name)
        q = c.soft_shadow(0, 0, w * 0.44, 0.9, 0.75)
        q.location.z = 0.004
        cam = s.camera or bpy.data.objects.new("camera", bpy.data.cameras.new("camera"))
        if not s.camera:
            s.collection.objects.link(cam)
            s.camera = cam
        cam.location, cam.rotation_euler = (0, -10, 1.62), (math.pi / 2, 0, 0)
        cam.data.sensor_fit, cam.data.sensor_width, cam.data.lens = "HORIZONTAL", 36, 10 / w * 36
        cam.data.shift_x, cam.data.shift_y = 0, (h / 2 - LOW - 1.62) / w
        s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = int(w * 200), int(h * 200), 100
        s.render.film_transparent, s.render.image_settings.color_mode = True, "RGBA"
        s.render.filepath = os.path.join(out, f"ride-{name}.png")
        bpy.ops.render.render(write_still=True)
        print("RESULT", name, flush=True)


def photo(out):
    """Rohan and the new car, as he posted it. Nobody real, no real make."""
    from act import Body, Clips, rx, ry, rz
    import stall
    s = c.scene()
    light(2.9)
    stall.street()
    for o in list(s.objects):
        if o.name.startswith("near wall"): bpy.data.objects.remove(o)
    before = set(s.objects)
    car("#b4332c")
    for o in set(s.objects) - before:                        # it stands at the kerb, its front towards us
        o.location = Vector((0.55, 4.9, stall.ROAD)) + rz(-32) @ o.location
        o.rotation_mode = "QUATERNION"
        o.rotation_quaternion = rz(-32) @ o.rotation_euler.to_quaternion() if o.rotation_euler[:] != (0, 0, 0) else rz(-32)
    with bpy.data.libraries.load(os.path.join(HERE, "guest3.blend")) as (a, b): b.objects = [n for n in a.objects if n.startswith("guest3")]
    for o in b.objects: s.collection.objects.link(o)
    for m in bpy.data.materials:
        if m.name.startswith("ink"): m.use_backface_culling_shadow = True
    P = Body(bpy.data.objects["guest3 bones"], bpy.data.objects["guest3 face"])
    D = dict(Clips(os.path.join(HERE, "moves.npz")).at("Idle_Loop", 0.2)[0])
    for side in "LR": P.fingers(D, side, 13)
    D["C_Neck"], D["C_Head"] = rz(4) @ rx(-2), rz(8) @ rx(-5) @ ry(5)
    from film import hand_turn
    # one hand on the roof, the other shows the key
    P.arm_to(D, Vector(), "L", Vector((0.50, 0.06, 1.34)), hand_turn((0.90, 0.25, -0.05), (0.05, 0.1, 1), 1), Vector((0.2, 0.9, -0.5)), 1.0, 8)
    P.arm_to(D, Vector(), "R", Vector((-0.235, -0.28, 1.36)), hand_turn((-0.18, -0.15, 0.97), (-0.3, 0.9, 0.2), -1), Vector((-0.5, 0.1, -0.9)), 1.0, 42)
    P.key(0, D, Vector((0, 0, -0.012)), (-0.62, 4.15, stall.ROAD), 8)
    P.look(0, BRW_Sorrow=0.45, BRW_Surprised=0.45, EYE_Joy=0.25, MTH_Joy=0.55, MTH_Fun=0.5)
    s.frame_set(0)
    c.soft_shadow(-0.62, 4.15, 0.30, 0.25, 0.6).location.z = stall.ROAD + 0.006
    c.soft_shadow(0.55, 4.9, 1.9, 1.5, 0.75).location.z = stall.ROAD + 0.005
    cam = s.camera or bpy.data.objects.new("camera", bpy.data.cameras.new("camera"))
    if not s.camera:
        s.collection.objects.link(cam)
        s.camera = cam
    cam.location, cam.rotation_euler = (-0.15, -0.9, 1.42), (math.radians(86.5), 0, math.radians(-2))
    cam.data.sensor_fit, cam.data.sensor_width, cam.data.lens = "HORIZONTAL", 36, 52
    s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = 1360, 1400, 100
    s.render.film_transparent, s.render.image_settings.color_mode = False, "RGB"
    s.render.filepath = os.path.join(out, "photo-car.png")
    bpy.ops.render.render(write_still=True)
    print("RESULT photo", flush=True)


def face(out):
    """His own face, as the dark glass shows it: seen from the phone, left and right exchanged."""
    from act import Body, Clips, rx, ry, rz
    s = bpy.context.scene
    s.render.engine = next(e.identifier for e in type(s.render).bl_rna.properties["engine"].enum_items if "EEVEE" in e.identifier)
    s.view_settings.view_transform, s.eevee.use_raytracing, s.eevee.taa_render_samples = "Standard", False, 24
    s.world = s.world or bpy.data.worlds.new("air")
    s.world.use_nodes = True
    s.world.node_tree.nodes["Background"].inputs[1].default_value = 0
    d = bpy.data.lights.new("sun", "SUN")
    d.energy, d.angle = 3.2, 0.05
    o = bpy.data.objects.new("sun", d)
    o.rotation_euler = (math.radians(38), 0, math.radians(-50))
    s.collection.objects.link(o)
    for m in bpy.data.materials:
        if m.name.startswith("ink"): m.use_backface_culling_shadow = True
    b = Body(bpy.data.objects["aarav bones"], bpy.data.objects["aarav face"])
    D = dict(Clips(os.path.join(HERE, "moves.npz")).at("Idle_Loop", 0.1)[0])
    D["C_Neck"], D["C_Head"] = rx(22), rx(34) @ ry(-3)
    for e in "LR": D[f"J_Adj_{e}_FaceEye"] = D["C_Head"] @ rx(5)
    b.key(0, D, Vector(), (0, 0, 0), 0)
    s.frame_set(0)
    head = b.arm.matrix_world @ b.arm.pose.bones["J_Bip_C_Head"].head
    cam = bpy.data.objects.new("camera", bpy.data.cameras.new("camera"))
    s.collection.objects.link(cam)
    s.camera = cam
    look = Vector(head) + Vector((0, -0.055, 0.045))
    at = look + rx(44) @ Vector((0, -0.62, 0))
    cam.location = at
    cam.rotation_euler = (look - at).to_track_quat("-Z", "Y").to_euler()
    cam.data.sensor_fit, cam.data.sensor_width, cam.data.lens = "HORIZONTAL", 36, 56
    s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = 680, 1000, 100
    s.render.film_transparent, s.render.image_settings.color_mode = True, "RGBA"
    for i, k in enumerate((0.16, 0.45, 0.75, 1.0)):
        for p in b.face.data.shape_keys.key_blocks:
            p.value = {"BRW_Sorrow": 0.65, "EYE_Sorrow": 0.3, "MTH_Sorrow": 0.35, "EYE_Close": k}.get(p.name.split("Fcl_")[-1], 0)
        s.render.filepath = os.path.join(out, f"glass-face-{i}.png")
        bpy.ops.render.render(write_still=True)
    print("RESULT face", flush=True)


if __name__ == "__main__":
    out, *jobs = sys.argv[sys.argv.index("--") + 1:]
    for j in jobs: {"sprites": sprites, "photo": photo, "face": face}[j](os.path.abspath(out))
