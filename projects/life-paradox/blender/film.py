# Life Paradox, the hospital scenes in 3D. One file for every shot; shots.py says what happens in each of them.
# blender -b --factory-startup --gpu-backend vulkan corridor.blend --python-exit-code 1 --python film.py -- <shot> <work folder> <jobs...>
# jobs: build            stage and animate the shot, keep it as <work>/<shot>/shot.blend (without it, that file must be the one opened)
#       room             the empty place, painted once, 125 % (room.png, and room-dim.png when a lamp flickers)
#       still=0,24,48    single pictures of the people, see-through (p0000.png ...)
#       film=0-239       all of them; pictures that are already there are kept
#       size=50 samples=12 every=1
import json, math, os, sys, time
import bpy
from mathutils import Matrix, Quaternion, Vector
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import act, corridor as c
from act import *

s = bpy.context.scene
PAGE = (1280, 720)


# ---------- the camera ----------
class Lens:
    """at: where it stands. yaw, pitch: where it looks (plus is left, up). see: (point, page x, page y): this point lands there.
    push: (zoom at the start, zoom per second, page x, page y): a slow push in towards that place on the page."""
    def __init__(self, at, F, yaw=0, pitch=0, see=None, vx=640, vy=360, push=(1, 0, 640, 360)):
        self.at, self.F, self.yaw, self.pitch, self.push, self.vx, self.vy = Vector(at), F, yaw, pitch, push, vx, vy
        self.turn = Matrix.Rotation(rad(yaw), 3, "Z") @ Matrix.Rotation(rad(90 + pitch), 3, "X")
        if see:
            p = self.turn.inverted() @ (Vector(see[0]) - self.at)
            self.vx, self.vy = see[1] - F * p.x / -p.z, see[2] + F * p.y / -p.z

    def zoom(self, t): return self.push[0] + self.push[1] * t

    def aim(self, t):
        cam, z = s.camera, self.zoom(t)
        cam.location, cam.rotation_euler = self.at, (rad(90 + self.pitch), 0, rad(self.yaw))
        px, py = self.push[2:]
        F, vx, vy = self.F * z, (self.vx - px) * z + px, (self.vy - py) * z + py
        d = cam.data
        d.sensor_width, d.lens, d.shift_x, d.shift_y = 36, F / 1280 * 36, -(vx - 640) / 1280, -(360 - vy) / 1280


# ---------- people and things ----------
CAST = None


def bring(who):
    with bpy.data.libraries.load(os.path.join(HERE, f"{who}.blend")) as (a, b): b.objects = [n for n in a.objects if n.startswith(who)]
    for o in b.objects: CAST.objects.link(o)
    return Body(bpy.data.objects[f"{who} bones"], bpy.data.objects[f"{who} face"])


def add(o):
    """This object belongs to the people layer."""
    for k in list(o.users_collection): k.objects.unlink(o)
    CAST.objects.link(o)
    return o


def shade(x, y, wide, deep, dark, z=0.004):
    o = add(c.soft_shadow(x, y, wide, deep, dark))
    o.location.z = z
    return o


def hang_on(o, body, bone):
    """Tie a thing to a bone; its own place is then written in the T-pose space of the person."""
    b = body.arm.data.bones["J_Bip_" + bone]
    o.parent, o.parent_type, o.parent_bone = body.arm, "BONE", b.name
    o.matrix_parent_inverse = (b.matrix_local @ Matrix.Translation((0, b.length, 0))).inverted()
    return o


def world(body, f, bone):
    """The bone's movement at a picture: T-pose space to world."""
    s.frame_set(f)
    a = body.arm
    return a.matrix_world @ a.pose.bones["J_Bip_" + bone].matrix @ a.data.bones["J_Bip_" + bone].matrix_local.inverted()


# ---------- sitting on the bench ----------
SEAT, FACE = (-1.225, 3.475), 78
CLASP = {"L": 0.0, "R": 0.0}


def hand_turn(fingers, back, m):
    """A hand from where its fingers point and where its back points."""
    return frame(Vector(fingers), Vector(back)) @ frame(Vector((m, 0, 0)), Vector((0, 0, 1))).inverted()


def sitting(b, clips, f, t, sit=1.0, yaw=0.0, nod=0.0, roll=0.0, eyes=(0.0, 0.0), breath=1.0, shoulders=0.0, twist=0.0, chest=0.0,
            hands=None, tight=0.0, shiver=0.0, face=None, at=SEAT, look=FACE, feet=0.0, tilt=0.0):
    """One picture of somebody on the bench. sit: how bent (1 = sunk, 0.45 = looking up). hands: {side: (wrist, turn, elbow, curl)}."""
    S, _ = clips.at("Sitting_Idle_Loop", t / 3.2)
    D = dict(S)
    knee = (b.H["L_LowerLeg"] - b.H["L_UpperLeg"]).length
    br = math.sin(t * 2 * math.pi / 3.9 + 0.6) * breath
    hip = Vector((0, 0, 0.545 - b.hip))
    D["C_Hips"] = rx(mix(-2, -6, sit))
    D["C_Spine"] = rz(twist * 0.3) @ rx(14 * sit)
    D["C_Chest"] = rz(twist * 0.7) @ rx(27 * sit + 0.7 * br) @ ry(tilt * 0.6)
    D["C_UpperChest"] = rz(twist) @ rx(35 * sit + 1.1 * br + chest) @ ry(tilt)
    D["C_Neck"] = rz(twist + yaw * 0.5) @ rx(mix(38 * sit, nod, 0.55)) @ ry(roll * 0.4)
    D["C_Head"] = rz(twist + yaw) @ rx(nod) @ ry(roll)
    for e in "LR": D[f"J_Adj_{e}_FaceEye"] = D["C_Head"] @ rz(eyes[0]) @ rx(eyes[1])
    for side, m in (("L", 1), ("R", -1)):
        D[f"{side}_Shoulder"] = D["C_UpperChest"] @ rz(-m * 6) @ ry(m * (5 - shoulders - 0.8 * br))
        ankle = Vector((m * 0.125, -knee - 0.012 + (0.030 if side == "R" else 0) + feet * m, b.H["L_Foot"].z))
        b.leg(D, hip, side, ankle, rz(m * 7), Vector((m * 0.10, -1, 0.35)))
        if hands and side in hands: wrist, turn, elbow, curl = hands[side]
        else:
            wrist = Vector((m * (0.062 - tight), -knee + 0.045 - (0.018 if side == "L" else 0), 0.640 + (0.010 if side == "L" else 0) + 0.0016 * shiver * hum(t, 11 + m, 6)))
            turn = frame(Vector((-m * 0.42, -0.62, -0.62)), Vector((-m * 0.30, -0.55, 0.70))) @ frame(Vector((m, 0, 0)), Vector((0, -1, 0))).inverted()
            elbow, curl = Vector((m * 0.85, 0.35, -0.30)), 15 + 600 * tight
        b.arm_to(D, hip, side, Vector(wrist), turn, Vector(elbow), 1.0, curl if not isinstance(curl, dict) else 0)
        if isinstance(curl, dict): grip(b, D, side, curl)
    b.key(f, D, hip, (*at, 0), look)
    if face: b.look(f, **face)
    return D, hip


def standing(b, clips, f, t, at, look, lean=0.0, yaw=0.0, nod=0.0, roll=0.0, eyes=(0.0, 0.0), breath=1.0, hands=None, face=None, chest=0.0, shift=0.0):
    """One picture of somebody who stands. lean: how far the upper body comes forward."""
    S, _ = clips.at("Idle_Loop", t / 2.9)
    D = dict(S)
    br = math.sin(t * 2 * math.pi / 3.6) * breath
    D["C_Hips"] = rz(1.5 * hum(t, 3, 0.4)) @ rx(lean * 0.25)
    D["C_Spine"] = rx(1 + lean * 0.45)
    D["C_Chest"] = rx(1.5 + lean * 0.75 + 0.5 * br)
    D["C_UpperChest"] = rx(4 + lean + 0.9 * br + chest)
    D["C_Neck"] = rz(yaw * 0.45) @ rx(mix(6 + lean, nod, 0.5)) @ ry(roll * 0.4)
    D["C_Head"] = rz(yaw) @ rx(nod) @ ry(roll)
    for e in "LR": D[f"J_Adj_{e}_FaceEye"] = D["C_Head"] @ rz(eyes[0]) @ rx(eyes[1])
    hip = Vector((0.016 + 0.008 * hum(t, 1.0, 0.55) + shift, 0.0025 * lean, -0.012 - 0.0004 * lean))
    for side, m in (("L", 1), ("R", -1)):
        b.leg(D, hip, side, Vector((m * 0.080, 0.015 * m, b.H["L_Foot"].z)), rz(m * 8), Vector((m * 0.08, -1, 0)))
        b.fingers(D, side, 13)
        if hands and side in hands:
            wrist, turn, elbow, curl, k = hands[side]
            b.arm_to(D, hip, side, Vector(wrist), turn, Vector(elbow), k, 13)
            if k > 0.5 and isinstance(curl, dict): grip(b, D, side, curl)
    b.key(f, D, hip, (*at, 0), look)
    if face: b.look(f, **face)
    return D, hip


def local(at, look, p):
    """From the world into the space of a person who stands or sits at this place."""
    return rz(-look) @ (Vector(p) - Vector((*at, 0)))


def outside(at, look, p): return Vector((*at, 0)) + rz(look) @ Vector(p)


def grip(b, D, s_, g):

    """Fingers one by one. g: curl = (index, middle, ring, little) in degrees per joint, spread, thumb = (in, bend)."""
    m = 1 if s_ == "L" else -1
    H = D[f"{s_}_Hand"]
    for i, n in enumerate(("Index", "Middle", "Ring", "Little")):
        k = g.get("curl", (12,) * 4)[i]
        k = k if isinstance(k, tuple) else (k, k, k)
        turn = 0
        for j in (1, 2, 3):
            turn += k[j - 1]
            D[f"{s_}_{n}{j}"] = H @ rz(-m * g.get("spread", 0) * (1.5 - i)) @ ry(m * turn)
    a, d = g.get("thumb", (8, 6))           # a: away from the fingers (minus: beside them), d: bend
    op = g.get("oppose", 0)                 # brings the thumb across the palm
    for j in (1, 2, 3): D[f"{s_}_Thumb{j}"] = H @ rx(op * (0.75, 1, 1)[j - 1]) @ rz(-m * a * (0.6 + 0.4 * j)) @ ry(m * d * j)


def mouth(open_, t, sounds, gain=1.0):
    """Mouth shapes from the loudness of the real voice. sounds: [(from second, vowel), ...]"""
    x = t * FPS
    k = int(math.floor(x))
    v = 0 if k < 0 or k >= len(open_) else mix(open_[k], open_[k + 1] if k + 1 < len(open_) else 0, x - k)
    out = dict.fromkeys(("MTH_A", "MTH_I", "MTH_U", "MTH_E", "MTH_O"), 0.0)
    now = [q for q in sounds if q[0] <= t]
    if not now: return out, 0
    i = len(now) - 1
    fade = soft(t, sounds[i][0], sounds[i][0] + 0.07)
    out["MTH_" + sounds[i][1]] += v * gain * fade
    if i: out["MTH_" + sounds[i - 1][1]] += v * gain * (1 - fade)
    return out, v


# ---------- tears ----------
def tear(body, side, name="tear", start=(0.0385, 1.583), end=(0.041, 1.512), wide=0.0032):
    """A wet line on the cheek that grows downwards. Returns the value to animate: 0 nothing, 1 all the way down."""
    import people
    from mathutils.bvhtree import BVHTree
    me = body.face.data
    tree = BVHTree.FromPolygons([v.co for v in me.vertices], [tuple(p.vertices) for p in me.polygons])
    N, v, f, uv = 28, [], [], []
    m = 1 if side == "L" else -1
    for i in range(N + 1):
        k = i / N
        x = mix(start[0], end[0], k) + 0.0022 * math.sin(k * 5)
        z = mix(start[1], end[1], k)
        w = wide * (0.45 + 0.30 * k)
        for j in (-1, 0, 1):
            h = tree.ray_cast(Vector((m * (x + j * w), -0.4, z)), Vector((0, 1, 0)))
            v.append(h[0] + Vector((0, -0.0006 - (0.0008 if j == 0 else 0), 0)))
            uv.append((0.5 + j * 0.5, k))
    for i in range(N):
        for j in (0, 1):
            a = i * 3 + j
            f.append((a, a + 1, a + 4, a + 3))
    d = bpy.data.meshes.new(name)
    d.from_pydata([tuple(p) for p in v], [], f)
    lay = d.uv_layers.new(name="uv")
    for p in d.polygons:
        for li in p.loop_indices: lay.data[li].uv = uv[d.loops[li].vertex_index]
    o = add_object(name, d)
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    t = mat.node_tree
    t.nodes.clear()
    New, L = t.nodes.new, t.links.new
    val, tex, sep = New("ShaderNodeValue"), New("ShaderNodeUVMap"), New("ShaderNodeSeparateXYZ")
    val.name = "down"
    # the drop at the lower end is wide and bright, the line above it is thin and faint
    ex = []
    def math_(op, a, b=None, clamp_=False):
        n = New("ShaderNodeMath")
        n.operation, n.use_clamp = op, clamp_
        for i, q in enumerate((a, b)):
            if q is None: continue
            if isinstance(q, (int, float)): n.inputs[i].default_value = q
            else: L(q, n.inputs[i])
        return n.outputs[0]
    L(tex.outputs[0], sep.inputs[0])
    across = math_("ABSOLUTE", math_("MULTIPLY", math_("SUBTRACT", sep.outputs[0], 0.5), 2))
    behind = math_("SUBTRACT", val.outputs[0], sep.outputs[1])                       # above the drop: positive
    drop = math_("SUBTRACT", 1, math_("DIVIDE", math_("ABSOLUTE", math_("SUBTRACT", behind, 0.06)), 0.085), True)
    round_ = math_("SQRT", drop)
    width = math_("MAXIMUM", math_("MULTIPLY", round_, 0.95), 0.34)
    inside = math_("MULTIPLY", math_("LESS_THAN", across, width), math_("GREATER_THAN", behind, 0.0))
    strong = math_("MAXIMUM", math_("MULTIPLY", math_("GREATER_THAN", drop, 0.02), 0.92), 0.42)
    alpha = math_("MULTIPLY", inside, strong)
    glint = math_("MULTIPLY", math_("LESS_THAN", math_("ABSOLUTE", math_("SUBTRACT", sep.outputs[0], 0.38)), 0.10), math_("GREATER_THAN", drop, 0.45))
    col, e, see, mx, out = New("ShaderNodeMix"), New("ShaderNodeEmission"), New("ShaderNodeBsdfTransparent"), New("ShaderNodeMixShader"), New("ShaderNodeOutputMaterial")
    col.data_type = "RGBA"
    col.inputs[6].default_value, col.inputs[7].default_value = people.lin("#bfe0ea"), (1, 1, 1, 1)
    L(glint, col.inputs[0]); L(col.outputs[2], e.inputs[0]); L(alpha, mx.inputs[0]); L(see.outputs[0], mx.inputs[1]); L(e.outputs[0], mx.inputs[2]); L(mx.outputs[0], out.inputs[0])
    mat.surface_render_method = "DITHERED"
    d.materials.append(mat)
    hang_on(o, body, "C_Head")
    def at(f, k):
        val.outputs[0].default_value = k
        val.outputs[0].keyframe_insert("default_value", frame=f)
    return at


def add_object(name, data):
    o = bpy.data.objects.new(name, data)
    CAST.objects.link(o)
    return o


# ---------- pictures ----------
def layer_room(lens, out, spec, size):
    keep = {o: o.hide_render for o in s.objects}
    for o in CAST.objects: o.hide_render = True
    for n in ("people reflection", "sun", *spec.get("without", ())):
        if n in bpy.data.objects: bpy.data.objects[n].hide_render = True
    lens.aim(0)
    s.render.film_transparent, s.render.image_settings.color_mode = False, "RGB"
    s.render.resolution_percentage, s.eevee.taa_render_samples = size, 64
    s.render.filepath = os.path.join(out, "room.png")
    if int("".join(ch for ch in os.path.basename(out) if ch.isdigit())) >= 16: several(out)
    else: bpy.ops.render.render(write_still=True)
    if "dim" in spec:   # the same place while one lamp is off
        for n in spec["dim"]:
            for o in s.objects:
                if o.name in (f"light {n}", f"lamp {n}"): o.hide_render = True
        s.render.filepath = os.path.join(out, "room-dim.png")
        bpy.ops.render.render(write_still=True)
    for o, h in keep.items(): o.hide_render = h


def several(out, times=10):
    """This graphics chip drops lamps after the first few samples (measured: 4 samples right, 64 much too dark).
    So the room is painted several times with 4 samples, each time moved by a part of a pixel, and the pictures are averaged."""
    import subprocess
    d, px = s.camera.data, 100 / s.render.resolution_percentage / s.render.resolution_x
    x, y, s.eevee.taa_render_samples, files = d.shift_x, d.shift_y, 4, []
    for i in range(times):
        d.shift_x, d.shift_y = x + ((i * 0.618034) % 1 - 0.5) * px, y + ((i + 0.5) / times - 0.5) * px
        files.append(os.path.join(out, f"part{i}.png"))
        s.render.filepath = files[-1]
        bpy.ops.render.render(write_still=True)
    d.shift_x, d.shift_y = x, y
    tool = os.path.join(HERE, "..", "..", "..", "tools", "ffmpeg", "bin", "ffmpeg.exe")
    subprocess.run([tool, "-y", "-v", "error", *[a for f in files for a in ("-i", f)], "-filter_complex", "".join(f"[{i}]format=gbrp16[a{i}];" for i in range(times)) + "".join(f"[a{i}]" for i in range(times)) + f"mix=inputs={times},format=rgb24", "-frames:v", "1", "-update", "1", os.path.join(out, "room.png")], check=True)
    for f in files: os.remove(f)


def layer_people(spec=None):
    """Only the people and their things stay visible; everything else cuts them where it stands in front."""
    mine = set(CAST.objects)
    if spec and "far" in spec:                                # what lies behind everybody, and lines on the ground, cannot cut anything
        for o in list(s.objects):
            if o in mine or o.type != "MESH": continue
            b = [o.matrix_world @ Vector(q) for q in o.bound_box]
            if min(q.y for q in b) > spec["far"] or max(q.z for q in b) < 0.02: o.hide_render = True
    for o in list(s.objects):
        if o in mine or o.name == "sun" or o.type in ("CAMERA", "EMPTY"): continue
        if o.type == "LIGHT" or o.name.startswith("shade"): o.hide_render = True
        elif o.type == "MESH": o.is_holdout, o.visible_shadow = o.name != "floor", False
    if "floor" in bpy.data.objects:
        floor = bpy.data.objects["floor"]
        floor.data.transform(Matrix.Translation((0, -c.END, 0)))
        floor.location.y += c.END
        m = floor.data.materials[0]
        hold = m.node_tree.nodes.new("ShaderNodeHoldout")
        m.node_tree.links.new(hold.outputs[0], next(n for n in m.node_tree.nodes if n.type == "MIX_SHADER").inputs[1])
        m.surface_render_method = "BLENDED"
    s.world.node_tree.nodes["Background"].inputs[1].default_value = 0
    s.render.film_transparent, s.render.image_settings.color_mode, s.render.image_settings.compression = True, "RGBA", 30
    s.render.use_persistent_data = True


if __name__ == "__main__":
    ARGS = sys.argv[sys.argv.index("--") + 1:]
    sys.modules["film"] = sys.modules["__main__"]  # shots.py uses this same copy
    import shots
    name, work, jobs = ARGS[0], os.path.join(os.path.abspath(ARGS[1]), ARGS[0]), ARGS[2:]
    opt = dict(j.split("=", 1) for j in jobs if "=" in j)
    os.makedirs(work, exist_ok=True)
    spec, make = shots.ALL[name]
    clock = time.time()
    CAST = bpy.data.collections.get("people")
    if "build" in jobs:
        s.render.fps, s.frame_start, s.frame_end = FPS, 0, spec["sec"] * FPS - 1
        CAST = bpy.data.collections.new("people")
        s.collection.children.link(CAST)
        make(Clips(os.path.join(HERE, "moves.npz")), spec)
        for m in bpy.data.materials:                          # the drawn line must not throw a shadow on its own thing: that gave a fine line pattern
            if m.name.startswith("ink"): m.use_backface_culling_shadow = True
        if "corridor" not in bpy.data.filepath: spec["mirror"] = False
        if spec.get("mirror", True): c.mirror([o for o in CAST.objects if o.name not in spec.get("no mirror", ())], "people reflection")
        a, z = spec.get("sun", (48, -38))
        sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
        sun.data.energy, sun.data.angle, sun.rotation_euler = 3.2, 0.05, (rad(a), 0, rad(z))
        s.collection.objects.link(sun)
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(work, "shot.blend"))
        l = spec["lens"]
        with open(os.path.join(work, "shot.json"), "w") as h: json.dump({"sec": spec["sec"], "push": l.push, "blur": spec.get("blur", 0), "dim": spec.get("flicker", []), "cover": spec.get("cover", 0.0)}, h)
        print("RESULT", name, "built", round(time.time() - clock, 1), "s", flush=True)
    lens, size, samples = spec["lens"], int(opt.get("size", 100)), int(opt.get("samples", 16))
    if "room" in jobs:
        layer_room(lens, work, spec, int(opt.get("room", 125)))
        print("RESULT", name, "room", round(time.time() - clock, 1), "s", flush=True)
    todo = [int(v) for v in opt["still"].split(",")] if opt.get("still") else []
    if "film" in opt:
        a, b = (int(v) for v in opt["film"].split("-"))
        todo = [f for f in range(a, b + 1, int(opt.get("every", 1))) if not os.path.exists(os.path.join(work, f"p{f:04d}.png"))]
    if todo:
        layer_people(spec)
        s.render.resolution_percentage, s.eevee.taa_render_samples = size, samples
        for f in todo:
            t0 = time.time()
            s.frame_set(f)
            lens.aim(f / FPS)
            s.render.filepath = os.path.join(work, f"p{f:04d}.png")
            bpy.ops.render.render(write_still=True)
            print("RESULT", name, f, round(time.time() - t0, 2), "s", flush=True)
