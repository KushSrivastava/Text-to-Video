# 2:00 to 3:11, Aarav's room: the bed edge, the messages, the lie, the new car, his own face in the glass, the promise, the door. Read in by shots.py.
import math
import bpy, bmesh
import numpy as np
from mathutils import Matrix, Quaternion, Vector
from act import *
import film
from film import Lens, grip, hand_turn, bring, shade, mouth, sitting
from shots import shot, frames, VOICE, between
from waking import rounded, lathe, table, sunbeam

AT, LOOK = (0.02, 0.30), 0                     # where he sits: the foot end of the bed
SEAT_TOP = 0.478
PX = 0.0665 / 680                              # one pixel of a phone page, in metres
def him(x, y, z): return film.outside(AT, LOOK, (x, y, z))


# ---------- the phone with moving pages ----------
class Sheet:
    """A picture on the glass. Everything in page pixels: 680 wide, 1420 high, 0,0 is the upper left corner."""
    def __init__(self, phone, name, pic, w, h, level, flip=False):
        from props import mesh, image, child
        self.w, self.h, self.last = w, h, {}
        m = bpy.data.materials.new("sheet " + name)
        m.use_nodes = True
        t = m.node_tree
        t.nodes.clear()
        N, L = t.nodes.new, t.links.new
        uv, mp, tex, dim, opa, mul, al, e, see, mx, out = (N(k) for k in ("ShaderNodeUVMap", "ShaderNodeMapping", "ShaderNodeTexImage", "ShaderNodeValue", "ShaderNodeValue", "ShaderNodeVectorMath", "ShaderNodeMath", "ShaderNodeEmission", "ShaderNodeBsdfTransparent", "ShaderNodeMixShader", "ShaderNodeOutputMaterial"))
        tex.extension = "CLIP"
        mul.operation, al.operation = "SCALE", "MULTIPLY"
        dim.outputs[0].default_value = opa.outputs[0].default_value = 1
        if pic: tex.image = image(pic)
        for a, b in ((uv.outputs[0], mp.inputs[0]), (mp.outputs[0], tex.inputs[0]), (dim.outputs[0], mul.inputs["Scale"]), (mul.outputs[0], e.inputs[0]), (opa.outputs[0], al.inputs[0]), (al.outputs[0], mx.inputs[0]), (see.outputs[0], mx.inputs[1]), (e.outputs[0], mx.inputs[2]), (mx.outputs[0], out.inputs[0])): L(a, b)
        if pic: L(tex.outputs[0], mul.inputs[0]); L(tex.outputs[1], al.inputs[1])
        else: mul.inputs[0].default_value, al.inputs[1].default_value = (0.003, 0.004, 0.006), 1
        m.surface_render_method = "BLENDED"
        x, y = w * PX / 2, h * PX / 2
        u = [(1, 0), (0, 0), (0, 1), (1, 1)] if flip else [(0, 0), (1, 0), (1, 1), (0, 1)]
        self.o = child(mesh("sheet " + name, [(-x, -y, 0), (x, -y, 0), (x, y, 0), (-x, y, 0)], [(0, 1, 2, 3)], [m], uv=u, line=0), phone.root)
        self.o.visible_shadow = False
        self.z, self.dim, self.opa, self.map = 0.00862 + 0.00006 * level, dim.outputs[0], opa.outputs[0], mp

    def at(self, f, x=None, y=None, see=1.0, size=1.0, dim=1.0, zoom=None):
        """x, y: its upper left corner. zoom: (how much, u, v): the picture grows inside its frame around that point."""
        new = dict(x=x, y=y, see=see, size=size, dim=dim, zoom=zoom)
        if new == self.last: return
        self.last = new
        hide = see <= 0.004
        self.o.hide_render = hide
        self.o.keyframe_insert("hide_render", frame=f)
        self.opa.default_value, self.dim.default_value = see, dim
        self.opa.keyframe_insert("default_value", frame=f); self.dim.keyframe_insert("default_value", frame=f)
        if x is not None:
            self.o.location = ((x + self.w / 2 - 340) * PX, (710 - y - self.h / 2) * PX, self.z)
            self.o.scale = (size, size, 1)
            self.o.keyframe_insert("location", frame=f); self.o.keyframe_insert("scale", frame=f)
        if zoom:
            k, u, v = zoom
            self.map.inputs["Scale"].default_value = (1 / k, 1 / k, 1)
            self.map.inputs["Location"].default_value = (u * (1 - 1 / k), v * (1 - 1 / k), 0)
            self.map.inputs["Scale"].keyframe_insert("default_value", frame=f); self.map.inputs["Location"].keyframe_insert("default_value", frame=f)


class Glass:
    def __init__(self):
        from props import empty, child, mat
        self.root = empty("phone")
        child(rounded("phone body", 0.074, 0.152, 0.010, 0, 0.008, [mat("phone", "#26292e")]), self.root)
        child(rounded("phone face", 0.070, 0.148, 0.008, 0.008, 0.0085, [mat("phone edge", "#15171a", flat=True)], line=0), self.root)
        self.n = 0

    def sheet(self, name, pic, w, h, flip=False):
        self.n += 1
        return Sheet(self, name, pic, w, h, self.n, flip)

    def at(self, f, K):
        self.root.location, self.root.rotation_quaternion = K.to_translation(), K.to_quaternion()
        self.root.keyframe_insert("location", frame=f); self.root.keyframe_insert("rotation_quaternion", frame=f)


def page(x, y, high=0.0): return Vector(((x - 340) * PX, (710 - y) * PX, 0.0087 + high))


def key_at(ch):
    """The middle of a key of the painted keyboard."""
    for r, row in enumerate(("qwertyuiop", "asdfghjkl", "zxcvbnm")):
        if ch.lower() in row: return (680 - len(row) * 66) / 2 + row.index(ch.lower()) * 66 + 33, 899 + r * 122
    return {" ": (332, 1266), ",": (150, 1266), "<": (627, 1144), ">": (622, 752)}[ch]


# ---------- hands that hold it ----------
def solve(fn, x0, goal, stiff, steps=9):
    """Numbers x near x0 for which fn(x) comes as close as possible to the goal."""
    x0, goal, S = np.array(x0, float), np.array(goal, float), np.diag(np.array(stiff, float) ** 2)
    x = x0.copy()
    for _ in range(steps):
        r = np.array(fn(x)) - goal
        J = np.empty((len(goal), len(x)))
        for i in range(len(x)):
            h = 0.002 if stiff[i] >= 0.05 else 0.5
            y = x.copy(); y[i] += h
            J[:, i] = (np.array(fn(y)) - goal - r) / h
        x = x - np.linalg.solve(J.T @ J + S + 1e-12 * np.eye(len(x)), J.T @ r + S @ (x - x0))
    return x


class Holder:
    """Both hands at the phone. The pose of the trunk is taken from D, hip; K is the phone in his own space."""
    def __init__(self, M, D, hip, K):
        self.M, self.D, self.hip, self.K = M, D, hip, K

    def base(self, side, low=-0.030):
        """The fingers lie behind the phone, the thumb is free above the glass."""
        m = 1 if side == "L" else -1
        R = self.K.to_quaternion()
        edge = self.K @ Vector((-m * 0.037, low, 0.0))           # his left is the left edge as he sees it
        ax, ay, az = R @ Vector((-m, 0, 0)), R @ Vector((0, 1, 0)), R @ Vector((0, 0, 1))      # outwards, up along the page, out of the glass
        fingers = (ay * 0.80 - ax * 0.58 - az * 0.04)
        back = (-az * 0.86 + ax * 0.50)
        turn = hand_turn(fingers, back, m)
        wrist = edge + ax * 0.030 - ay * 0.088 - az * 0.021
        return wrist, turn, Vector((m * 0.80, 0.55, -0.55)), {"curl": ((1, 2, 2), (1, 2, 2), (1, 3, 2), (2, 3, 2)), "spread": 1, "thumb": (-6, 7), "oppose": 78}

    def pose(self, side, h, tips):
        E = dict(self.D)
        self.M.arm_to(E, self.hip, side, h[0], h[1], h[2], 1.0, 0)
        grip(self.M, E, side, h[3])
        P, _ = self.M.heads(E, self.hip)
        return [v for n in tips for v in P[f"{side}_{n}3_end"]]

    def thumb(self, side, spot, low=-0.030):
        """The thumb tip at a point of the page (phone space); the hand itself gives way a little."""
        w, turn, el, g = self.base(side, low)
        R = self.K.to_quaternion()
        def hand(x): return w + R @ Vector(x[:3]), turn, el, {**g, "thumb": (x[3], x[4]), "oppose": x[5]}
        goal = self.K @ spot
        x = solve(lambda x: self.pose(side, hand(x), ["Thumb"]), [0, 0, 0, *g["thumb"], g["oppose"]], goal, [0.25, 0.25, 0.45, 0.0004, 0.0006, 0.0003])
        x[3], x[4], x[5] = clamp(x[3], -60, 40), clamp(x[4], -20, 45), clamp(x[5], 20, 130)
        return hand(x)

    def pinch(self, side, finger, thumb):
        """First finger and thumb on two points of the page, the other fingers half closed."""
        m = 1 if side == "L" else -1
        R = self.K.to_quaternion()
        ax, ay, az = R @ Vector((-m, 0, 0)), R @ Vector((0, 1, 0)), R @ Vector((0, 0, 1))
        f, th = self.K @ finger, self.K @ thumb
        fingers, back = (-ax * 0.62 + ay * 0.62 - az * 0.48), (az * 0.80 + ay * 0.42 + ax * 0.30)
        turn = hand_turn(fingers, back, m)
        w0 = f - fingers.normalized() * 0.150 + az * 0.030
        def hand(x): return w0 + Vector(x[:3]), turn, Vector((m * 0.9, 0.3, -0.2)), {"curl": ((x[3], x[3] * 1.3, x[3]), (44, 54, 36), (52, 60, 40), (58, 62, 42)), "spread": 1, "thumb": (x[4], x[5]), "oppose": x[6]}
        x = solve(lambda x: self.pose(side, hand(x), ["Index", "Thumb"]), [0, 0, 0, 16, -20, 8, 40], [*f, *th], [0.05, 0.05, 0.05, 0.0002, 0.0002, 0.0004, 0.0002], 14)
        return hand(x)


def track(keys_, t):
    """Between held poses: [(time, pose), ...]"""
    if t <= keys_[0][0]: return keys_[0][1]
    for (a, p), (b, q) in zip(keys_, keys_[1:]):
        if t <= b: return p if p is q else between(p, q, soft(t, a, b))
    return keys_[-1][1]


def still(h, t, seed, a=0.0006): return (h[0] + Vector((a * hum(t, seed, 1.4), a * hum(t, seed + 3, 1.1), a * hum(t, seed + 5, 1.2))), *h[1:])


# ---------- looking out of his eyes ----------
EYE, SPOT = Vector((0, -0.130, 1.215)), Vector((0, -0.335, 0.900))         # his eye and the phone, in his own space
GAZE = SPOT - EYE
DOWN = math.degrees(math.atan2(-GAZE.z, -GAZE.y))
OWN = Matrix.Translation(SPOT) @ (rz(180) @ rx(90 - DOWN)).to_matrix().to_4x4()
PHONE = Matrix.Translation(Vector((*AT, 0))) @ rz(LOOK).to_matrix().to_4x4() @ OWN
POV = dict(sun=(36, LOOK - 30), blur=8, mirror=False)


def eye_lens(px, y, push=(1.0, 0.006, 640, 360), x=340, page_x=640, page_y=360):
    """px: how wide the page is in the picture; x, y: the point of the page that lies at page_x, page_y."""
    return Lens(him(*EYE), px / 0.0665 * GAZE.length, yaw=LOOK + 180, pitch=-DOWN, see=(PHONE @ page(x, y), page_x, page_y), push=push)


def headless():
    M = bring("aarav")
    for o in list(film.CAST.objects):
        if o.name in ("aarav face", "aarav hair", "aarav collar"): o.hide_render = True
    me = bpy.data.objects["aarav body"].data
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z > 1.42 and abs(v.co.x) < 0.14], context="VERTS")
    bm.to_mesh(me)
    bm.free()
    return M


def sits(M, clips, f, t, hands, **k): return sitting(M, clips, f, t, sit=k.pop("sit", 0.34), nod=k.pop("nod", 26), breath=k.pop("breath", 0.7), at=AT, look=LOOK, hands=hands, **k)


def reader(M, clips):
    """The trunk while he looks at the phone, for working out the hands."""
    D, hip = sits(M, clips, 0, 0.0, {})
    return Holder(M, D, hip, OWN)


# ---------- the room as he lives in it ----------
DOOR = (-0.30, 0.56)


def lived_in(shirt=True):
    """Everything that lies around. Painted with the room."""
    import corridor as c
    from corridor import box, paint, disc
    from flat import cushion, LEFT, RIGHT
    cushion("blanket heap", (-0.03, 1.22, 0.56), 1.02, 0.86, 0.25, paint("blanket paint", "#7d93a6", 0.95), 5.3, 0.12, 0.04, 0.075)
    cushion("blanket heap", (0.20, 0.98, 0.58), 0.62, 0.44, 0.20, paint("blanket paint", "#7d93a6", 0.95), 9.1, -0.5, 0.05, 0.060)
    for i, (x, y, z, w, d, h, col, turn) in enumerate(((-0.27, 0.72, 0.50, 0.44, 0.34, 0.10, "#8d5146", 0.5), (0.34, 0.66, 0.50, 0.34, 0.26, 0.09, "#b9b4a6", -0.3))): cushion("clothes", (x, y, z), w, d, h, paint(f"clothes {i}", col, 0.95), 2.9 + 4 * i, turn, 0.0, 0.035)
    cushion("trousers on the floor", (-0.98, 0.12, 0.05), 0.55, 0.36, 0.10, paint("clothes 2", "#4f5a68", 0.95), 6.6, 0.6, 0.0, 0.035)
    # half-eaten takeaway on the bed
    foil, rice, curry = paint("foil", "#c3c6c4", 0.35), paint("rice", "#e6d9b0", 0.95), paint("curry", "#a8622f", 0.7)
    x, y, z = -0.37, 0.27, SEAT_TOP
    box(x - 0.085, x + 0.085, y - 0.060, y + 0.060, z, z + 0.042, foil, 0.008)
    box(x - 0.076, x + 0.020, y - 0.051, y + 0.051, z + 0.036, z + 0.0435, rice, 0.003)
    box(x + 0.012, x + 0.076, y - 0.051, y + 0.051, z + 0.036, z + 0.0430, curry, 0.003)
    o = box(-0.085, 0.085, -0.060, 0.060, 0, 0.004, paint("lid", "#e7e3d6", 0.8), 0.001)
    o.location, o.rotation_euler = (x - 0.05, y + 0.155, z + 0.004), (0, 0, 0.5)
    o = box(-0.065, 0.065, -0.008, 0.008, 0, 0.004, paint("spoon", "#f1efe8", 0.5), 0.002)
    o.location, o.rotation_euler = (x + 0.01, y - 0.01, z + 0.046), (0.0, 0.10, 0.7)
    disc(-0.62, -0.34, 0.006 + 0.10, 0.032, paint("bottle", "#7fa0a6", 0.25), (0, 0, 0), 0.20)
    disc(-0.62, -0.34, 0.006 + 0.215, 0.014, paint("bottle cap", "#3f6f8f", 0.5), (0, 0, 0), 0.025)
    c.soft_shadow(-0.62, -0.34, 0.08, 0.07, 0.6).location.z = 0.008
    # the door in the right wall, and the light of the stairs behind it
    a, b = DOOR
    trim = paint("flat trim", "#a9a598", 0.8)
    for q in ((a - 0.07, a, 0, 2.09), (b, b + 0.07, 0, 2.09), (a - 0.07, b + 0.07, 2.03, 2.10)): box(RIGHT - 0.03, RIGHT + 0.01, *q, trim, 0.004)
    box(RIGHT - 0.004, RIGHT + 0.01, a, b, 0, 2.03, paint("stairs light", "#d9cfb6", 1, 0.55))
    # the side walls without the dark corners: seen at a low angle, the whole wall would turn dark
    plain = paint("flat wall plain", "#c9c5ba", 0.95)
    for l in list(plain.node_tree.nodes["Principled BSDF"].inputs["Base Color"].links): plain.node_tree.links.remove(l)
    for o in bpy.data.objects:
        if o.type == "MESH" and o.data.materials and o.data.materials[0] and o.data.materials[0].name == "flat wall":
            x = [v.co.x for v in o.data.vertices]
            if max(x) - min(x) < 0.2: o.data.materials[0] = plain
    # a bright morning outside, softer light in the room, and the sun on the floor
    o = box(LEFT - 1.1, LEFT - 1.0, 2.25, 5.5, 0.0, 4.5, paint("morning sky", "#e3ebee", 1, 0.95), name="sky")
    o.visible_shadow = False
    L = bpy.data.objects
    L["window light"].data.energy, L["window light"].location.x, L["window light"].data.size, L["window light"].data.size_y = 3.2, LEFT + 0.35, 1.0, 1.3
    L["window light"].location.y, L["window light"].location.z = 0.10, 1.25
    L["fill"].data.energy, L["fill"].data.size, L["fill"].data.size_y, L["fill"].location.x, L["fill"].location.y = 4.5, 1.2, 1.2, -0.1, -0.5
    L["window light"].data.use_shadow = L["fill"].data.use_shadow = False        # several lamps with shadows put each other out on this graphics chip
    d = bpy.data.lights.new("bounce", "AREA")
    d.shape, d.size, d.size_y, d.energy, d.color, d.use_shadow = "RECTANGLE", 1.0, 2.0, 2.5, (1.0, 0.97, 0.91), False
    o = bpy.data.objects.new("bounce", d)
    o.location, o.rotation_euler = (RIGHT - 0.25, 0.1, 1.5), (0, math.pi / 2, 0)
    bpy.context.scene.collection.objects.link(o)
    L["morning sun"].rotation_euler, L["morning sun"].data.energy = (rad(65.4), 0, rad(-124.4)), 26
    if not shirt:
        for o in list(bpy.data.objects):
            if o.name.startswith(("shirt on the hook", "sleeve on the hook")): bpy.data.objects.remove(o, do_unlink=True)


def leaf(f=None, k=None, made={}):
    """The door itself. k: 0 shut, 1 wide open into the room."""
    from props import slab, mat, empty, child
    from flat import RIGHT
    a, b = DOOR
    if not made or made["hinge"].name not in bpy.data.objects:
        h = empty("door hinge")
        h.location = (RIGHT - 0.008, b - 0.004, 0)
        wood, edge = mat("door wood", "#93785c", shade=(0.66, 0.64, 0.72)), mat("door panel", "#a3886b", shade=(0.66, 0.64, 0.72))
        child(slab("door leaf", -0.036, 0.0, -(b - a) + 0.010, 0, 0.012, 2.022, [wood], line=0.0016), h)
        for z0, z1 in ((0.16, 0.92), (1.04, 1.88)): child(slab("door panel", -0.042, -0.036, -(b - a) + 0.13, -0.12, z0, z1, [edge], line=0.0012), h)
        child(slab("door handle", -0.085, -0.036, -(b - a) + 0.055, -(b - a) + 0.075, 0.985, 1.005, [mat("door metal", "#c9c4b4")], line=0.001), h)
        child(slab("door handle", -0.088, -0.072, -(b - a) + 0.055, -(b - a) + 0.165, 0.985, 1.005, [mat("door metal", "#c9c4b4")], line=0.001), h)
        made["hinge"] = h
    if f is not None:
        made["hinge"].rotation_quaternion = rz(-78 * k)
        made["hinge"].keyframe_insert("rotation_quaternion", frame=f)


def fan():
    """The ceiling fan; returns the function that turns it."""
    from props import slab, mat, empty, child, mesh
    from flat import HIGH
    root = empty("fan")
    root.location = (0.05, -0.15, HIGH - 0.34)
    white, blade = mat("fan hub", "#d8d3c4", shade=(0.66, 0.68, 0.74)), mat("fan blade", "#b8a78e", shade=(0.70, 0.70, 0.76))
    rod = lathe("fan rod", [(0.012, 0.0), (0.012, 0.30), (0.055, 0.31), (0.06, 0.34)], white)
    rod.location = root.location
    child(lathe("fan hub", [(0.0, -0.055), (0.06, -0.05), (0.095, -0.02), (0.095, 0.02), (0.06, 0.045), (0.0, 0.05)], white), root)
    for i in range(3):
        a = 2 * math.pi * i / 3
        v = [Vector((r, s * w, s * 0.014)) for r, w in ((0.10, 0.030), (0.18, 0.058), (0.58, 0.072), (0.62, 0.050)) for s in (-1, 1)]
        v = [rz(math.degrees(a)) @ p for p in v]
        child(mesh("fan blade", v, [(2 * j, 2 * j + 2, 2 * j + 3, 2 * j + 1) for j in range(3)], [blade], line=0.0016), root)
    for o in film.CAST.objects:
        if o.name.startswith("fan"): o.visible_shadow = False
    def turn(f, t):
        root.rotation_quaternion = rz(-(t * 318) % 360)
        root.keyframe_insert("rotation_quaternion", frame=f)
    return turn


class Bill:
    """A thin sheet that can lift one end and slide away."""
    def __init__(self, name, pic, at, turn):
        from props import mesh, mat, image
        N, M, w, h = 8, 10, 0.075, 0.100
        m = mat(pic, image=image(pic), shade=(0.70, 0.70, 0.76))
        pts = [(i / N * 2 - 1, j / M * 2 - 1) for j in range(M + 1) for i in range(N + 1)]
        self.o = mesh(name, [(a * w, b * h, 0) for a, b in pts], [(j * (N + 1) + i, j * (N + 1) + i + 1, (j + 1) * (N + 1) + i + 1, (j + 1) * (N + 1) + i) for j in range(M) for i in range(N)], [m], uv=[((a + 1) / 2, (b + 1) / 2) for a, b in pts], line=0.0009, smooth=True)
        self.o.shape_key_add(name="flat")
        self.up, self.wave = self.o.shape_key_add(name="up"), self.o.shape_key_add(name="wave")
        for d, e, (a, b) in zip(self.up.data, self.wave.data, pts):
            s = max(0, (a * 0.45 - b + 0.55) / 2)                  # the near corner comes up
            d.co = (a * w - 0.010 * s * s, b * h + 0.030 * s * s, 0.075 * s * s)
            e.co = (a * w, b * h, 0.012 * math.sin(b * 3.4 + 0.6) + 0.006 * a * a)
        self.o.rotation_mode = "QUATERNION"
        self.home, self.turn = Vector(at), turn

    def at(self, f, up=0.0, wave=0.0, move=(0, 0, 0), rot=None):
        self.up.value, self.wave.value = up, wave
        self.up.keyframe_insert("value", frame=f); self.wave.keyframe_insert("value", frame=f)
        self.o.location, self.o.rotation_quaternion = self.home + Vector(move), (rot or I) @ rz(self.turn)
        self.o.keyframe_insert("location", frame=f); self.o.keyframe_insert("rotation_quaternion", frame=f)


PILE = Vector((0.36, 0.215, SEAT_TOP))


def bills():
    """The unpaid bills: a pile beside him and some on the floor. Returns the uppermost one."""
    from props import slab, mat, image
    def sheet(pic, x, y, z, turn):
        o = slab(pic, -0.075, 0.075, -0.100, 0.100, 0, 0.0012, [mat("bill edge", "#d8d3c4"), mat(pic, image=image(pic), shade=(0.70, 0.70, 0.76))], 1, line=0.0009)
        o.location, o.rotation_euler = (x, y, z), (0, 0, rad(turn))
    for i, (pic, dx, dy, turn) in enumerate((("bill-1", 0.00, 0.005, 6), ("bill-2", 0.012, -0.006, -5), ("bill-1", -0.010, 0.010, 14), ("bill-2", 0.006, 0.0, -12), ("bill-1", -0.004, 0.006, 3))): sheet(pic, PILE.x + dx, PILE.y + dy, PILE.z + 0.0016 * i, turn)
    sheet("bill-2", 0.62, -0.40, 0.014, 32)
    sheet("bill-1", -0.30, -0.66, 0.003, -24)
    sheet("bill-2", 0.235, 0.45, SEAT_TOP + 0.001, 41)
    return Bill("loose bill", "bill-2", PILE + Vector((0.004, -0.004, 0.0100)), -7)


# ---------- 16: the room, and he in the middle of it ----------
@shot("s16", 9, Lens((0.12, -3.00, 1.30), 760, vx=630, vy=348, push=(1.0, 0.010, 640, 430)), sun=(50, -34), blur=0, mirror=False)
def s16(clips, spec):
    lived_in(); leaf(0, 0)
    M, P, top, spin = bring("aarav"), Glass(), bills(), fan()
    table()
    scr = P.sheet("lock", "lock-843", 680, 1420)
    sunbeam()
    shade(AT[0], AT[1] + 0.02, 0.26, 0.17, 0.62, SEAT_TOP + 0.002)
    shade(AT[0], AT[1] - 0.46, 0.25, 0.17, 0.60, 0.010)
    K = Matrix.Translation((0.0, -0.395, 0.735)) @ (rz(180) @ rx(24)).to_matrix().to_4x4()
    H = None
    for f, t in frames(spec):
        sigh = soft(t, 4.6, 5.9) * (1 - soft(t, 6.1, 7.6))
        pose = dict(sit=0.66 - 0.10 * sigh, nod=37 - 5 * sigh + 1.2 * hum(t, 1, 0.5), yaw=2 * hum(t, 4, 0.3), roll=1.5 * hum(t, 2, 0.4), breath=1.1, shoulders=-3 * sigh)
        if H is None:
            D, hip = sits(M, clips, 0, 0.0, {}, **pose)
            W = Holder(M, D, hip, K)
            H = {"L": W.base("L"), "R": W.base("R")}
        k = Vector((0, 0, 0.004 * hum(t, 2, 0.7)))
        sits(M, clips, f, t, {s: (h[0] + k, *h[1:]) for s, h in H.items()}, **pose,
             face=dict(BRW_Sorrow=0.8, EYE_Sorrow=0.2, MTH_Sorrow=0.25, EYE_Close=max(0.30, blinks(t, 1.4, 4.4, 7.2))))
        P.at(f, Matrix.Translation(Vector((*AT, 0)) + k) @ rz(LOOK).to_matrix().to_4x4() @ K)
        scr.at(f, 0, 0)
        spin(f, t)
        # every time the draught comes round, the uppermost bill lifts
        g = keys(t, [(1.0, 0), (1.35, 0.8), (1.6, 0.45), (1.85, 0.9), (2.3, 0), (4.9, 0), (5.3, 1), (5.55, 0.5), (5.9, 0.85), (6.5, 0), (7.9, 0), (8.25, 0.7), (8.6, 0.3), (9, 0.5)])
        top.at(f, g, 0.25 * g * math.sin(t * 21))


# ---------- 17: three messages ----------
@shot("s17", 11, eye_lens(452, 690), **POV)
def s17(clips, spec):
    M, P = headless(), Glass()
    lock = P.sheet("lock", "lock-843", 680, 1420)
    cards = [(P.sheet(n, "card-" + n, 632, h), at, h) for n, at, h in (("papa", 0.9, 222), ("meera", 2.9, 284), ("nikhil", 7.0, 222))]
    W = reader(M, clips)
    L, R = W.thumb("L", page(64, 1180, 0.010)), W.thumb("R", page(628, 1200, 0.012))
    for f, t in frames(spec):
        sits(M, clips, f, t, {"L": still(L, t, 1), "R": still(R, t, 4)})
        P.at(f, PHONE)
        buzz = max((1 if 0 <= t - at < 0.35 or 0.5 <= t - at < 0.75 else 0) for _, at, _ in cards)
        lock.at(f, 0, 0)
        y = 420
        for c, at, h in reversed(cards):                       # the newest stands on top and pushes the others down
            k = 1 - (1 - clamp((t - at) / 0.38)) ** 3
            c.at(f, 24, y - 70 * (1 - k) + 1.2 * buzz * math.sin(t * 150), see=clamp(k * 1.4))
            y += (h + 26) * k


# ---------- 18: he types, stops, deletes ----------
SAY = "Sorry, so gaya tha"
LETTERS = [0.90, 1.12, 1.30, 1.46, 1.66, 1.90, 2.04, 2.24, 2.42, 2.58, 2.78, 2.98, 3.16, 3.34, 3.50, 3.74, 3.94, 4.14]      # when every letter falls
BACK = [6.35 + i * 0.178 + 0.02 * math.sin(i * 2.3) for i in range(18)]


def taps(W, side, hits, rest):
    """The way of one thumb: hits = [(time, page x, page y)]; between them it floats a little above the glass."""
    made = {}
    def over(x, y, z):
        q = (round(x), round(y), round(z, 4))
        if q not in made: made[q] = W.thumb(side, page(x, y, z))
        return made[q]
    way = [(0.0, over(*rest, 0.017))]
    for i, (t, x, y) in enumerate(hits):
        if t - way[-1][0] > 0.45: way.append((t - 0.40, over(*rest, 0.017)))
        way += [(t - 0.065, over(x, y, 0.012)), (t, over(x, y, 0.0068)), (t + 0.035, over(x, y, 0.0068)), (t + 0.085, over(x, y, 0.012))]
    way.append((way[-1][0] + 0.40, over(*rest, 0.017)))
    for i in range(1, len(way)): way[i] = (max(way[i][0], way[i - 1][0] + 0.004), way[i][1])
    return way


@shot("s18", 11, eye_lens(470, 800), **POV)
def s18(clips, spec):
    M, P = headless(), Glass()
    chat = P.sheet("chat", "chat", 680, 1420)
    line = [P.sheet(f"type {i}", f"type-{i:02d}", 500, 84) for i in range(len(SAY) + 1)]
    W = reader(M, clips)
    hits = {"L": [], "R": []}
    for at, ch in zip(LETTERS, SAY):
        x, y = key_at(ch)
        hits["L" if x < 335 and ch != " " else "R"].append((at, x, y))
    hits["R"] += [(at, *key_at("<")) for at in BACK]
    way = {"L": taps(W, "L", hits["L"], (190, 1090)), "R": taps(W, "R", hits["R"], (520, 1090))}
    for f, t in frames(spec):
        sits(M, clips, f, t, {s: still(track(way[s], t), t, 1 if s == "L" else 4) for s in "LR"})
        P.at(f, PHONE)
        chat.at(f, 0, 0)
        n = sum(at <= t for at in LETTERS) - sum(at <= t for at in BACK)
        for i, q in enumerate(line): q.at(f, 44, 710, see=1 if i == n else 0)


# ---------- 19: the other message, and the relief ----------
@shot("s19", 3, eye_lens(470, 700), **POV)
def s19(clips, spec):
    M, P = headless(), Glass()
    before, after = P.sheet("chat", "chat", 680, 1420), P.sheet("chat low", "chat-low", 680, 1420)
    bubble = P.sheet("bubble", "bubble", 560, 212)
    full, none = P.sheet("office", "type-office", 500, 84), P.sheet("nothing", "type-00", 500, 84)
    W = reader(M, clips)
    SEND = 0.80
    way = {"L": taps(W, "L", [], (150, 1120)), "R": taps(W, "R", [(SEND, *key_at(">"))], (560, 1060))}
    for f, t in frames(spec):
        sits(M, clips, f, t, {s: still(track(way[s], t), t, 1 if s == "L" else 4) for s in "LR"})
        P.at(f, PHONE)
        k = 1 - (1 - clamp((t - SEND - 0.05) / 0.25)) ** 3
        sent = t >= SEND + 0.05
        before.at(f, 0, 0, see=0 if sent else 1); after.at(f, 0, 0, see=1 if sent else 0)
        full.at(f, 44, 710, see=0 if sent else 1); none.at(f, 44, 710, see=1 if sent else 0)
        bubble.at(f, 98, 424 + 190 * (1 - k), see=k, size=0.85 + 0.15 * k)


@shot("s19b", 4, Lens((-0.60, -1.00, 1.17), 1500, see=(him(0, -0.10, 1.17), 660, 330), push=(1.0, 0.010, 660, 320)), sun=(50, -58), blur=9, mirror=False)
def s19b(clips, spec):
    lived_in()
    M, P = bring("aarav"), Glass()
    scr = P.sheet("chat low", "chat-low", 680, 1420)
    sunbeam()
    K = Matrix.Translation((0.0, -0.345, 0.885)) @ (rz(180) @ rx(32)).to_matrix().to_4x4()
    H = None
    for f, t in frames(spec):
        up, drop = soft(t, 0.25, 0.95), ease(t, 1.0, 1.75)       # he held his breath; now it goes, and the shoulders with it
        pose = dict(sit=0.34 + 0.13 * drop - 0.03 * up, nod=mix(25, 17, drop) - 3 * up + 1.0 * hum(t, 1, 0.5), yaw=-5 * drop + 1.2 * hum(t, 4, 0.5), roll=-2 * drop, breath=0.5, chest=-3.0 * up * (1 - drop), shoulders=10.0 * up * (1 - drop) - 7.0 * drop, eyes=(0, mix(6, 2, drop)))
        if H is None:
            D, hip = sits(M, clips, 0, 0.0, {}, **{**pose, "sit": 0.36})
            W = Holder(M, D, hip, K)
            H = {"L": W.base("L"), "R": W.base("R")}
        k = Vector((0, 0.010 * drop, -0.045 * drop))
        sits(M, clips, f, t, {s: (h[0] + k, *h[1:]) for s, h in H.items()}, **pose,
             face=dict(BRW_Sorrow=mix(0.95, 0.60, drop), BRW_Surprised=0.15 * drop, EYE_Sorrow=0.2, MTH_Sorrow=0.30 * (1 - drop), MTH_O=keys(t, [(0.95, 0), (1.2, 0.26), (1.8, 0.10), (2.2, 0)]), MTH_Fun=0.10 * soft(t, 2.3, 3.2),
                       EYE_Close=max(blinks(t, 0.15, (1.15, 0.30), 3.1), 0.16)))
        P.at(f, Matrix.Translation(Vector((*AT, 0)) + k) @ rz(LOOK).to_matrix().to_4x4() @ K)
        scr.at(f, 0, 0)


# ---------- 20: the new car ----------
ZOOM = [(0, 1.0), (1.75, 1.0), (2.75, 1.75), (3.95, 1.75), (5.0, 2.7), (9, 2.7)]
WHERE = (0.37, 0.60)                            # the point of the photo that stays in its place (0,0 is the lower left corner)


@shot("s20", 8, eye_lens(560, 760), **POV)
def s20(clips, spec):
    M, P = headless(), Glass()
    feed, photo = P.sheet("feed", "feed", 680, 1420), P.sheet("photo", "photo-car", 680, 700)
    W = reader(M, clips)
    L = W.thumb("L", page(60, 1130, 0.012))
    mid = Vector((355, 700))
    def spread(d, z): return W.pinch("R", page(mid.x - 0.55 * d, mid.y - 0.84 * d, z), page(mid.x + 0.55 * d, mid.y + 0.84 * d, z))
    near, wide, near_up, wide_up = spread(62, 0.001), spread(168, 0.001), spread(62, 0.012), spread(168, 0.012)
    half, half_up = spread(115, 0.001), spread(115, 0.012)
    away = W.thumb("R", page(620, 1170, 0.014))
    lift = (near_up[0] + Vector((-0.03, 0.05, 0.03)), *near_up[1:])
    way = [(0.55, away), (1.15, lift), (1.55, near_up), (1.70, near), (2.25, half), (2.80, wide), (3.00, wide_up), (3.35, half_up), (3.70, near_up), (3.90, near), (4.45, half), (5.05, wide), (5.25, wide_up), (5.75, lift), (6.5, away)]
    for f, t in frames(spec):
        sits(M, clips, f, t, {"L": still(L, t, 1), "R": still(track(way, t), t, 4, 0.0004)})
        P.at(f, PHONE)
        feed.at(f, 0, 0)
        photo.at(f, 0, 306, zoom=(keys(t, ZOOM), *WHERE))


# ---------- 21: his own face over the car ----------
@shot("s21", 9, eye_lens(905, 640, push=(1.0, 0.010, 640, 350)), **POV)
def s21(clips, spec):
    M, P = headless(), Glass()
    feed, photo, black = P.sheet("feed", "feed", 680, 1420), P.sheet("photo", "photo-car", 680, 700), P.sheet("off", None, 680, 1420)
    face = [P.sheet(f"face {i}", f"glass-face-{i}", 680, 1000, flip=True) for i in range(4)]
    W = reader(M, clips)
    L, R = W.thumb("L", page(40, 1240, 0.012)), W.thumb("R", page(648, 1240, 0.012))
    LOCK = 6.60
    for f, t in frames(spec):
        sits(M, clips, f, t, {"L": still(L, t, 1), "R": still(R, t, 4)})
        P.at(f, PHONE)
        off = t >= LOCK
        d = 0 if off else mix(1, 0.34, soft(t, 1.7, 2.2))
        feed.at(f, 0, 0, dim=d); photo.at(f, 0, 306, dim=d, zoom=(2.7, *WHERE))
        black.at(f, 0, 0, see=1 if off else 0)
        # the darker the glass, the clearer he is
        see = (0.50 + 0.10 * soft(t, LOCK, LOCK + 0.5)) if off else 0.40 * soft(t, 1.9, 3.2)
        lid = max(blinks(t, (3.7, 0.05), (5.35, 0.22), 8.0), 0)
        n = 0 if lid < 0.25 else 1 if lid < 0.55 else 2 if lid < 0.88 else 3
        x, y = 5 * hum(t, 2, 0.5), 150 + 7 * hum(t, 5, 0.4) + 10 * soft(t, 5.3, 6.4)
        for i, q in enumerate(face): q.at(f, x, y, see=see if i == n else 0)


# ---------- 22: a promise he has made before ----------
BOW, HANG = ((-0.10, -0.42, 0.10), (-0.80, 0.30, -0.60)), (0.0, 1.0)


def getting_up(M, clips, f, t, k, lean, yaw, nod, roll, eyes, hands, face, turn=0.0, breath=1.0):
    """From the edge of the bed to standing. k: 0 sits, 1 stands; the feet never move."""
    A, B = clips.at("Sitting_Idle_Loop", t / 3.2)[0], clips.at("Idle_Loop", t / 2.9)[0]
    D = blend(dict(A), dict(B), k)
    knee = (M.H["L_LowerLeg"] - M.H["L_UpperLeg"]).length
    br = math.sin(t * 2 * math.pi / 3.7) * breath
    fwd, up = ease(k, 0.0, 0.72), ease(k, 0.22, 1.0)
    bow = 34 * math.sin(math.pi * clamp(k / 0.86)) ** 1.2
    hip = Vector((0, -(knee - 0.005) * fwd, mix(0.545 - M.hip, -0.014, up)))
    l = lean + bow
    D["C_Hips"] = rz(turn * 0.3) @ rx(l * 0.55 - 2)
    D["C_Spine"] = rz(turn * 0.5) @ rx(l * 0.75)
    D["C_Chest"] = rz(turn * 0.8) @ rx(l * 0.95 + 0.6 * br)
    D["C_UpperChest"] = rz(turn) @ rx(l + 3 + 1.0 * br)
    D["C_Neck"] = rz(turn + yaw * 0.45) @ rx(mix(l + 5, nod, 0.55)) @ ry(roll * 0.4)
    D["C_Head"] = rz(turn + yaw) @ rx(nod) @ ry(roll)
    for e in "LR": D[f"J_Adj_{e}_FaceEye"] = D["C_Head"] @ rz(eyes[0]) @ rx(eyes[1])
    for side, m in (("L", 1), ("R", -1)):
        D[f"{side}_Shoulder"] = D["C_UpperChest"] @ rz(-m * 5) @ ry(m * (4 - 0.7 * br))
        M.leg(D, hip, side, Vector((m * 0.118, -knee - 0.012 + (0.030 if side == "R" else 0), M.H["L_Foot"].z)), rz(m * 7), Vector((m * 0.10, -1, mix(0.35, 0.02, k))), soft_=0.02)
    P, W = M.heads(D, hip)
    for side, m in (("L", 1), ("R", -1)):
        # where the hands are: on the thighs, then hanging
        wrist_sit, wrist_up = Vector((m * 0.150, hip.y - knee * 0.60, mix(0.655, 0.72, k))), P[f"{side}_UpperArm"] + Vector((m * 0.085, -0.045 + 0.01 * hum(t, 3 + m, 0.7), -0.515))
        a, b = hand_turn((-m * 0.16, -0.90, -0.34), (m * 0.14, -0.28, 0.94), m), hand_turn((m * 0.04, -0.16, -0.98), (m * 0.96, -0.20, 0.06), m)
        r = ease(k, *HANG)
        wrist, turn_, el, curl = wrist_sit.lerp(wrist_up, r), a.slerp(b if a.dot(b) >= 0 else -b, r), Vector((m * 0.75, 0.70, -0.30)), {"curl": ((mix(10, 14, r), mix(14, 20, r), 10),) * 4, "spread": 3, "thumb": (-12, 6), "oppose": 16}
        if side in hands:
            (w2, t2, e2, c2), q = hands[side](P, W), hands[side].k
            if q > 0:                                          # in a bow past the side of the shoulder; the straight way would go through it
                now, there = (wrist, turn_, el, curl), (w2, t2, e2, c2)
                side_ = (P[f"{side}_UpperArm"] + Vector(BOW[0]), hand_turn((0.10, -0.55, 0.80), (-0.70, 0.60, 0.35), m), Vector(BOW[1]), c2)
                wrist, turn_, el, curl = between(between(now, side_, q), between(side_, there, q), q)
        M.arm_to(D, hip, side, wrist, turn_, el, 1.0, 0)
        grip(M, D, side, curl)
    M.key(f, D, hip, (*AT, 0), LOOK)
    M.look(f, **face)


class Hair:
    """The right hand goes through his hair from the forehead to the neck. way: 0 forehead, 1 neck; k: how much the hand is there."""
    def __init__(self, way, k): self.way, self.k = way, k

    def __call__(self, P, W):
        q, c = W["C_Head"], P["C_Head"]
        a = mix(-38, 128, self.way)                            # the angle over the head, 0 is straight up
        d = Vector((-0.30, math.sin(rad(a)), math.cos(rad(a)))).normalized()
        spot = Vector((-0.012, 0.000, 0.088)) + Vector((d.x * 0.088, d.y * 0.108, d.z * 0.112))
        along = Vector((0.10, math.cos(rad(a)), -math.sin(rad(a)))).normalized()
        wrist = c + q @ (spot + d * 0.018 - along * 0.088)
        return wrist, hand_turn(q @ along, q @ d, -1), Vector((-0.95, -0.35, 0.20)), {"curl": ((14, 18, 12), (16, 20, 12), (18, 22, 14), (20, 26, 16)), "spread": 7, "thumb": (-20, 6), "oppose": 20}


@shot("s22", 9, Lens((0.52, -2.20, 1.18), 1250, see=(him(0, -0.12, 1.12), 600, 408), push=(1.0, 0.006, 620, 330)), sun=(50, -30), blur=4, mirror=False)
def s22(clips, spec):
    lived_in(); leaf(0, 0)
    M, top = bring("aarav"), bills()
    table()
    sunbeam()
    shade(AT[0], AT[1] + 0.02, 0.26, 0.17, 0.55, SEAT_TOP + 0.002)
    shade(AT[0], AT[1] - 0.46, 0.25, 0.17, 0.60, 0.010)
    WORDS = [(0, "A"), (0.24, "A"), (0.38, "I"), (0.72, "A"), (0.98, "U"), (1.14, "O"), (1.30, "A"), (1.50, "A"), (1.72, "A"), (1.95, "E")]
    TALK = 2.95
    for f, t in frames(spec):
        top.at(f, 0.35 * soft(t, 3.0, 3.3) * (1 - soft(t, 3.5, 4.1)))
        k = ease(t, 5.45, 7.45)
        m, v = mouth(VOICE["chal"]["open"], t - TALK, WORDS, 0.55)
        comb = Hair(ease(t, 1.15, 2.45), soft(t, 0.35, 1.15) * (1 - soft(t, 2.35, 3.15)))
        air = soft(t, 0.2, 1.0) * (1 - soft(t, 1.8, 2.7))
        up = soft(t, 2.3, 3.0)                                  # he lifts his eyes when he says it, but not for long
        nod = keys(t, [(0, 24), (1.0, 15), (2.0, 20), (3.0, 7), (3.35, 9), (3.7, 4), (4.3, 8), (5.2, 5), (5.9, 14), (6.7, 10), (7.3, 1), (9, 0)])
        turn = keys(t, [(7.2, 0), (8.3, 20), (9, 24)])
        getting_up(M, clips, f, t, k, lean=mix(15, 0, max(up * 0.35, k)) - 3 * air, yaw=keys(t, [(0, 0), (2.4, 2), (3.1, 9), (4.9, 6), (5.6, -2), (7.1, 0), (8.0, 24), (9, 26)]) + 1.0 * hum(t, 4, 0.5), nod=nod + 1.5 * v, roll=-4 * soft(t, 1.0, 2.0) * (1 - soft(t, 2.4, 3.1)) + 1.2 * hum(t, 6, 0.4),
                   eyes=(1.4 * hum(t, 9, 1.1) + 4 * soft(t, 7.3, 7.7), 3), hands={"R": comb}, turn=turn,
                   face=dict(BRW_Sorrow=keys(t, [(0, 0.90), (2.6, 0.80), (3.2, 0.50), (5.2, 0.62), (7, 0.50)]), BRW_Surprised=0.28 * up * (1 - soft(t, 5.2, 5.8)), EYE_Sorrow=0.15, MTH_Fun=0.16 * soft(t, 5.0, 5.4) * (1 - soft(t, 6.0, 7)), MTH_Sorrow=0.18 * (1 - up),
                             EYE_Close=max(blinks(t, 0.5, (1.6, 0.45), 3.45, 5.3, 7.35), 0.10), **m))


# ---------- 23: the door, the bills ----------
@shot("s23", 7, Lens((-1.30, -1.92, 1.42), 770, yaw=-36, pitch=-7, vx=640, vy=350, push=(1.0, 0.012, 560, 420)), sun=(50, -20), blur=0, mirror=False)
def s23(clips, spec):
    lived_in(shirt=False)
    top, spin = bills(), fan()
    table()
    GO = 4.05
    for f, t in frames(spec):
        leaf(f, keys(t, [(0, 0.80), (0.85, 0.0), (0.90, 0.014), (0.97, 0.0)], lambda q, a, b: clamp((q - a) / (b - a)) ** 1.6))
        spin(f, t)
        gust = math.exp(-((t - 1.05) / 0.16) ** 2)
        g = 0.55 * gust + keys(t, [(2.3, 0), (2.7, 0.5), (3.0, 0.15), (3.3, 0), (3.6, 0), (GO, 0.9), (GO + 0.45, 0.25), (GO + 1.0, 0)])
        s1 = ease(t, GO - 0.1, GO + 0.62)                       # over the edge of the bed
        u = clamp((t - GO - 0.48) / 0.92)                       # and down, rocking like paper
        fall = u * u * (3 - 2 * u) * 0.35 + u * 0.65
        rock = math.sin(math.pi * 2 * u) * (1 - u)
        move = Vector((0.03 * s1 + 0.07 * rock, -0.185 * s1 - 0.20 * fall - 0.04 * rock, 0.004 * s1 - (SEAT_TOP + 0.0050) * fall + 0.0))
        rot = rz(18 * s1 + 22 * fall) @ rx(-20 * math.sin(math.pi * clamp(s1 * 0.9)) * (1 - fall) + 24 * rock) @ ry(16 * rock)
        top.at(f, g * (1 - u) if t > GO else g, 0.9 * math.sin(math.pi * clamp(u)) + 0.3 * g * math.sin(t * 20), move, rot)
