# The things of the hospital scenes: the diary with pages that turn, the clear bag, spectacles, phone, handkerchief, the wall clock.
import math, os
import bpy, bmesh
import numpy as np
from mathutils import Matrix, Quaternion, Vector
from act import FPS, clamp, mix, rad, soft
from people import INK, ink_line, lin, toon
import film

W, H = 0.125, 0.155                  # one page of the diary
BLOCK, STACK, COVER = 0.0080, 0.0035, 0.0024   # thickness: pages right, pages left, cover


def image(name):
    p = os.path.join(film.HERE, "pictures", name + ".png")
    i = bpy.data.images.load(p, check_existing=True)
    if not i.packed_file: i.pack()
    return i


def mat(name, *a, **k): return bpy.data.materials.get(name) or toon(name, *a, **k)


def mesh(name, verts, faces, mats, slots=None, uv=None, line=0.0008, smooth=False):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in verts], [], faces)
    for m in mats: me.materials.append(m)
    for i, p in enumerate(me.polygons): p.use_smooth, p.material_index = smooth, slots[i] if slots else 0
    if uv:
        lay = me.uv_layers.new(name="uv")
        for p in me.polygons:
            for li in p.loop_indices: lay.data[li].uv = uv[me.loops[li].vertex_index]
    me.update()
    o = film.add_object(name, me)
    if line: ink_line(o, line)
    return o


def slab(name, x0, x1, y0, y1, z0, z1, mats, top=None, line=0.0008, under=None):
    """A flat box. top, under: material numbers for the upper and lower face, with the picture upright."""
    v = [(x, y, z) for z in (z0, z1) for y in (y0, y1) for x in (x0, x1)]
    f = [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (1, 3, 7, 5), (3, 2, 6, 7), (2, 0, 4, 6)]
    o = mesh(name, v, f, mats, [under or 0, top or 0, 0, 0, 0, 0], line=line)
    lay = o.data.uv_layers.new(name="uv")
    for p in o.data.polygons:
        for li in p.loop_indices:
            q = o.data.vertices[o.data.loops[li].vertex_index].co
            lay.data[li].uv = ((q.x - x0) / (x1 - x0), (q.y - y0) / (y1 - y0))
    return o


def empty(name):
    o = film.add_object(name, None)
    o.rotation_mode = "QUATERNION"
    return o


def child(o, parent):
    o.parent = parent
    return o


class Diary:
    """Lies flat: the spine is the y axis (its middle is 0,0,0), the right half goes to +x, z is up, the top of the page is +y.
    opened(f, k): 0 closed, 1 open. leaves turn with turned(f, number, k)."""
    def __init__(self, right="title", leaves=()):
        red, dark, page = mat("diary cover", image=image("cover"), shade=(0.62, 0.55, 0.62)), mat("diary edge", "#6b272b", shade=(0.62, 0.55, 0.62)), mat("page edge", "#eadfc6", shade=(0.80, 0.74, 0.72))
        self.root = empty("diary")
        paper = mat("page " + right, image=image(right), shade=(0.82, 0.77, 0.76), edge=0.30)
        blank = mat("page blank", image=image("blank"), shade=(0.82, 0.77, 0.76), edge=0.30)
        self.back = child(slab("diary back", 0, W + 0.004, -H / 2 - 0.004, H / 2 + 0.004, 0, COVER, [dark], line=0.0009), self.root)
        self.block = child(slab("diary pages", 0.001, W, -H / 2, H / 2, COVER, COVER + BLOCK, [page, paper], 1, line=0.0006), self.root)
        self.hinge = child(empty("diary hinge"), self.root)
        self.front = child(slab("diary front", 0, W + 0.004, -H / 2 - 0.004, H / 2 + 0.004, 0, COVER, [dark, red], 1, line=0.0009), self.hinge)
        # the pages on the left: seen from inside, so their picture is mirrored back
        self.left = child(slab("diary left pages", 0.001, W, -H / 2, H / 2, -STACK, 0, [page, blank], None, 0.0006, 1), self.hinge)
        for d in self.left.data.uv_layers.active.data: d.uv = (1 - d.uv[0], d.uv[1])
        self.spine = child(slab("diary spine", -0.0022, 0.0005, -H / 2 - 0.004, H / 2 + 0.004, 0, 1, [dark], line=0.0006), self.root)
        self.leaves = [self.leaf(n, i, len(leaves)) for i, n in enumerate(leaves)]

    def leaf(self, name, number, count):
        """A page that bends while it turns: 17 shapes from lying right to lying left."""
        N, S = 18, 17
        front, blank = image(name), image("blank")
        m = bpy.data.materials.get("leaf " + name) or toon("leaf " + name, image=front, shade=(0.82, 0.77, 0.76), edge=0.30)
        t = m.node_tree
        if not t.nodes.get("other side"):
            a = next(n for n in t.nodes if n.type == "TEX_IMAGE")
            b, g, x, uv, sep, com = (t.nodes.new(n) for n in ("ShaderNodeTexImage", "ShaderNodeNewGeometry", "ShaderNodeMix", "ShaderNodeUVMap", "ShaderNodeSeparateXYZ", "ShaderNodeCombineXYZ"))
            b.name, b.image, x.data_type = "other side", blank, "RGBA"
            flip = t.nodes.new("ShaderNodeMath")
            flip.operation, flip.inputs[0].default_value = "SUBTRACT", 1
            for p, q in ((uv.outputs[0], sep.inputs[0]), (sep.outputs[0], flip.inputs[1]), (flip.outputs[0], com.inputs[0]), (sep.outputs[1], com.inputs[1]), (com.outputs[0], b.inputs[0])): t.links.new(p, q)
            targets = [l.to_socket for l in a.outputs[0].links]
            t.links.new(g.outputs["Backfacing"], x.inputs[0]); t.links.new(a.outputs[0], x.inputs[6]); t.links.new(b.outputs[0], x.inputs[7])
            for q in targets: t.links.new(x.outputs[2], q)
        def shape(k):
            pts, x, z = [], 0.001, 0.0
            for i in range(N + 1):
                pts.append((x, z))
                u = (i + 0.5) / N
                a = math.pi * clamp(k + 0.42 * math.sin(math.pi * k) * (u - 0.45))
                x, z = x + math.cos(a) * W / N, z + math.sin(a) * W / N
            return pts
        base = COVER + BLOCK + 0.0004
        def grid(k):
            low = mix(base + 0.0006 * (count - 1 - number), COVER + STACK + 0.0004 + 0.0006 * number, k)  # the next page lies below, the turned one too
            return [Vector((x, y, z + low)) for y in (-H / 2, H / 2) for x, z in shape(k)]
        v = grid(0)
        f = [(i, i + 1, i + N + 2, i + N + 1) for i in range(N)]
        uv = [(i / N, r) for r in (0, 1) for i in range(N + 1)]
        o = child(mesh("leaf " + name, v, f, [m], uv=uv, line=0, smooth=True), self.root)
        o.shape_key_add(name="k0")
        for j in range(1, S):
            q = o.shape_key_add(name=f"k{j}")
            for d, p in zip(q.data, grid(j / (S - 1))): d.co = p
        o["shapes"] = S - 1
        return o

    def turned(self, f, number, k):
        o, n = self.leaves[number], self.leaves[number]["shapes"]
        x = clamp(k) * n
        for j in range(1, n + 1):
            b = o.data.shape_keys.key_blocks[f"k{j}"]
            b.value = max(0, 1 - abs(x - j))
            b.keyframe_insert("value", frame=f)

    @staticmethod
    def tip(k, side=0.5):
        """Where the outer edge of a turning page is; side 0..1 along the page (0 = bottom)."""
        N, x, z = 18, 0.001, 0.0
        for i in range(N):
            u = (i + 0.5) / N
            a = math.pi * clamp(k + 0.42 * math.sin(math.pi * k) * (u - 0.45))
            x, z = x + math.cos(a) * W / N, z + math.sin(a) * W / N
        return Vector((x, (side - 0.5) * H, z + COVER + BLOCK))

    def opened(self, f, k):
        self.hinge.location = (0, 0, mix(COVER + BLOCK + STACK, COVER, soft(k, 0, 1)))
        self.hinge.rotation_quaternion = Quaternion((0, 1, 0), -math.pi * k)
        self.spine.scale = (1, 1, mix(2 * COVER + BLOCK + STACK, COVER, soft(k, 0.2, 1)))
        self.hinge.keyframe_insert("location", frame=f)
        self.hinge.keyframe_insert("rotation_quaternion", frame=f)
        self.spine.keyframe_insert("scale", frame=f)

    def at(self, f, M):
        self.root.location, self.root.rotation_quaternion = M.to_translation(), M.to_quaternion()
        self.root.keyframe_insert("location", frame=f)
        self.root.keyframe_insert("rotation_quaternion", frame=f)


def glass(name, tint, clear, rim):
    """See-through plastic or glass: faint in the middle, stronger where it is seen at an angle."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    t = m.node_tree
    t.nodes.clear()
    lw, rng, e, see, mx, out = (t.nodes.new(n) for n in ("ShaderNodeLayerWeight", "ShaderNodeMapRange", "ShaderNodeEmission", "ShaderNodeBsdfTransparent", "ShaderNodeMixShader", "ShaderNodeOutputMaterial"))
    lw.inputs[0].default_value = 0.35
    rng.inputs[3].default_value, rng.inputs[4].default_value = clear, rim
    e.inputs[0].default_value = lin(tint)
    for a, b in ((lw.outputs["Facing"], rng.inputs[0]), (rng.outputs[0], mx.inputs[0]), (see.outputs[0], mx.inputs[1]), (e.outputs[0], mx.inputs[2]), (mx.outputs[0], out.inputs[0])): t.links.new(a, b)
    m.surface_render_method = "BLENDED"
    return m


def wire(name, points, r, material, closed=False, line=0.0):
    cu = bpy.data.curves.new(name, "CURVE")
    cu.dimensions, cu.bevel_depth, cu.bevel_resolution, cu.resolution_u = "3D", r, 2, 6
    sp = cu.splines.new("NURBS")
    sp.points.add(len(points) - 1)
    for a, b in zip(sp.points, points): a.co = (*b, 1)
    sp.use_endpoint_u, sp.order_u, sp.use_cyclic_u = not closed, 3, closed
    tmp = bpy.data.objects.new(name, cu)
    bpy.context.scene.collection.objects.link(tmp)
    me = bpy.data.meshes.new_from_object(tmp.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(tmp, do_unlink=True)
    me.materials.clear()
    me.materials.append(material)
    for p in me.polygons: p.use_smooth = True
    o = film.add_object(name, me)
    if line: ink_line(o, line)
    return o


def spectacles():
    root, frame_, lens = empty("spectacles"), mat("spectacle frame", "#2b2422"), glass("spectacle glass", "#eef7f8", 0.16, 0.45)
    for s in (1, -1):
        ring = [(s * 0.030 + 0.0215 * math.cos(a) * (1.06 if abs(math.cos(a)) > 0.5 else 1), 0, 0.0175 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 16, endpoint=False)]
        child(wire("rim", ring, 0.0014, frame_, True), root)
        child(mesh("glass", [(x, 0, z) for x, _, z in ring], [tuple(range(16))], [lens], line=0), root)
        child(wire("side piece", [(s * 0.053, 0, 0.006), (s * 0.055, 0.004, 0.006), (s * 0.052, 0.060, 0.007), (s * 0.050, 0.100, 0.004), (s * 0.049, 0.118, -0.010)], 0.0013, frame_), root)
    child(wire("bridge", [(-0.0085, 0, 0.004), (0, -0.001, 0.009), (0.0085, 0, 0.004)], 0.0014, frame_), root)
    return root


def phone():
    root = empty("phone")
    child(slab("phone body", -0.034, 0.034, -0.070, 0.070, 0, 0.008, [mat("phone", "#26292e"), mat("phone screen", "#41505a", flat=True)], line=0.0009), root)
    child(slab("phone glass", -0.030, 0.030, -0.060, 0.062, 0.008, 0.0084, [mat("phone screen", "#41505a", flat=True)], line=0), root)
    child(mesh("phone glint", [(-0.028, 0.060, 0.0087), (-0.028, 0.004, 0.0087), (0.010, 0.060, 0.0087)], [(0, 1, 2)], [mat("phone glint", "#66757e", flat=True)], line=0), root)
    return root


def handkerchief():
    root = empty("handkerchief")
    for i in range(3): child(slab("cloth", -0.045 + 0.002 * i, 0.045 - 0.001 * i, -0.033 + 0.001 * i, 0.033 - 0.002 * i, 0.004 * i, 0.004 * i + 0.0036, [mat("cloth white", "#f3f1ea"), mat("handkerchief", image=image("hanky"))], 1, line=0.0007), root)
    return root


class Bag:
    """A clear bag with a zip. Hangs from 0,0,0 (the middle of the upper edge); its front looks to -y."""
    WIDE, DEEP = 0.255, 0.265

    def __init__(self, diary=True):
        self.root = empty("bag")
        clear = glass("bag plastic", "#e6f2f3", 0.13, 0.62)
        n, m = 14, 14
        def sheet(side):
            v = []
            for j in range(m + 1):
                for i in range(n + 1):
                    a, b = i / n * 2 - 1, j / m
                    fat = 0.030 * (1 - abs(a) ** 3.0) * math.sin(math.pi * min(1, b * 0.80 + 0.02)) ** 0.8
                    wide = self.WIDE / 2 * (0.94 + 0.08 * b - 0.05 * max(0, b - 0.85) / 0.15)
                    crease = 0.0025 * math.sin(a * 7 + b * 9) * (1 - abs(a)) * b
                    v.append((a * wide, side * (0.0012 + fat + crease), -b * self.DEEP + 0.010 * a * a * (b > 0.98)))
            f = [(j * (n + 1) + i, j * (n + 1) + i + 1, (j + 1) * (n + 1) + i + 1, (j + 1) * (n + 1) + i) for j in range(m) for i in range(n)]
            return child(mesh("bag sheet", v, f if side > 0 else [tuple(reversed(q)) for q in f], [clear], line=0, smooth=True), self.root), v
        self.behind, _ = sheet(1)
        self.before, v = sheet(-1)
        for o in (self.behind, self.before): o.visible_shadow = False
        k = n + 1
        rim = [v[j * k] for j in range(m + 1)] + [v[m * k + i] for i in range(1, k)] + [v[j * k + n] for j in range(m - 1, -1, -1)]
        child(wire("bag edge", [(x, 0, z) for x, _, z in rim], 0.0009, mat("bag edge", "#5d7679", flat=True)), self.root)
        child(slab("zip", -self.WIDE / 2 * 0.95, self.WIDE / 2 * 0.95, -0.0028, 0.0028, -0.010, 0.006, [mat("zip", "#8fb4c0")], line=0.0009), self.root)
        shine = glass("bag shine", "#ffffff", 0.62, 0.62)
        for a, b0, b1, w in ((-0.80, 0.10, 0.62, 0.0035), (-0.68, 0.12, 0.34, 0.0028), (0.78, 0.30, 0.72, 0.0035), (0.35, 0.90, 0.955, 0.0)):
            if not w: continue
            q = []
            for i in range(9):
                b = mix(b0, b1, i / 8)
                fat = 0.030 * (1 - abs(a) ** 3.0) * math.sin(math.pi * min(1, b * 0.80 + 0.02)) ** 0.8
                x = a * self.WIDE / 2 * (0.94 + 0.08 * b)
                ww = w * math.sin(math.pi * (0.08 + 0.84 * i / 8))
                q += [(x - ww, -0.0040 - fat, -b * self.DEEP), (x + ww, -0.0040 - fat, -b * self.DEEP)]
            o = child(mesh("shine", q, [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(8)], [shine], line=0), self.root)
            o.visible_shadow = False
        # what is in it; everything stands on the lower edge, leaning a little
        def put(o, x, y, z, *turns):
            q = Quaternion()
            for ax, d in turns: q = Quaternion(ax, rad(d)) @ q
            child(o, self.root).location = (x, y, z)
            o.rotation_quaternion = q
            return o
        X, Y, Z = (1, 0, 0), (0, 1, 0), (0, 0, 1)
        put(handkerchief(), -0.055, 0.006, -0.212, (X, 90), (Y, -4))
        put(phone(), -0.062, -0.004, -0.150, (X, 90), (Y, 14))
        put(spectacles(), 0.020, -0.018, -0.118, (X, -14), (Y, 7))
        self.diary = None
        if diary:
            self.diary = Diary()
            self.diary.opened(0, 0)
            d = self.diary.root
            d.parent = self.root
            q = Quaternion(Y, rad(6)) @ Quaternion(X, rad(90))
            d.location, d.rotation_quaternion = Vector((-0.030, 0.014, -0.162)), q

    def at(self, f, M):
        self.root.location, self.root.rotation_quaternion = M.to_translation(), M.to_quaternion()
        self.root.keyframe_insert("location", frame=f)
        self.root.keyframe_insert("rotation_quaternion", frame=f)


def clock(centre, turn, r=0.17):
    """The wall clock; looks along its own +z. Returns the function that sets its hands (degrees)."""
    root = empty("clock")
    root.location, root.rotation_quaternion = centre, turn
    def disc_(name, rr, z0, z1, m, top=None, line=0.0):
        N = 96
        v = [(rr * math.cos(a), rr * math.sin(a), z) for z in (z0, z1) for a in np.linspace(0, 2 * math.pi, N, endpoint=False)]
        f = [tuple(range(N - 1, -1, -1)), tuple(range(N, 2 * N))] + [(i, (i + 1) % N, N + (i + 1) % N, N + i) for i in range(N)]
        o = mesh(name, v, f, m, [0, top or 0] + [0] * N, uv=[(0.5 + 0.5 * math.cos(a), 0.5 + 0.5 * math.sin(a)) for _ in (0, 1) for a in np.linspace(0, 2 * math.pi, N, endpoint=False)], line=line)
        return child(o, root)
    rim = mat("clock rim", "#3a4a4c", shade=(0.62, 0.66, 0.70))
    disc_("clock body", r, 0, 0.020, [rim], line=0.0016)
    ring = [[(q * math.cos(a), q * math.sin(a), z) for a in np.linspace(0, 2 * math.pi, 96, endpoint=False)] for q, z in ((r * 0.905, 0.022), (r * 0.905, 0.034), (r * 0.94, 0.038), (r * 0.985, 0.034), (r, 0.020))]
    v = [p for q in ring for p in q]
    f = [(j * 96 + i, j * 96 + (i + 1) % 96, (j + 1) * 96 + (i + 1) % 96, (j + 1) * 96 + i) for j in range(4) for i in range(96)]
    child(mesh("clock ring", v, [tuple(reversed(q)) for q in f], [rim], smooth=True, line=0.0), root)
    disc_("clock face", r * 0.915, 0.0201, 0.0212, [rim, mat("clock face", image=image("clock"), flat=True)], 1)
    dark, red = mat("clock hand", "#28383a", flat=True), mat("clock second", "#a8382f", flat=True)
    grey = glass("clock hand shade", "#24383a", 0.30, 0.30)
    def hand(name, tail, tip, wide, z, m):
        k = r / 0.2 * 0.001
        w = wide * k / 2
        n = 7
        v = [(w * math.cos(a), -tail * k + w * math.sin(a), 0) for a in np.linspace(math.pi, 2 * math.pi, n)] + [(w * math.cos(a), tip * k + w * math.sin(a), 0) for a in np.linspace(0, math.pi, n)]
        o = child(mesh(name, v, [tuple(range(2 * n))], [m], line=0), root)
        o.location.z, o.rotation_mode = z, "XYZ"
        return o
    hands = [hand("hour hand", 18, 86, 13, 0.0232, dark), hand("minute hand", 24, 136, 9, 0.0240, dark), hand("second hand", 40, 152, 4.4, 0.0256, red)]
    shades = [hand("hand shade", *q, 0.0218 + 0.0003 * i, grey) for i, q in enumerate(((18, 86, 13), (24, 136, 9), (40, 152, 4.4)))]
    disc_("clock middle", r * 0.055, 0.0258, 0.0272, [red])
    def set_(f, *angles):
        for h, q, a in zip(hands, shades, angles):
            for o in (h, q):
                o.rotation_euler.z = -rad(a)
                o.keyframe_insert("rotation_euler", frame=f)
            q.location.x, q.location.y = 0.0035, -0.0055
    return set_
