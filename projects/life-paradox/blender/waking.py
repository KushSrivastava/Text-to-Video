# 1:40 to 2:00, Aarav's room: the alarm, the hand, the second alarm, 8:42. Read in by shots.py; the set is flat.blend.
import math
import bpy, bmesh
import numpy as np
from mathutils import Matrix, Quaternion, Vector, noise
from act import *
import film
from film import Lens, grip, hand_turn, bring, shade
from shots import shot, frames

HIP = Vector((0, 1.16, 0.575))            # where his hips are in the bed
TOP = 0.50                                # the bedside table
PHONE = Matrix.Translation((-0.800, 1.617, TOP + 0.042)) @ (rz(-5) @ rx(28)).to_matrix().to_4x4()
RING = 1.15                               # one ring of the alarm, in seconds; the sound uses the same


# ---------- light: a soft key everywhere, and the morning sun as a third, warm tone ----------
def sunbeam(edge=None):
    """The sun from the window. edge(t): how far right (x) its patch reaches on the table; without it, it falls everywhere."""
    d = bpy.data.lights.new("sunbeam", "SUN")
    d.energy, d.angle = 9.0, 0.012
    o = film.add_object("sunbeam", d)
    o.rotation_euler = (rad(60), 0, rad(-66))              # as the morning sun of the room
    warm()
    if not edge: return lambda f, t: None
    from props import mesh, mat
    X, up, along = -1.60, 0.632, 0.445                       # rise and way in y for every metre in x
    y0, y1, bar = 1.36 - along * 0.75, 1.93 - along * 0.75, 0.020
    ym, low = (y0 + y1) / 2 + 0.03, -0.62
    v, q = [], []
    def pane(a, b, c, d_):                                   # y from, y to, z from, z to; the upper edge of the window is z = 0
        n = len(v)
        v.extend([(0, a, c), (0, b, c), (0, b, d_), (0, a, d_)]); q.append((n, n + 1, n + 2, n + 3))
    pane(-4, y0, -4, 4); pane(y1, 6, -4, 4); pane(y0, y1, 0, 4); pane(y0, y1, -4, low); pane(ym - bar, ym + bar, low, 0); pane(y0, y1, -0.33, -0.33 + bar * 1.6)
    wall = mesh("window shade", v, q, [mat("window shade", "#808080")], line=0)
    def at(f, t):
        wall.location = (X, 0, TOP + up * (edge(t) - X))
        wall.keyframe_insert("location", frame=f)
    return at


def warm():
    """Cartoon paint gets a third tone where the sun itself falls on it."""
    for m in {m for o in film.CAST.objects if o.type == "MESH" for m in o.data.materials if m and m.use_nodes}:
        if m.name.startswith("ink"): m.use_backface_culling_shadow = True      # the drawn line must not throw a shadow on its own thing
        t = m.node_tree
        s2r, em = next((n for n in t.nodes if n.type == "SHADERTORGB"), None), next((n for n in t.nodes if n.type == "EMISSION"), None)
        if not s2r or not em or t.nodes.get("sunlit") or not em.inputs[0].links: continue
        r, x = t.nodes.new("ShaderNodeMapRange"), t.nodes.new("ShaderNodeMix")
        r.name, r.inputs[1].default_value, r.inputs[2].default_value = "sunlit", 1.34, 1.70
        x.data_type, x.blend_type, x.inputs[7].default_value = "RGBA", "MULTIPLY", (1.28, 1.17, 0.97, 1)
        t.links.new(s2r.outputs[0], r.inputs[0]); t.links.new(r.outputs[0], x.inputs[0])
        t.links.new(em.inputs[0].links[0].from_socket, x.inputs[6]); t.links.new(x.outputs[2], em.inputs[0])


# ---------- things ----------
def rounded(name, w, h, r, z0, z1, mats, line=0.0009, top=None):
    """A flat thing with round corners; its picture stands upright on the upper face."""
    from props import mesh
    e = [(sx * (w / 2 - r) + r * math.cos(a0 + a), sy * (h / 2 - r) + r * math.sin(a0 + a)) for sx, sy, a0 in ((1, 1, 0), (-1, 1, math.pi / 2), (-1, -1, math.pi), (1, -1, 1.5 * math.pi)) for a in np.linspace(0, math.pi / 2, 7)]
    n = len(e)
    v = [(x, y, z) for z in (z0, z1) for x, y in e]
    f = [tuple(range(n - 1, -1, -1)), tuple(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    return mesh(name, v, f, mats, [0, top or 0] + [0] * n, uv=[(x / w + 0.5, y / h + 0.5) for _ in (0, 1) for x, y in e], line=line)


class Phone:
    def __init__(self, names):
        from props import empty, child, mat, image
        self.root = empty("phone")
        child(rounded("phone body", 0.074, 0.152, 0.010, 0, 0.008, [mat("phone", "#26292e")]), self.root)
        child(rounded("phone face", 0.070, 0.148, 0.008, 0.008, 0.0082, [mat("phone edge", "#15171a", flat=True)], line=0), self.root)
        self.pages = {n: child(rounded("screen " + n, 0.0665, 0.1390, 0.006, 0.0082, 0.0085, [mat("screen edge", "#15171a", flat=True), mat("screen " + n, image=image(n), flat=True)], line=0, top=1), self.root) for n in names}
        self.now = None

    def at(self, f, t, page, ringing):
        """ringing: seconds since the alarm began, or None. It buzzes in pulses and dances a little on the books."""
        k = pulse(ringing) if ringing is not None else 0
        j = Vector((math.sin(t * 171), math.sin(t * 133 + 1), abs(math.sin(t * 157)))) * 0.0013 * k
        M = PHONE @ Matrix.Translation(j) @ rz(1.1 * k * math.sin(t * 149)).to_matrix().to_4x4()
        self.root.location, self.root.rotation_quaternion = M.to_translation(), M.to_quaternion()
        self.root.keyframe_insert("location", frame=f); self.root.keyframe_insert("rotation_quaternion", frame=f)
        if page != self.now:
            for n, o in self.pages.items():
                o.hide_render = n != page
                o.keyframe_insert("hide_render", frame=f)
            self.now = page


def pulse(t):
    """The buzz of one ring: on, off, on, pause."""
    u = t % RING
    return 1.0 if u < 0.32 or 0.42 <= u < 0.74 else 0.0


def lathe(name, prof, m, N=40, line=0.0009):
    from props import mesh
    v = [(r * math.cos(a), r * math.sin(a), z) for r, z in prof for a in np.linspace(0, 2 * math.pi, N, endpoint=False)]
    f = [(j * N + i, j * N + (i + 1) % N, (j + 1) * N + (i + 1) % N, (j + 1) * N + i) for j in range(len(prof) - 1) for i in range(N)]
    return mesh(name, v, f, [m], smooth=True, line=line)


def table():
    from props import slab, mat, image, wire, child, empty
    wood, side, knob = mat("table wood", "#b08a68", shade=(0.62, 0.60, 0.68)), mat("table side", "#94704f", shade=(0.62, 0.60, 0.68)), mat("knob", "#d9c9a4")
    slab("table top", -1.07, -0.57, 1.40, 1.97, TOP - 0.028, TOP, [wood], line=0.0014)
    slab("table body", -1.04, -0.60, 1.43, 1.95, 0.06, TOP - 0.028, [side], line=0.0014)
    slab("drawer", -1.015, -0.625, 1.418, 1.43, 0.30, TOP - 0.050, [wood], line=0.0012)
    k = lathe("knob", [(0.0, 0.020), (0.012, 0.018), (0.015, 0.010), (0.008, 0.0)], knob)
    k.location, k.rotation_euler = (-0.82, 1.418, 0.38), (rad(90), 0, 0)
    def lay(o, x, y, z, turn): o.location, o.rotation_euler = (x, y, z), (0, 0, rad(turn)); return o
    for i, (n, x, y, turn) in enumerate((("bill-2", -0.940, 1.512, 17), ("bill-1", -0.975, 1.585, -9))):
        p = mat(n, image=image(n), shade=(0.70, 0.70, 0.76))
        lay(slab(n, -0.075, 0.075, -0.100, 0.100, 0, 0.0008, [mat("bill edge", "#d8d3c4"), p], 1, line=0.0007), x, y, TOP + 0.0004 + 0.0012 * i, turn)
    pages = mat("book pages", "#e6dfcd", shade=(0.70, 0.70, 0.76))
    for i, (c, turn, z, w, d, h) in enumerate((("#8a4a3f", -4, 0, 0.155, 0.215, 0.034), ("#4f6673", 5, 0.034, 0.140, 0.200, 0.028))):
        m = mat(f"book {i} cover", c, shade=(0.60, 0.58, 0.68))
        r = empty(f"book {i}")
        for a, b, q, s in ((z, z + 0.003, m, 0), (z + 0.003, z + h - 0.003, pages, 0.004), (z + h - 0.003, z + h, m, 0)): child(slab("book part", -w / 2 + s, w / 2 - s, -d / 2 + s, d / 2 - s, a, b, [q], line=0.0008), r)
        r.location, r.rotation_quaternion = (-0.800, 1.795 + 0.008 * i, TOP), rz(turn)
    cup, inside, tea = mat("mug", "#d8d2c2", shade=(0.62, 0.64, 0.72)), mat("mug inside", "#b9b3a4", shade=(0.62, 0.64, 0.72)), mat("cold tea", "#6e4a30", shade=(0.62, 0.62, 0.70))
    at = (-0.985, 1.800)
    for o in (lathe("mug", [(0.0, 0.0), (0.034, 0.0), (0.038, 0.006), (0.040, 0.090), (0.0385, 0.092), (0.036, 0.089)], cup, line=0.0011), lathe("mug inside", [(0.0365, 0.090), (0.035, 0.060)], inside, line=0), lathe("tea", [(0.0355, 0.066), (0.0, 0.066)], tea, line=0),
              wire("handle", [(-0.039 - 0.030 * math.sin(a), 0.004 * math.cos(a), 0.047 + 0.027 * math.cos(a)) for a in np.linspace(0.05, math.pi - 0.05, 9)], 0.0052, cup, line=0.0010)): lay(o, *at, TOP, 40)
    wire("cable", [(-0.8055, 1.545, TOP + 0.011), (-0.8065, 1.530, TOP + 0.006), (-0.806, 1.500, TOP + 0.003), (-0.838, 1.462, TOP + 0.003), (-0.886, 1.440, TOP + 0.003), (-0.902, 1.405, TOP + 0.003), (-0.905, 1.392, TOP - 0.010), (-0.905, 1.388, TOP - 0.100), (-0.900, 1.390, 0.10)], 0.0021, mat("cable", "#e9e6dc"), line=0.0007)


# ---------- the blanket ----------
class Blanket:
    NU, NV, HALF, EDGE, Y0, Y1, HINGE, ARM = 64, 84, 0.475, 0.67, 0.02, 1.80, 0.985, 1.522
    RIDGE = [(0.00, 0.488), (0.16, 0.668), (0.36, 0.640), (0.75, 0.672), (1.16, 0.712), (1.45, 0.742), (1.62, 0.752), (1.70, 0.775), (1.80, 0.765)]

    def __init__(self):
        u, v = np.meshgrid(np.linspace(-1, 1, self.NU + 1), np.linspace(0, 1, self.NV + 1))
        self.a, self.y = u * self.EDGE, self.Y0 + v * (self.Y1 - self.Y0)
        n = lambda s, q: np.array([[noise.noise(Vector((a * s + q, y * s * 0.8, q))) for a, y in zip(*r)] for r in zip(self.a, self.y)])
        self.folds = 0.012 * n(4.2, 1.7) + 0.0075 * n(9.0, 5.1)
        self.wild = n(5.0, 8.3)

    def rest(self, arm=0.0):
        """It lies over him from the feet to the nose. arm: lifted where the hand comes out."""
        a, y, A = self.a, self.y, np.abs(self.a)
        st = lambda p, q, x: (lambda k: k * k * (3 - 2 * k))(np.clip((x - p) / (q - p), 0, 1))
        ridge = np.vectorize(lambda q: keys(q, self.RIDGE))(y)
        bell = 1 - st(0.06, 0.41, A)
        # long soft folds that run down from the body to the sides
        run = 0.0065 * np.sin(y * 31 + 5 * A + 2.0 * np.sin(y * 7)) * st(0.10, 0.26, A) + 0.004 * np.sin(y * 19 - 9 * a) * bell
        d = np.maximum(0, A - self.HALF)
        over = 0.066 * (1 - np.exp(-d / 0.066))
        x = np.sign(a) * (np.minimum(A, self.HALF) + over * (1 + 0.22 * np.sin(y * 23 + a)))
        z = 0.499 + (ridge - 0.499) * bell + (self.folds + run) * (0.45 + 0.55 * bell) - (d - over)
        if arm:
            w = arm * np.exp(-(np.abs(y - self.ARM) / 0.112) ** 2.7) * (a < 0) * st(0.10, 0.22, A)
            up = 0.722 - 0.036 * st(0.46, self.EDGE, A) + 0.004 * np.sin(A * 40) + 0.006 * np.sin(y * 60 + A * 9)
            z, x = z + (np.maximum(z, up) - z) * w, x + (a * 0.90 - x) * w * st(0.44, 0.50, A)
        return x, y.copy(), z

    def thrown(self, lean, heap):
        """The upper half is thrown forward. lean: its angle in degrees (0 lies towards the pillow, 180 lies on his legs), heap: crumpled in the lap."""
        x0, y0, z0 = self.rest()
        if lean <= 0: return x0, y0, z0
        j = int(np.searchsorted(self.y[:, 0], self.HINGE))
        x, y, z = x0.copy(), y0.copy(), z0.copy()
        long_ = self.y[-1, 0] - self.y[j, 0]
        phi = rad(lean)
        cy, cz = y0[j].copy(), z0[j].copy()
        near = clamp(lean / 28)
        for i in range(j + 1, self.NV + 1):
            u = (self.y[i, 0] - self.y[j, 0]) / long_
            s = self.y[i, 0] - self.y[i - 1, 0]
            ang = phi * min(1, 0.55 + u * 6) - 0.75 * math.sin(phi) * (u - 0.15) + heap * 1.12 * np.sin(2 * math.pi * 3.6 * u + 3.2 * self.wild[i] + 2.6 * self.a[i]) * min(1, u * 14)
            cy, cz = cy + np.cos(ang) * s, cz + np.sin(ang) * s
            tight = 1 - 0.20 * heap * min(1, u * 3) - 0.10 * math.sin(phi) * u
            wide = self.a[i] * tight + 0.012 * heap * self.wild[i]
            y[i], z[i], x[i] = y0[i] + (cy - y0[i]) * near, z0[i] + (cz - z0[i]) * near, x0[i] + (wide - x0[i]) * near
        # it never sinks into what lies below it
        A = np.abs(x)
        for i in range(j + 1, self.NV + 1):
            row = np.clip((y[i] - self.Y0) / (self.Y1 - self.Y0) * self.NV, 0, self.NV).astype(int)
            col = np.clip((np.clip(x[i], -0.52, 0.52) / self.EDGE + 1) / 2 * self.NU, 0, self.NU).astype(int)
            ground = np.where(y[i] < self.HINGE + 0.02, z0[row, col], 0.482) + 0.010 + 0.012 * (i - j) / (self.NV - j)
            z[i] = np.where(z[i] < ground + 0.02, ground + 0.02 * np.exp((np.minimum(z[i], ground + 0.02) - ground - 0.02) / 0.02), z[i])
        return x, y, z

    def points(self, xyz):
        """The cloth and the dark seam around it."""
        g = np.stack(xyz, -1)
        ring = np.concatenate([g[0, :-1], g[:-1, -1], g[-1, :0:-1], g[:0:-1, 0]])
        t = np.roll(ring, -1, 0) - np.roll(ring, 1, 0)
        t /= np.linalg.norm(t, axis=1, keepdims=True) + 1e-9
        p = np.cross(t, np.array([0.31, 0.17, 0.94]))
        p /= np.linalg.norm(p, axis=1, keepdims=True) + 1e-9
        q = np.cross(t, p)
        seam = np.stack([ring + 0.0034 * (p * math.cos(k) + q * math.sin(k)) for k in (0.5, 2.6, 4.7)], 1)
        return np.concatenate([g.reshape(-1, 3), seam.reshape(-1, 3)]), len(ring)

    def make(self, first):
        from props import mesh, mat
        v, n = self.points(first)
        w, base = self.NU + 1, (self.NU + 1) * (self.NV + 1)
        f = [(j * w + i, j * w + i + 1, (j + 1) * w + i + 1, (j + 1) * w + i) for j in range(self.NV) for i in range(self.NU)]
        slots = [0] * len(f)
        for i in range(n):
            for k in range(3): f.append((base + i * 3 + k, base + i * 3 + (k + 1) % 3, base + (i + 1) % n * 3 + (k + 1) % 3, base + (i + 1) % n * 3 + k)); slots.append(1)
        self.o = mesh("blanket", v, f, [mat("blanket", "#7d93a6", shade=(0.60, 0.62, 0.72), edge=0.52, soft=0.05), mat("blanket seam", "#46586a", shade=(0.60, 0.62, 0.72))], slots, line=0.0014, smooth=True)
        self.o.shape_key_add(name="rest")
        return self.o

    def shape(self, name, xyz):
        q = self.o.shape_key_add(name=name)
        q.data.foreach_set("co", self.points(xyz)[0].astype(np.float32).ravel())
        return q


def bedding():
    """What he lies on, in the same paint as he is."""
    from props import slab, mat
    slab("sheet", -0.500, 0.500, 0.07, 2.125, 0.300, 0.476, [mat("sheet", "#d3d0c6", shade=(0.76, 0.78, 0.85))], line=0.0014)
    o = bpy.data.objects["pillow"]
    o.data = o.data.copy()
    film.add(o)
    o.data.materials.clear(); o.data.materials.append(mat("pillow cloth", "#dfded8", shade=(0.78, 0.80, 0.86), edge=0.50, soft=0.05))
    from people import ink_line
    ink_line(o, 0.0014)


# ---------- the hand ----------
def only_arm():
    """The right arm of Aarav; the rest of him is under the blanket."""
    M = bring("aarav")
    for o in list(film.CAST.objects):
        if o.name.startswith("aarav") and o.type == "MESH" and o.name != "aarav body": o.hide_render = True
    me = bpy.data.objects["aarav body"].data
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.x > -0.335 or v.co.z < 1.2], context="VERTS")
    bm.to_mesh(me)
    bm.free()
    return M


LAZY = {"curl": ((8, 14, 10), (20, 28, 18), (28, 34, 22), (34, 38, 24)), "spread": 3, "thumb": (-4, 8), "oppose": 20}
LIMP = {"curl": ((14, 20, 14), (18, 24, 16), (22, 28, 18), (28, 32, 20)), "spread": 4, "thumb": (-8, 6), "oppose": 16}


def reach(M, f, t):
    """t: seconds since the alarm began. It feels its way out, misses, finds the phone, rests, slides back."""
    at = Vector((-0.10, HIP.y, HIP.z)) - M.H["C_Hips"]
    D = {n: rx(-90) for n in ("C_Hips", "C_Spine", "C_Chest", "C_UpperChest", "C_Neck", "C_Head", "R_Shoulder", "L_Shoulder")}
    for n in ("R_UpperArm", "R_LowerArm", "R_Hand"): D[n] = I
    button = PHONE @ Vector((0.006, -0.020, 0.0090))
    # where the tip of the first finger is
    way = [(1.35, (-0.545, 1.500, 0.560)), (1.95, (-0.665, 1.478, 0.585)), (2.16, (-0.690, 1.480, TOP + 0.008)), (2.30, (-0.694, 1.482, TOP + 0.008)), (2.52, (-0.728, 1.530, 0.590)),
           (2.82, tuple(button + Vector((0.006, -0.004, 0.034)))), (2.96, tuple(button)), (3.95, tuple(button + Vector((0.010, -0.010, 0.001)))), (4.20, tuple(button + Vector((0.050, -0.020, 0.020)))), (5.10, (-0.560, 1.500, 0.560))]
    tip = Vector([keys(t, [(q, p[i]) for q, p in way]) for i in range(3)])
    tired = keys(t, [(2.96, 0), (3.40, 1), (4.0, 1), (4.6, 0.5)])
    g = {"curl": tuple(tuple(mix(u, v, tired) for u, v in zip(p, q)) for p, q in zip(LAZY["curl"], LIMP["curl"])), "spread": 3 + tired, "thumb": tuple(mix(u, v, tired) for u, v in zip(LAZY["thumb"], LIMP["thumb"])), "oppose": mix(20, 16, tired)}
    press = math.exp(-((t - 2.96) / 0.07) ** 2) + math.exp(-((t - 2.20) / 0.08) ** 2)
    down = mix(-0.20, -0.30, clamp((tip.x + 0.60) / -0.12)) - 0.06 * press
    turn = hand_turn((-0.93, 0.30 * soft(t, 2.3, 2.8) * (1 - soft(t, 4.0, 4.8)) + 0.06, down), (-0.24, -0.10, 0.95), -1)
    wrist = tip - at + Vector((0.17, 0.03, 0.03))
    for _ in range(4):
        E = dict(D)
        M.arm_to(E, Vector(), "R", wrist, turn, Vector((0.10, -0.60, -0.55)), 1.0, 10)
        grip(M, E, "R", g)
        P, _w = M.heads(E, Vector())
        wrist += tip - at - P["J_Bip_R_Index3_end"[6:]]
    M.key(f, E, Vector(), at, 0)


def alarm(spec, start, pages, edge, quiet=None):
    """Both alarm shots: the same hand, the same move. start: when it rings. pages: [(from second, picture)]."""
    from props import mat
    M, B, P = only_arm(), Blanket(), Phone([p for _, p in pages])
    table(); bedding()
    o = B.make(B.rest())
    lift = B.shape("arm", B.rest(1.0))
    sun = sunbeam(edge)
    arm = bpy.data.objects["aarav body"]
    shown = None
    for f, t in frames(spec):
        u = t - start
        k = keys(u, [(0.75, 0), (0.98, 0.30), (1.10, 0.22), (1.42, 1), (4.95, 1), (5.45, 0.10), (5.75, 0)])
        breath = 0.030 * math.sin(t * 2 * math.pi / 3.7)
        lift.value = k
        lift.keyframe_insert("value", frame=f)
        see = 1.36 < u < 5.05
        if see != shown:
            arm.hide_render = not see
            arm.keyframe_insert("hide_render", frame=f)
            shown = see
        reach(M, f, u)
        P.at(f, t, [p for s_, p in pages if s_ <= t + 1e-6][-1], u if 0 <= u < 2.96 else None)
        sun(f, t)


TABLE = dict(sun=(34, 16), blur=5, mirror=False, without=("morning sun",))
def bedside(push=(1.0, 0.006, 560, 380)): return Lens((-0.845, 0.86, 1.115), 1640, yaw=0, pitch=-37, see=((-0.800, 1.617, 0.545), 520, 392), push=push)


@shot("s13", 6, bedside(), **TABLE)
def s13(clips, spec): alarm(spec, 0.0, [(0, "alarm-730"), (2.96, "lock-730")], lambda t: -1.000 + 0.002 * t)


@shot("s14", 8, bedside((1.036, 0.006, 560, 380)), **TABLE)
def s14(clips, spec): alarm(spec, 2.2, [(0, "lock-730"), (0.55, "lock-736"), (1.05, "lock-742"), (1.55, "lock-747"), (2.2, "alarm-750"), (5.16, "lock-750")], lambda t: -0.985 + 0.265 * ease(t, 0.05, 2.1) + 0.003 * t)


# ---------- 15: 8:42. First the phone and the still heap, then he sits bolt upright ----------
BOLT = 0.42                                                  # seconds from lying to sitting


def rising(t):
    """How far he has come up: 0 lying, 1 sitting; a little too far first."""
    return keys(t, [(0, 0), (BOLT, 1.07), (BOLT + 0.22, 0.985), (BOLT + 0.45, 1.0)], ease)


def cloth_at(B, t):
    """The blanket t seconds after he starts."""
    up = rising(t) * 92
    lean = max(0, up + 10 * soft(t, 0.02, 0.15)) + 84 * keys(t, [(0.20, 0), (0.60, 1.0)], soft)
    return B.thrown(min(lean, 184), keys(t, [(0.34, 0), (0.72, 1.12), (1.0, 0.97), (1.3, 1.0)]))


@shot("s15", 2, bedside((1.084, 0.010, 560, 380)), **TABLE)
def s15(clips, spec):
    B, P = Blanket(), Phone(["lock-842"])
    table(); bedding()
    B.make(B.rest())
    start = 1.80                                             # the heap moves: the cut comes in the middle of it
    ks = [(f, B.shape(f"b{f}", cloth_at(B, f / FPS - start))) for f in range(int(start * FPS), spec["sec"] * FPS + 1)]
    sun = sunbeam(lambda t: -0.28 + 0.004 * t)
    for f, t in frames(spec):
        for g, q in ks:
            q.value = 1.0 if g == f else 0.0
            q.keyframe_insert("value", frame=f)
        P.at(f, t, "lock-842", None)
        sun(f, t)


@shot("s15b", 4, Lens((-0.62, -0.52, 1.03), 1245, yaw=-21, pitch=-3, see=((0.0, 1.10, 1.10), 700, 308), push=(1.0, 0.014, 700, 300)), sun=(52, -26), blur=6, mirror=False)
def s15b(clips, spec):
    M, B, P = bring("aarav"), Blanket(), Phone(["lock-842"])
    table(); bedding()
    late = 0.20                                              # the shot before showed the first moment
    B.make(cloth_at(B, late))
    last = int(1.35 * FPS)
    ks = [(f, B.shape(f"b{f}", cloth_at(B, f / FPS + late))) for f in range(1, last + 1)]
    sun = sunbeam()
    shade(0.0, 1.24, 0.30, 0.22, 0.55, 0.4805)
    at = HIP - M.H["C_Hips"]
    for f, t in frames(spec):
        for g, q in ks:
            q.value = 1.0 if g == min(f, last) else 0.0
            q.keyframe_insert("value", frame=f)
        u = t + late
        up = rising(u)
        # quick, deep breaths that slowly calm down
        br = math.sin((t - 0.35) * 2 * math.pi / 0.98) * soft(t, 0.3, 0.7) * mix(1, 0.72, soft(t, 1.5, 4))
        look = ease(t, 1.45, 1.80)                            # then he sees the phone
        jerk = keys(u, [(BOLT - 0.08, 0), (BOLT + 0.06, 1), (BOLT + 0.40, 0)])
        A = lambda lie, sit: rx(mix(lie, sit, up))
        D = {"C_Hips": A(-90, -14), "C_Spine": A(-90, -3), "C_Chest": A(-88, 4 + 0.6 * br), "C_UpperChest": rz(-5 * look) @ A(-84, 9 - 2.2 * br + 4 * jerk),
             "C_Neck": rz(-20 * look) @ A(-70, 8 + 6 * jerk), "C_Head": rz(-50 * look) @ rx(9 * look) @ A(-66, -1 + 7 * jerk + 0.8 * br + 0.7 * hum(t, 2, 1.0))}
        for e in "LR":
            D[f"J_Adj_{e}_FaceEye"] = D["C_Head"] @ rz(-9 * keys(t, [(1.32, 0), (1.44, 1), (1.85, 0.45)]) + 1.2 * hum(t, 5, 1.6)) @ rx(5 * keys(t, [(1.32, 0), (1.44, 1)]))
        for side, m in (("L", 1), ("R", -1)):
            D[f"{side}_Shoulder"] = D["C_UpperChest"] @ ry(m * (-3 - 3.5 * max(0, br)))
            D[f"{side}_UpperLeg"], D[f"{side}_LowerLeg"], D[f"{side}_Foot"] = rz(m * 4) @ rx(-91), rz(m * 4) @ rx(-88), rz(m * 14) @ rx(-70)
            for n in ("UpperArm", "LowerArm", "Hand"): D[f"{side}_{n}"] = D[f"{side}_Shoulder"]
            lie, sit = Vector((m * 0.150, HIP.y - 0.06, 0.530)), Vector((m * 0.300, HIP.y + 0.035, 0.512))
            wrist = lie.lerp(sit, clamp(up)) + Vector((m * 0.05, 0.02, 0)) * math.sin(math.pi * clamp(up))
            turn = hand_turn((m * 0.42, -0.90, -0.10), (m * 0.05, -0.12, 0.99), m)
            M.arm_to(D, Vector(), side, wrist - at, turn, Vector((m * 0.75, 0.75, 0.10)), 1.0, 10)
            grip(M, D, side, {"curl": ((6, 10, 6), (6, 10, 6), (7, 11, 7), (9, 12, 8)), "spread": 6, "thumb": (-20, 4), "oppose": 10})
        M.key(f, D, Vector(), at, 0)
        a = keys(t, [(0.0, 0.35), (0.25, 0.62), (0.9, 0.34), (4, 0.24)]) + 0.10 * br * soft(t, 0.4, 0.9)
        M.look(f, BRW_Surprised=keys(t, [(0, 0.3), (0.25, 1), (4, 0.85)]), EYE_Surprised=keys(t, [(0, 0.0), (0.2, 0.9), (2.2, 0.62), (4, 0.55)]), MTH_O=a * 0.75, MTH_A=a * 0.30, BRW_Sorrow=0.25 * look,
               EYE_Close=max(blinks(t, 1.36, (2.75, 0.03)), 1 - soft(t, 0.0, 0.16)))
        P.at(f, t, "lock-842", None)
        sun(f, t)
