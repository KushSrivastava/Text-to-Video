# The man and the doctor, made from the free (CC0) VRoid base models: older faces, brown skin, new hair, new clothes.
# Run: blender -b --python people.py -- <parts folder> <output folder> man|doctor
# Measures are metres. A person looks towards -y, stands on z = 0, and has the arms out to the sides (x).
import math, os, random, sys
import addon_utils, bmesh, bpy
import numpy as np
from mathutils import Matrix, Vector, noise
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree

INK = "#2a1a18"


def srgb(h): return np.array([int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)])
def lin(h): return [*(v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in srgb(h)), 1]
def step(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def mix(a, b, k): return a + (b - a) * k


# ---------- materials ----------
def toon(name, colour=None, image=None, shade=(0.66, 0.58, 0.66), edge=0.42, soft=0.035, alpha=False, shine=0.0, flat=False):
    """Cartoon paint: one light tone, one shade tone, a clean edge between them."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    t = m.node_tree
    t.nodes.clear()
    N, L = t.nodes.new, t.links.new
    out, em = N("ShaderNodeOutputMaterial"), N("ShaderNodeEmission")
    if image:
        tex = N("ShaderNodeTexImage")
        tex.image = image
        base = tex.outputs[0]
    else:
        c = N("ShaderNodeRGB")
        c.outputs[0].default_value = lin(colour)
        base = c.outputs[0]
    if flat: L(base, em.inputs[0])
    else:
        d, s2r, ramp = N("ShaderNodeBsdfDiffuse"), N("ShaderNodeShaderToRGB"), N("ShaderNodeValToRGB")
        d.inputs[0].default_value = (1, 1, 1, 1)
        e = ramp.color_ramp.elements
        e[0].position, e[1].position = edge - soft, edge + soft
        e[0].color, e[1].color = (0, 0, 0, 1), (1, 1, 1, 1)
        dark, mx = N("ShaderNodeMix"), N("ShaderNodeMix")
        for n in (dark, mx): n.data_type = "RGBA"
        dark.blend_type = "MULTIPLY"
        dark.inputs[0].default_value, dark.inputs[7].default_value = 1, (*shade, 1)
        for a, b in ((d.outputs[0], s2r.inputs[0]), (s2r.outputs[0], ramp.inputs[0]), (base, dark.inputs[6]), (ramp.outputs[0], mx.inputs[0]), (dark.outputs[2], mx.inputs[6]), (base, mx.inputs[7])): L(a, b)
        last = mx.outputs[2]
        if shine:
            g, s3, r3, add = N("ShaderNodeBsdfAnisotropic"), N("ShaderNodeShaderToRGB"), N("ShaderNodeValToRGB"), N("ShaderNodeMix")
            g.inputs["Roughness"].default_value = 0.42
            r3.color_ramp.elements[0].position, r3.color_ramp.elements[1].position = 0.30, 0.40
            r3.color_ramp.elements[1].color = (shine, shine, shine, 1)
            add.data_type, add.blend_type = "RGBA", "ADD"
            add.inputs[0].default_value = 1
            L(g.outputs[0], s3.inputs[0]); L(s3.outputs[0], r3.inputs[0]); L(last, add.inputs[6]); L(r3.outputs[0], add.inputs[7])
            last = add.outputs[2]
        L(last, em.inputs[0])
    if alpha and image:
        see, mh = N("ShaderNodeBsdfTransparent"), N("ShaderNodeMixShader")
        L(tex.outputs[1], mh.inputs[0]); L(see.outputs[0], mh.inputs[1]); L(em.outputs[0], mh.inputs[2]); L(mh.outputs[0], out.inputs[0])
        m.surface_render_method = "DITHERED"
    else: L(em.outputs[0], out.inputs[0])
    return m


def ink_line(o, thick=0.0014, group=None):
    """The drawn line around things: a slightly larger dark copy, seen only from inside."""
    m = bpy.data.materials.get("ink") or toon("ink", INK, flat=True)
    m.use_backface_culling = True
    o.data.materials.append(m)
    s = o.modifiers.new("ink", "SOLIDIFY")
    s.thickness, s.offset, s.use_flip_normals, s.use_rim, s.material_offset = thick, 1, True, False, 99
    if group: s.vertex_group = group


# ---------- pictures ----------
def pixels(img):
    a = np.empty(img.size[0] * img.size[1] * 4, np.float32)
    img.pixels.foreach_get(a)
    return a.reshape(img.size[1], img.size[0], 4)


def picture(name, a):
    i = bpy.data.images.new(name, a.shape[1], a.shape[0], alpha=True)
    i.pixels.foreach_set(np.clip(a, 0, 1).astype(np.float32).ravel())
    i.pack()
    return i


def tint(a, base, target, power=1.0):
    b = a.copy()
    b[..., :3] = srgb(target) * (np.clip(a[..., :3], 0.01, 1) / srgb(base)) ** power
    return np.clip(b, 0, 1)


def places(o, mat, size):
    """For every dot of the face painting: where it is on the head."""
    me, uv = o.data, o.data.uv_layers.active.data
    pos, hit = np.zeros((size, size, 3)), np.zeros((size, size), bool)
    for p in me.polygons:
        if p.material_index != mat: continue
        li = list(p.loop_indices)
        for k in range(1, len(li) - 1):
            q = [li[0], li[k], li[k + 1]]
            t = np.array([[uv[i].uv.x * size, uv[i].uv.y * size] for i in q])
            v = np.array([me.vertices[me.loops[i].vertex_index].co for i in q])
            x0, y0 = np.maximum(np.floor(t.min(0)).astype(int) - 1, 0)
            x1, y1 = np.minimum(np.ceil(t.max(0)).astype(int) + 2, size)
            gx, gy = np.meshgrid(np.arange(x0, x1) + 0.5, np.arange(y0, y1) + 0.5)
            d = (t[1, 1] - t[2, 1]) * (t[0, 0] - t[2, 0]) + (t[2, 0] - t[1, 0]) * (t[0, 1] - t[2, 1])
            if abs(d) < 1e-9: continue
            a = ((t[1, 1] - t[2, 1]) * (gx - t[2, 0]) + (t[2, 0] - t[1, 0]) * (gy - t[2, 1])) / d
            b = ((t[2, 1] - t[0, 1]) * (gx - t[2, 0]) + (t[0, 0] - t[2, 0]) * (gy - t[2, 1])) / d
            c = 1 - a - b
            m = (a > -0.06) & (b > -0.06) & (c > -0.06)
            pos[y0:y1, x0:x1][m] = (a[..., None] * v[0] + b[..., None] * v[1] + c[..., None] * v[2])[m]
            hit[y0:y1, x0:x1] |= m
    return pos, hit


def stroke(a, pos, hit, pts, width, colour, alpha, both=True, soft=0.5, taper=True):
    """A painted line on the face; pts are (x, z) as seen from the front."""
    if len(pts) == 3:
        (ax, az), (bx, bz), (cx, cz) = pts
        bx, bz = 2 * bx - (ax + cx) / 2, 2 * bz - (az + cz) / 2
        pts = [((1 - k) ** 2 * ax + 2 * k * (1 - k) * bx + k * k * cx, (1 - k) ** 2 * az + 2 * k * (1 - k) * bz + k * k * cz) for k in np.linspace(0, 1, 11)]
    for side in ((1, -1) if both else (1,)):
        P = np.array([(x * side, z) for x, z in pts])
        best, along = np.full(hit.shape, 9.0), np.zeros(hit.shape)
        seg = np.linalg.norm(np.diff(P, axis=0), axis=1)
        tot, run = seg.sum(), 0
        X, Z = pos[..., 0], pos[..., 2]
        for i in range(len(P) - 1):
            d = P[i + 1] - P[i]
            k = np.clip(((X - P[i, 0]) * d[0] + (Z - P[i, 1]) * d[1]) / max(1e-12, d @ d), 0, 1)
            r = np.hypot(X - P[i, 0] - k * d[0], Z - P[i, 1] - k * d[1])
            m = r < best
            best[m], along[m] = r[m], ((run + k * seg[i]) / tot)[m]
            run += seg[i]
        w = width * (np.sin(np.pi * np.clip(along, 0.02, 0.98)) ** 0.6 if taper else 1)
        k = (1 - step(w * (1 - soft), w * (1 + soft), best)) * alpha * (hit & (pos[..., 1] < 0.0))
        a[..., :3] = a[..., :3] * (1 - k[..., None]) + srgb(colour) * k[..., None]


# ---------- the base person ----------
class Person:
    def __init__(self, path, name):
        old, imgs = set(bpy.data.objects), set(bpy.data.images)
        bpy.ops.import_scene.vrm(filepath=path)
        new = [o for o in bpy.data.objects if o not in old]
        self.name, self.imgs = name, {i.name: i for i in bpy.data.images if i not in imgs}
        self.arm = next(o for o in new if o.type == "ARMATURE")
        self.body = next(o for o in new if o.type == "MESH" and o.name.startswith("Body"))
        self.face = next(o for o in new if o.type == "MESH" and o.name.startswith("Face"))
        for o in new:
            if o not in (self.arm, self.body, self.face): bpy.data.objects.remove(o, do_unlink=True)
        for o in (self.body, self.face):
            for m in [m for m in o.modifiers if m.type != "ARMATURE"]: o.modifiers.remove(m)
        # Inside the file the person looks the other way: turn the data itself, so that x, y, z mean the same everywhere.
        for o in (self.body, self.face, self.arm):
            M = o.matrix_world.copy()
            if o.type == "MESH": o.data.transform(M, shape_keys=True)
            else: o.data.transform(M)
        for o in (self.arm, self.body, self.face):
            o.matrix_parent_inverse, o.matrix_basis = Matrix.Identity(4), Matrix.Identity(4)
        bpy.context.view_layer.update()
        addon_utils.disable("bl_ext.user_default.vrm")  # it was needed for opening the file only
        self.arm.name, self.body.name, self.face.name = f"{name} bones", f"{name} body", f"{name} face"
        self.bones = {b.name.replace("J_Bip_", ""): b.head_local.copy() for b in self.arm.data.bones}
        self.parts, self.kinds = [self.body, self.face], {o: [m.name for m in o.data.materials] for o in (self.body, self.face)}  # what each paint slot was at first

    def img(self, part): return next(i for n, i in self.imgs.items() if part in n and not any(k in n for k in ("_nml", "_out", "_spe")))
    def slot(self, o, part): return next(n for n, m in enumerate(self.kinds[o]) if part in m)

    def warp(self, fn):
        """Bend the head to another shape; every expression of the face bends with it."""
        for o in (self.face, self.body):
            blocks = o.data.shape_keys.key_blocks if o.data.shape_keys else [None]
            for b in blocks:
                src = b.data if b else o.data.vertices
                c = np.empty(len(src) * 3, np.float32)
                src.foreach_get("co", c)
                src.foreach_set("co", fn(c.reshape(-1, 3).astype(float)).astype(np.float32).ravel())
            o.data.vertices.foreach_set("co", np.array([v.co for v in blocks[0].data], np.float32).ravel()) if blocks[0] else None
            o.data.update()

    def skin_piece(self, name, keep, detail=1):
        """A copy of part of the skin: the start of a piece of clothing."""
        o = self.body.copy()
        o.data = self.body.data.copy()
        o.name = f"{self.name} {name}"
        bpy.context.scene.collection.objects.link(o)
        bm = bmesh.new()
        bm.from_mesh(o.data)
        skin = self.slot(self.body, "SKIN")
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.material_index != skin or not keep(f.calc_center_median())], context="FACES")
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=2e-4)
        bmesh.ops.join_triangles(bm, faces=bm.faces, angle_face_threshold=0.9, angle_shape_threshold=0.9)
        for f in bm.faces: f.smooth, f.material_index = True, 0
        bm.to_mesh(o.data)
        bm.free()
        o.data.materials.clear()
        if detail:
            for m in list(o.modifiers): o.modifiers.remove(m)
            s = o.modifiers.new("fine", "SUBSURF")
            s.levels = detail
            bpy.context.view_layer.objects.active = o
            bpy.ops.object.modifier_apply(modifier="fine")
            self.bind(o)
        self.parts.append(o)
        return o

    def bind(self, o):
        o.parent = self.arm
        m = o.modifiers.new("bones", "ARMATURE")
        m.object = self.arm

    def mesh(self, name, verts, faces, mats, weights=None, slots=None, line=0.0014, from_=None, out="closed"):
        me = bpy.data.meshes.new(name)
        me.from_pydata([tuple(v) for v in verts], [], faces)
        for m in mats: me.materials.append(m)
        for i, p in enumerate(me.polygons): p.use_smooth, p.material_index = True, (slots[i] if slots else 0)
        me.update()
        # the outside of every piece must really be its outside, or it gets no drawn line
        bm = bmesh.new()
        bm.from_mesh(me)
        if out == "closed": bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        elif out == "front": bmesh.ops.reverse_faces(bm, faces=[p for p in bm.faces if p.normal.y > 0])
        elif sum(p.normal.x * p.calc_center_median().x + p.normal.y * p.calc_center_median().y for p in bm.faces) < 0: bmesh.ops.reverse_faces(bm, faces=bm.faces)
        bm.to_mesh(me)
        bm.free()
        o = bpy.data.objects.new(f"{self.name} {name}", me)
        bpy.context.scene.collection.objects.link(o)
        if from_: self.follow(o, from_)
        elif isinstance(weights, str): o.vertex_groups.new(name=weights).add(range(len(verts)), 1, "REPLACE")
        else:
            for i, w in enumerate(weights):
                for b, k in w.items(): (o.vertex_groups.get(b) or o.vertex_groups.new(name=b)).add([i], k, "REPLACE")
        self.bind(o)
        if line: ink_line(o, line)
        self.parts.append(o)
        return o

    def follow(self, o, src):
        """Move with the nearest part of another piece."""
        kd = KDTree(len(src.data.vertices))
        for v in src.data.vertices: kd.insert(v.co, v.index)
        kd.balance()
        names = {g.index: g.name for g in src.vertex_groups}
        for v in o.data.vertices:
            near = kd.find_n(v.co, 3)
            tot = sum(1 / (d + 1e-4) for *_, d in near)
            for _, i, d in near:
                for g in src.data.vertices[i].groups:
                    if g.weight > 0: (o.vertex_groups.get(names[g.group]) or o.vertex_groups.new(name=names[g.group])).add([v.index], g.weight / (d + 1e-4) / tot, "ADD")

    def drop_skin(self, hidden):
        """Take away the skin that is covered, so that it can never show through the clothes."""
        bm = bmesh.new()
        bm.from_mesh(self.body.data)
        skin = self.slot(self.body, "SKIN")
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.material_index == skin and hidden(f.calc_center_median())], context="FACES")
        bm.to_mesh(self.body.data)
        bm.free()

    def drop_material(self, *names):
        bm = bmesh.new()
        bm.from_mesh(self.body.data)
        ids = [n for n, m in enumerate(self.kinds[self.body]) if any(k in m for k in names)]
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.material_index in ids], context="FACES")
        bm.to_mesh(self.body.data)
        bm.free()


# ---------- cloth ----------
def coords(o):
    a = np.empty(len(o.data.vertices) * 3, np.float32)
    o.data.vertices.foreach_get("co", a)
    return a.reshape(-1, 3).astype(float)


def put(o, a): o.data.vertices.foreach_set("co", a.astype(np.float32).ravel()); o.data.update()
def normals(o): return np.array([v.normal for v in o.data.vertices])


class Torso:
    """How far the body reaches in every direction, at every height; from that, how cloth hangs on it."""
    A = 72

    def __init__(self, body, low, high, wide, cy=0.0):
        keep = [tuple(p.vertices) for p in body.data.polygons if abs(p.center.x) < wide(p.center.z) and low - 0.05 < p.center.z < high + 0.05]
        tree = BVHTree.FromPolygons([v.co for v in body.data.vertices], keep)
        self.z, self.cy = np.arange(low, high, 0.01), cy
        self.r = np.full((len(self.z), self.A), np.nan)
        for i, z in enumerate(self.z):
            for j in range(self.A):
                a = 2 * math.pi * j / self.A
                far, at, d = 0, Vector((0, cy, z)), Vector((math.sin(a), -math.cos(a), 0))
                for _ in range(6):
                    h = tree.ray_cast(at, d)
                    if h[0] is None: break
                    far, at = (h[0] - Vector((0, cy, z))).length, h[0] + d * 1e-4
                if far: self.r[i, j] = far
            bad = np.isnan(self.r[i])
            if bad.any() and not bad.all(): self.r[i, bad] = np.interp(np.flatnonzero(bad), np.flatnonzero(~bad), self.r[i, ~bad], period=self.A)
        for i in range(1, len(self.z)):
            if np.isnan(self.r[i]).any(): self.r[i] = self.r[i - 1]

    def hang(self, ease, start, inward, blur=3):
        """Cloth falls straight from the widest place above it, and comes in only slowly."""
        R = self.r + ease
        for i in range(len(self.z) - 2, -1, -1):
            if self.z[i] < start: R[i] = np.maximum(R[i], R[i + 1] - inward * 0.01)
        for _ in range(blur): R = (np.roll(R, 1, 1) + R * 2 + np.roll(R, -1, 1)) / 4
        for _ in range(blur): R[1:-1] = (R[:-2] + R[1:-1] * 2 + R[2:]) / 4
        return R

    def look(self, R, ang, z):
        i = np.clip((z - self.z[0]) / 0.01, 0, len(self.z) - 1.001)
        j = (ang / (2 * math.pi) * self.A) % self.A
        i0, j0 = np.floor(i).astype(int), np.floor(j).astype(int)
        fi, fj, j1 = i - i0, j - j0, (j0 + 1) % self.A
        j0 = j0 % self.A
        return (R[i0, j0] * (1 - fj) + R[i0, j1] * fj) * (1 - fi) + (R[i0 + 1, j0] * (1 - fj) + R[i0 + 1, j1] * fj) * fi

    def angle(self, c): return np.arctan2(c[:, 0], -(c[:, 1] - self.cy))


def ripple(c, amount, size, seed):
    return amount * np.array([noise.noise(Vector((p[0] / size + seed, p[1] / size, p[2] / size * 0.6))) for p in c])


def sleeves(P, c, nor, radius, ease, start):
    """Shape sleeves around the line shoulder, elbow, wrist. radius: list of (x, radius)."""
    s, e, w = P.bones["L_UpperArm"], P.bones["L_LowerArm"], P.bones["L_Hand"]
    x = np.abs(c[:, 0])
    ay, az = np.interp(x, [s.x, e.x, w.x], [s.y, e.y, w.y]), np.interp(x, [s.x, e.x, w.x], [s.z, e.z, w.z])
    dy, dz = c[:, 1] - ay, c[:, 2] - az
    r = np.hypot(dy, dz) + 1e-6
    ang = np.arctan2(dy, dz)
    want = np.maximum(r + ease, np.interp(x, *zip(*radius)))
    # folds: rings that press together in the elbow, long soft ones elsewhere
    want = want + 0.0030 * np.exp(-((x - e.x) / 0.045) ** 2) * np.sin(x * 2 * math.pi / 0.021 + 1.6 * np.sin(ang + 0.6)) * (0.6 + 0.4 * np.cos(ang - 2.6))
    want = want + 0.0009 * np.sin(x * 2 * math.pi / 0.071 + 2.2 * np.sin(ang * 1.0 + 1.1) + 2 * np.sign(c[:, 0])) * step(start, start + 0.08, x) + ripple(c, 0.0055, 0.040, 9.4) * step(start, start + 0.08, x)
    k = step(start, start + 0.05, x)[:, None]
    round_ = np.stack([c[:, 0], ay + dy / r * want, az + dz / r * want], 1)
    return (c + nor * ease) * (1 - k) + round_ * k


def tube(rings, close=False):
    """Skin over a list of rings of points."""
    n = len(rings[0])
    v = [p for r in rings for p in r]
    f = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(len(rings) - 1) for j in range(n)]
    if close: f += [tuple(range(n - 1, -1, -1)), tuple(range((len(rings) - 1) * n, len(rings) * n))]
    return v, f


def on_front(tree, pts, lift, back=False):
    """Lay points (x, z) on the front of a piece of clothing."""
    o = []
    for x, z in pts:
        d = 1 if not back else -1
        h = tree.ray_cast(Vector((x, -d, z)), Vector((0, d, 0)))
        o.append(h[0] + h[1] * lift if h[0] else Vector((x, -0.1 * d, z)))
    return o


def patch(P, name, src, corners, mat, lift=0.002, n=(6, 8), line=0.0009):
    """A thin flat piece on the front: pocket, button strip, badge. corners: (x0, x1, z0, z1)."""
    x0, x1, z0, z1 = corners
    tree = BVHTree.FromPolygons([v.co for v in src.data.vertices], [tuple(p.vertices) for p in src.data.polygons])
    pts = [(mix(x0, x1, i / n[0]), mix(z0, z1, j / n[1])) for j in range(n[1] + 1) for i in range(n[0] + 1)]
    w = n[0] + 1
    f = [(j * w + i, j * w + i + 1, (j + 1) * w + i + 1, (j + 1) * w + i) for j in range(n[1]) for i in range(n[0])]
    if line:
        big = [(x + (line if i % w == n[0] else -line if i % w == 0 else 0), z + (line if i >= len(pts) - w else -line if i < w else 0)) for i, (x, z) in enumerate(pts)]
        P.mesh(name + " edge", on_front(tree, big, lift - 0.0011), f, [bpy.data.materials.get("ink") or toon("ink", INK, flat=True)], from_=src, line=0, out="front")
    return P.mesh(name, on_front(tree, pts, lift), f, [mat], from_=src, line=0, out="front")


def dots(P, name, src, spots, r, mat, lift=0.003, line=0.0007):
    tree = BVHTree.FromPolygons([v.co for v in src.data.vertices], [tuple(p.vertices) for p in src.data.polygons])
    v, f = [], []
    for x, z in spots:
        c = on_front(tree, [(x, z)], lift)[0]
        b = len(v)
        v += [c + Vector((r * math.cos(a), 0, r * math.sin(a))) for a in np.linspace(0, 2 * math.pi, 12, endpoint=False)] + [c + Vector((0, -0.0012, 0))]
        f += [(b + i, b + (i + 1) % 12, b + 12) for i in range(12)]
    return P.mesh(name, v, f, [mat], from_=src, line=line, out="front")


def open_front(o, points):
    """Cut an opening in the front with clean edges. points: (z, half width), from low to high."""
    bm = bmesh.new()
    bm.from_mesh(o.data)
    for (za, a), (zb, b) in zip(points, points[1:]):
        for s in (1, -1):
            near = [q for q in bm.faces if q.calc_center_median().y < 0 and za - 0.03 < q.calc_center_median().z < zb + 0.03 and abs(q.calc_center_median().x) < max(a, b) + 0.04]
            geom = list({e for q in near for e in q.edges} | {v for q in near for v in q.verts}) + near
            bmesh.ops.bisect_plane(bm, geom=geom, dist=1e-5, plane_co=(s * a, 0, za), plane_no=(s * (zb - za), 0, -(b - a)))
    zs, ws = zip(*points)
    gone = [q for q in bm.faces if q.calc_center_median().y < 0 and zs[0] - (0.0 if ws[0] < 0.004 else 9) < q.calc_center_median().z and abs(q.calc_center_median().x) < float(np.interp(q.calc_center_median().z, zs, ws)) - 1e-5]
    bmesh.ops.delete(bm, geom=gone, context="FACES")
    bm.to_mesh(o.data)
    bm.free()


def calm(o, times=2, k=0.4):
    """Take the sharp little errors out of cloth, keep the folds."""
    bm = bmesh.new()
    bm.from_mesh(o.data)
    for _ in range(times): bmesh.ops.smooth_vert(bm, verts=[v for v in bm.verts if not v.is_boundary], factor=k, use_axis_x=True, use_axis_y=True, use_axis_z=True)
    bm.to_mesh(o.data)
    bm.free()


# ---------- hair ----------
class Scalp:
    def __init__(self, P, centre):
        self.c, self.least, self.most = Vector(centre), 0.080, 0.125
        v, f = [], []
        for o in (P.body, P.face):
            b = len(v)
            v += [x.co.copy() for x in o.data.vertices]
            ok = [n for n, m in enumerate(P.kinds[o]) if "SKIN" in m or "HairBack" in m]
            f += [tuple(i + b for i in p.vertices) for p in o.data.polygons if p.material_index in ok and abs(p.center.x) < 0.0925]
        self.tree = BVHTree.FromPolygons(v, f)

    def at(self, d, lift=0.0):
        d = d.normalized()
        far, p = 0, self.c.copy()
        for _ in range(5):
            h = self.tree.ray_cast(p, d)
            if h[0] is None: break
            far, p = (h[0] - self.c).length, h[0] + d * 1e-4
        return self.c + d * (min(max(far, self.least), self.most) + lift)


def lock(pts, scalp, width, thick, v, f):
    """One lock of hair: flat, wide in the middle, pointed at the end."""
    b, n, K = len(v), len(pts), 6
    for i, p in enumerate(pts):
        t = (pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]).normalized()
        out = (p - scalp.c).normalized()
        side = t.cross(out).normalized()
        out = side.cross(t).normalized()
        s = i / (n - 1)
        k = (0.22 + 0.78 * min(1, s / 0.38) ** 0.8) * (1 - max(0, (s - 0.45) / 0.55) ** 1.8) + 0.02
        for a in range(K):
            q = 2 * math.pi * a / K
            v.append(p + side * math.cos(q) * width * k / 2 + out * math.sin(q) * thick * k / 2)
    for i in range(n - 1):
        for a in range(K): f.append((b + i * K + a, b + i * K + (a + 1) % K, b + (i + 1) * K + (a + 1) % K, b + (i + 1) * K + a))
    f += [tuple(b + a for a in range(K - 1, -1, -1)), tuple(b + (n - 1) * K + a for a in range(K))]


def comb(o, S, own=0.28):
    """Shade the hair as one mass: every lock takes most of its light direction from the head."""
    o.data.normals_split_custom_set_from_vertices([((v.co - S.c).normalized() * (1 - own) + v.normal * own).normalized() for v in o.data.vertices])


def roots(P, count, seed):
    """Spread hair roots evenly over the painted hair cap."""
    rnd, me = random.Random(seed), P.body.data
    cap = [p for p in me.polygons if p.material_index == P.slot(P.body, "HairBack")]
    area = [p.area for p in cap]
    out = []
    while len(out) < count:
        best = None
        for _ in range(8):
            p = rnd.choices(cap, area)[0]
            a, b = sorted((rnd.random(), rnd.random()))
            q = [me.vertices[i].co for i in p.vertices[:3]]
            c = q[0] * a + q[1] * (b - a) + q[2] * (1 - b)
            d = min(((c - o).length for o in out), default=1)
            if best is None or d > best[0]: best = (d, c)
        out.append(best[1])
    return out, rnd


# ---------- the two of them ----------
def paint_skin(P, skin, base, marks, parts):
    f, i = P.face, P.slot(P.face, "Face_00_SKIN")
    a = tint(pixels(P.img("Face_00")), base, skin, 1.15)
    pos, hit = places(f, i, a.shape[0])
    for m in marks: stroke(a, pos, hit, *m[0], **m[1])
    if "beard" in parts:
        X, Y, Z = pos[..., 0], pos[..., 1], pos[..., 2]
        z0, zl, much = (*parts["beard"], 0.20)[:3]
        k = step(z0 + 0.012, z0 - 0.012, Z + 0.10 * np.abs(X) ** 1.2 * -1 + 0.0) * hit * (Y < 0.0)
        lips = np.exp(-(((X) / 0.020) ** 2 + ((Z - zl) / 0.006) ** 2) ** 1.5)
        k = k * (1 - lips) * much
        a[..., :3] = a[..., :3] * (1 - k[..., None]) + srgb("#5b4238") * k[..., None]
    if "bristles" in parts:
        colour, much, crisp = parts["bristles"]
        X, Y, Z = np.abs(pos[..., 0]), pos[..., 1], pos[..., 2]
        line = np.interp(X, [0, 0.012, 0.026, 0.040, 0.058, 0.069, 0.076], [1.5555, 1.5555, 1.5480, 1.5340, 1.5390, 1.5600, 1.6020])   # under the nose, around the mouth, up to the ears
        k = step(crisp, -crisp, Z - line) * hit * step(0.002, -0.008, Y)
        k = k * (1 - np.exp(-((X / 0.0205) ** 2 + ((Z - 1.5385) / 0.0062) ** 2) ** 2))                # not on the lips
        k = k * (1 - 0.75 * np.exp(-((X / 0.006) ** 2 + ((Z - 1.5290) / 0.003) ** 2)))
        grain = np.random.default_rng(3).random(k.shape)
        k = np.clip(k * much * (0.72 + 0.56 * grain), 0, 1)
        a[..., :3] = a[..., :3] * (1 - k[..., None]) + srgb(colour) * k[..., None]
    if "calm" in parts:                                          # no red around the eyes, no blush
        s_ = srgb(skin)
        red = np.clip((a[..., 0] / np.maximum(a[..., 1], 0.01)) / (s_[0] / s_[1]) - 1.04, 0, 1) * 5
        k = np.clip(red, 0, parts["calm"]) * hit * (np.abs(pos[..., 2] - 1.605) < 0.045)
        light = a[..., :3].mean(-1, keepdims=True) / s_.mean()
        a[..., :3] = a[..., :3] * (1 - k[..., None]) + np.clip(s_ * (0.35 + 0.65 * light), 0, 1) * k[..., None]
    P.face.data.materials[i] = toon(f"{P.name} face", image=picture(f"{P.name} face", a), shade=(0.78, 0.66, 0.64), edge=0.20, soft=0.05)
    b = tint(pixels(P.img("Body_00")), base, skin, 1.0)
    P.body.data.materials[P.slot(P.body, "SKIN")] = toon(f"{P.name} skin", image=picture(f"{P.name} skin", b), shade=(0.72, 0.58, 0.58), edge=0.34, soft=0.10)
    # brown eyes, dark brows and lashes
    e = pixels(P.img("EyeIris"))
    g = e[..., :3].mean(-1, keepdims=True)
    e = np.concatenate([np.clip(srgb(parts["eyes"]) * (0.25 + 1.9 * g), 0, 1), e[..., 3:]], -1)
    F = P.face.data.materials
    F[P.slot(P.face, "EyeIris")] = toon(f"{P.name} iris", image=picture(f"{P.name} iris", e), alpha=True, flat=True)
    w = pixels(P.img("EyeWhite")).copy()
    w[..., :3] = w[..., :3] * 0.94
    F[P.slot(P.face, "EyeWhite")] = toon(f"{P.name} eye white", image=picture(f"{P.name} eye white", w), alpha=True, flat=True)
    F[P.slot(P.face, "EyeHighlight")] = toon(f"{P.name} glint", image=P.img("EyeHighlight"), alpha=True, flat=True)
    F[P.slot(P.face, "EyeExtra")] = toon(f"{P.name} eye extra", image=P.img("EyeExtra"), alpha=True, flat=True)
    F[P.slot(P.face, "FaceMouth")] = toon(f"{P.name} mouth", image=P.img("FaceMouth"), alpha=True, flat=True)
    for part, colour in (("FaceBrow", parts["brow"]), ("FaceEyelash", "#1d1413"), ("FaceEyeline", "#241614")):
        x = pixels(P.img(part)).copy()
        x[..., :3] = srgb(colour)
        if part == "FaceBrow": x[..., 3] = np.clip(x[..., 3] * 1.6, 0, 1)
        F[P.slot(P.face, part)] = toon(f"{P.name} {part}", image=picture(f"{P.name} {part}", x), alpha=True, flat=True)


def hair_cap(P, colour, grey=None):
    a = pixels(P.img("HairBack"))
    g = a[..., :3].mean(-1, keepdims=True)
    b = np.concatenate([np.clip(srgb(colour) * (0.55 + 1.3 * g), 0, 1), a[..., 3:]], -1)
    P.body.data.materials[P.slot(P.body, "HairBack")] = toon(f"{P.name} hair cap", image=picture(f"{P.name} hair cap", b), alpha=True, edge=0.3)


def shoes(P, colour):
    a = pixels(P.img("Shoes"))
    g = a[..., :3].mean(-1, keepdims=True)
    b = np.concatenate([np.clip(srgb(colour) * (0.6 + 2.2 * g), 0, 1), np.ones_like(g)], -1)
    P.body.data.materials[P.slot(P.body, "Shoes")] = toon(f"{P.name} shoes", image=picture(f"{P.name} shoes", b))


def short_lashes(P, out, keep=0.25, thin=0.6):
    """Pull the outer tips of the lashes in, for every expression."""
    for part in ("FaceEyelash", "FaceEyeline"):
        i = P.slot(P.face, part)
        vs = list({v for p in P.face.data.polygons if p.material_index == i for v in p.vertices})
        for b in P.face.data.shape_keys.key_blocks:
            for s in (1, -1):
                w = [v for v in vs if b.data[v].co.x * s > 0]
                if not w: continue
                edge = [b.data[v].co.z for v in w if abs(b.data[v].co.x) > out - 0.006]
                zm = sum(edge) / len(edge) if edge else 0
                for v in w:
                    co = b.data[v].co
                    over = abs(co.x) - out
                    if over > 0: co.x, co.z = s * (out + over * keep), zm + (co.z - zm) * thin
    P.face.data.vertices.foreach_set("co", np.array([d.co for d in P.face.data.shape_keys.key_blocks[0].data], np.float32).ravel())


def outline_skin(P):
    """No line inside the eyes and the mouth, a finer one on the face."""
    for o, thick in ((P.body, 0.0013), (P.face, 0.0011)):
        g = o.vertex_groups.new(name="line")
        ok = {n for n, m in enumerate(o.data.materials) if m and not any(k in m.name for k in ("iris", "eye", "glint", "mouth", "FaceBrow", "FaceEye", "cap"))}
        g.add(list({v for p in o.data.polygons if p.material_index in ok for v in p.vertices}), 1, "REPLACE")
        ink_line(o, thick, "line")


def eye_warp(c, centre, size, reach):
    """Make the eyes smaller (older faces have smaller eyes): size = how much of the width and the height stays."""
    for s in (1, -1):
        d = np.stack([c[:, 0] - centre[0] * s, c[:, 2] - centre[1]], 1)
        k = np.exp(-((d[:, 0] / reach) ** 2 + (d[:, 1] / (reach * 0.85)) ** 2) ** 1.6) * (c[:, 1] < -0.02)
        c[:, 0] -= d[:, 0] * (1 - size[0]) * k
        c[:, 2] -= d[:, 1] * (1 - size[1]) * k
    return c


def bump(c, at, reach, push):
    d2 = ((c[:, 0] - at[0]) / reach[0]) ** 2 + ((c[:, 2] - at[1]) / reach[1]) ** 2
    c += np.outer(np.exp(-d2) * (c[:, 1] < -0.04), push)
    return c


def man(folder):
    P = Person(os.path.join(folder, "base_male", "files", "Base_Male.vrm"), "man")
    P.drop_material("Tops", "Tie")
    lines = dict(colour="#5a3428")
    paint_skin(P, "#ba8b69", "#f6e0c9", [
        ((((0.0170, 1.5650), (0.0245, 1.5550), (0.0290, 1.5420)), 0.0010, "#6b3d2c", 0.50), {}),
        ((((0.0230, 1.5830), (0.0390, 1.5775), (0.0550, 1.5820)), 0.0009, "#6b3d2c", 0.50), {}),
        ((((0.0220, 1.5800), (0.0390, 1.5745), (0.0560, 1.5800)), 0.0050, "#7d4a3a", 0.22), {"soft": 1.0}),
        ((((-0.0300, 1.6600), (0.0000, 1.6625), (0.0300, 1.6600)), 0.0008, "#6b3d2c", 0.38), {"both": False}),
        ((((-0.0230, 1.6710), (0.0000, 1.6730), (0.0230, 1.6710)), 0.0007, "#6b3d2c", 0.30), {"both": False}),
        ((((0.0690, 1.6000), (0.0770, 1.6040)), 0.0007, "#6b3d2c", 0.45), {}),
        ((((0.0690, 1.5950), (0.0780, 1.5935)), 0.0007, "#6b3d2c", 0.45), {}),
        ((((0.0060, 1.6190), (0.0050, 1.6300)), 0.0008, "#6b3d2c", 0.45), {}),
        ((((0.0660, 1.5700), (0.0560, 1.5450), (0.0480, 1.5300)), 0.0090, "#7d4a3a", 0.20), {"soft": 1.0}),
    ], {"beard": (1.541, 1.5355), "eyes": "#5a3520", "brow": "#241c1a"})

    def older(c):
        head = c[:, 2] > 1.47
        front = step(0.03, -0.05, c[:, 1]) * head
        c = eye_warp(c, (0.039, 1.602), (0.90, 0.80), 0.034)
        down = step(1.582, 1.500, c[:, 2]) * front
        c[:, 2] -= 0.013 * down
        c[:, 0] *= 1 + 0.10 * np.exp(-((c[:, 2] - 1.525) / 0.028) ** 2) * front * step(0.0, 0.05, np.abs(c[:, 0]))
        c[:, 0] *= 1 + 0.30 * np.exp(-((c[:, 2] - 1.500) / 0.017) ** 2) * front
        c = bump(c, (0, 1.569), (0.009, 0.010), (0, -0.0075, -0.0015))
        c = bump(c, (0, 1.588), (0.006, 0.016), (0, -0.0040, 0))
        # fuller brows, a little lower
        return c

    P.warp(older)
    # thicker eyebrows
    i = P.slot(P.face, "FaceBrow")
    vs = list({v for p in P.face.data.polygons if p.material_index == i for v in p.vertices})
    for b in P.face.data.shape_keys.key_blocks:
        for s in (1, -1):
            w = [v for v in vs if b.data[v].co.x * s > 0]
            m = sum(b.data[v].co.z for v in w) / len(w)
            for v in w: b.data[v].co.z = m + (b.data[v].co.z - m) * 1.55 - 0.003
    P.face.data.vertices.foreach_set("co", np.array([d.co for d in P.face.data.shape_keys.key_blocks[0].data], np.float32).ravel())

    short_lashes(P, 0.0580, 0.35, 0.8)

    # ----- shirt: loose, creased, tucked in -----
    cloth = toon("man shirt", "#cfd6d4", shade=(0.72, 0.76, 0.80), edge=0.47, soft=0.02)
    white = toon("man collar", "#e6ebe8", shade=(0.74, 0.78, 0.82), edge=0.45, soft=0.02)
    T = Torso(P.body, 1.00, 1.46, lambda z: 0.17 if z < 1.33 else 0.125)
    BELT = 1.064
    o = P.skin_piece("shirt", lambda c: (BELT + 0.006 < c.z < 1.49 and abs(c.x) < 0.598 and (c.z < (1.476 if c.y > 0.0 else 1.440) or abs(c.x) > 0.08)), 2)
    c, n = coords(o), normals(o)
    R = T.hang(0.012, 1.34, 0.10)
    ang, z = T.angle(c), c[:, 2]
    r = T.look(R, ang, z)
    tuck = T.look(T.r, ang, np.full_like(z, BELT)) + 0.010
    r = mix(tuck - 0.004, r, step(BELT + 0.012, BELT + 0.060, z)) + 0.009 * np.exp(-((z - BELT - 0.058) / 0.020) ** 2) * (0.6 + 0.4 * np.sin(ang * 9))
    # creases: they pull from the armpit to the belly, and gather above the belt
    side = np.abs(np.sin(ang))
    r += 0.0030 * np.sin((z * 1.0 + 0.25 * np.abs(c[:, 0])) * 2 * math.pi / 0.060 + 3 * np.sin(ang * 2 + 0.7)) * step(1.36, 1.22, z) * (0.35 + 0.65 * side)
    r += ripple(c, 0.0045, 0.045, 3.1)
    hung = np.stack([np.sin(ang) * r, T.cy - np.cos(ang) * r, z], 1)
    arms = sleeves(P, c, n, [(0.16, 0.066), (0.25, 0.060), (0.367, 0.054), (0.50, 0.049), (0.575, 0.043), (0.62, 0.037)], 0.009, 0.165)
    k = (step(1.375, 1.325, z) * (np.abs(c[:, 0]) < 0.19))[:, None]
    put(o, arms * (1 - k) + hung * k)
    calm(o)
    open_front(o, [(1.378, 0.0015), (1.480, 0.060)])  # open collar: a V of skin
    o.data.materials.append(cloth)
    ink_line(o, 0.0015)
    shirt = o
    patch(P, "button strip", shirt, (-0.0135, 0.0135, BELT + 0.022, 1.376), cloth, 0.0030, (3, 40), 0.0010)
    dots(P, "buttons", shirt, [(0, z) for z in (1.365, 1.30, 1.235, 1.17)], 0.0048, toon("button", "#f4f5f1", flat=True), 0.0045)
    patch(P, "pocket", shirt, (0.043, 0.106, 1.255, 1.335), cloth, 0.0035, (8, 10), 0.0011)
    # cuffs
    w = P.bones["L_Hand"]
    for s, b in ((1, "J_Bip_L_LowerArm"), (-1, "J_Bip_R_LowerArm")):
        rings = [[Vector((s * x, w.y - 0.001 + rr * 1.02 * math.sin(a), w.z + rr * math.cos(a))) for a in np.linspace(0, 2 * math.pi, 28, endpoint=False)] for x, rr in ((0.560, 0.036), (0.562, 0.0385), (0.580, 0.0390), (0.602, 0.0375), (0.604, 0.0350), (0.590, 0.0340))]
        v, f = tube(rings if s > 0 else [list(reversed(q)) for q in rings])
        P.mesh(f"cuff {'L' if s > 0 else 'R'}", v, f, [white], b)
    collar(P, white, z0=1.452, high=0.030, leaf=0.036, point=0.030, gap=0.40, wide=0.019)
    # belt
    rings = []
    for z_, e in ((BELT - 0.020, 0.010), (BELT - 0.020, 0.013), (BELT + 0.014, 0.013), (BELT + 0.014, 0.009)):
        a = np.linspace(0, 2 * math.pi, 64, endpoint=False)
        rr = T.look(T.r, a, np.full(64, z_)) + e
        rings.append([Vector((math.sin(q) * d, T.cy - math.cos(q) * d, z_)) for q, d in zip(a, rr)])
    v, f = tube([list(r) for r in rings])
    P.mesh("belt", v, f, [toon("man belt", "#2c1c18")], "J_Bip_C_Hips")
    a = math.pi * 0
    front = T.cy - float(T.look(T.r, np.array([0.0]), np.array([BELT]))[0]) - 0.016
    v = [Vector((x, front + y, z_)) for y in (0, 0.004) for x, z_ in ((-0.019, BELT - 0.018), (0.019, BELT - 0.018), (0.019, BELT + 0.012), (-0.019, BELT + 0.012))]
    P.mesh("buckle", v, [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)], [toon("buckle", "#b9b3a4")], "J_Bip_C_Hips", line=0.0009)
    # trousers and shoes come with the base model, in new colours
    t = pixels(P.img("Bottoms"))
    g = t[..., :3].mean(-1, keepdims=True)
    P.body.data.materials[P.slot(P.body, "Bottoms")] = toon("man trousers", image=picture("man trousers", np.concatenate([np.clip(srgb("#4a4f57") * (0.72 + 1.5 * g), 0, 1), np.ones_like(g)], -1)), shade=(0.68, 0.68, 0.76))
    shoes(P, "#3a2620")
    P.drop_skin(lambda c: c.z < 1.345 and abs(c.x) < 0.585 or (c.z < 1.50 and 0.10 < abs(c.x) < 0.585))

    # ----- hair: short, parted on his left, grey at the temples -----
    hair_cap(P, "#2b2524")
    S = Scalp(P, (0, -0.005, 1.640))
    R0, rnd = roots(P, 430, 7)
    V, F, sl = [], [], []
    PART = 0.032
    for p in R0:
        d0 = (p - S.c).normalized()
        if p.z < 1.548 or (abs(p.x) > 0.066 and p.z < 1.615 and p.y < 0.040): continue
        top, sideways, back = step(0.35, 0.75, d0.z), step(0.35, 0.8, abs(d0.x)), step(0.2, 0.8, d0.y)
        fringe = step(-0.040, -0.080, p.y) * step(0.1, 0.4, d0.z)
        top = max(top, float(fringe))
        flow = Vector(((-1 if p.x < PART else 0.9) * 0.9 * top, (0.70 + 0.55 * fringe) * top + 0.55 * sideways * (1 - top), -1.0 * (1 - top) * (0.6 + 0.4 * back)))
        flow += Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-1, 1))) * 0.13
        long_ = mix(mix(0.040, 0.050, back), 0.088, top) * rnd.uniform(0.85, 1.15)
        rise = mix(0.0045, (0.0115 + 0.003 * fringe) * mix(0.45, 1.0, float(step(0.004, 0.030, abs(p.x - PART)))), top)
        n, q, pts = 8, d0, []
        for i in range(n):
            s = i / (n - 1)
            pts.append(S.at(q, 0.0015 + rise * math.sin(math.pi * min(1, 0.02 + s * 0.90)) ** 0.8))
            here = S.at(q)
            tang = flow - q * flow.dot(q)
            q = (here + tang.normalized() * long_ / (n - 1) - S.c).normalized()
        b = len(F)
        lock(pts, S, mix(0.013, 0.020, top) * rnd.uniform(0.85, 1.2), mix(0.0035, 0.0055, top), V, F)
        temple = abs(p.x) > 0.060 and p.z < 1.668 and p.y < 0.050
        sl += [1 if temple and rnd.random() < 0.82 or (rnd.random() < 0.03 and sideways > 0.3) else 0] * (len(F) - b)
    hair = P.mesh("hair", V, F, [toon("man hair", "#2d2726", shade=(0.55, 0.50, 0.56), edge=0.4, shine=0.05), toon("man grey hair", "#8f8d8c", shade=(0.62, 0.60, 0.64), edge=0.4)], "J_Bip_C_Head", sl, 0.0006)
    comb(hair, S)
    outline_skin(P)
    return P


def collar(P, mat, z0, high, leaf, point, gap, wide, slope=0.020):
    """A shirt collar: a band around the neck, folded over, with two points in front."""
    tree = BVHTree.FromPolygons([v.co for v in P.body.data.vertices], [tuple(p.vertices) for p in P.body.data.polygons if abs(p.center.x) < 0.1])
    vv, ff = [], []
    for o in [P.body] + [q for q in P.parts if q.name.split(" ", 1)[1] in ("shirt", "coat")]:
        ff += [tuple(i + len(vv) for i in p.vertices) for p in o.data.polygons]
        vv += [v.co.copy() for v in o.data.vertices]
    clothes = BVHTree.FromPolygons(vv, ff)
    cy, n = P.bones["C_Neck"].y - 0.004, 48
    rows = [[] for _ in range(7)]
    for i in range(n + 1):
        t = -1 + 2 * i / n
        a = t * (math.pi - gap)          # 0 is the back of the neck
        d, fr = Vector((math.sin(a), math.cos(a), 0)), abs(t)
        z = z0 + slope * math.cos(a)
        h = tree.ray_cast(Vector((0, cy, z + 0.012)), d)
        r = ((h[0] - Vector((0, cy, z + 0.012))).length if h[0] else 0.05) + 0.006
        r = min(r, 0.075)
        tip = step(0.55, 1.0, fr)
        down = leaf + point * tip
        for at, (row, (rr, zz)) in enumerate(zip(rows, ((r + 0.004, z - 0.006), (r + 0.002, z + high * 0.5), (r + 0.001, z + high * (1 - 0.35 * tip)), (r + 0.005, z + high * (1 - 0.35 * tip) + 0.002), (r + 0.010 + wide * 0.3, z + high * 0.75 - down * 0.35), (r + 0.012 + wide * 0.8, z + high * 0.75 - down * 0.70), (r + 0.012 + wide * 1.25, z + high * 0.75 - down)))):
            if at > 3:
                hit = clothes.ray_cast(Vector((0, cy, zz)) + d * 0.16, -d)
                close = max(r + 0.004 + 0.003 * (at - 3), 0.16 - hit[3] + 0.0065 if hit[0] else 0)
                rr = mix(min(close, rr), rr, float(step(0.40, 0.58, fr)))
            row.append(Vector((0, cy, zz)) + d * rr + Vector((0, -0.010 * tip * (rr - r) / 0.03, 0)))
    m = n + 1
    v = [p for r in rows for p in r]
    f = [(j * m + i, j * m + i + 1, (j + 1) * m + i + 1, (j + 1) * m + i) for j in range(6) for i in range(n)]
    f = [tuple(reversed(q)) for q in f]
    k = [{"J_Bip_C_Neck": 0.35, "J_Bip_C_UpperChest": 0.65} for _ in v]
    o = P.mesh("collar", v, f, [mat], k, out="around", line=0)
    under = next(q for q in P.parts if q.name.split(" ", 1)[1] in ("shirt", "coat"))
    kd, names = KDTree(len(under.data.vertices)), {g.index: g.name for g in under.vertex_groups}
    for q in under.data.vertices: kd.insert(q.co, q.index)
    kd.balance()
    leaf_ = o.vertex_groups.new(name="leaf")
    for i in range(4 * m, 7 * m):  # the folded part moves with the cloth below it, not with the neck
        part = (0, 0.5, 0.85, 1.0)[i // m - 3]
        for g in o.vertex_groups:
            if g.name != "leaf": g.add([i], k[i].get(g.name, 0) * (1 - part), "REPLACE")
        near = kd.find_n(o.data.vertices[i].co, 3)
        tot = sum(1 / (d + 1e-4) for *_, d in near)
        for _, j, d in near:
            for g in under.data.vertices[j].groups:
                if g.weight > 0: (o.vertex_groups.get(names[g.group]) or o.vertex_groups.new(name=names[g.group])).add([i], part * g.weight / (d + 1e-4) / tot, "ADD")
        leaf_.add([i], 1, "REPLACE")
    # a hidden copy of the shirt without its drawn line keeps the leaf outside
    keep = under.copy()
    keep.name, keep.hide_render = f"{P.name} under collar", True
    for q in [q for q in keep.modifiers if q.name == "ink"]: keep.modifiers.remove(q)
    bpy.context.scene.collection.objects.link(keep)
    w = o.modifiers.new("on the shirt", "SHRINKWRAP")
    w.target, w.wrap_method, w.wrap_mode, w.offset, w.vertex_group = keep, "NEAREST_SURFACEPOINT", "OUTSIDE", 0.0045, "leaf"
    fine = o.modifiers.new("fine", "SUBSURF")
    fine.levels = fine.render_levels = 1
    ink_line(o, 0.0014)
    return o


def trousers(P, o):
    c, n = coords(o), normals(o)
    h, kn, ft = P.bones["L_UpperLeg"], P.bones["L_LowerLeg"], P.bones["L_Foot"]
    s = np.where(c[:, 0] >= 0, 1, -1)
    Z = [ft.z, kn.z, h.z]
    ax, ay = np.interp(c[:, 2], Z, [ft.x + 0.004, kn.x, h.x]) * s, np.interp(c[:, 2], Z, [ft.y, kn.y, h.y])
    dx, dy = c[:, 0] - ax, c[:, 1] - ay
    r = np.hypot(dx, dy) + 1e-6
    a = np.arctan2(dx * s, -dy)
    want = np.maximum(r + 0.007, np.interp(c[:, 2], [0.05, 0.12, 0.30, 0.52, 0.72], [0.053, 0.050, 0.055, 0.061, 0.072]))
    want *= 1 - 0.17 * np.clip(-dx * s / r, 0, 1)  # slimmer on the inner side, so the legs part naturally
    want += (1 - np.clip(-1.6 * dx * s / r, 0, 1)) * (0.0025 * np.exp(-((c[:, 2] - kn.z) / 0.05) ** 2) * np.sin(c[:, 2] * 2 * math.pi / 0.024 + 1.5 * np.sin(a)) + 0.003 * np.exp(-((c[:, 2] - 0.10) / 0.035) ** 2) * np.sin(c[:, 2] * 2 * math.pi / 0.026 + 1.5 * np.sin(a + 1)))
    k = step(0.80, 0.68, c[:, 2])[:, None]
    leg = np.stack([ax + dx / r * want, ay + dy / r * want, c[:, 2]], 1)
    leg[:, 0] = np.where(leg[:, 0] * s < 0.0025, 0.0025 * s, leg[:, 0])
    put(o, (c + n * 0.007) * (1 - k) + leg * k)


def doctor(folder):
    P = Person(os.path.join(folder, "base_female", "files", "Base_Female.vrm"), "doctor")
    P.drop_material("Tops", "Tie", "Bottoms")
    paint_skin(P, "#cd9f7c", "#f8e2cf", [
        ((((0.0165, 1.4120), (0.0240, 1.4030), (0.0280, 1.3890)), 0.0011, "#7d4b38", 0.68), {}),
        ((((0.0280, 1.3830), (0.0300, 1.3760), (0.0290, 1.3690)), 0.0009, "#7d4b38", 0.45), {}),
        ((((-0.0230, 1.5030), (0.0000, 1.5045), (0.0230, 1.5030)), 0.0007, "#8a5640", 0.32), {"both": False}),
        ((((0.0240, 1.4270), (0.0390, 1.4215), (0.0550, 1.4265)), 0.0009, "#8a5640", 0.50), {}),
        ((((0.0230, 1.4240), (0.0390, 1.4185), (0.0550, 1.4240)), 0.0045, "#9c654d", 0.20), {"soft": 1.0}),
        ((((-0.0250, 1.5120), (0.0000, 1.5140), (0.0250, 1.5120)), 0.0007, "#8a5640", 0.34), {"both": False}),
        ((((0.0690, 1.4480), (0.0770, 1.4520)), 0.0007, "#8a5640", 0.45), {}),
        ((((0.0690, 1.4430), (0.0780, 1.4415)), 0.0007, "#8a5640", 0.42), {}),
        ((((0.0215, 1.3840), (0.0245, 1.3770)), 0.0008, "#8a5640", 0.40), {}),
        ((((-0.0150, 1.3885), (0.0000, 1.3870), (0.0150, 1.3885)), 0.0022, "#a8584c", 0.42), {"both": False}),
    ], {"eyes": "#4d2c1c", "brow": "#2e211e"})

    def older(c):
        front = step(0.04, -0.04, c[:, 1]) * (c[:, 2] > 1.33)
        c = eye_warp(c, (0.039, 1.446), (0.88, 0.70), 0.036)
        c[:, 2] -= 0.015 * step(1.430, 1.358, c[:, 2]) * front
        c[:, 0] *= 1 + 0.085 * np.exp(-((c[:, 2] - 1.378) / 0.026) ** 2) * front * step(0.0, 0.05, np.abs(c[:, 0]))
        c = bump(c, (0, 1.416), (0.008, 0.009), (0, -0.0055, -0.001))
        c = bump(c, (0, 1.432), (0.005, 0.014), (0, -0.0028, 0))
        return c

    P.warp(older)
    short_lashes(P, 0.0600, 0.4, 0.8)
    teal = toon("doctor scrubs", "#3f8379", shade=(0.62, 0.66, 0.72), edge=0.46, soft=0.02)
    coat = toon("doctor coat", "#edf1ef", shade=(0.73, 0.78, 0.84), edge=0.47, soft=0.02)
    slate = toon("doctor trousers", "#414753", shade=(0.68, 0.68, 0.76), edge=0.45, soft=0.02)
    T = Torso(P.body, 0.84, 1.33, lambda z: 0.19 if z < 1.17 else 0.105, cy=-0.005)

    def cut(o, gone):
        bm = bmesh.new()
        bm.from_mesh(o.data)
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if gone(f.calc_center_median())], context="FACES")
        bm.to_mesh(o.data)
        bm.free()

    # ----- scrubs top -----
    o = P.skin_piece("scrubs", lambda c: 0.835 < c.z < 1.312 and abs(c.x) < (0.125 if c.z < 1.24 else 0.092 if c.z < 1.292 else 0.055) and not (c.y > 0.02 and c.z > 1.285), 2)
    c, n = coords(o), normals(o)
    ang, z = T.angle(c), c[:, 2]
    r = T.look(T.hang(0.008, 1.20, 0.18), ang, z) + ripple(c, 0.003, 0.05, 1.7) + 0.0018 * np.sin(z * 2 * math.pi / 0.05 + 3 * np.sin(ang)) * step(1.15, 1.02, z)
    k = (step(1.235, 1.185, z))[:, None]
    put(o, (c + n * 0.006) * (1 - k) + np.stack([np.sin(ang) * r, T.cy - np.cos(ang) * r, z], 1) * k)
    calm(o)
    open_front(o, [(1.215, 0.0015), (1.330, 0.080)])
    o.data.materials.append(teal)
    ink_line(o, 0.0013)
    scrubs = o

    # ----- trousers -----
    o = P.skin_piece("trousers", lambda c: 0.055 < c.z < 0.945 and abs(c.x) < 0.25, 1)
    trousers(P, o)
    o.data.materials.append(slate)
    ink_line(o, 0.0014)

    # ----- white coat: body and sleeves -----
    WAIST = 0.93
    o = P.skin_piece("coat", lambda c: WAIST - 0.02 < c.z < 1.318 and abs(c.x) < 0.522 and not (c.z > 1.292 and abs(c.x) < 0.048 and c.y < 0.022), 2)
    c, n = coords(o), normals(o)
    ang, z = T.angle(c), c[:, 2]
    H = T.hang(0.020, 1.21, 0.05, 5)
    r = T.look(H, ang, z) + ripple(c, 0.004, 0.06, 5.2) + 0.0022 * np.sin((z + 0.3 * np.abs(c[:, 0])) * 2 * math.pi / 0.07 + 2 * np.sin(ang * 2)) * step(1.2, 1.05, z)
    hung = np.stack([np.sin(ang) * r, T.cy - np.cos(ang) * r, z], 1)
    arms = sleeves(P, c, n, [(0.12, 0.062), (0.22, 0.058), (0.327, 0.054), (0.45, 0.051), (0.53, 0.049)], 0.014, 0.125)
    k = (step(1.235, 1.185, z) * (np.abs(c[:, 0]) < 0.17))[:, None]
    put(o, arms * (1 - k) + hung * k)
    FRONT = [(0.44, 0.050), (1.09, 0.030), (1.32, 0.074)]
    OPEN = lambda z_: float(np.interp(z_, *zip(*FRONT)))
    calm(o)
    open_front(o, FRONT)
    o.data.materials.append(coat)
    ink_line(o, 0.0015)
    body_coat = o
    cut(scrubs, lambda c: c.z > 1.24 and abs(c.x) > OPEN(c.z) + (0.004 if c.z < 1.275 else -0.006))

    # ----- white coat: the skirt, open in front -----
    rows, w, m = [], [], 72
    zs = np.linspace(WAIST + 0.035, 0.455, 26)
    for i, z_ in enumerate(zs):
        q = max(z_, T.z[0] + 0.02)
        fall = max(0, T.z[0] + 0.02 - z_)
        row = []
        for j in range(m + 1):
            t = -1 + 2 * j / m
            a0 = math.pi * t          # 0 is the back
            a = math.pi - a0
            r = float(T.look(H, np.array([a]), np.array([q]))[0]) - 0.0015 + fall * 0.10
            r += fall * 0.075 * math.sin(a * 7 + 0.6) * (0.4 + 0.6 * abs(math.sin(a)))
            x, y = math.sin(a) * r, T.cy - math.cos(a) * r
            e = OPEN(z_)
            if y < 0 and abs(x) < e: x = e * (-1 if t < 0 else 1)
            row.append(Vector((x, y, z_)))
            g = float(step(0.95, 0.60, z_)) * 0.62
            side = float(np.clip(0.5 + x / 0.11, 0, 1))
            w.append({"J_Bip_C_Hips": 1 - g, "J_Bip_L_UpperLeg": g * side, "J_Bip_R_UpperLeg": g * (1 - side)})
        rows.append(row)
    k = m + 1
    f = [(i * k + j, i * k + j + 1, (i + 1) * k + j + 1, (i + 1) * k + j) for i in range(len(rows) - 1) for j in range(m)]
    sk = P.mesh("coat skirt", [p for r in rows for p in r], f, [coat], w, line=0.0015, out="around")

    # ----- lapels, collar, pocket, badge -----
    tree = BVHTree.FromPolygons([v.co for v in body_coat.data.vertices], [tuple(p.vertices) for p in body_coat.data.polygons])
    for s_ in (1, -1):
        v, f = [], []
        N = 16
        for i in range(N + 1):
            z_ = mix(1.075, 1.292, i / N)
            e = OPEN(z_) + 0.001
            wide = 0.004 + 0.040 * math.sin(math.pi * min(1, i / N * 0.86)) ** 0.8 + (0.012 if 0.70 < i / N < 0.82 else 0)
            for j in range(5): v.append((s_ * (e + wide * j / 4), z_))
        pts = []
        for x, z_ in v:
            h = tree.ray_cast(Vector((x, -1, z_)), Vector((0, 1, 0)))
            y = h[0].y if h[0] and h[0].y < 0.02 else (pts[-1].y if pts else -0.09)
            pts.append(Vector((x, y - 0.0045, z_)))
        f = [(i * 5 + j, i * 5 + j + 1, (i + 1) * 5 + j + 1, (i + 1) * 5 + j) for i in range(N) for j in range(4)]
        if s_ < 0: f = [tuple(reversed(q)) for q in f]
        side_ = "L" if s_ > 0 else "R"
        edge = [Vector((q.x + s_ * (0.0013 if i % 5 == 4 else -0.0013 if i % 5 == 0 else 0), q.y + 0.0012, q.z + (0.0013 if i >= 5 * N else -0.0013 if i < 5 else 0))) for i, q in enumerate(pts)]
        P.mesh(f"lapel edge {side_}", edge, f, [bpy.data.materials["ink"]], from_=body_coat, line=0, out="front")
        P.mesh(f"lapel {side_}", pts, f, [coat], from_=body_coat, line=0, out="front")
    collar(P, coat, z0=1.303, high=0.020, leaf=0.038, point=0.010, gap=0.80, wide=0.024, slope=0.016)
    patch(P, "chest pocket", body_coat, (0.064, 0.110, 1.055, 1.115), coat, 0.0025, (8, 8), 0.0008)
    patch(P, "badge", body_coat, (-0.112, -0.072, 1.085, 1.111), toon("badge", "#f7f8f4", flat=True), 0.0045, (6, 4), 0.0008)
    patch(P, "badge stripe", body_coat, (-0.109, -0.075, 1.101, 1.107), toon("badge stripe", "#3f7f97", flat=True), 0.0060, (6, 2), 0)

    # ----- stethoscope around the neck -----
    path = [(0.052, 1.100, 0), (0.058, 1.150, 0), (0.062, 1.200, 0), (0.064, 1.245, 0), (0.060, 1.285, 0), (0.054, 1.312, 1), (0.040, 1.326, 2), (0.0, 1.334, 3), (-0.040, 1.326, 2), (-0.054, 1.312, 1), (-0.060, 1.285, 0), (-0.064, 1.240, 0), (-0.062, 1.190, 0), (-0.056, 1.130, 0), (-0.050, 1.075, 0), (-0.046, 1.040, 0)]
    pts = []
    everything = [p for p in P.parts if p.name.split(" ", 1)[1] in ("coat", "scrubs", "lapel L", "lapel R", "collar")]
    vv, ff = [], []
    for q in everything:
        b = len(vv)
        vv += [v.co.copy() for v in q.data.vertices]
        ff += [tuple(i + b for i in p.vertices) for p in q.data.polygons]
    allt = BVHTree.FromPolygons(vv, ff)
    ny = P.bones["C_Neck"].y
    for x, z_, k in path:
        if k == 0:
            h = allt.ray_cast(Vector((x, -1, z_)), Vector((0, 1, 0)))
            pts.append(Vector((x, (h[0].y if h[0] else -0.08) - 0.007, z_)))
        else: pts.append(Vector((x, ny + {1: -0.030, 2: 0.030, 3: 0.052}[k], z_)))
    cu = bpy.data.curves.new("tube", "CURVE")
    cu.dimensions, cu.bevel_depth, cu.bevel_resolution, cu.resolution_u = "3D", 0.0042, 3, 8
    sp = cu.splines.new("NURBS")
    sp.points.add(len(pts) - 1)
    for a, b in zip(sp.points, pts): a.co = (*b, 1)
    sp.use_endpoint_u, sp.order_u = True, 4
    tmp = bpy.data.objects.new("tube", cu)
    bpy.context.scene.collection.objects.link(tmp)
    me = bpy.data.meshes.new_from_object(tmp.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    P.mesh("stethoscope", [v.co.copy() for v in me.vertices], [tuple(p.vertices) for p in me.polygons], [toon("rubber", "#2c3540")], from_=body_coat, line=0.0008)
    bpy.data.objects.remove(tmp, do_unlink=True)
    end = pts[-1]
    rings = [[end + Vector((math.cos(a) * rr, y, math.sin(a) * rr - 0.012)) for a in np.linspace(0, 2 * math.pi, 24, endpoint=False)] for y, rr in ((0.004, 0.012), (0.0, 0.0145), (-0.004, 0.0145), (-0.006, 0.010))]
    v, f = tube(rings, True)
    P.mesh("chest piece", v, f, [toon("steel", "#c5cdd0", shade=(0.6, 0.63, 0.7), shine=0.15)], from_=body_coat, line=0.0008)
    shoes(P, "#33262a")
    P.drop_skin(lambda c: (c.z < 1.17 and abs(c.x) < 0.512) or (0.085 < abs(c.x) < 0.512))

    # ----- hair: combed back into a bun, one grey streak -----
    hair_cap(P, "#2c2224")
    S = Scalp(P, (0, 0.010, 1.487))
    bun = Vector((0, 0.72, 0.72)).normalized()
    R0, rnd = roots(P, 400, 11)
    V, F, sl = [], [], []
    for p in R0:
        d0 = (p - S.c).normalized()
        if d0.angle(bun) < 0.25 or (abs(p.x) > 0.070 and p.z < 1.470 and p.y < 0.035): continue
        n, pts = 12, []
        wob = Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-1, 1))) * 0.05
        for i in range(n):
            s_ = i / (n - 1)
            q = d0.slerp(bun, s_ * 0.94) if d0.angle(bun) < 3.0 else d0
            lift = 0.0015 + 0.0085 * math.sin(math.pi * min(1, 0.1 + s_ * 0.85)) * step(-0.2, 0.5, d0.z) + 0.003
            pts.append(S.at(q + wob * math.sin(math.pi * s_), float(lift)))
        b = len(F)
        lock(pts, S, 0.0165 * rnd.uniform(0.8, 1.25), 0.0060, V, F)
        streak = 0.022 < p.x < 0.052 and p.y < -0.030
        temple = abs(p.x) > 0.052 and p.y < 0.030 and p.z < 1.525
        sl += [1 if streak or (temple and rnd.random() < 0.75) or rnd.random() < 0.05 else 0] * (len(F) - b)
    # the bun: a ball wound with locks
    base = S.at(bun, 0.024)
    side, up = Vector((1, 0, 0)), bun.cross(Vector((1, 0, 0))).normalized()
    ball = Scalp.__new__(Scalp)
    ball.c = base
    for i in range(26):
        a0, tilt, pts = i * 2.399, rnd.uniform(-0.8, 0.8), []
        for j in range(11):
            a = a0 + j * 0.30
            h = math.sin(tilt + 0.05 * j)
            rr = 0.031 * math.sqrt(max(0.05, 1 - h * h * 0.75))
            pts.append(base + (side * math.cos(a) + up * math.sin(a)) * rr + bun * 0.026 * h)
        b = len(F)
        lock(pts, ball, 0.017, 0.010, V, F)
        sl += [1 if rnd.random() < 0.12 else 0] * (len(F) - b)
    hair = P.mesh("hair", V, F, [toon("doctor hair", "#30262a", shade=(0.55, 0.50, 0.56), edge=0.4, shine=0.06), toon("doctor grey hair", "#a5a1a3", shade=(0.62, 0.60, 0.64), edge=0.4)], "J_Bip_C_Head", sl, 0.0006)
    comb(hair, S)
    outline_skin(P)
    return P


def nurse(folder):
    """A young woman in a pale blue uniform, hair in a ponytail."""
    P = Person(os.path.join(folder, "base_female", "files", "Base_Female.vrm"), "nurse")
    P.drop_material("Tops", "Tie", "Bottoms")
    paint_skin(P, "#c4926e", "#f8e2cf", [
        ((((0.0240, 1.4270), (0.0390, 1.4215), (0.0550, 1.4265)), 0.0007, "#8a5640", 0.30), {}),
        ((((-0.0150, 1.3960), (0.0000, 1.3945), (0.0150, 1.3960)), 0.0022, "#a8584c", 0.40), {"both": False}),
    ], {"eyes": "#3f2417", "brow": "#241a18"})

    def shape(c):
        front = step(0.04, -0.04, c[:, 1]) * (c[:, 2] > 1.33)
        c = eye_warp(c, (0.039, 1.446), (0.94, 0.84), 0.036)
        c[:, 2] -= 0.005 * step(1.430, 1.358, c[:, 2]) * front
        c = bump(c, (0, 1.416), (0.008, 0.009), (0, -0.0040, -0.001))
        return bump(c, (0, 1.432), (0.005, 0.014), (0, -0.0020, 0))

    P.warp(shape)
    short_lashes(P, 0.0600, 0.4, 0.8)
    blue = toon("nurse uniform", "#a9cbe0", shade=(0.68, 0.74, 0.82), edge=0.46, soft=0.02)
    trim = toon("nurse trim", "#eef4f6", shade=(0.74, 0.78, 0.84), edge=0.46, soft=0.02)
    T = Torso(P.body, 0.84, 1.33, lambda z: 0.19 if z < 1.17 else 0.105, cy=-0.005)

    # ----- top with short sleeves -----
    o = P.skin_piece("top", lambda c: 0.835 < c.z < 1.318 and abs(c.x) < 0.262 and not (c.z > 1.296 and abs(c.x) < 0.052 and c.y < 0.022), 2)
    c, n = coords(o), normals(o)
    ang, z = T.angle(c), c[:, 2]
    r = T.look(T.hang(0.014, 1.20, 0.12, 4), ang, z) + ripple(c, 0.0035, 0.05, 2.9) + 0.0020 * np.sin((z + 0.3 * np.abs(c[:, 0])) * 2 * math.pi / 0.06 + 3 * np.sin(ang)) * step(1.18, 1.02, z)
    arms = sleeves(P, c, n, [(0.12, 0.060), (0.20, 0.060), (0.27, 0.062)], 0.010, 0.125)
    k = (step(1.235, 1.185, z) * (np.abs(c[:, 0]) < 0.17))[:, None]
    put(o, arms * (1 - k) + np.stack([np.sin(ang) * r, T.cy - np.cos(ang) * r, z], 1) * k)
    calm(o)
    open_front(o, [(1.225, 0.0015), (1.330, 0.066)])
    o.data.materials.append(blue)
    ink_line(o, 0.0014)
    top = o
    patch(P, "chest pocket", top, (0.044, 0.098, 1.055, 1.115), blue, 0.0030, (8, 8), 0.0009)
    patch(P, "badge", top, (-0.098, -0.056, 1.085, 1.111), toon("nurse badge", "#f7f8f4", flat=True), 0.0045, (6, 4), 0.0008)
    patch(P, "badge stripe", top, (-0.095, -0.059, 1.101, 1.107), toon("nurse badge stripe", "#3f7f97", flat=True), 0.0060, (6, 2), 0)
    # white bands at the ends of the sleeves
    w = P.bones["L_LowerArm"]
    u = P.bones["L_UpperArm"]
    for s in (1, -1):
        at = lambda x: Vector((0, float(np.interp(x, [u.x, w.x], [u.y, w.y])), float(np.interp(x, [u.x, w.x], [u.z, w.z]))))
        rings = [[Vector((s * x, at(x).y + rr * math.sin(a), at(x).z + rr * math.cos(a))) for a in np.linspace(0, 2 * math.pi, 32, endpoint=False)] for x, rr in ((0.246, 0.060), (0.247, 0.0655), (0.266, 0.0655), (0.267, 0.060), (0.258, 0.058))]
        v, f = tube(rings if s > 0 else [list(reversed(q)) for q in rings])
        P.mesh(f"band {'L' if s > 0 else 'R'}", v, f, [trim], f"J_Bip_{'L' if s > 0 else 'R'}_UpperArm")

    # ----- trousers -----
    o = P.skin_piece("trousers", lambda c: 0.055 < c.z < 0.945 and abs(c.x) < 0.25, 1)
    trousers(P, o)
    o.data.materials.append(toon("nurse trousers", "#93b8d0", shade=(0.68, 0.72, 0.80), edge=0.45, soft=0.02))
    ink_line(o, 0.0014)
    shoes(P, "#d9dfe0")
    P.drop_skin(lambda c: (c.z < 1.17 and abs(c.x) < 0.240) or (0.085 < abs(c.x) < 0.240 and c.z < 1.33))

    # ----- hair: combed back, tied high -----
    hair_cap(P, "#1f191b")
    S = Scalp(P, (0, 0.010, 1.487))
    tie = Vector((0, 0.86, 0.50)).normalized()
    R0, rnd = roots(P, 400, 5)
    V, F = [], []
    for p in R0:
        d0 = (p - S.c).normalized()
        if d0.angle(tie) < 0.20 or (abs(p.x) > 0.070 and p.z < 1.470 and p.y < 0.035): continue
        n, pts = 12, []
        wob = Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-1, 1))) * 0.05
        for i in range(n):
            s_ = i / (n - 1)
            lift = 0.0045 + 0.0085 * math.sin(math.pi * min(1, 0.1 + s_ * 0.85)) * step(-0.2, 0.5, d0.z)
            pts.append(S.at(d0.slerp(tie, s_ * 0.95) + wob * math.sin(math.pi * s_), float(lift)))
        lock(pts, S, 0.0165 * rnd.uniform(0.8, 1.25), 0.0060, V, F)
    base = S.at(tie, 0.012)
    ball = Scalp.__new__(Scalp)
    ball.c = base + Vector((0, -0.05, -0.16))
    for i in range(46):  # the tail: out to the back, then down
        a, q, pts = i * 2.399, math.sqrt((i + 0.5) / 46), []
        dx, dz = math.cos(a) * q, math.sin(a) * q
        for j in range(12):
            s_ = j / 11
            body = 0.012 + 0.021 * math.sin(math.pi * min(1, 0.12 + 0.80 * s_)) * (1 - 0.35 * s_)
            mid = base + Vector((0, 0.058 * math.sin(math.pi * min(0.62, 0.10 + 0.75 * s_)) + 0.004, 0.020 * math.sin(math.pi * min(1, s_ * 2.2)) * (s_ < 0.46) - 0.245 * s_ ** 1.35))
            pts.append(mid + Vector((dx * body, dz * body * (0.9 if s_ > 0.3 else 0.5), dz * body * (0.3 if s_ > 0.3 else 0.8))))
        lock(pts, ball, 0.013, 0.007, V, F)
    hair = P.mesh("hair", V, F, [toon("nurse hair", "#231c1f", shade=(0.55, 0.50, 0.56), edge=0.4, shine=0.07)], "J_Bip_C_Head", None, 0.0006)
    comb(hair, S)
    rings = [[base + tie * h + Vector((math.cos(a) * rr, math.sin(a) * rr * tie.z, -math.sin(a) * rr * tie.y)) for a in np.linspace(0, 2 * math.pi, 20, endpoint=False)] for h, rr in ((-0.004, 0.012), (-0.002, 0.0175), (0.010, 0.0175), (0.012, 0.012))]
    v, f = tube(rings, True)
    P.mesh("hair tie", v, f, [toon("hair tie", "#4f7f97")], "J_Bip_C_Head")
    outline_skin(P)
    return P


def over_shirt(P, T):
    """His slate-blue shirt, worn open."""
    blue, fold = toon("dressed blue", "#6d8499", shade=(0.64, 0.66, 0.74), edge=0.47, soft=0.02), toon("dressed blue fold", "#7f95a9", shade=(0.66, 0.68, 0.76), edge=0.46, soft=0.02)
    o = P.skin_piece("coat", lambda c: 0.885 < c.z < 1.49 and abs(c.x) < 0.598 and (c.z < 1.470 or abs(c.x) > 0.075), 2)
    c, n = coords(o), normals(o)
    ang, z = T.angle(c), c[:, 2]
    r = T.look(T.hang(0.026, 1.34, 0.06, 4), ang, z) + ripple(c, 0.0050, 0.055, 2.2)
    r += 0.0032 * np.sin((z + 0.28 * np.abs(c[:, 0])) * 2 * math.pi / 0.072 + 3 * np.sin(ang * 2 + 1.1)) * step(1.36, 1.18, z) * (0.35 + 0.65 * np.abs(np.sin(ang)))
    arms = sleeves(P, c, n, [(0.16, 0.070), (0.25, 0.064), (0.367, 0.058), (0.50, 0.052), (0.575, 0.046), (0.62, 0.040)], 0.013, 0.165)
    k = (step(1.375, 1.325, z) * (np.abs(c[:, 0]) < 0.19))[:, None]
    put(o, arms * (1 - k) + np.stack([np.sin(ang) * r, T.cy - np.cos(ang) * r, z], 1) * k)
    calm(o)
    open_front(o, [(0.86, 0.082), (1.10, 0.060), (1.36, 0.056), (1.49, 0.072)])
    o.data.materials.append(blue)
    ink_line(o, 0.0015)
    patch(P, "pocket", o, (0.078, 0.128, 1.255, 1.330), fold, 0.0035, (8, 10), 0.0011)
    w = P.bones["L_Hand"]
    for s, b in ((1, "J_Bip_L_LowerArm"), (-1, "J_Bip_R_LowerArm")):
        rings = [[Vector((s * x, w.y - 0.001 + rr * 1.02 * math.sin(a), w.z + rr * math.cos(a))) for a in np.linspace(0, 2 * math.pi, 28, endpoint=False)] for x, rr in ((0.560, 0.038), (0.562, 0.0415), (0.580, 0.0420), (0.602, 0.0400), (0.604, 0.0370), (0.590, 0.0350))]
        v, f = tube(rings if s > 0 else [list(reversed(q)) for q in rings])
        P.mesh(f"cuff {'L' if s > 0 else 'R'}", v, f, [fold], b)
    collar(P, fold, z0=1.455, high=0.028, leaf=0.040, point=0.018, gap=0.78, wide=0.026)


def aarav(folder, out=False):
    """28: messy black hair, light stubble, brown eyes; a white T-shirt and dark track pants, straight out of bed. out: open slate-blue shirt, jeans, white shoes."""
    P = Person(os.path.join(folder, "base_male", "files", "Base_Male.vrm"), "dressed" if out else "aarav")
    P.drop_material("Tops", "Tie")
    paint_skin(P, "#c18f69", "#f6e0c9", [
        ((((0.0240, 1.5820), (0.0390, 1.5770), (0.0550, 1.5815)), 0.0008, "#7a4934", 0.34), {}),
        ((((0.0175, 1.5620), (0.0235, 1.5540), (0.0265, 1.5450)), 0.0008, "#7a4934", 0.26), {}),
    ], {"bristles": ("#3a2a28", 0.40, 0.007), "calm": 0.9, "eyes": "#5c3a22", "brow": "#1c1718"})

    def shape(c):
        front = step(0.03, -0.05, c[:, 1]) * (c[:, 2] > 1.47)
        c = eye_warp(c, (0.039, 1.602), (0.88, 0.74), 0.034)
        c[:, 2] -= 0.016 * step(1.585, 1.500, c[:, 2]) * front                                       # a longer face, a firm jaw and chin
        c[:, 0] *= 1 + 0.12 * np.exp(-((c[:, 2] - 1.522) / 0.028) ** 2) * front * step(0.0, 0.05, np.abs(c[:, 0]))
        c[:, 0] *= 1 + 0.34 * np.exp(-((c[:, 2] - 1.497) / 0.017) ** 2) * front
        c = bump(c, (0, 1.569), (0.010, 0.010), (0, -0.0080, -0.002))
        return bump(c, (0, 1.588), (0.006, 0.016), (0, -0.0045, 0))

    P.warp(shape)
    i = P.slot(P.face, "FaceBrow")
    vs = list({v for p in P.face.data.polygons if p.material_index == i for v in p.vertices})
    for b in P.face.data.shape_keys.key_blocks:
        for s in (1, -1):
            w = [v for v in vs if b.data[v].co.x * s > 0]
            m = sum(b.data[v].co.z for v in w) / len(w)
            for v in w: b.data[v].co.z = m + (b.data[v].co.z - m) * 1.75 - 0.005
    P.face.data.vertices.foreach_set("co", np.array([d.co for d in P.face.data.shape_keys.key_blocks[0].data], np.float32).ravel())
    short_lashes(P, 0.0590, 0.35, 0.8)

    # ----- T-shirt: loose, slept in -----
    white = toon(f"{P.name} shirt", "#e6e5df", shade=(0.70, 0.73, 0.80), edge=0.47, soft=0.02)
    T = Torso(P.body, 0.86 if out else 0.92, 1.46, lambda z: 0.17 if z < 1.33 else 0.125)
    o = P.skin_piece("tee" if out else "shirt", lambda c: 0.955 < c.z < 1.50 and abs(c.x) < (0.122 if out else 0.318) and not (c.z > 1.485 and abs(c.x) < 0.06), 2)
    bm = bmesh.new()
    bm.from_mesh(o.data)
    slope, zc, yc = 0.34, 1.458, P.bones["C_Neck"].y
    near = [q for q in bm.faces if q.calc_center_median().z > 1.415 and abs(q.calc_center_median().x) < 0.115]
    geom = list({e for q in near for e in q.edges} | {v for q in near for v in q.verts}) + near
    bmesh.ops.bisect_plane(bm, geom=geom, dist=1e-5, plane_co=(0, yc, zc), plane_no=(0, -slope, 1))
    bmesh.ops.delete(bm, geom=[q for q in bm.faces if abs(q.calc_center_median().x) < 0.115 and q.calc_center_median().z > zc + slope * (q.calc_center_median().y - yc) + 1e-5], context="FACES")
    bm.to_mesh(o.data)
    bm.free()
    c, n = coords(o), normals(o)
    ang, z = T.angle(c), c[:, 2]
    side = np.abs(np.sin(ang))
    r = T.look(T.hang(0.009 if out else 0.014, 1.34, 0.14 if out else 0.09), ang, z) + ripple(c, 0.0035 if out else 0.0050, 0.050, 5.3)
    r += 0.0032 * np.sin((z + 0.30 * np.abs(c[:, 0])) * 2 * math.pi / 0.066 + 3 * np.sin(ang * 2 + 0.4)) * step(1.36, 1.20, z) * (0.35 + 0.65 * side)
    arms = sleeves(P, c, n, [(0.16, 0.070), (0.24, 0.069), (0.32, 0.071)], 0.009, 0.165)
    k = (step(1.375, 1.325, z) * (np.abs(c[:, 0]) < 0.19))[:, None]
    put(o, arms * (1 - k) + np.stack([np.sin(ang) * r, T.cy - np.cos(ang) * r, z], 1) * k)
    calm(o)
    o.data.materials.append(white)
    ink_line(o, 0.0015)
    # the round neck band
    skin = BVHTree.FromPolygons([v.co for v in P.body.data.vertices], [tuple(p.vertices) for p in P.body.data.polygons if abs(p.center.x) < 0.12])
    rows = [[] for _ in range(5)]
    for j in range(56):
        a = 2 * math.pi * j / 56
        d = Vector((math.sin(a), -math.cos(a), slope * -math.cos(a))).normalized()
        h = skin.ray_cast(Vector((0, yc, zc)), d)
        far = min((h[0] - Vector((0, yc, zc))).length if h[0] else 0.06, 0.092)
        up = Vector((0, -slope, 1)).normalized()
        for row, (e, z_) in zip(rows, ((0.003, 0.007), (0.007, 0.0085), (0.0125, 0.002), (0.0145, -0.0085), (0.008, -0.010))): row.append(Vector((0, yc, zc)) + d * (far + e) + up * z_)
    v, f = tube(rows)
    P.mesh("neck band", v, f, [white], from_=o, line=0.0011, out="around")
    if out: over_shirt(P, T)
    t = pixels(P.img("Bottoms"))
    g = t[..., :3].mean(-1, keepdims=True)
    P.body.data.materials[P.slot(P.body, "Bottoms")] = toon(f"{P.name} legs", image=picture(f"{P.name} legs", np.concatenate([np.clip(srgb("#2f3d5c" if out else "#3a4256") * (0.72 + 1.5 * g), 0, 1), np.ones_like(g)], -1)), shade=(0.68, 0.68, 0.76))
    shoes(P, "#d8d8d2")
    bare = 0.585 if out else 0.285
    P.drop_skin(lambda c: c.z < 1.345 and abs(c.x) < bare or (c.z < (1.50 if out else 1.44) and 0.10 < abs(c.x) < bare))

    # ----- hair: short, wavy, never combed; it falls into his forehead and stands up at the back -----
    hair_cap(P, "#1b171b")
    S = Scalp(P, (0, -0.005, 1.640))
    R0, rnd = roots(P, 440, 11)
    V, F, crown = [], [], Vector((0.16, 0.42, 0.89)).normalized()
    for p in R0:
        d0 = (p - S.c).normalized()
        if p.z < 1.548 or (abs(p.x) > 0.066 and p.z < 1.615 and p.y < 0.040): continue
        top, back = float(step(0.35, 0.75, d0.z)), float(step(0.1, 0.7, d0.y))
        fringe = float(step(-0.030, -0.075, p.y) * step(0.1, 0.4, d0.z))
        wild = Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-1, 1)))
        fringe *= rnd.random() > 0.30 or p.x < -0.010                     # a few strands still fall into his forehead
        flow = (d0 - crown).normalized() * 0.9 * (1 - fringe) + Vector((0, -0.25, 0)) * top * (1 - fringe) + Vector((0, 0, -0.75)) * (1 - top) * (1 - fringe) + Vector((0.95, 0.55, 0.45)) * fringe + wild * 0.34   # in front it goes up and to the side: his forehead is free
        long_ = mix(mix(0.040, 0.050, back), 0.074, top) * rnd.uniform(0.78, 1.18)
        rise = mix(mix(0.006, 0.010, back), 0.017 + 0.007 * fringe, top) * rnd.uniform(0.65, 1.35)
        m, q, pts, bend = 9, d0, [], rnd.uniform(0, 6.28)
        for i in range(m):
            s = i / (m - 1)
            here = S.at(q)
            tang = (flow - q * flow.dot(q)).normalized()
            wave = q.cross(tang) * 0.0065 * math.sin(s * 6.6 + bend) * s
            pts.append(S.at(q, 0.0015 + rise * math.sin(math.pi * min(1, 0.03 + s * mix(0.72, 0.84, fringe))) ** 0.8) + wave)
            q = (here + tang * long_ / (m - 1) - S.c).normalized()
        wide = mix(0.0150, 0.0225, top) * rnd.uniform(0.8, 1.25)
        if any(abs(q.x) > 0.060 and 1.555 < q.z < 1.634 and -0.016 < q.y < 0.050 for q in pts[4:]): continue      # its tip would come out of the ear
        lock(pts, S, wide, mix(0.0050, 0.0075, top), V, F)
    hair = P.mesh("hair", V, F, [toon(f"{P.name} hair", "#221d22", shade=(0.52, 0.48, 0.58), edge=0.4, shine=0.07)], "J_Bip_C_Head", None, 0.0006)
    comb(hair, S, 0.34)
    outline_skin(P)
    P.arm.pose.bones["J_Bip_C_Head"].scale = (0.90,) * 3   # a grown man: the head is smaller against the body
    return P


# ---------- poses and pictures ----------
def turn(P, bone, axis, deg):
    b = P.arm.pose.bones["J_Bip_" + bone]
    h = b.matrix.translation.copy()
    b.matrix = Matrix.Translation(h) @ Matrix.Rotation(math.radians(deg), 4, axis) @ Matrix.Translation(-h) @ b.matrix
    bpy.context.view_layer.update()


def stand(P):
    for s, k in (("L", 1), ("R", -1)):
        turn(P, f"{s}_Shoulder", "Y", 6 * k)
        turn(P, f"{s}_UpperArm", "Y", 73 * k)
        turn(P, f"{s}_LowerArm", "X", -14)
        turn(P, f"{s}_LowerArm", "Y", 4 * k)
        for f in ("Index", "Middle", "Ring", "Little"):
            for j in (1, 2, 3): turn(P, f"{s}_{f}{j}", "Y", (9 + 2 * j) * k)


def face(P, **keys):
    for b in P.face.data.shape_keys.key_blocks:
        short = b.name.split("Fcl_")[-1]
        if short in keys: b.value = keys[short]


if __name__ == "__main__":
    parts, out, who = sys.argv[sys.argv.index("--") + 1:][:3]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("bl_ext.user_default.vrm", default_set=True)
    P = {"man": man, "doctor": doctor, "nurse": nurse, "aarav": aarav}[who](parts)
    bpy.ops.outliner.orphans_purge(do_recursive=True)
    print("RESULT", who, "parts", len(P.parts), "faces", sum(len(o.data.polygons) for o in P.parts), flush=True)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(os.path.join(out, f"{who}.blend")))
