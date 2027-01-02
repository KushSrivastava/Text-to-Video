# The people of the tea stall: Nikhil, the tea seller, two guests, and Aarav in the clothes he goes out in. Built like the people in people.py.
# Run: blender -b --python friends.py -- <parts folder> <output folder> nikhil|seller|guest1|guest2|dressed
import math, os, random, sys
import addon_utils, bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import people
from people import (Person, Scalp, Torso, calm, collar, comb, coords, dots, eye_warp, bump, hair_cap, ink_line, lock, mix, normals, on_front, open_front, outline_skin,
                    paint_skin, patch, picture, pixels, put, ripple, roots, shoes, short_lashes, sleeves, srgb, step, toon, tube)

BELT = 1.064


def base(folder, name):
    P = Person(os.path.join(folder, "base_male", "files", "Base_Male.vrm"), name)
    P.drop_material("Tops", "Tie")
    return P


def face_shape(P, eyes=(0.90, 0.80), chin=0.013, jaw=0.11, low=0.30, nose=0.0078, brows=1.6, wide=1.0):
    def fn(c):
        front = step(0.03, -0.05, c[:, 1]) * (c[:, 2] > 1.47)
        c = eye_warp(c, (0.039, 1.602), eyes, 0.034)
        c[:, 2] -= chin * step(1.585, 1.500, c[:, 2]) * front
        c[:, 0] *= 1 + jaw * np.exp(-((c[:, 2] - 1.522) / 0.028) ** 2) * front * step(0.0, 0.05, np.abs(c[:, 0]))
        c[:, 0] *= 1 + low * np.exp(-((c[:, 2] - 1.498) / 0.017) ** 2) * front
        c[:, 0] *= 1 + (wide - 1) * step(1.60, 1.53, c[:, 2]) * front
        c = bump(c, (0, 1.569), (0.0095, 0.010), (0, -nose, -0.002))
        return bump(c, (0, 1.588), (0.006, 0.016), (0, -nose * 0.55, 0))
    P.warp(fn)
    i = P.slot(P.face, "FaceBrow")
    vs = list({v for p in P.face.data.polygons if p.material_index == i for v in p.vertices})
    for b in P.face.data.shape_keys.key_blocks:
        for s in (1, -1):
            w = [v for v in vs if b.data[v].co.x * s > 0]
            m = sum(b.data[v].co.z for v in w) / len(w)
            for v in w: b.data[v].co.z = m + (b.data[v].co.z - m) * brows - 0.004
    P.face.data.vertices.foreach_set("co", np.array([d.co for d in P.face.data.shape_keys.key_blocks[0].data], np.float32).ravel())
    short_lashes(P, 0.0580, 0.35, 0.8)


def checked(o, T, tile=0.052):
    """Lays the check pattern along the cloth: around the body, and along the sleeves."""
    me = o.data
    c = coords(o)
    lay = me.uv_layers.new(name="check")
    lay.active_render = True
    me.uv_layers.active = lay
    for p in me.polygons:
        q = [c[me.loops[li].vertex_index] for li in p.loop_indices]
        arm = abs(sum(v[0] for v in q) / len(q)) > 0.185
        uv = [(abs(v[0]), math.atan2(v[2] - 1.42, v[1] + 0.01) * 0.055) if arm else (math.atan2(v[0], -(v[1] - T.cy)) * 0.135, v[2]) for v in q]
        for li, a in zip(p.loop_indices, uv):
            k = 2 * math.pi * (0.055 if arm else 0.135)
            first = uv[0][1 if arm else 0]
            now = a[1 if arm else 0]
            now += k * round((first - now) / k)
            lay.data[li].uv = (a[0] / tile, now / tile) if arm else (now / tile, a[1] / tile)


def shirt(P, cloth, fold, end=0.40, check=False, pocket=True, seed=3.1, buttons="#f4f5f1", ease=0.012):
    """A tucked-in shirt. end: where the sleeves stop (0.40 = rolled up over the elbow, 0.60 = long)."""
    T = Torso(P.body, 1.00, 1.46, lambda z: 0.17 if z < 1.33 else 0.125)
    long_ = end > 0.5
    o = P.skin_piece("shirt", lambda c: (BELT + 0.006 < c.z < 1.49 and abs(c.x) < (0.598 if long_ else end) and (c.z < (1.476 if c.y > 0.0 else 1.440) or abs(c.x) > 0.08)), 2)
    c, n = coords(o), normals(o)
    R = T.hang(ease, 1.34, 0.10)
    ang, z = T.angle(c), c[:, 2]
    r = T.look(R, ang, z)
    tuck = T.look(T.r, ang, np.full_like(z, BELT)) + 0.010
    r = mix(tuck - 0.004, r, step(BELT + 0.012, BELT + 0.060, z)) + 0.009 * np.exp(-((z - BELT - 0.058) / 0.020) ** 2) * (0.6 + 0.4 * np.sin(ang * 9))
    r += 0.0030 * np.sin((z + 0.25 * np.abs(c[:, 0])) * 2 * math.pi / 0.060 + 3 * np.sin(ang * 2 + 0.7)) * step(1.36, 1.22, z) * (0.35 + 0.65 * np.abs(np.sin(ang)))
    r += ripple(c, 0.0045, 0.045, seed)
    wide = [(0.16, 0.066), (0.25, 0.060), (0.367, 0.054), (0.50, 0.049), (0.575, 0.043), (0.62, 0.037)] if long_ else [(0.16, 0.066), (0.25, 0.062), (0.34, 0.060), (0.42, 0.058)]
    arms = sleeves(P, c, n, wide, 0.009, 0.165)
    k = (step(1.375, 1.325, z) * (np.abs(c[:, 0]) < 0.19))[:, None]
    put(o, arms * (1 - k) + np.stack([np.sin(ang) * r, T.cy - np.cos(ang) * r, z], 1) * k)
    calm(o)
    open_front(o, [(1.378, 0.0015), (1.480, 0.060)])
    o.data.materials.append(cloth)
    if check: checked(o, T)
    ink_line(o, 0.0015)
    patch(P, "button strip", o, (-0.0135, 0.0135, BELT + 0.022, 1.376), fold if check else cloth, 0.0030, (3, 40), 0.0010)
    dots(P, "buttons", o, [(0, z_) for z_ in (1.365, 1.30, 1.235, 1.17)], 0.0048, toon(f"{P.name} button", buttons, flat=True), 0.0045)
    if pocket: patch(P, "pocket", o, (0.043, 0.106, 1.255, 1.335), fold, 0.0035, (8, 10), 0.0011)
    # cuffs, or the roll of the sleeves
    e, w = P.bones["L_LowerArm"], P.bones["L_Hand"]
    for s, b in ((1, "J_Bip_L_LowerArm"), (-1, "J_Bip_R_LowerArm")):
        at = lambda x: (float(np.interp(x, [e.x, w.x], [e.y, w.y])), float(np.interp(x, [e.x, w.x], [e.z, w.z])))
        prof = ((0.560, 0.036), (0.562, 0.0385), (0.580, 0.0390), (0.602, 0.0375), (0.604, 0.0350), (0.590, 0.0340)) if long_ else \
               ((end - 0.030, 0.052), (end - 0.028, 0.0595), (end - 0.004, 0.0610), (end + 0.016, 0.0590), (end + 0.019, 0.0540), (end + 0.004, 0.0500))
        rings = [[Vector((s * x, at(x)[0] - 0.001 + rr * 1.02 * math.sin(a), at(x)[1] + rr * math.cos(a))) for a in np.linspace(0, 2 * math.pi, 28, endpoint=False)] for x, rr in prof]
        v, f = tube(rings if s > 0 else [list(reversed(q)) for q in rings])
        P.mesh(f"cuff {'L' if s > 0 else 'R'}", v, f, [fold], b)
    collar(P, fold, z0=1.452, high=0.030, leaf=0.036, point=0.030, gap=0.40, wide=0.019)
    rings = []
    for z_, e_ in ((BELT - 0.020, 0.010), (BELT - 0.020, 0.013), (BELT + 0.014, 0.013), (BELT + 0.014, 0.009)):
        a = np.linspace(0, 2 * math.pi, 64, endpoint=False)
        rr = T.look(T.r, a, np.full(64, z_)) + e_
        rings.append([Vector((math.sin(q) * d, T.cy - math.cos(q) * d, z_)) for q, d in zip(a, rr)])
    v, f = tube([list(r_) for r_ in rings])
    P.mesh("belt", v, f, [toon(f"{P.name} belt", "#2c1c18")], "J_Bip_C_Hips")
    front = T.cy - float(T.look(T.r, np.array([0.0]), np.array([BELT]))[0]) - 0.016
    v = [Vector((x, front + y, z_)) for y in (0, 0.004) for x, z_ in ((-0.019, BELT - 0.018), (0.019, BELT - 0.018), (0.019, BELT + 0.012), (-0.019, BELT + 0.012))]
    P.mesh("buckle", v, [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)], [toon(f"{P.name} buckle", "#b9b3a4")], "J_Bip_C_Hips", line=0.0009)
    bare = 0.585 if long_ else end - 0.015
    P.drop_skin(lambda c: c.z < 1.345 and abs(c.x) < bare or (c.z < 1.50 and 0.10 < abs(c.x) < bare))
    return o, T


def trousers(P, colour, shoe):
    t = pixels(P.img("Bottoms"))
    g = t[..., :3].mean(-1, keepdims=True)
    P.body.data.materials[P.slot(P.body, "Bottoms")] = toon(f"{P.name} trousers", image=picture(f"{P.name} trousers", np.concatenate([np.clip(srgb(colour) * (0.72 + 1.5 * g), 0, 1), np.ones_like(g)], -1)), shade=(0.68, 0.68, 0.76))
    shoes(P, shoe)


def parted(P, colour, grey="#8f8d8c", temples=0.0, any_=0.0, seed=7, side=0.032, long_=1.0, high=1.0, hairline=0.0, shine=0.07):
    """Short hair, parted at one side and combed over, like the hair of the man."""
    hair_cap(P, colour)
    S = Scalp(P, (0, -0.005, 1.640))
    R0, rnd = roots(P, 430, seed)
    V, F, sl = [], [], []
    for p in R0:
        d0 = (p - S.c).normalized()
        if p.z < 1.548 or (abs(p.x) > 0.066 and p.z < 1.615 and p.y < 0.040): continue
        if hairline and p.y < -0.055 - hairline + 0.9 * abs(p.x) and p.z > 1.62: continue
        top, sideways, back = step(0.35, 0.75, d0.z), step(0.35, 0.8, abs(d0.x)), step(0.2, 0.8, d0.y)
        fringe = step(-0.040, -0.080, p.y) * step(0.1, 0.4, d0.z)
        top = max(top, float(fringe))
        flow = Vector(((-1 if p.x < side else 0.9) * 0.9 * top, (0.70 + 0.55 * fringe) * top + 0.55 * sideways * (1 - top), -1.0 * (1 - top) * (0.6 + 0.4 * back)))
        flow += Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-1, 1))) * 0.13
        far = mix(mix(0.040, 0.050, back), 0.088, top) * rnd.uniform(0.85, 1.15) * long_
        rise = mix(0.0045, (0.0115 + 0.003 * fringe) * mix(0.45, 1.0, float(step(0.004, 0.030, abs(p.x - side)))), top) * high
        n, q, pts = 8, d0, []
        for i in range(n):
            s = i / (n - 1)
            pts.append(S.at(q, 0.0015 + rise * math.sin(math.pi * min(1, 0.02 + s * 0.90)) ** 0.8))
            here = S.at(q)
            tang = flow - q * flow.dot(q)
            q = (here + tang.normalized() * far / (n - 1) - S.c).normalized()
        b = len(F)
        lock(pts, S, mix(0.013, 0.020, top) * rnd.uniform(0.85, 1.2), mix(0.0035, 0.0055, top), V, F)
        temple = abs(p.x) > 0.060 and p.z < 1.668 and p.y < 0.050
        sl += [1 if temple and rnd.random() < temples or rnd.random() < any_ else 0] * (len(F) - b)
    hair = P.mesh("hair", V, F, [toon(f"{P.name} hair", colour, shade=(0.55, 0.50, 0.56), edge=0.4, shine=shine), toon(f"{P.name} grey hair", grey, shade=(0.62, 0.60, 0.64), edge=0.4)], "J_Bip_C_Head", sl, 0.0006)
    comb(hair, S)


def grown(P, k=0.91): P.arm.pose.bones["J_Bip_C_Head"].scale = (k,) * 3


def pipe(pts, r, closed=False, n=8):
    """A round wire through points."""
    pts = [Vector(p) for p in pts]
    m, rings, up = len(pts), [], None
    for i, p in enumerate(pts):
        a, b = (pts[(i - 1) % m], pts[(i + 1) % m]) if closed else (pts[max(0, i - 1)], pts[min(m - 1, i + 1)])
        t = (b - a).normalized()
        up = (up or Vector((0.13, 0.21, 0.97))) - t * (up or Vector((0.13, 0.21, 0.97))).dot(t)
        up.normalize()
        e = t.cross(up)
        rings.append([p + (up * math.cos(q) + e * math.sin(q)) * r for q in np.linspace(0, 2 * math.pi, n, endpoint=False)])
    if closed: rings.append(rings[0])
    return tube(rings, not closed)


def glasses(P):
    """Round spectacles; they belong to the head."""
    tree = BVHTree.FromPolygons([v.co for v in P.face.data.vertices], [tuple(p.vertices) for p in P.face.data.polygons])
    hit = tree.ray_cast(Vector((0.037, -1, 1.600)), Vector((0, 1, 0)))
    y, dark = hit[0].y - 0.0135, toon("nikhil spectacles", "#26282c", shade=(0.7, 0.7, 0.8))
    glass = bpy.data.materials.new("nikhil glass")
    glass.use_nodes = True
    t = glass.node_tree
    t.nodes.clear()
    e, see, mx, out = (t.nodes.new(k) for k in ("ShaderNodeEmission", "ShaderNodeBsdfTransparent", "ShaderNodeMixShader", "ShaderNodeOutputMaterial"))
    mx.inputs[0].default_value, e.inputs[0].default_value = 0.07, (0.9, 0.97, 1, 1)
    for a, b in ((see.outputs[0], mx.inputs[1]), (e.outputs[0], mx.inputs[2]), (mx.outputs[0], out.inputs[0])): t.links.new(a, b)
    glass.surface_render_method = "BLENDED"
    R, CX, CZ = 0.0285, 0.0385, 1.5985
    bow = lambda x: 0.9 * max(0, abs(x) - 0.03) ** 1.5 * 1.6     # they follow the face a little
    for s, nm in ((1, "L"), (-1, "R")):
        ring = [(s * CX + R * math.cos(a), y + bow(CX + R * math.cos(a)), CZ + R * 0.97 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 40, endpoint=False)]
        P.mesh(f"rim {nm}", *pipe(ring, 0.0016, True), [dark], "J_Bip_C_Head", line=0.0005)
        P.mesh(f"glass {nm}", ring, [tuple(range(40))], [glass], "J_Bip_C_Head", line=0, out="front")
        P.mesh(f"side piece {nm}", *pipe([(s * (CX + R), y + bow(CX + R), CZ + 0.006), (s * (CX + R + 0.006), y + 0.012, CZ + 0.007), (s * 0.0835, -0.040, CZ + 0.006), (s * 0.0860, -0.005, CZ + 0.004), (s * 0.0840, 0.014, CZ - 0.008)], 0.0015), [dark], "J_Bip_C_Head", line=0.0004)
    P.mesh("bridge", *pipe([(-(CX - R) - 0.0008, y, CZ + 0.004), (0, y - 0.0028, CZ + 0.0095), ((CX - R) + 0.0008, y, CZ + 0.004)], 0.0016), [dark], "J_Bip_C_Head", line=0.0004)


def ribbon(P, name, o, mid, wide, mat, lift=0.004, weights=None):
    """A band along a row of points that lie on the cloth. mid: [(point, outward)]"""
    v = []
    for i, (p, nrm) in enumerate(mid):
        t = (mid[min(i + 1, len(mid) - 1)][0] - mid[max(i - 1, 0)][0]).normalized()
        e = t.cross(nrm).normalized() * wide / 2
        v += [p + nrm * lift - e, p + nrm * (lift + 0.0022), p + nrm * lift + e]
    f = [(i * 3 + j, i * 3 + j + 1, i * 3 + j + 4, i * 3 + j + 3) for i in range(len(mid) - 1) for j in (0, 1)]
    return P.mesh(name, v, f, [mat], weights, from_=None if weights else o, out="around", line=0.0011)


def smooth_line(pts, times=6):
    for _ in range(times): pts = [pts[0]] + [(a + b * 2 + c) / 4 for a, b, c in zip(pts, pts[1:], pts[2:])] + [pts[-1]]
    return pts


def satchel(P, o, T):
    """The canvas bag: the strap goes from his left shoulder to his right hip."""
    canvas, flap, strap = toon("nikhil bag", "#747a58", shade=(0.64, 0.64, 0.70)), toon("nikhil bag flap", "#82885f", shade=(0.64, 0.64, 0.70)), toon("nikhil strap", "#7d8260", shade=(0.64, 0.64, 0.70))
    tree = BVHTree.FromPolygons([v.co for v in o.data.vertices], [tuple(p.vertices) for p in o.data.polygons])
    C, pts = Vector((0.0, T.cy, 0)), []
    low, top = Vector((-0.135, 0, BELT + 0.005)), Vector((0.116, 0, 1.452))
    for k in np.linspace(0, 1, 26):                                # the front, upwards
        q = low.lerp(top, float(k))
        h = tree.ray_cast(Vector((q.x, -0.6, q.z)), Vector((0, 1, 0)))
        pts.append(h[0] if h[0] else Vector((q.x, -0.02, q.z)))
    for a in np.linspace(-50, 60, 7):                              # over the shoulder
        d = Vector((0.10, math.sin(math.radians(a)), math.cos(math.radians(a)))).normalized()
        c = Vector((0.114, 0.0, 1.38))
        h = tree.ray_cast(c + d * 0.4, -d)
        if h[0]: pts.append(h[0])
    for k in np.linspace(1, 0, 24):                                # the back, downwards
        q = low.lerp(top, float(k))
        h = tree.ray_cast(Vector((q.x, 0.6, q.z)), Vector((0, -1, 0)))
        if h[0]: pts.append(h[0])
    pts = smooth_line(pts, 14)
    mid = []
    for p in pts:
        d = Vector((p.x * 0.5, p.y - T.cy, max(0, p.z - 1.40) * 2.0)).normalized()
        mid.append((p, d))
    ribbon(P, "strap", o, mid, 0.036, strap, 0.006)
    turn, at = math.radians(-38), Vector((-0.172, -0.098, 0.955))
    def block(name, x0, x1, y0, y1, z0, z1, m, round_=0.012):
        # a box with soft corners, standing upright, its broad side to the front
        rings = []
        for y, inn in ((y0, round_ * 0.6), (y0 + round_ * 0.5, 0), (y1 - round_ * 0.5, 0), (y1, round_ * 0.6)):
            e = []
            for sx, sz, a0 in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)):
                cx, cz = (x1 - round_ - inn if sx > 0 else x0 + round_ + inn), (z1 - round_ - inn if sz > 0 else z0 + round_ + inn)
                for a in (0, 30, 60, 90): e.append((cx + round_ * math.cos(math.radians(a0 + a)), y, cz + round_ * math.sin(math.radians(a0 + a))))
            rings.append([at + Vector((x * math.cos(turn) - y_ * math.sin(turn), x * math.sin(turn) + y_ * math.cos(turn), z)) for x, y_, z in e])
        v, f = tube(rings, True)
        return P.mesh(name, v, f, [m], "J_Bip_C_Hips", line=0.0013)
    block("bag", -0.135, 0.135, -0.040, 0.030, -0.105, 0.085, canvas, 0.018)
    block("bag flap", -0.139, 0.139, -0.050, -0.036, -0.020, 0.092, flap, 0.016)
    block("bag lock", -0.016, 0.016, -0.057, -0.048, -0.034, -0.008, toon("nikhil bag lock", "#c9a24b"), 0.005)


def nikhil(folder):
    """29: round glasses, neat short beard, side-parted dark brown hair, mustard shirt with rolled sleeves, canvas bag."""
    P = base(folder, "nikhil")
    paint_skin(P, "#b9825c", "#f6e0c9", [
        ((((0.0240, 1.5820), (0.0390, 1.5775), (0.0550, 1.5815)), 0.0008, "#74422e", 0.30), {}),
    ], {"bristles": ("#33211b", 0.93, 0.0028), "calm": 0.9, "eyes": "#3f271a", "brow": "#2c1c17"})
    face_shape(P, (0.90, 0.80), 0.012, 0.12, 0.34, 0.0078, 1.75)
    o, T = shirt(P, toon("nikhil shirt", "#cf9c3b", shade=(0.70, 0.60, 0.62), edge=0.47, soft=0.02), toon("nikhil collar", "#dcb35a", shade=(0.72, 0.62, 0.62), edge=0.45, soft=0.02), 0.395, seed=6.4)
    satchel(P, o, T)
    trousers(P, "#54504b", "#6b4430")
    parted(P, "#3a2821", seed=12, side=0.036, long_=1.06, high=1.25, shine=0.018)
    glasses(P)
    outline_skin(P)
    grown(P)
    return P


def seller(folder):
    """About fifty: moustache, grey at the temples, checked shirt, a towel on his shoulder."""
    P = base(folder, "seller")
    m = lambda *p, w=0.0010, a=0.5, **k: ((p, w, "#5a3120", a), k)
    paint_skin(P, "#a06b47", "#f6e0c9", [
        m((0.0170, 1.5650), (0.0250, 1.5550), (0.0300, 1.5410), a=0.60), m((0.0230, 1.5820), (0.0390, 1.5765), (0.0550, 1.5810)), m((0.0240, 1.5775), (0.0390, 1.5715), (0.0540, 1.5765), a=0.35),
        m((-0.0300, 1.6600), (0.0000, 1.6625), (0.0300, 1.6600), a=0.42, both=False), m((-0.0250, 1.6710), (0.0000, 1.6735), (0.0250, 1.6710), a=0.36, both=False),
        m((0.0690, 1.6000), (0.0775, 1.6040), w=0.0007), m((0.0690, 1.5950), (0.0780, 1.5935), w=0.0007),
        (((0.0005, 1.5530), (0.0150, 1.5525), (0.0285, 1.5425)), 0.0052, "#2b211e", 1.0) and ((((0.0005, 1.5525), (0.0150, 1.5535), (0.0290, 1.5430)), 0.0050, "#2b211e", 1.0), {"soft": 0.15}),
    ], {"bristles": ("#4a352c", 0.24, 0.008), "calm": 0.9, "eyes": "#3a2216", "brow": "#2a211e"})
    face_shape(P, (0.86, 0.72), 0.014, 0.14, 0.38, 0.0092, 1.9, 1.03)
    n = 52
    tile = np.ones((n, n, 4), np.float32)
    tile[..., :3] = srgb("#9c5546")
    for a, b, col, k in ((0, 9, "#6d3530", 0.62), (26, 35, "#6d3530", 0.62), (17, 20, "#e2c3a4", 0.85), (43, 46, "#e2c3a4", 0.85)):
        for ax in (0, 1):
            s = (slice(a, b), slice(None)) if ax == 0 else (slice(None), slice(a, b))
            tile[s][..., :3] = tile[s][..., :3] * (1 - k) + srgb(col) * k
    o, T = shirt(P, toon("seller shirt", image=picture("seller check", tile), shade=(0.68, 0.60, 0.66), edge=0.47, soft=0.02), toon("seller collar", "#a9665a", shade=(0.70, 0.60, 0.64), edge=0.45, soft=0.02), 0.40, check=True, seed=1.3, ease=0.018)
    trousers(P, "#5d5848", "#5a3b2a")
    parted(P, "#2f2826", "#8c8885", temples=0.85, any_=0.12, seed=21, side=0.030, long_=0.80, high=0.75, hairline=0.006)
    # the towel: over his left shoulder, down in front and behind
    tree = BVHTree.FromPolygons([v.co for v in o.data.vertices], [tuple(p.vertices) for p in o.data.polygons])
    cols, rows = np.linspace(0.056, 0.126, 9), []
    def lay(x, j):
        front = on_front(tree, [(x, 1.395)], 0.008)[0]
        behind = on_front(tree, [(x, 1.395)], 0.008, True)[0]
        if j < 12:
            z = 1.395 - 0.028 * (12 - j)
            q = on_front(tree, [(x, z)], 0.014)[0]
            return Vector((x, min(q.y, front.y + 0.004 * (12 - j) * 0.3), z))
        if j > 20:
            z = 1.395 - 0.026 * (j - 20)
            q = on_front(tree, [(x, z)], 0.014, True)[0]
            return Vector((x, max(q.y, behind.y), z))
        a = math.radians(mix(-72, 72, (j - 12) / 8))
        d = Vector((0, math.sin(a), math.cos(a)))
        h = tree.ray_cast(Vector((x, 0, 1.395)) + d * 0.3, -d)
        return h[0] + h[1] * 0.009 if h[0] else front.lerp(behind, (j - 12) / 8)
    v = [lay(x, j) + Vector((0, 0.0022 * math.sin(i * 2.2), 0)) for j in range(33) for i, x in enumerate(cols)]
    f = [(j * 9 + i, j * 9 + i + 1, (j + 1) * 9 + i + 1, (j + 1) * 9 + i) for j in range(32) for i in range(8)]
    P.mesh("towel", v, f, [toon("seller towel", "#ece5d3", shade=(0.74, 0.74, 0.80), edge=0.46, soft=0.02), toon("seller towel stripe", "#b4543f", shade=(0.70, 0.62, 0.66))], from_=o, slots=[1 if (q // 8) in (1, 3) else 0 for q in range(len(f))], out="around", line=0.0013)
    outline_skin(P)
    grown(P, 0.92)
    return P


def guest(folder, name, skin, cloth, trim, legs, hair, seed, end, beard):
    P = base(folder, name)
    paint_skin(P, skin, "#f6e0c9", [], {"bristles": ("#33261f", beard, 0.006), "calm": 0.9, "eyes": "#3a2418", "brow": "#241b19"})
    face_shape(P)
    shirt(P, toon(f"{name} shirt", cloth, shade=(0.68, 0.68, 0.76), edge=0.47, soft=0.02), toon(f"{name} collar", trim, shade=(0.70, 0.70, 0.78), edge=0.45, soft=0.02), end, seed=seed * 0.7)
    trousers(P, legs, "#3b2d28")
    parted(P, hair, seed=seed, side=-0.030 if seed % 4 else 0.034, long_=0.9, high=0.9)
    outline_skin(P)
    grown(P)
    return P


def dressed(folder):
    """Aarav for the street: the slate-blue shirt open over the white T-shirt, dark jeans, white shoes."""
    return people.aarav(folder, out=True)


if __name__ == "__main__":
    parts, out, who = sys.argv[sys.argv.index("--") + 1:][:3]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("bl_ext.user_default.vrm", default_set=True)
    P = {"nikhil": nikhil, "seller": seller, "dressed": dressed,
         "guest1": lambda f: guest(f, "guest1", "#b88560", "#7c4a4f", "#925c60", "#3f4654", "#2a1f1c", 6, 0.395, 0.30),
         "guest3": lambda f: guest(f, "guest3", "#a97450", "#8d7f6b", "#a29480", "#45484c", "#1d1818", 10, 0.60, 0.70),
         "guest2": lambda f: guest(f, "guest2", "#9c6a48", "#5f7560", "#718770", "#6b6152", "#1f1a1a", 8, 0.395, 0.55)}[who](parts)
    bpy.ops.outliner.orphans_purge(do_recursive=True)
    print("RESULT", who, "parts", len(P.parts), "faces", sum(len(o.data.polygons) for o in P.parts), flush=True)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(os.path.join(out, f"{who}.blend")))
