# 3:11 to 5:00, the tea stall: Nikhil waits, Aarav comes late, two glasses of tea, a promise that is not one. Read in by shots.py; the set is stall.blend.
import math, os
import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector
from act import *
import film
from film import Lens, grip, hand_turn, bring, shade, mouth, sitting
from shots import shot, frames, VOICE, between
from waking import lathe
from leaving import Glass as Phone, Holder, track

N_AT, N_LOOK = (0.43, 0.42), -60               # Nikhil, in front of the left end of the counter; he looks to the left and a little towards us
A_AT, A_LOOK = (-0.43, 0.40), 56               # Aarav, opposite
TOP = 0.95
DAY = dict(mirror=False, far=9.6)


def at4(p, q=I): return Matrix.Translation(Vector(p)) @ q.to_matrix().to_4x4()


# ---------- standing people ----------
class Pose:
    def __init__(self, P, W, at, look): self.P, self.W, self.o, self.r = P, W, Vector((*at, 0)), rz(look)

    def world(self, bone, p=(0, 0, 0)): return self.o + self.r @ (self.P[bone] + self.W[bone] @ Vector(p))

    def turn(self, bone): return self.r @ self.W[bone]


def hanging(P, side, t, seed=0.0, fwd=0.0):
    m = 1 if side == "L" else -1
    w = P[f"{side}_UpperArm"] + Vector((m * 0.075, -0.040 - 0.16 * fwd + 0.008 * hum(t, 3 + m + seed, 0.7), -0.520 + 0.05 * fwd))
    return w, hand_turn((m * 0.03, -0.18 - 0.5 * fwd, -0.97), (m * 0.96, -0.22, 0.05), m), Vector((m * 0.45, 0.85, -0.15)), {"curl": ((12, 18, 10), (15, 21, 12), (18, 24, 14), (21, 27, 16)), "spread": 1, "thumb": (-6, 6), "oppose": 18}


def person(M, clips, f, t, at, look, lean=0.0, twist=0.0, yaw=0.0, nod=0.0, roll=0.0, eyes=(0.0, 0.0), breath=1.0, shoulders=0.0, chest=0.0, shift=0.0, laugh=0.0, hands=None, face=None, seed=0.0, wide=0.088):
    """Somebody who stands. hands: {side: (pose, how much)}; a pose can be a function of the joints. laugh: the shoulders shake."""
    D = dict(clips.at("Idle_Loop", t / 2.9 + seed)[0])
    br = math.sin(t * 2 * math.pi / 3.6 + seed * 9) * breath
    j = laugh * (0.5 + 0.5 * math.sin(t * 2 * math.pi * 4.4 + seed * 5))
    lean = lean + 1.2 * j
    D["C_Hips"] = rz(twist * 0.25 + 1.2 * hum(t, 3 + seed, 0.4)) @ rx(lean * 0.25)
    D["C_Spine"] = rz(twist * 0.5) @ rx(1 + lean * 0.5)
    D["C_Chest"] = rz(twist * 0.8) @ rx(1.5 + lean * 0.8 + 0.5 * br)
    D["C_UpperChest"] = rz(twist) @ rx(4 + lean + 0.9 * br + chest)
    D["C_Neck"] = rz(twist + yaw * 0.45) @ rx(mix(6 + lean, nod, 0.5)) @ ry(roll * 0.4)
    D["C_Head"] = rz(twist + yaw) @ rx(nod + 1.5 * j) @ ry(roll)
    for e in "LR": D[f"J_Adj_{e}_FaceEye"] = D["C_Head"] @ rz(eyes[0]) @ rx(eyes[1])
    hip = Vector((0.014 + 0.007 * hum(t, 1.0 + seed, 0.55) + shift, 0.003 * lean, -0.013 - 0.0005 * abs(lean) - 0.05 * shift * shift * 8))
    for side, m in (("L", 1), ("R", -1)):
        D[f"{side}_Shoulder"] = D["C_UpperChest"] @ rz(-m * 2) @ ry(m * (2 - shoulders - 0.8 * br - 4.5 * j))
        M.leg(D, hip, side, Vector((m * wide, 0.022 * m * (1 if seed < 0.5 else -1), M.H["L_Foot"].z)), rz(m * 9), Vector((m * 0.08, -1, 0)), soft_=0.02)
    P, W = M.heads(D, hip)
    for side, m in (("L", 1), ("R", -1)):
        h = hanging(P, side, t, seed)
        if hands and side in hands:
            q, k = hands[side]
            if callable(q): q = q(P, W)
            h = q if k >= 1 else between(h, q, k) if k > 0 else h
        M.arm_to(D, hip, side, Vector(h[0]), h[1], Vector(h[2]), 1.0, 0)
        grip(M, D, side, h[3])
    M.key(f, D, hip, (*at, 0), look)
    if face is not None: M.look(f, **{**face, "BRW_Sorrow": max(face.get("BRW_Sorrow", 0), min(0.62, 0.34 + 0.012 * max(0, nod)) - 0.5 * face.get("BRW_Surprised", 0))})     # without this the brows look angry from the side
    return Pose(*M.heads(D, hip), at, look)


def toward(at, look, p, high=1.50):
    """How far to turn the head (left is plus) and to lower it to face a point in the world."""
    d = Vector(p) - Vector((*at, high))
    a = math.degrees(math.atan2(d.x, -d.y)) - look
    return (a + 180) % 360 - 180, math.degrees(math.atan2(-d.z, math.hypot(d.x, d.y)))


def smile(k, eyes=0.5): return dict(BRW_Surprised=0.22 * k, BRW_Joy=0.0, EYE_Joy=eyes * k, MTH_Fun=0.55 * k, MTH_Joy=0.30 * k)


def faces(*many):
    """Adds several sets of face keys."""
    out = {}
    for d in many:
        for n, v in d.items(): out[n] = max(out.get(n, 0), v) if n == "EYE_Close" else out.get(n, 0) + v
    return out


# ---------- the tea glass ----------
class Tea:
    """A small glass of tea; its own 0,0,0 is the middle of its bottom."""
    HIGH = 0.086

    def __init__(self, name="tea"):
        from props import mat, glass, empty, child
        self.root = empty("glass " + name)
        clear = bpy.data.materials.get("tea glass") or glass("tea glass", "#eef6f4", 0.015, 0.45)
        o = child(lathe("glass wall", [(0.0, 0.0), (0.0225, 0.0), (0.0235, 0.006), (0.0240, 0.050), (0.0300, 0.064), (0.0310, self.HIGH)], clear, 28, 0.0), self.root)
        o.visible_shadow = False
        child(lathe("glass rim", [(0.0302, self.HIGH - 0.0016), (0.0316, self.HIGH - 0.0008), (0.0310, self.HIGH + 0.0006), (0.0300, self.HIGH)], mat("glass rim", "#f4faf8", flat=True), 28, 0.0), self.root)
        child(lathe("glass foot", [(0.0, 0.001), (0.0225, 0.001), (0.0238, 0.004), (0.0232, 0.006), (0.0, 0.006)], mat("glass foot", "#c3d3d0"), 28, 0.0005), self.root)
        tea, top = mat("tea", "#bf8146", shade=(0.80, 0.72, 0.66)), mat("tea top", "#d9aa74", flat=True)
        # one shape for every tenth of the way up, so that the tea always follows the glass
        prof = lambda l: [(0.0, 0.0)] + [(self.wide(0.070 * l * k), 0.070 * l * k) for k in np.linspace(0, 1, 9)]
        self.tea = child(lathe("tea body", prof(0.02), tea, 28, 0.0005), self.root)
        self.tea.shape_key_add(name="Basis")
        for i in range(1, 11):
            key = self.tea.shape_key_add(name=f"{i}")
            for q, (r, z) in enumerate(prof(i / 10)):
                for j in range(28): key.data[q * 28 + j].co = (r * math.cos(j * math.tau / 28), r * math.sin(j * math.tau / 28), z)
        self.top = child(lathe("tea surface", [(0.0287, 0.0), (0.0270, 0.0006), (0.0, 0.0004)], top, 28, 0.0), self.root)
        self.last = None

    @staticmethod
    def wide(z): return float(np.interp(z, (0, 0.044, 0.0585, 0.070), (0.0218, 0.0228, 0.0282, 0.0287)))

    def at(self, f, M, level=1.0):
        self.root.location, self.root.rotation_quaternion = M.to_translation(), M.to_quaternion()
        self.root.keyframe_insert("location", frame=f); self.root.keyframe_insert("rotation_quaternion", frame=f)
        level = max(level, 0.02)
        if level != self.last:
            z = 0.006 + 0.070 * level
            r = self.wide(0.070 * level) / 0.0287
            self.tea.location = (0, 0, 0.006)
            for i in range(1, 11):
                b = self.tea.data.shape_keys.key_blocks[i]
                b.value = max(0.0, 1 - abs(level * 10 - i))
                b.keyframe_insert("value", frame=f)
            self.top.location, self.top.scale = (0, 0, z), (r, r, 1)
            for o in (self.tea, self.top): o.keyframe_insert("location", frame=f); o.keyframe_insert("scale", frame=f)
            for o in (self.tea, self.top): o.hide_render = level <= 0.021; o.keyframe_insert("hide_render", frame=f)
            self.last = level
        return self


def cup(m, G, tip=0.0, low=0.0):
    """How a hand holds a glass whose bottom is at G (his own space). tip: towards the mouth, in degrees."""
    fingers, back = Vector((-m * 0.42, -0.88, 0.14)), Vector((m * 0.90, -0.42, 0.10))
    q = rx(-tip)
    turn = q @ hand_turn(fingers, back, m)
    f, b = fingers.normalized(), back.normalized()
    off = Vector((0, 0, 0.040)) - f * 0.082 + b * 0.034          # from the bottom of the glass to the wrist
    return Vector(G) + q @ off, turn, Vector((m * 0.55, 0.45, -0.95)), {"curl": ((30, 40, 26), (32, 42, 28), (34, 44, 28), (36, 46, 30)), "spread": 1, "thumb": (-25, 8), "oppose": 50}


def carried(pose, side):
    """Where the glass is, when this hand holds it as cup() says."""
    m = 1 if side == "L" else -1
    w, turn, _, _ = cup(m, (0, 0, 0))
    b = f"{side}_Hand"
    rel = turn.inverted() @ -w
    return at4(pose.world(b, rel), pose.turn(b) @ turn.inverted())


def sip(m, rest, k, face_):
    """From where the glass is carried to the mouth. face_: the mouth in his own space."""
    a, b = cup(m, rest), cup(m, Vector(face_) + Vector((m * 0.004, -0.045, -0.062)), 32)
    return between(a, b, k)


# ---------- steam, traffic, things of the stall ----------
def soft_dot(name, colour=(1, 1, 1)):
    """A round soft patch of light; returns the material and its strength."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    t = m.node_tree
    t.nodes.clear()
    N, L = t.nodes.new, t.links.new
    uv, mp, g, val, mul, e, see, mx, out = (N(k) for k in ("ShaderNodeUVMap", "ShaderNodeMapping", "ShaderNodeTexGradient", "ShaderNodeValue", "ShaderNodeMath", "ShaderNodeEmission", "ShaderNodeBsdfTransparent", "ShaderNodeMixShader", "ShaderNodeOutputMaterial"))
    g.gradient_type, mul.operation = "QUADRATIC_SPHERE", "MULTIPLY"
    mp.inputs["Location"].default_value, mp.inputs["Scale"].default_value = (-1, -1, 0), (2, 2, 1)
    e.inputs[0].default_value = (*colour, 1)
    for a, b in ((uv.outputs[0], mp.inputs[0]), (mp.outputs[0], g.inputs[0]), (g.outputs[1], mul.inputs[0]), (val.outputs[0], mul.inputs[1]), (mul.outputs[0], mx.inputs[0]), (see.outputs[0], mx.inputs[1]), (e.outputs[0], mx.inputs[2]), (mx.outputs[0], out.inputs[0])): L(a, b)
    m.surface_render_method = "BLENDED"
    return m, val.outputs[0]


class Steam:
    def __init__(self, turn, n=5, size=0.05, high=0.30, strong=0.34, speed=0.42, thin=0.5):
        from props import mesh
        self.size, self.high, self.strong, self.speed, self.parts = size * 1.3, high, strong * thin, speed, []
        for i in range(n):
            m, v = soft_dot("steam")
            o = mesh("steam", [(-1, -1, 0), (1, -1, 0), (1, 1, 0), (-1, 1, 0)], [(0, 1, 2, 3)], [m], uv=[(0, 0), (1, 0), (1, 1), (0, 1)], line=0)
            o.visible_shadow, o.rotation_mode, o.rotation_quaternion = False, "QUATERNION", turn.to_quaternion()
            self.parts.append((o, v, i / n))

    def at(self, f, t, p, k=1.0):
        for i, (o, v, a) in enumerate(self.parts):
            u = (t * self.speed + a) % 1
            o.location = Vector(p) + Vector((0.16 * self.high * math.sin(u * 5 + i * 2.1 + t * 0.7) * u, 0, self.high * u))
            s = self.size * (0.35 + 0.95 * u)
            o.scale = (s, s * 1.5, 1)
            v.default_value = k * self.strong * math.sin(math.pi * u) ** 1.3
            o.keyframe_insert("location", frame=f); o.keyframe_insert("scale", frame=f); v.keyframe_insert("default_value", frame=f)


LANE = {"near": (5.15, -1), "far": (8.75, 1)}          # traffic keeps left: the lane on our side goes to the left


class Traffic:
    """Painted vehicles that drive by. plan: [(name, lane, x at the start, metres per second)]; soft_: 0, 4, 10 or 18, how blurred the pictures are."""
    def __init__(self, plan, soft_=0):
        from props import mesh, image
        from traffic import SIZE, LOW
        self.cars, self.low = [], {}
        for i, (name, lane, x, v) in enumerate(plan):
            w, h = SIZE[name]
            pad = 0.4 if soft_ else 0
            key = f"ride {name} {soft_}"
            m = bpy.data.materials.get(key)
            if not m:
                m = bpy.data.materials.new(key)
                m.use_nodes = True
                t = m.node_tree
                t.nodes.clear()
                tex, e, see, mx, out = (t.nodes.new(k) for k in ("ShaderNodeTexImage", "ShaderNodeEmission", "ShaderNodeBsdfTransparent", "ShaderNodeMixShader", "ShaderNodeOutputMaterial"))
                tex.image = image(f"ride-{name}" + (f"-{soft_}" if soft_ else ""))
                for a, b in ((tex.outputs[0], e.inputs[0]), (tex.outputs[1], mx.inputs[0]), (see.outputs[0], mx.inputs[1]), (e.outputs[0], mx.inputs[2]), (mx.outputs[0], out.inputs[0])): t.links.new(a, b)
                m.surface_render_method = "BLENDED"
            y, way = LANE[lane]
            a, z0, z1 = w / 2 + pad, -LOW - pad, h - LOW + pad
            u = (0, 1) if way > 0 else (1, 0)
            o = mesh("ride", [(-a, 0, z0), (a, 0, z0), (a, 0, z1), (-a, 0, z1)], [(0, 1, 2, 3)], [m], uv=[(u[0], 0), (u[1], 0), (u[1], 1), (u[0], 1)], line=0)
            o.visible_shadow = False
            if name not in self.low:                          # where the wheels end in the picture, in metres below the axle plane
                im = image(f"ride-{name}")
                a_ = np.array(im.pixels[:], dtype=np.float32).reshape(im.size[1], im.size[0], 4)[..., 3]
                self.low[name] = LOW - float(np.argmax((a_ > 0.97).sum(axis=1) > 12)) * h / im.size[1]
            o.location = (x, y + 0.02 * i, -0.12)
            self.cars.append((o, x, v * way, i, self.low[name]))

    def at(self, f, t):
        for o, x, v, i, low in self.cars:
            o.location.x = x + v * t
            o.location.z = -0.12 + low + 0.004 * math.sin(t * 17 + i)
            o.keyframe_insert("location", frame=f)


def table_out():
    """The high round table in front of the stall, where people put their glasses. Painted with the street."""
    import corridor as c
    from corridor import paint, disc
    x, y = TABLE_AT
    disc(x, y, 1.005, 0.27, paint("tin", "#b4b9b8", 0.35, 0, 0.35), (0, 0, 0), 0.022)
    disc(x, y, 0.50, 0.024, paint("stall dark", "#59402f", 0.7), (0, 0, 0), 1.0)
    disc(x, y, 0.015, 0.17, paint("stall dark", "#59402f", 0.7), (0, 0, 0), 0.03)
    c.soft_shadow(x, y, 0.30, 0.24, 0.6).location.z = 0.006


TABLE_AT = (0.52, -2.02)


def feet(at, dark=0.60): shade(at[0], at[1], 0.27, 0.23, dark)


def still_life(M, clips, at, look, t=0.7, **k):
    """A person who does not move: painted with the street, blurred with it."""
    k.setdefault("face", {})
    person(M, clips, 0, t, at, look, **k)
    bpy.context.scene.frame_set(0)
    for o in [o for o in film.CAST.objects if o.name.startswith(M.arm.name.split()[0])]:
        o.animation_data_clear()
        film.CAST.objects.unlink(o)
        bpy.context.scene.collection.objects.link(o)


# ---------- walking ----------
class Walk:
    """Walks along a path. arrive: when the last foot lands (then the body turns to final); without it, he just goes on."""
    def __init__(self, M, clips, path, speed, length, arrive=None, final=0, start=0.0, loop="Walk_Loop", first="R"):
        self.M, self.clips, self.path, self.v, self.arrive, self.final, self.start, self.loop = M, clips, path, speed, arrive, final, start, loop
        self.ahead, self.T = length / 2, length / speed
        ys = [M.heads(clips.at(loop, i / 32)[0], Vector())[0]["L_Foot"].y for i in range(32)]
        self.lands = ys.index(min(ys)) / 32
        plan = {"L": [], "R": []}
        left = lambda a: np.array([math.cos(rad(a)), math.sin(rad(a))])
        front = lambda a: np.array([math.sin(rad(a)), -math.cos(rad(a))])
        if arrive:
            times = [arrive - k * self.T for k in range(40) if arrive - k * self.T > -2.5 * self.T][::-1]
            sides = ["L" if (len(times) - 1 - i) % 2 == 0 else "R" for i in range(len(times))]
        else:
            times = [start + k * self.T for k in range(-3, 40)]
            sides = [first if k % 2 == 0 else ("L" if first == "R" else "R") for k in range(-3, 40)]
        self.left0 = next(t for t, s_ in zip(times, sides) if s_ == "L")
        for t, side in zip(times[:-1] if arrive else times, sides):
            w = self.way(t) + self.ahead
            a = path.look(min(w, 0))
            plan[side].append((t, tuple(path.at(w) + left(a) * (0.055 if side == "L" else -0.055)), a + (4 if side == "L" else -4), 1.0))
        if arrive:
            end = path.at(0)
            plan["L"].append((arrive, tuple(end + left(final) * 0.088 - front(final) * 0.022), final + 9, 0.7))
            plan["R"].append((arrive + self.T * 1.05, tuple(end - left(final) * 0.088 + front(final) * 0.022), final - 9, 0.35))
        self.feet = Steps(M, plan)

    def way(self, t):
        if not self.arrive: return float(self.path.s[0]) + self.v * (t - self.start)
        if t <= self.arrive: return -self.ahead - self.v * (self.arrive - t)
        T = 2 * self.ahead / self.v
        k = min(t - self.arrive, T)
        return -self.ahead + self.v * k - self.v * k * k / (2 * T)

    def go(self, spec, body):
        """body(D, f, t, still, xy, look, hip): changes the upper body and returns the face. Runs twice: first to find out how far the hips must sink."""
        import s03
        need = []
        for sag in (None, 1):
            if sag: sag = s03.smooth(need)
            for f, t in frames(spec):
                M, w = self.M, self.way(t)
                xy = self.path.at(w)
                still = ease(t, self.arrive - 0.25, self.arrive + self.T * 1.1) if self.arrive else 0.0
                a = mix(self.path.look(min(w, 0)), self.final, ease(t, self.arrive - 0.9, self.arrive + 0.7)) if self.arrive else self.path.look(min(w, 0))
                W, hw = self.clips.at(self.loop, self.lands + (t - self.left0) / (2 * self.T))
                S, _ = self.clips.at("Idle_Loop", t / 2.9)
                D = blend(W, S, still)
                for side in "LR": M.fingers(D, side, 13)
                br = math.sin(t * 2 * math.pi / 3.6)
                for n, q in {"C_Hips": rx(0.5), "C_Spine": rx(1), "C_Chest": rx(1.5 + 0.5 * br), "C_UpperChest": rx(4 + 0.9 * br)}.items(): D[n] = W[n].slerp(q, still)
                hip = Vector((hw.x * M.hip * (1 - still) + 0.012 * still, 0, mix(-0.022, -0.013, still) + hw.z * M.hip * 0.6 * (1 - still)))
                if sag is not None: hip.z -= sag[f]
                face = body(D, f, t, still, xy, a, hip) if sag is not None else None
                turn, lack = rz(-a), 0
                for side in "LR":
                    p, tip, toe = self.feet.at(side, t)
                    _, short = M.leg(D, hip, side, turn @ (p - Vector((xy[0], xy[1], 0))), turn @ tip, Vector((0.06 if side == "L" else -0.06, -1, 0)), turn @ toe, 0.030)
                    lack = max(lack, short)
                if sag is None: need.append(lack); continue
                M.key(f, D, hip, (xy[0], xy[1], 0), a)
                M.look(f, **face)
                q = self.shadow
                q.location, q.rotation_euler = (xy[0], xy[1], 0.005), (0, 0, rad(a))
                q.keyframe_insert("location", frame=f); q.keyframe_insert("rotation_euler", frame=f)
        print(f"RESULT feet miss the ground by at most {max(need) * 1000:.0f} mm before the hips sink", flush=True)


def phone_hold(M, clips, side="R", at=(-0.085, -0.315, 1.135), tip=36, yaw=0):
    """One hand holds the phone in front of him. Returns the hand and the place of the phone, in his own space."""
    K = at4(at, rz(180 + yaw) @ rx(tip))
    D = dict(clips.at("Idle_Loop", 0.1)[0])
    return Holder(M, D, Vector((0.014, 0, -0.013)), K).base(side), K


def phone_in(pose, hold, K, side="R"):
    """Where the phone is, when this hand holds it that way."""
    w, turn, _, _ = hold
    b, q = f"{side}_Hand", turn.inverted()
    return at4(pose.world(b, q @ (K.to_translation() - Vector(w))), pose.turn(b) @ q @ K.to_quaternion())


# ---------- 24: he waits, and the other one is late ----------
WIDE = Lens((-0.12, -3.08, 1.52), 600, vx=640, vy=322, push=(1.0, 0.008, 700, 360))


def keeper(S, clips, f, t, **k):
    """The tea seller behind his counter."""
    return person(S, clips, f, t, (1.84, 1.86), k.pop("look", -8), seed=0.37, **k)


def stir(S, t, k=1.0):
    """His right hand stirs the pan, the left lies on the counter."""
    a = t * 2 * math.pi * 0.62
    G = Vector((-0.02 + 0.045 * math.cos(a), -0.50 + 0.030 * math.sin(a), 1.395))
    R = (G, hand_turn((0.05, -0.62, -0.78), (-0.60, -0.55, 0.45), -1), Vector((-0.75, 0.55, -0.50)), {"curl": ((48, 56, 34),) * 4, "spread": 0, "thumb": (8, 16), "oppose": 55})
    L = (Vector((0.33, -0.34, 1.055)), hand_turn((0.10, -0.92, -0.30), (0.10, -0.28, 0.95), 1), Vector((0.75, 0.55, -0.20)), {"curl": ((8, 12, 8),) * 4, "spread": 6, "thumb": (-16, 5), "oppose": 12})
    return {"R": (R, k), "L": (L, 1)}


def spoon():
    from props import mat, empty, child
    r = empty("ladle")
    o = child(lathe("ladle stick", [(0.0, -0.20), (0.0055, -0.20), (0.0055, 0.10), (0.0, 0.10)], mat("ladle", "#c4c8c7"), 10, 0.0008), r)
    def at(f, pose):
        M = at4(pose.world("R_Hand", (-0.075, -0.010, -0.030)), rz(8) @ rx(-10))
        r.location, r.rotation_quaternion = M.to_translation(), M.to_quaternion()
        r.keyframe_insert("location", frame=f); r.keyframe_insert("rotation_quaternion", frame=f)
    return at


def crowd(clips):
    """The other guests of the wide pictures: one on the bench, two at the counter."""
    G1, G2, G3 = bring("guest1"), bring("guest2"), bring("guest3")
    a, b, sit_ = (2.35, 0.10), (3.10, 0.30), (-2.52, 2.40)
    for p in (a, b): feet(p)
    shade(sit_[0], sit_[1] - 0.44, 0.24, 0.17, 0.55, 0.010)
    T1, T3 = Tea("guest 1"), Tea("guest 3")
    def at(f, t):
        k = keys((t + 1.5) % 6.5, [(1.0, 0), (1.7, 1), (2.5, 1), (3.3, 0)])
        p = person(G1, clips, f, t, a, 118, seed=0.1, yaw=8 * hum(t, 3, 0.4) - 12, nod=3 + 2 * hum(t, 8, 1.2) - 8 * k, hands={"R": (sip(-1, (-0.10, -0.30, 1.05), k, MOUTH), 1)}, face=dict(MTH_A=0.18 * max(0, hum(t, 2, 3.5)) * (1 - k), EYE_Close=blinks(t, 2.2, 6.0)))
        T1.at(f, carried(p, "R"))
        n = max(0, hum(t, 6, 3.2))
        p = person(G3, clips, f, t, b, -74, seed=0.6, yaw=6 * hum(t, 5, 0.5), nod=2 + 3 * hum(t, 1, 1.0), hands={"L": (cup(1, (0.10, -0.30, 1.06)), 1)}, face=faces(smile(0.5, 0.2), dict(MTH_A=0.35 * n, EYE_Close=blinks(t, 1.1, 4.4, 7.9))))
        T3.at(f, carried(p, "L"))
        sitting(G2, clips, f, t, sit=0.30, nod=24 + 2 * hum(t, 4, 0.5), yaw=10 * hum(t, 9, 0.35), at=sit_, look=-12, breath=0.8, face=dict(EYE_Close=max(0.2, blinks(t, 2.9, 6.7))))
    return at


MOUTH = (0.0, -0.085, 1.455)


@shot("s24", 9, WIDE, sun=(48, -34), blur=0, **DAY)
def s24(clips, spec):
    N, A, S = bring("nikhil"), bring("dressed"), bring("seller")
    feet(N_AT)
    cars = Traffic([("auto", "near", 3.2, 5.2), ("bus", "far", -11.5, 5.4), ("scooter", "near", 13.5, 6.6), ("car1", "near", 31, 6.9), ("tempo", "far", -43, 6.3), ("car2", "far", -22.5, 6.0)])
    steam, more, stick_ = Steam(spec["lens"].turn, 6, 0.10, 0.60, 0.30), crowd(clips), spoon()
    ARRIVE = 5.15
    W = Walk(A, clips, Path((-6.6, 0.95), (-4.2, 0.25), (-2.2, 0.10), A_AT), 1.16, 0.64, ARRIVE, A_LOOK)
    W.shadow = shade(*A_AT, 0.27, 0.23, 0.60)
    def him(D, f, t, still, xy, a, hip):
        yaw, down = toward(xy, a, (*N_AT, 1.52))
        see = soft(t, 1.2, 2.4)
        wave = soft(t, 2.9, 3.5) * (1 - soft(t, 5.0, 5.7))
        sorry = soft(t, 5.9, 6.4) * (1 - soft(t, 7.6, 8.4))
        D["C_Neck"], D["C_Head"] = rz(clamp(yaw, -50, 50) * 0.35 * see) @ rx(6), rz(clamp(yaw, -50, 50) * 0.72 * see) @ rx(3 + 5 * sorry + 1.2 * hum(t, 4, 1.0)) @ ry(4 * sorry)
        for e in "LR": D[f"J_Adj_{e}_FaceEye"] = D["C_Head"] @ rz(clamp(yaw * 0.28, -12, 12) * see)
        up = (Vector((-0.25, -0.17 + 0.0 * still, 1.53 + 0.01 * math.sin(t * 9))), hand_turn((-0.10 + 0.22 * math.sin(t * 9), -0.10, 0.98), (0.10, 0.98, 0.10), -1), Vector((-0.55, 0.25, -0.85)), {"curl": ((5, 7, 5),) * 4, "spread": 7, "thumb": (-26, 4), "oppose": 6})
        palm = (Vector((-0.20, -0.30, 1.13)), hand_turn((-0.35, -0.90, 0.10), (-0.20, 0.10, -0.96), -1), Vector((-0.60, 0.50, -0.75)), {"curl": ((8, 12, 8),) * 4, "spread": 5, "thumb": (-22, 5), "oppose": 8})
        A.arm_to(D, hip, "R", *up[:3], wave, 10)
        if sorry: A.arm_to(D, hip, "R", *palm[:3], sorry, 10)
        return faces(smile(0.5 * see, 0.2), dict(BRW_Sorrow=0.3 * sorry, MTH_A=0.25 * soft(t, 6.2, 6.4) * (1 - soft(t, 6.9, 7.1)) * (0.6 + 0.4 * math.sin(t * 26)), EYE_Close=blinks(t, 1.6, 4.2, 7.3)))
    W.go(spec, him)
    for f, t in frames(spec):
        cars.at(f, t); more(f, t)
        steam.at(f, t, (1.86, 1.10, TOP + 0.28))
        watch = soft(t, 0.5, 1.2) * (1 - soft(t, 2.5, 3.2))
        see, open_ = soft(t, 2.9, 3.5), soft(t, 5.5, 6.0) * (1 - soft(t, 7.4, 8.2))
        yaw, down = toward(N_AT, N_LOOK, (*W.path.at(W.way(t)), 1.50))
        wrist = (Vector((0.045, -0.265, 1.235)), hand_turn((-0.97, -0.22, 0.02), (0.05, -0.30, 0.95), 1), Vector((0.80, 0.10, -0.55)), {"curl": ((16, 22, 14),) * 4, "spread": 1, "thumb": (-8, 6), "oppose": 20})
        ask = (Vector((0.235, -0.285, 1.13)), hand_turn((0.28, -0.94, 0.12), (0.25, 0.10, -0.95), 1), Vector((0.60, 0.50, -0.75)), {"curl": ((8, 12, 8),) * 4, "spread": 6, "thumb": (-22, 5), "oppose": 8})
        strap = (Vector((-0.020, -0.185, 1.235)), hand_turn((0.62, -0.20, 0.75), (-0.35, -0.90, 0.10), -1), Vector((-0.75, 0.20, -0.60)), {"curl": ((52, 60, 36),) * 4, "spread": 0, "thumb": (8, 14), "oppose": 50})
        person(N, clips, f, t, N_AT, N_LOOK, yaw=mix(mix(-10, -4, watch), clamp(yaw, -60, 60) * 0.75, see), nod=mix(4, 30, watch) * (1 - see) + 2 * see - 3 * open_, roll=-4 * open_, eyes=(clamp(yaw * 0.2, -10, 10) * see, 4 * watch), shoulders=6 * open_, shift=0.012,
               hands={"L": ((wrist, watch) if watch > 0 else (ask, open_)), "R": (strap, 1)}, face=faces(smile(0.55 * soft(t, 3.2, 4.0), 0.2), dict(BRW_Surprised=0.45 * open_, EYE_Close=blinks(t, 0.4, 3.3, 5.4, 8.0))))
        stick_(f, keeper(S, clips, f, t, nod=18 + 3 * hum(t, 3, 0.6), yaw=-6 + 6 * hum(t, 8, 0.4), lean=7, hands=stir(S, t), face=dict(EYE_Close=max(0.15, blinks(t, 2.0, 5.1, 7.7)))))


# ---------- 25: tea from high up ----------
SPOTS = ((1.215, 1.135), (1.335, 1.120))


def kettle():
    from props import mat, empty, child, wire, mesh
    r = empty("kettle")
    tin, dark = mat("kettle tin", "#b9bdbb", shade=(0.58, 0.62, 0.70), shine=0.10), mat("kettle handle", "#3a3230")
    child(lathe("kettle body", [(0.0, 0.0), (0.070, 0.0), (0.082, 0.012), (0.086, 0.045), (0.074, 0.085), (0.050, 0.108), (0.046, 0.112), (0.0, 0.118)], tin, 36, 0.0012), r)
    child(lathe("kettle lid", [(0.010, 0.116), (0.013, 0.124), (0.010, 0.134), (0.0, 0.136)], dark, 16, 0.0008), r)
    child(wire("kettle spout", [(-0.070, 0, 0.035), (-0.098, 0, 0.048), (-0.116, 0, 0.082), (-0.130, 0, 0.108)], 0.0125, tin, line=0.0011), r)
    child(wire("kettle bow", [(-0.050, 0, 0.100), (-0.054, 0, 0.150), (-0.030, 0, 0.188), (0.0, 0, 0.196), (0.030, 0, 0.188), (0.054, 0, 0.150), (0.050, 0, 0.100)], 0.0055, dark, line=0.0009), r)
    return r


SPOUT, BOW = Vector((-0.136, 0, 0.114)), Vector((0.0, 0, 0.196))


@shot("s25", 5, Lens((1.18, 0.02, 1.245), 1190, see=((1.275, 1.13, 1.155), 640, 392), push=(1.0, 0.012, 640, 440)), sun=(46, -30), blur=7, **DAY)
def s25(clips, spec):
    from props import mat, mesh
    S, K = bring("seller"), kettle()
    T = [Tea("one"), Tea("two")]
    for x, y in SPOTS: shade(x, y, 0.040, 0.034, 0.60, TOP + 0.0015)
    flow = lathe("stream", [(0.0042, 1.0), (0.0036, 0.75), (0.0030, 0.35), (0.0027, 0.0)], mat("stream", "#bf8146", shade=(0.72, 0.64, 0.62)), 12, 0.0)
    ring = [lathe("splash", [(0.0075, 0.0), (0.0085, 0.0016), (0.0060, 0.0024)], mat("foam", "#e2b98c", flat=True), 16, 0.0) for _ in (0, 1)]
    cars = Traffic([("auto", "near", 6.5, 5.0), ("car1", "far", -8.5, 6.0)], 10)
    steam = [Steam(spec["lens"].turn, 5, 0.030, 0.17, 0.42, 0.55) for _ in T]
    AT = (1.50, 1.78)
    for f, t in frames(spec):
        cars.at(f, t)
        # from the first glass to the second; the stream gets long, and short again at the end
        go = ease(t, 2.05, 2.55)
        spot = Vector((*SPOTS[0], 0)).lerp(Vector((*SPOTS[1], 0)), go)
        high = keys(t, [(0, 0.16), (1.15, 0.335), (1.95, 0.30), (2.3, 0.26), (3.3, 0.350), (4.0, 0.30), (4.5, 0.20)])
        pour = keys(t, [(0.10, 0), (0.30, 1), (1.95, 1), (2.10, 0), (2.48, 0), (2.64, 1), (4.05, 1), (4.22, 0)])
        level = [0.80 * clamp((t - 0.34) / 1.66), 0.80 * clamp((t - 2.70) / 1.42)]
        tilt = ry(-mix(12, 44 + 4 * soft(t, 0.3, 4), pour))
        q = rz(-14) @ tilt
        lip = Vector((spot.x + 0.0015 * math.sin(t * 9), spot.y, TOP + high + 0.085))
        o = lip - q @ SPOUT
        K.location, K.rotation_quaternion = o, q
        K.keyframe_insert("location", frame=f); K.keyframe_insert("rotation_quaternion", frame=f)
        n = 0 if t < 2.3 else 1
        ground = TOP + 0.006 + 0.070 * max(level[n], 0.03)
        # it starts to fall, and the last drops run out
        head = lip.z - (lip.z - ground) * clamp((t - (0.16 if n == 0 else 2.52)) / 0.16)
        tail = lip.z - (lip.z - ground) * clamp((t - (1.98 if n == 0 else 4.10)) / 0.16)
        flow.location, flow.scale = (lip.x, lip.y, head), (1, 1, max(tail - head, 0.0001))
        flow.hide_render = tail - head < 0.002
        for p in ("location", "scale", "hide_render"): flow.keyframe_insert(p, frame=f)
        for i, (g, r) in enumerate(zip(T, ring)):
            g.at(f, at4((*SPOTS[i], TOP)), level[i])
            hit = i == n and not flow.hide_render and head <= ground + 0.002
            r.location, r.scale, r.hide_render = (*SPOTS[i], TOP + 0.0068 + 0.070 * level[i]), (1 + 0.25 * math.sin(t * 31),) * 2 + (1,), not hit
            for p in ("location", "scale", "hide_render"): r.keyframe_insert(p, frame=f)
            steam[i].at(f, t + i, (*SPOTS[i], TOP + 0.05), soft(t, 0.9 + 2.4 * i, 2.0 + 2.4 * i))
        bow = film.local(AT, -6, o + q @ BOW)
        turn = hand_turn((0.20, -0.95, -0.12), (-0.05, -0.12, 0.99), -1)
        hold = (bow + Vector((0.016, 0.088, 0.016)), turn, Vector((-0.85, 0.35, -0.25)), {"curl": ((56, 66, 40),) * 4, "spread": 0, "thumb": (10, 16), "oppose": 60})
        person(S, clips, f, t, AT, -6, lean=12, nod=26, hands={"R": (hold, 1)}, seed=0.37, face=dict(EYE_Close=0.2))


# ---------- 26, 28, 31: both of them ----------
def two(push=(1.0, 0.007, 640, 330), F=1540, page=(640, 340)): return Lens((0.0, -2.42, 1.47), F, see=((0.0, 0.42, 1.38), *page), push=push)
BOTH = dict(sun=(48, -34), blur=5, **DAY)
N_CUP, A_CUP = Vector((0.085, -0.285, 1.085)), Vector((0.090, -0.285, 1.080))     # where they carry their glasses (both in the left hand)


@shot("s26", 10, two((1.0, 0.007, 640, 330)), **BOTH)
def s26(clips, spec):
    N, A = bring("nikhil"), bring("dressed")
    feet(N_AT); feet(A_AT)
    mine, his = Tea("nikhil"), Tea("aarav")
    fog = [Steam(spec["lens"].turn, 4, 0.026, 0.15, 0.34, 0.5) for _ in (0, 1)]
    cars = Traffic([("car2", "far", -3.0, 5.5), ("scooter", "near", 9.0, 6.0), ("auto", "near", 26, 5.4), ("bus", "far", -27, 5.0)], 4)
    TALK, MEET = 3.05, Vector((-0.02, 0.38, 1.075))
    WORDS = [(0, "I"), (0.20, "E"), (0.42, "O"), (0.62, "A"), (0.88, "E"), (1.05, "E"), (1.20, "A"), (1.38, "I"), (1.58, "E"), (1.75, "I"), (1.95, "A"), (2.12, "A"), (2.28, "A"), (2.45, "E"), (2.65, "U"), (2.76, "A"), (2.88, "E"), (3.12, "A"), (3.30, "I"), (3.55, "A")]
    n0, a0 = film.local(N_AT, N_LOOK, MEET), film.local(A_AT, A_LOOK, MEET)
    for f, t in frames(spec):
        cars.at(f, t)
        give, back = ease(t, 0.55, 1.55), ease(t, 2.25, 3.0)
        reach_, take = ease(t, 0.95, 1.85), ease(t, 2.15, 2.95)
        m, v = mouth(VOICE["linkedin"]["open"], t - TALK, WORDS, 0.55)
        say = soft(t, 2.9, 3.3) * (1 - soft(t, 7.0, 7.6))
        got = soft(t, 6.55, 6.95)                               # it reaches him: career kam
        # Nikhil: his own glass in the left hand, the right one gives; completely serious
        G = Vector((-0.105, -0.270, 1.075)).lerp(n0, give)
        p = person(N, clips, f, t, N_AT, N_LOOK, lean=3 * give * (1 - back), twist=-5, yaw=keys(t, [(0, -4), (0.6, -9), (2.2, -11), (6.8, -13), (7.5, -4), (10, -8)]) + 1.5 * hum(t, 3, 0.6), nod=3 + 2 * v + keys(t, [(0, 8), (1.0, 12), (2.3, 3), (6.9, 1), (7.6, 9), (8.6, 6)]), roll=3 * say + 1.2 * hum(t, 7, 0.5), eyes=(-9, 2), seed=0.62,
                   hands={"L": (sip(1, N_CUP, soft(t, 7.5, 8.2) * (1 - soft(t, 9.0, 9.7)), MOUTH), 1), "R": (cup(-1, G), 1 - back)},
                   face=faces(m, smile(0.45 * soft(t, 9.3, 9.9), 0.3), dict(BRW_Surprised=0.30 * say, EYE_Close=max(blinks(t, 0.8, 2.6, 5.2, 7.2, 9.4), 0.10))))
        mine.at(f, carried(p, "L"))
        g1 = carried(p, "R")
        # Aarav takes it with his left hand; the free hand waves it off
        H = a0.lerp(A_CUP, take)
        off = soft(t, 7.1, 7.6) * (1 - soft(t, 8.9, 9.6))
        wave = (Vector((-0.235, -0.255, 1.155 + 0.018 * math.sin(t * 7))), hand_turn((-0.25, -0.85, 0.40), (-0.30, 0.25, -0.90), -1), Vector((-0.65, 0.45, -0.70)), {"curl": ((10, 14, 8),) * 4, "spread": 6, "thumb": (-20, 5), "oppose": 8})
        p = person(A, clips, f, t, A_AT, A_LOOK, lean=3 * reach_ * (1 - take) - 5 * got * (1 - soft(t, 8.0, 9.0)), twist=5, yaw=keys(t, [(0, 10), (0.9, 6), (2.0, 4), (3.0, 12), (6.6, 12), (7.1, 3), (8.3, 15)]) + 1.2 * hum(t, 5, 0.6), nod=keys(t, [(0, 3), (1.0, 14), (2.3, 15), (3.1, 2), (6.6, 2), (6.95, -7), (7.6, -5), (8.6, 4)]), roll=-3 * got + 1.0 * hum(t, 9, 0.5), eyes=(8, 2), laugh=0.45 * got * (1 - soft(t, 8.3, 9.2)),
                   hands={"L": (cup(1, H), reach_), "R": (wave, off)},
                   face=faces(smile(0.35 * soft(t, 0.2, 1.0) + 0.65 * got * (1 - 0.45 * soft(t, 8.4, 9.6)), 0.5), dict(MTH_A=0.30 * got * (1 - soft(t, 7.5, 8.2)), BRW_Surprised=0.35 * soft(t, 4.3, 4.8) * (1 - got), EYE_Close=blinks(t, 1.3, 3.9, 6.45, 8.8))))
        g2 = carried(p, "L")
        k = soft(t, 1.85, 2.20)
        q1, q2 = g1.to_quaternion(), g2.to_quaternion()
        M = at4(g1.to_translation().lerp(g2.to_translation(), k), q1.slerp(q2 if q1.dot(q2) >= 0 else -q2, k))
        his.at(f, M)
        fog[0].at(f, t, mine.root.location + Vector((0, -0.01, 0.07))); fog[1].at(f, t + 1, M.to_translation() + Vector((0, -0.01, 0.07)))


@shot("s28", 5, two((1.05, 0.016, 640, 320), 1640), **BOTH)
def s28(clips, spec):
    N, A = bring("nikhil"), bring("dressed")
    feet(N_AT); feet(A_AT)
    mine, his = Tea("nikhil"), Tea("aarav")
    cars = Traffic([("car1", "near", 4.0, 5.6), ("tempo", "far", -9.0, 5.2)], 4)
    for f, t in frames(spec):
        cars.at(f, t)
        big = keys(t, [(0, 0.55), (0.5, 1.0), (2.6, 0.95), (3.8, 0.50), (5, 0.35)])
        beat = 0.5 + 0.5 * math.sin(t * 2 * math.pi * 4.4)
        jump = Vector((0, 0, 0.010 * big * beat)) + Vector((0.012 * math.sin(t * 13), 0, 0)) * soft(t, 1.0, 1.4) * (1 - soft(t, 2.0, 2.5))
        p = person(N, clips, f, t, N_AT, N_LOOK, lean=keys(t, [(0, 2), (1.0, 14), (2.4, 11), (4.0, 3)]), twist=-4, yaw=-8 + 3 * hum(t, 3, 1.0), nod=keys(t, [(0, 2), (1.0, 11), (2.4, 8), (3.8, 1)]), roll=6, eyes=(-6, 2), seed=0.62, laugh=big, hands={"L": (cup(1, N_CUP + jump, 4 * math.sin(t * 11) * big), 1)},
                   face=dict(BRW_Surprised=0.55, BRW_Sorrow=0.40, EYE_Joy=mix(0.45, 1.0, soft(big, 0.45, 0.85)), MTH_Joy=0.60 * big, MTH_Fun=0.55))
        mine.at(f, carried(p, "L"))
        slap = soft(t, 1.3, 1.7) * (1 - soft(t, 3.2, 3.9))
        belly = (Vector((-0.045, -0.170, 1.085)), hand_turn((0.80, -0.35, -0.10), (-0.15, -0.97, 0.10), -1), Vector((-0.85, 0.15, -0.50)), {"curl": ((10, 14, 10),) * 4, "spread": 5, "thumb": (-14, 6), "oppose": 12})
        p = person(A, clips, f, t, A_AT, A_LOOK, lean=keys(t, [(0, -4), (0.9, -9), (1.7, 6), (2.8, 12), (4.2, 3)]), twist=4, yaw=8 + 3 * hum(t, 6, 0.9), nod=keys(t, [(0, -4), (0.9, -15), (1.7, 8), (2.8, 14), (4.2, 3)]), roll=-4, eyes=(6, 2), laugh=big, hands={"L": (cup(1, A_CUP + jump * 1.5 + Vector((0, -0.03, 0)) * slap, 7 * math.sin(t * 12 + 1) * big), 1), "R": (belly, slap)},
                   face=dict(BRW_Surprised=0.35, EYE_Joy=mix(0.45, 1.0, soft(big, 0.45, 0.85)), MTH_Joy=1.0 * big, MTH_A=0.15 * big * (1 - beat), MTH_Fun=0.2))
        his.at(f, carried(p, "L"), 0.86)


# ---------- 27: over the shoulder, both ways ----------
def over(him, yaw, page, F=1330): return Lens(him, F, yaw=yaw, pitch=-1.5, see=page, push=(1.0, 0.007, 640, 330))


@shot("s27", 4, over((1.08, 0.02, 1.60), 77, ((-0.43, 0.38, 1.50), 470, 330)), sun=(50, 30), blur=7, **DAY)
def s27(clips, spec):
    N, A = bring("nikhil"), bring("dressed")
    his = Tea("aarav")
    mine = Tea("nikhil")
    TALK = 0.75
    WORDS = [(0, "U"), (0.13, "O"), (0.30, "E"), (0.42, "A"), (0.55, "E"), (0.74, "A")]
    for f, t in frames(spec):
        m, v = mouth(VOICE["hr"]["open"], t - TALK, WORDS, 0.62)
        say = soft(t, 0.45, 0.8) * (1 - soft(t, 2.2, 2.9))
        p = person(N, clips, f, t, N_AT, N_LOOK, yaw=-18 + 2 * hum(t, 3, 0.6), nod=2 + 1.5 * hum(t, 5, 0.8), seed=0.62, hands={"L": (cup(1, N_CUP), 1)}, face={})
        mine.at(f, carried(p, "L"))
        ask = (Vector((-0.215, -0.300, 1.16 + 0.02 * say)), hand_turn((-0.15, -0.90, 0.35), (-0.55, 0.10, -0.80), -1), Vector((-0.65, 0.45, -0.70)), {"curl": ((8, 12, 8),) * 4, "spread": 6, "thumb": (-22, 5), "oppose": 8})
        p = person(A, clips, f, t, A_AT, A_LOOK, lean=4 * say, yaw=22 + 2 * hum(t, 8, 0.7), nod=mix(4, -2, say) + 3 * v, roll=-6 * say, eyes=(7, 1), hands={"L": (cup(1, A_CUP), 1), "R": (ask, say)},
                   face=faces(m, smile(0.35 + 0.35 * soft(t, 2.0, 2.6), 0.35), dict(BRW_Surprised=0.55 * say, EYE_Close=blinks(t, 0.3, 2.3))))
        his.at(f, carried(p, "L"), 0.92)


@shot("s27b", 5, over((-1.10, 0.02, 1.60), -76, ((0.43, 0.40, 1.52), 800, 330)), sun=(50, -96), blur=7, **DAY)
def s27b(clips, spec):
    N, A, S = bring("nikhil"), bring("dressed"), bring("seller")
    still_life(S, clips, (1.84, 1.86), -8, nod=20, lean=6)
    his, mine = Tea("aarav"), Tea("nikhil")
    TALK = 0.85
    WORDS = [(0, "O"), (0.20, "O"), (0.50, "A"), (0.70, "A"), (0.83, "A"), (0.95, "I"), (1.08, "A"), (1.20, "I"), (1.35, "I"), (1.52, "I")]
    for f, t in frames(spec):
        m, v = mouth(VOICE["dono"]["open"], t - TALK, WORDS, 0.60)
        p = person(A, clips, f, t, A_AT, A_LOOK, yaw=20 + 2 * hum(t, 3, 0.6), nod=2 + 1.5 * hum(t, 5, 0.8) - 5 * soft(t, 2.9, 3.4), laugh=0.5 * soft(t, 3.0, 3.4), hands={"L": (cup(1, A_CUP), 1)}, face={})
        his.at(f, carried(p, "L"), 0.92)
        shrug = soft(t, 1.25, 1.6) * (1 - soft(t, 2.6, 3.2))
        grin = soft(t, 2.75, 3.4)
        open_ = (Vector((-0.225, -0.280, 1.13)), hand_turn((-0.30, -0.92, 0.15), (-0.30, 0.10, -0.94), -1), Vector((-0.60, 0.50, -0.75)), {"curl": ((8, 12, 8),) * 4, "spread": 6, "thumb": (-22, 5), "oppose": 8})
        p = person(N, clips, f, t, N_AT, N_LOOK, yaw=-22 + 2 * hum(t, 6, 0.7), nod=3 + 2.5 * v - 3 * shrug, roll=5 * shrug, shoulders=7 * shrug, eyes=(-7, 1), seed=0.62, laugh=0.35 * soft(t, 3.3, 3.8), hands={"L": (cup(1, N_CUP), 1), "R": (open_, shrug)},
                   face=faces(m, smile(0.10 + 0.9 * grin, 0.6), dict(BRW_Surprised=0.50 * soft(t, 0.5, 0.9) * (1 - grin), EYE_Close=blinks(t, 0.45, 2.7))))
        mine.at(f, carried(p, "L"))


# ---------- 29, 30b, 33: Nikhil ----------
def on_nikhil(F, push, page=(640, 335), z=1.46): return Lens((-0.52, -1.10, 1.47), F, see=((*N_AT, z), *page), push=push)


@shot("s29", 9, on_nikhil(1330, (1.0, 0.012, 640, 320)), sun=(50, -62), blur=8, **DAY)
def s29(clips, spec):
    N = bring("nikhil")
    mine, fog = Tea("nikhil"), Steam(spec["lens"].turn, 4, 0.022, 0.13, 0.30, 0.5)
    cars = Traffic([("car2", "far", -7.0, 5.5), ("auto", "near", 14.0, 5.0), ("scooter", "near", 31, 5.6)], 10)
    TALK = 2.0
    WORDS = [(0, "A"), (0.22, "E"), (0.75, "O"), (1.00, "I"), (1.20, "A"), (1.42, "E"), (1.62, "A"), (1.85, "I"), (2.05, "O"), (2.28, "E"), (2.50, "A"), (2.72, "U"), (2.92, "O"), (3.12, "A"), (3.35, "A")]
    for f, t in frames(spec):
        cars.at(f, t)
        m, v = mouth(VOICE["project"]["open"], t - TALK, WORDS, 0.55)
        up = keys(t, [(0, 0), (2.9, 0), (3.4, 0.55), (3.9, 0.15), (4.6, 0.2), (5.15, 1)])      # he speaks into the glass, then looks up
        proud = soft(t, 4.7, 5.9)
        turn = 9 * math.sin(t * 1.9) * (1 - soft(t, 1.5, 2.4))                                # he turns the glass a little
        p = person(N, clips, f, t, N_AT, N_LOOK, lean=mix(5, 0, proud), chest=-2.5 * proud, yaw=mix(14, -2, up) + 1.5 * hum(t, 3, 0.6), nod=mix(25, 1, up) + 2 * v + 3 * soft(t, 7.3, 7.7) * (1 - soft(t, 7.9, 8.4)), roll=mix(4, -2, up) + 1.0 * hum(t, 7, 0.5), eyes=(mix(0, -9, up), mix(9, 2, up)), seed=0.62,
                   hands={"L": (cup(1, N_CUP + Vector((-0.03, 0.01, 0.03 + 0.005 * math.sin(t * 1.9)))), 1)},
                   face=faces(m, smile(0.25 * soft(t, 0.8, 1.8) + 0.60 * proud, 0.35), dict(BRW_Surprised=0.30 * soft(t, 4.9, 5.4), BRW_Sorrow=0.55 * (1 - up), EYE_Close=max(blinks(t, 1.1, 3.1, 5.0, 7.0, 9.1), 0.18 * (1 - up)))))
        mine.at(f, carried(p, "L") @ at4((0, 0, 0), rz(turn)), 0.80)
        fog.at(f, t, mine.root.location + Vector((0, -0.01, 0.07)), 0.8)


@shot("s30b", 6, on_nikhil(1480, (1.0, 0.010, 640, 315), (640, 345), 1.47), sun=(50, -62), blur=9, **DAY)
def s30b(clips, spec):
    N = bring("nikhil")
    mine = Tea("nikhil")
    cars = Traffic([("car1", "near", 6.0, 5.0), ("tempo", "far", -15.0, 5.0)], 10)
    for f, t in frames(spec):
        cars.at(f, t)
        fade = keys(t, [(0, 1.0), (2.6, 0.95), (4.6, 0.30), (6, 0.15)], ease)                  # the smile stays a little too long
        down = soft(t, 3.9, 4.7)
        nods = 4 * math.sin((t - 0.5) * 5.2) * math.exp(-max(0, t - 0.5) * 1.3) * (t > 0.5)
        p = person(N, clips, f, t, N_AT, N_LOOK, yaw=mix(-2, 10, down) + 1.0 * hum(t, 3, 0.5), nod=2 + nods + 17 * down, roll=-2 + 4 * down, eyes=(mix(-9, 0, down), mix(2, 7, down)), seed=0.62, hands={"L": (cup(1, N_CUP), 1)},
                   face=faces(dict(BRW_Surprised=0.28 * fade, BRW_Sorrow=0.35 * (1 - fade), EYE_Joy=0.30 * soft(1.2 - t, 0, 1.2), MTH_Fun=0.55 * fade, MTH_Joy=0.28 * fade, EYE_Close=max(blinks(t, 0.9, (2.9, 0.06), 4.0), 0.20 * down))))
        mine.at(f, carried(p, "L"), 0.62)


@shot("s33", 6, on_nikhil(2080, (1.0, 0.012, 640, 320), (640, 345), 1.50), sun=(50, -62), blur=12, **DAY)
def s33(clips, spec):
    N = bring("nikhil")
    cars = Traffic([("auto", "near", 7.5, 4.6), ("car1", "far", -14, 5.0)], 18)
    for f, t in frames(spec):
        cars.at(f, t)
        s_ = keys(t, [(0, 0.10), (0.9, 0.80), (3.2, 0.72), (6, 0.42)])
        person(N, clips, f, t, N_AT, N_LOOK, yaw=-3 + 0.8 * hum(t, 3, 0.5), nod=mix(2, 5, soft(t, 2.6, 4.0)) + 2.0 * soft(t, 0.5, 0.8) * (1 - soft(t, 0.9, 1.3)), roll=-2 + 0.8 * hum(t, 7, 0.4), eyes=(-8, 2), breath=0.8, chest=1.5 * soft(t, 3.6, 4.8), shoulders=-2.5 * soft(t, 3.6, 4.8), seed=0.62,
               face=dict(MTH_Fun=0.75 * s_, MTH_Joy=0.10 * s_, BRW_Sorrow=0.20 + 0.35 * soft(t, 1.5, 4.0), EYE_Sorrow=0.22, EYE_Close=max(blinks(t, 0.35), min(soft(t, 2.75, 3.10), 1 - soft(t, 3.45, 3.95)), 0.06)))


# ---------- 30, 32b: Aarav ----------
def on_aarav(F, push, page=(640, 335), z=1.46): return Lens((0.56, -1.16, 1.47), F, see=((*A_AT, z), *page), push=push)


@shot("s30", 8, on_aarav(1180, (1.0, 0.010, 600, 320), (520, 340)), sun=(50, 20), blur=7, **DAY)
def s30(clips, spec):
    A, N = bring("dressed"), bring("nikhil")
    his, mine = Tea("aarav"), Tea("nikhil")
    cars = Traffic([("bus", "far", -5.0, 4.6), ("scooter", "near", 12, 5.6)], 10)
    T1, T2 = 0.55, 4.70
    W1 = [(0, "A"), (0.20, "A"), (0.38, "A"), (0.52, "E"), (0.95, "U"), (1.15, "A"), (1.35, "A"), (1.55, "O"), (1.85, "A"), (1.98, "I")]
    W2 = [(0, "A"), (0.18, "O"), (0.34, "E"), (0.50, "I"), (0.70, "E"), (0.86, "U"), (1.05, "O"), (1.22, "A"), (1.40, "I"), (1.55, "A"), (1.70, "A"), (1.85, "I"), (2.15, "A"), (2.35, "I"), (2.50, "I"), (2.65, "A"), (2.80, "A"), (2.95, "E"), (3.10, "A"), (3.30, "I")]
    AP, NP = (-0.33, 0.40), (0.31, 0.42)                                                     # a little closer than elsewhere, so that the arm reaches
    arm = film.local(AP, A_LOOK, film.outside(NP, N_LOOK, (0.205, -0.045, 1.27)))              # Nikhil's near upper arm
    for f, t in frames(spec):
        cars.at(f, t)
        a, v1 = mouth(VOICE["mubarak"]["open"], t - T1, W1, 0.62)
        b, v2 = mouth(VOICE["interview"]["open"], t - T2, W2, 0.52)
        m = a if t < 3.5 else b
        joy = soft(t, 0.05, 0.4) * (1 - soft(t, 3.1, 4.3))
        hit = math.exp(-((t - 0.62) / 0.10) ** 2)
        touch = keys(t, [(0.10, 0), (0.60, 1), (1.9, 1), (2.7, 0)], ease)
        own = soft(t, 3.9, 4.8)                                                                # then it is about himself
        jolt = math.exp(-max(0, t - 0.62) * 5) * (t > 0.62)
        p = person(N, clips, f, t, NP, N_LOOK, twist=-4 * jolt, yaw=-16 + 1.5 * hum(t, 3, 0.6), nod=2 + 4 * jolt, seed=0.62, hands={"L": (cup(1, N_CUP), 1)}, face=smile(0.9, 0.4))
        mine.at(f, carried(p, "L"), 0.70)
        slap = (arm + Vector((-0.060, 0.085, 0.020)), hand_turn((0.55, -0.80, 0.10), (-0.72, -0.45, 0.30), -1), Vector((-0.75, 0.30, -0.55)), {"curl": ((10, 15, 10),) * 4, "spread": 4, "thumb": (-16, 6), "oppose": 14})
        neck = (Vector((-0.130, 0.020, 1.475)), hand_turn((0.72, 0.62, 0.25), (-0.45, 0.75, 0.42), -1), Vector((-0.90, 0.20, -0.50)), {"curl": ((14, 18, 12),) * 4, "spread": 3, "thumb": (-10, 6), "oppose": 24})
        rub = soft(t, 4.3, 5.0) * (1 - soft(t, 6.9, 7.7))
        side_ = (Vector((-0.260, -0.420, 1.300)), hand_turn((-0.05, -0.75, 0.66), (-0.90, 0.20, 0.30), -1), Vector((-0.50, 0.50, -0.80)), {"curl": ((14, 18, 12),) * 4, "spread": 3, "thumb": (-10, 6), "oppose": 20})
        arc = lambda P_, W_, k=rub: between(between(hanging(P_, "R", t), side_, k), between(side_, neck, k), k)      # up and down in a bow in front of the body
        R = (arc, 1) if t > 3.5 else (slap, touch)
        p = person(A, clips, f, t, AP, A_LOOK, lean=8 * touch, twist=14 * touch - 3 * own, yaw=keys(t, [(0, 16), (2.8, 14), (4.2, -4), (5.4, -20), (6.4, -8), (7.2, 8), (8, 2)]) - 6 * touch + 1.2 * hum(t, 5, 0.7), nod=mix(0, 9, own) + 2.5 * (v1 + v2) - 4 * hit, roll=-4 * joy + 5 * own, eyes=(mix(8, -2, own), 1 + 3 * own), laugh=0.25 * joy, shoulders=-3 * own,
                   hands={"L": (cup(1, A_CUP), 1), "R": R},
                   face=faces(m, smile(0.95 * joy, 0.22), dict(BRW_Sorrow=0.90 * own, BRW_Surprised=0.25 * joy + 0.12 * own, MTH_Sorrow=0.12 * own, EYE_Close=blinks(t, 0.2, 2.6, 4.3, 6.1, 7.6))))
        his.at(f, carried(p, "L"), 0.60)


@shot("s32", 5, on_nikhil(1900, (1.0, 0.010, 640, 320), (640, 345), 1.50), sun=(50, -62), blur=12, **DAY)
def s32(clips, spec):
    N = bring("nikhil")
    cars = Traffic([("car2", "near", 6.5, 4.6), ("auto", "far", -12, 5.0)], 18)
    TALK = 2.35
    WORDS = [(0, "A"), (0.18, "A"), (0.38, "A"), (0.55, "A"), (0.75, "A"), (0.98, "E")]
    for f, t in frames(spec):
        cars.at(f, t)
        m, v = mouth(VOICE["pakka"]["open"], t - TALK, WORDS, 0.58)
        ask = soft(t, 2.1, 2.5)
        person(N, clips, f, t, N_AT, N_LOOK, yaw=-3 + 0.8 * hum(t, 3, 0.5), nod=mix(4, 7, ask) + 2 * v - 3 * soft(t, 3.6, 4.0), roll=mix(0, -5, ask) + 0.8 * hum(t, 7, 0.4), eyes=(-8, 1 + 3 * soft(t, 0.6, 0.9) * (1 - soft(t, 1.5, 1.9))), lean=3 * ask, breath=0.8, seed=0.62,
               face=faces(m, dict(BRW_Surprised=0.25 * ask, BRW_Sorrow=0.25 + 0.15 * ask, EYE_Sorrow=0.12, MTH_Fun=0.10, EYE_Close=blinks(t, 0.7, 1.95, 4.1))))


@shot("s32b", 5, on_aarav(1900, (1.0, 0.010, 640, 320), (640, 345), 1.48), sun=(50, 20), blur=12, **DAY)
def s32b(clips, spec):
    A = bring("dressed")
    cars = Traffic([("auto", "far", -9.5, 5.0), ("car1", "near", 9, 5.0)], 18)
    TALK = 2.05
    WORDS = [(0, "A"), (0.18, "A"), (0.40, "E")]
    for f, t in frames(spec):
        cars.at(f, t)
        m, v = mouth(VOICE["kasam"]["open"], t - TALK, WORDS, 0.62)
        up = ease(t, 0.85, 1.35) * (1 - ease(t, 3.9, 4.5))                                       # his eyes leave the phone, and go back to it
        person(A, clips, f, t, A_AT, A_LOOK, yaw=mix(-10, 5, up) + 0.8 * hum(t, 5, 0.6), nod=mix(25, 1, up) + 3 * v, roll=mix(2, -3, up) + 0.8 * hum(t, 8, 0.4), eyes=(mix(0, 8, up), mix(7, 1, up)),
               face=faces(m, smile(0.55 * soft(t, 1.3, 1.9) * (1 - 0.6 * soft(t, 3.8, 4.5)), 0.30), dict(BRW_Surprised=0.45 * soft(t, 1.1, 1.5) * (1 - soft(t, 3.2, 3.9)), EYE_Close=max(blinks(t, 1.0, 2.95, 4.15), 0.16 * (1 - up)))))


@shot("s31", 10, two((1.02, 0.007, 640, 330), 1600), **BOTH)
def s31(clips, spec):
    N, A, P = bring("nikhil"), bring("dressed"), Phone()
    feet(N_AT); feet(A_AT)
    mine, his = Tea("nikhil"), Tea("aarav")
    page = P.sheet("feed", "feed", 680, 1420)
    hold, K = phone_hold(A, clips)
    cars = Traffic([("tempo", "near", 7.0, 4.6), ("car1", "far", -12, 5.4), ("scooter", "far", -30, 5.6)], 4)
    T1, T2 = 1.75, 5.05
    W1 = [(0, "A"), (0.22, "O"), (0.42, "A"), (0.58, "I"), (0.75, "I"), (1.10, "I"), (1.28, "O"), (1.45, "A"), (1.65, "A"), (1.85, "E")]
    W2 = [(0, "A"), (0.15, "A"), (0.28, "I"), (0.42, "A"), (0.58, "A")]
    for f, t in frames(spec):
        cars.at(f, t)
        m, v = mouth(VOICE["properly"]["open"], t - T1, W1, 0.58)
        n, u = mouth(VOICE["haan"]["open"], t - T2, W2, 0.60)
        face_ = ease(t, 0.4, 1.5)                                                               # Nikhil turns to him with his whole body
        p = person(N, clips, f, t, N_AT, N_LOOK, twist=-16 * face_, lean=5 * face_, yaw=-6 * face_ + 1.2 * hum(t, 3, 0.6), nod=mix(9, 2, face_) + 2 * v + keys(t, [(6.4, 0), (7.4, 6), (10, 9)]), roll=-2 * face_, eyes=(-7, 1 + 3 * soft(t, 6.6, 7.4)), seed=0.62, shoulders=-2 * soft(t, 6.4, 7.8),
                   hands={"L": (cup(1, N_CUP + Vector((0, 0, -0.03 * soft(t, 6.4, 7.8)))), 1), "R": ((Vector((-0.215, -0.275, 1.12)), hand_turn((-0.05, -0.95, 0.20), (-0.80, 0.05, 0.50), -1), Vector((-0.60, 0.50, -0.75)), {"curl": ((16, 22, 14),) * 4, "spread": 4, "thumb": (-18, 6), "oppose": 10}), soft(t, 1.5, 2.0) * (1 - soft(t, 4.2, 5.0)))},
                   face=faces(m, dict(BRW_Surprised=0.22 * face_ * (1 - soft(t, 5.8, 6.6)), BRW_Sorrow=0.12 + 0.30 * soft(t, 5.9, 7.2), MTH_Fun=0.15 * (1 - soft(t, 5.9, 7)), EYE_Close=blinks(t, 0.6, 3.0, 4.6, 7.0, 9.0))))
        mine.at(f, carried(p, "L"), 0.45)
        look_up = soft(t, 4.75, 5.10) * (1 - soft(t, 5.45, 5.95))                               # only for a moment
        scroll = Vector((0, 0.004 * math.sin(t * 5.3), 0.004 * max(0, math.sin(t * 5.3))))
        p = person(A, clips, f, t, A_AT, A_LOOK, twist=-9, yaw=mix(-4, 15, look_up) + 1.0 * hum(t, 5, 0.6), nod=mix(25, 6, look_up) + 2 * u, roll=2, eyes=(mix(0, 8, look_up), mix(7, 1, look_up)), lean=4,
                   hands={"R": ((hold[0] + scroll, *hold[1:]), 1), "L": (cup(1, A_CUP + Vector((0.055, 0.03, -0.045))), 1)},
                   face=faces(n, smile(0.30 * look_up + 0.15, 0.2), dict(BRW_Surprised=0.30 * look_up, EYE_Close=max(blinks(t, 1.4, 3.9, 5.5, 8.3), 0.18 * (1 - look_up)))))
        his.at(f, carried(p, "L"), 0.40)
        P.at(f, phone_in(p, hold, K))
        page.at(f, 0, 0)


# ---------- 34: who pays ----------
@shot("s34", 9, Lens((0.62, -3.00, 1.50), 1090, see=((0.62, 0.50, 1.25), 640, 385), push=(1.0, 0.007, 700, 340)), sun=(48, -34), blur=2, **DAY)
def s34(clips, spec):
    N, A, S = bring("nikhil"), bring("dressed"), bring("seller")
    feet(N_AT); feet(A_AT)
    steam, cars = Steam(spec["lens"].turn, 6, 0.10, 0.60, 0.30), Traffic([("auto", "near", 9.0, 5.0), ("car2", "far", -9.0, 5.6), ("bus", "far", -34, 5.4), ("car1", "near", 30, 5.8)], 4)
    TALK = 0.75
    WORDS = [(0, "A"), (0.15, "I"), (0.30, "A"), (0.52, "O"), (0.75, "A"), (0.92, "I")]
    def pocket(side, t, t0):
        """Pats the pocket three times."""
        m = 1 if side == "L" else -1
        u = t - t0
        off = 0.045 * abs(math.cos(u * 2 * math.pi * 1.55)) if 0 < u < 1.3 else 0.03
        return Vector((m * (0.185 + off), -0.075 - off * 0.4, 0.925)), hand_turn((-m * 0.08, -0.16, -0.98), (m * 0.90, -0.42, 0.0), m), Vector((m * 0.60, 0.75, -0.10)), {"curl": ((6, 9, 6),) * 4, "spread": 3, "thumb": (-10, 5), "oppose": 10}
    for f, t in frames(spec):
        cars.at(f, t); steam.at(f, t, (1.86, 1.10, TOP + 0.28))
        m, v = mouth(VOICE["chai"]["open"], t - TALK, WORDS, 0.75)
        call = soft(t, 0.10, 0.72) * (1 - soft(t, 2.3, 3.0))
        out = (Vector((-0.165, -0.345, 1.34)), hand_turn((-0.20, -0.93, 0.28), (-0.10, 0.30, -0.95), -1), Vector((-0.70, 0.40, -0.60)), {"curl": ((8, 12, 8),) * 4, "spread": 6, "thumb": (-22, 5), "oppose": 8})
        rest = stir(S, t)
        keeper(S, clips, f, t, look=-22, lean=6 + 4 * call, yaw=mix(0, -20, call) + 3 * hum(t, 8, 0.5), nod=mix(18, -3, call) + 3 * v, hands={"L": rest["L"], "R": (out, call) if call > 0 else (rest["R"][0], soft(t, 3.1, 3.9))}, face=faces(m, dict(BRW_Surprised=0.5 * call, EYE_Close=blinks(t, 0.5, 2.6, 5.5, 7.9))))
        hear = soft(t, 1.5, 2.0)
        one, other = soft(t, 2.1, 2.6) * (1 - soft(t, 3.9, 4.4)), soft(t, 4.0, 4.5) * (1 - soft(t, 5.9, 6.5))
        sheep = soft(t, 5.6, 6.2)
        up = (Vector((-0.240, -0.255, 1.17)), hand_turn((-0.35, -0.80, 0.45), (-0.25, 0.35, -0.90), -1), Vector((-0.60, 0.50, -0.75)), {"curl": ((8, 12, 8),) * 4, "spread": 7, "thumb": (-22, 5), "oppose": 8})
        person(A, clips, f, t, A_AT, A_LOOK, yaw=keys(t, [(0, 8), (1.4, 8), (1.9, 34), (2.4, -8), (3.9, -4), (4.4, 14), (5.5, 12), (6.1, 10)]) + 1.0 * hum(t, 5, 0.6), nod=keys(t, [(0, 4), (2.1, 2), (2.6, 22), (3.8, 20), (4.4, 24), (5.5, 20), (6.1, 1), (9, 3)]), roll=6 * sheep * (1 - soft(t, 8, 9)), eyes=(7 * sheep, 2), shoulders=8 * sheep * (1 - soft(t, 7.6, 8.5)), twist=-6 * one + 8 * other,
               hands={"R": (pocket("R", t, 2.45), one) if t < 4.9 else (up, sheep * (1 - soft(t, 8.0, 8.8))), "L": (pocket("L", t, 4.35), other)},
               face=faces(smile(0.75 * sheep, 0.35), dict(BRW_Sorrow=0.30 * sheep, BRW_Surprised=0.35 * soft(t, 2.9, 3.4) * (1 - soft(t, 5.3, 6)), EYE_Close=blinks(t, 1.5, 3.9, 6.0, 8.2))))
        know = soft(t, 4.6, 5.3)                                                                # Nikhil knows this already
        dig = soft(t, 6.1, 6.9)
        purse = (Vector((-0.175, -0.180 + 0.010 * math.sin(t * 7), 1.055)), hand_turn((-0.10, -0.50, -0.86), (-0.75, -0.55, 0.35), -1), Vector((-0.70, 0.60, -0.40)), {"curl": ((24, 30, 18),) * 4, "spread": 2, "thumb": (0, 10), "oppose": 30})
        person(N, clips, f, t, N_AT, N_LOOK, yaw=keys(t, [(0, 0), (1.3, 0), (1.8, 58), (2.6, 50), (3.2, -4), (6.0, -6), (6.8, -20), (9, -16)]) + 1.0 * hum(t, 3, 0.5), nod=keys(t, [(0, 4), (2.6, 2), (3.4, 9), (5.8, 4), (6.8, 25), (9, 27)]), roll=3 * know, eyes=(-5 * know, 2), seed=0.62, twist=10 * hear * (1 - soft(t, 2.7, 3.4)),
               hands={"R": (purse, dig)}, face=faces(smile(0.22 * know * (1 - dig), 0.1), dict(BRW_Surprised=0.20 * know * (1 - dig), BRW_Sorrow=0.18, EYE_Close=blinks(t, 1.7, 4.4, 6.6, 8.6))))


# ---------- 35: the money ----------
@shot("s35", 6, Lens((1.20, -0.10, 1.50), 1500, pitch=-31, see=((1.20, 0.80, TOP), 620, 395), push=(1.0, 0.012, 620, 400)), sun=(44, -28), blur=3, **DAY)
def s35(clips, spec):
    from props import mat
    N = bring("nikhil")
    PLATE = Vector((1.245, 0.795, TOP))
    shade(PLATE.x, PLATE.y, 0.115, 0.098, 0.60, TOP + 0.0012)
    tin = mat("plate tin", "#a9afae", shade=(0.60, 0.64, 0.70), shine=0.08)
    plate = lathe("plate", [(0.0, 0.003), (0.066, 0.003), (0.082, 0.010), (0.092, 0.013), (0.093, 0.0115), (0.083, 0.008), (0.067, 0.0008), (0.0, 0.0008)], tin, 48, 0.0009)
    plate.location = PLATE
    rim, gold = mat("coin rim", "#c9a24a", shade=(0.62, 0.56, 0.60)), mat("coin", "#c3c6c2", shade=(0.64, 0.66, 0.72))
    def coin(i):
        from props import empty, child
        r = empty(f"coin {i}")
        child(lathe("coin edge", [(0.0, 0.0), (0.0135, 0.0), (0.0135, 0.0019), (0.0092, 0.0021)], rim, 32, 0.0005), r)
        child(lathe("coin heart", [(0.0092, 0.0021), (0.0, 0.0021)], gold, 32, 0.0), r)
        return r
    coins, LET = [coin(0), coin(1)], (2.15, 2.62)
    lie = (PLATE + Vector((-0.016, 0.012, 0.0032)), PLATE + Vector((0.020, -0.012, 0.0032)))
    AT, LOOK = (0.86, 0.24), 158                                                                # he has stepped to the counter
    steam = Steam(spec["lens"].turn, 5, 0.06, 0.40, 0.20)
    for f, t in frames(spec):
        steam.at(f, t, (1.86, 1.10, TOP + 0.24))
        come, gone = ease(t, 0.35, 1.75), ease(t, 3.15, 4.35)
        aim = PLATE + Vector((-0.016, 0.012, 0.0)).lerp(Vector((0.020, -0.012, 0.0)), soft(t, 2.2, 2.55))
        tip = Vector((0.66, 0.34, 1.10)).lerp(aim + Vector((0, 0, 0.055 + 0.006 * math.sin(t * 3))), come).lerp(Vector((0.60, 0.30, 1.06)), gone)
        d = Vector((0.66, 0.52, -0.54)).normalized()
        back = Vector((-0.28, 0.20, 0.94))
        R = rz(-LOOK)
        turn = hand_turn(R @ d, R @ back, -1)
        wrist = film.local(AT, LOOK, tip) - (R @ d) * 0.125 + (R @ back.normalized()) * 0.040
        loose = soft(t, LET[1] - 0.06, LET[1] + 0.12)
        g = {"curl": (tuple(mix(a, b, loose) for a, b in zip((36, 44, 26), (20, 28, 16))), tuple(mix(a, b, loose) for a, b in zip((40, 46, 26), (26, 32, 18))), (52, 56, 34), (58, 60, 36)), "spread": 1, "thumb": (4, mix(17, 9, loose)), "oppose": 58}
        for again in range(3):                                                                   # until the fingertips are where they should be
            p = person(N, clips, f, t, AT, LOOK, lean=16 * come * (1 - gone), nod=20, seed=0.62, hands={"R": ((wrist, turn, Vector((-0.75, 0.40, -0.45)), g), 1)}, face={})
            pinch_ = p.world("R_Index3_end").lerp(p.world("R_Thumb3_end"), 0.5)
            wrist += R @ (tip - pinch_) * 0.9
        if f % 24 == 0: print(f"RESULT coin hand {t:.1f} s misses by {(tip - pinch_).length * 1000:.0f} mm", flush=True)
        for i, (o, at_, end) in enumerate(zip(coins, LET, lie)):
            u = t - at_
            start = getattr(o, "zz", None)
            if u <= 0:
                q = at4(pinch_ + Vector((0.003 * i, 0, -0.004 - 0.004 * i)), rz(40) @ rx(72))
                o["from"] = list(q.to_translation())
            else:
                a = Vector(o["from"])
                T = math.sqrt(2 * max(a.z - end.z, 0.01) / 9.81) * 1.25
                k = clamp(u / T)
                w = u - T                                                                       # then it dances on its edge and lies still
                wob = 20 * math.exp(-w * 6.0) * (w > 0) if k >= 1 else 0
                hop = 0.011 * math.sin(math.pi * clamp(w / 0.11)) * (0 < w < 0.11)
                pos = Vector((mix(a.x, end.x, k), mix(a.y, end.y, k), a.z - (a.z - end.z) * k * k + hop + 0.0135 * math.sin(rad(wob))))
                spin = w * 900 / (1 + 2 * max(w, 0)) if w > 0 else 0
                q = at4(pos, rz(spin) @ rx(wob) @ rz(-spin) if k >= 1 else rz(40) @ rx(mix(72, 20, k)))
            o.location, o.rotation_quaternion = q.to_translation(), q.to_quaternion()
            o.keyframe_insert("location", frame=f); o.keyframe_insert("rotation_quaternion", frame=f)


# ---------- 36: one goes, one stays ----------
@shot("s36", 7, Lens((0.18, -3.08, 1.40), 700, vx=640, vy=318, push=(1.0, 0.006, 560, 330)), sun=(48, -34), blur=0, **DAY)
def s36(clips, spec):
    table_out()
    N, A, S, P = bring("nikhil"), bring("dressed"), bring("seller"), Phone()
    feet(N_AT)
    done = [Tea("one"), Tea("two")]
    page = P.sheet("feed", "feed", 680, 1420)
    spots = ((TABLE_AT[0] - 0.085, TABLE_AT[1] - 0.02), (TABLE_AT[0] + 0.045, TABLE_AT[1] + 0.05))
    for x, y in spots: shade(x, y, 0.040, 0.034, 0.60, 1.0172)
    cars = Traffic([("auto", "near", 6.5, 5.0), ("bus", "far", -13.0, 5.0), ("car1", "near", 19, 6.2), ("scooter", "near", 33, 6.4), ("car2", "far", -27, 6.0)])
    steam, last, more, stick_ = Steam(spec["lens"].turn, 6, 0.10, 0.60, 0.30), Steam(spec["lens"].turn, 4, 0.020, 0.12, 0.22, 0.45), crowd(clips), spoon()
    hold, K = phone_hold(A, clips, at=(-0.075, -0.330, 1.16), tip=40)
    W = Walk(A, clips, Path((-0.55, 0.10), (-0.05, -0.55), (1.0, -0.62), (7.5, -0.30)), 1.20, 0.66)
    W.shadow = shade(-0.3, 0, 0.27, 0.23, 0.60)
    def him(D, f, t, still, xy, a, hip):
        D["C_Neck"], D["C_Head"] = rx(18), rz(-4) @ rx(28 + 1.2 * hum(t, 4, 0.9))
        for e in "LR": D[f"J_Adj_{e}_FaceEye"] = D["C_Head"] @ rx(6)
        A.arm_to(D, hip, "R", hold[0] + Vector((0, 0, hip.z * 0.7)), hold[1], hold[2], 1.0, 0)
        grip(A, D, "R", hold[3])
        P.at(f, phone_in(Pose(*A.heads(D, hip), xy, a), hold, K))
        page.at(f, 0, 0)
        return dict(EYE_Close=max(0.2, blinks(t, 1.3)), MTH_Fun=0.1)
    W.go(spec, him)
    for f, t in frames(spec):
        cars.at(f, t); more(f, t)
        steam.at(f, t, (1.86, 1.10, TOP + 0.28))
        last.at(f, t, (*spots[0], 1.07), 1 - soft(t, 3.0, 6.0))
        for g, (x, y) in zip(done, spots): g.at(f, at4((x, y, 1.0165)), 0.03)
        yaw, _ = toward(N_AT, N_LOOK, (*W.path.at(min(W.way(t), 0)), 1.5))
        yaw = clamp(yaw, -20, 118)
        sink = soft(t, 4.0, 5.6)
        strap = (Vector((-0.020, -0.185, 1.235)), hand_turn((0.62, -0.20, 0.75), (-0.35, -0.90, 0.10), -1), Vector((-0.75, 0.20, -0.60)), {"curl": ((52, 60, 36),) * 4, "spread": 0, "thumb": (8, 14), "oppose": 50})
        person(N, clips, f, t, N_AT, N_LOOK, twist=clamp(yaw * 0.30, 0, 34), yaw=clamp(yaw * 0.62, -10, 66), nod=3 + 7 * sink, eyes=(clamp(yaw * 0.08, 0, 9), 1), shoulders=-3 * sink, seed=0.62, hands={"R": (strap, 1)}, face=dict(BRW_Sorrow=0.35 + 0.2 * sink, EYE_Close=max(blinks(t, 1.5, 4.3, 6.1), 0.08)))
        stick_(f, keeper(S, clips, f, t, nod=20 + 3 * hum(t, 3, 0.6), yaw=-6 + 6 * hum(t, 8, 0.4), lean=7, hands=stir(S, t + 2), face=dict(EYE_Close=max(0.15, blinks(t, 2.0, 5.1)))))
