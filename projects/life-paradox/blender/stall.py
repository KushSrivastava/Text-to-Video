# The roadside tea stall as a real 3D set, in metres: x along the road, y away from the camera (the road lies behind the stall), z up.
# The friends stand in front of its left end, near 0,0.5. The seller stands behind the counter. Traffic is added in street.py.
# Run: blender -b --factory-startup --python stall.py -- <stall.blend> [picture.png]
import math, os, random, sys
import bpy
from mathutils import Vector, noise
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import corridor as c
from corridor import box, disc, paint, rgb
from flat import cloth

KERB, ROAD, FAR, WALLS = 3.3, -0.12, 10.6, 12.6      # y of the kerb, height of the road, y of the other kerb, y of the houses
TOP = 0.95                                          # the counter
COUNTER = (0.86, 3.05, 0.62, 1.55)                  # x from, x to, y from, y to


def words(text, x, y, z, size, mat, turn=(math.pi / 2, 0, 0)):
    cu = bpy.data.curves.new("words", "FONT")
    cu.body, cu.size, cu.align_x, cu.align_y, cu.extrude = text, size, "CENTER", "CENTER", 0.004
    o = bpy.data.objects.new("words", cu)
    o.location, o.rotation_euler = (x, y, z), turn
    o.data.materials.append(mat)
    bpy.context.scene.collection.objects.link(o)
    bpy.context.view_layer.objects.active = o
    o.select_set(True)
    bpy.ops.object.convert(target="MESH")
    bpy.context.object.select_set(False)


def crown(x, y, z, r, mat, seed, n=7):
    """The leaves of a tree: a few lumpy balls."""
    rnd = random.Random(seed)
    for i in range(n):
        a, k = rnd.uniform(0, 6.28), rnd.uniform(0.2, 0.75)
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=4, radius=r * rnd.uniform(0.45, 0.68), location=(x + math.cos(a) * r * k, y + math.sin(a) * r * k * 0.8, z + rnd.uniform(-0.28, 0.42) * r))
        o = bpy.context.object
        for v in o.data.vertices: v.co *= 1 + 0.20 * noise.noise(v.co * 3.2 / r + Vector((i * 3.1, seed, 0))) + 0.10 * noise.noise(v.co * 8 / r + Vector((i, seed, 4)))
        for p in o.data.polygons: p.use_smooth = True
        o.data.materials.append(mat)
        o.name = "leaves"


def trunk(x, y, h, r, mat):
    v, f, N = [], [], 12
    for j in range(8):
        k = j / 7
        for i in range(N):
            a = 2 * math.pi * i / N
            q = r * (1.35 - 0.6 * k + 0.35 * max(0, 0.15 - k) / 0.15) * (1 + 0.10 * math.sin(3 * a + k * 4))
            v.append((x + 0.12 * math.sin(k * 2.2) + q * math.cos(a), y + q * math.sin(a), h * k))
    f = [(j * N + i, j * N + (i + 1) % N, (j + 1) * N + (i + 1) % N, (j + 1) * N + i) for j in range(7) for i in range(N)]
    cloth("trunk", v, f, mat, 0)


def house(x0, x1, high, wall, rnd, y=WALLS, shop=None, turn=1):
    """A house front across the road: a shop below, balconies and windows above."""
    trim, glass, dark = paint("house trim", "#d9d2c2", 0.9), paint("house glass", "#5c7079", 0.3), paint("house dark", "#4c4a48", 0.9)
    box(x0, x1, y, y + 4, 0, high, wall)
    box(x0 - 0.05, x1 + 0.05, y - 0.12, y + 0.1, high, high + 0.18, trim)
    wide = x1 - x0
    if shop:
        name, board, ink = shop
        box(x0 + 0.25, x1 - 0.25, y - 0.05, y, 0.1, 2.35, dark)
        for i in range(int((wide - 0.5) / 0.16)): box(x0 + 0.27 + i * 0.16, x0 + 0.38 + i * 0.16, y - 0.07, y - 0.05, 1.55 if rnd.random() < 2 else 0, 2.3, paint("shutter", "#8b9497", 0.6))
        for i in range(int((wide - 0.6) / 0.42)): box(x0 + 0.34 + i * 0.42, x0 + 0.68 + i * 0.42, y - 0.30, y - 0.06, 0.1, rnd.uniform(0.5, 1.15), paint(f"goods {i % 5}", ("#a5744a", "#6f8a77", "#b08f58", "#7c6a80", "#94564a")[i % 5]))
        box(x0 + 0.15, x1 - 0.15, y - 0.16, y - 0.04, 2.45, 3.05, paint("board " + name, board, 0.6))
        words(name, (x0 + x1) / 2, y - 0.17, 2.74, 0.40, paint("board ink " + name, ink, 0.6))
        box(x0 + 0.1, x1 - 0.1, y - 1.1, y, 2.36, 2.41, paint("awning " + name, board, 0.9))
    z = 3.6
    while z + 1.6 < high:
        n = max(1, int(wide / 1.7))
        for i in range(n):
            a = x0 + wide * (i + 0.5) / n
            box(a - 0.48, a + 0.48, y - 0.05, y, z - 0.05, z + 1.30, trim)
            box(a - 0.40, a + 0.40, y - 0.06, y, z + 0.03, z + 1.22, glass)
            box(a - 0.015, a + 0.015, y - 0.075, y, z + 0.03, z + 1.22, trim)
            if rnd.random() < 0.5:
                box(a - 0.62, a + 0.62, y - 0.75, y, z - 0.18, z - 0.08, trim)
                for k in range(9): box(a - 0.60 + k * 0.148, a - 0.585 + k * 0.148, y - 0.74, y - 0.725, z - 0.08, z + 0.72, dark)
                box(a - 0.62, a + 0.62, y - 0.755, y - 0.71, z + 0.72, z + 0.76, dark)
                if rnd.random() < 0.6: box(a - 0.3, a + 0.25, y - 0.78, y - 0.76, z + 0.05, z + 0.74, paint(f"washing {i % 3}", ("#b7bfc4", "#a86a5b", "#6f8799")[i % 3], 0.95))
        z += 2.9


def street():
    box(-30, 30, -6, KERB, -0.10, 0, paint("pavement", "#a79e90", 0.95))
    joint = paint("pavement joint", "#8d8477", 0.95)
    for i in range(-60, 61): box(i * 0.5 - 0.005, i * 0.5 + 0.005, -6, KERB, 0, 0.0015, joint)
    for i in range(-12, 7): box(-30, 30, i * 0.5 - 0.005, i * 0.5 + 0.005, 0, 0.0015, joint)
    for i in range(-30, 30): box(i, i + 0.98, KERB, KERB + 0.16, -0.12, 0.03, paint("kerb a", "#d8d3c6", 0.9) if i % 2 else paint("kerb b", "#5d5c59", 0.9))
    box(-40, 40, KERB + 0.16, FAR, ROAD - 0.05, ROAD, paint("road", "#6b6c6d", 0.95))
    for i in range(-14, 14): box(i * 2.6, i * 2.6 + 1.3, 6.94, 7.06, ROAD, ROAD + 0.002, paint("road line", "#cfcbbd", 0.9))
    for i in range(-30, 30): box(i, i + 0.98, FAR, FAR + 0.16, -0.12, 0.03, paint("kerb a", "#d8d3c6", 0.9) if i % 2 else paint("kerb b", "#5d5c59", 0.9))
    box(-40, 40, FAR + 0.16, WALLS + 0.2, -0.1, 0, paint("far pavement", "#9c9487", 0.95))
    rnd, x = random.Random(6), -23.0
    shops = [("TAILOR", "#47616f", "#f0e9d8"), ("GENERAL STORE", "#a3553f", "#f5ecd8"), ("BOOKS", "#50705c", "#f2ead6"), ("MEDICAL", "#e9e5d8", "#3f7a5b"), ("MOBILE REPAIR", "#3f5578", "#f0e9d8"), ("SWEETS", "#b98436", "#fff5df"), ("HARDWARE", "#6a5a50", "#f0e6d0")]
    walls = ["#c9b79a", "#b9c0b4", "#d3c3ae", "#b5a392", "#c6c8c4", "#cfae94", "#aab4b6"]
    for i in range(11):
        w = rnd.uniform(3.7, 5.2)
        house(x, x + w - 0.06, rnd.choice([6.6, 7.4, 9.4, 10.2]), paint(f"house {i % 7}", walls[i % 7], 0.95), rnd, shop=shops[i % 7])
        x += w
    # both ends of the street, far away
    for s in (-1, 1):
        for i in range(5):
            a = s * (27 + 3.5 * i)
            box(min(a, a + s * 3), max(a, a + s * 3), -7 + 4.4 * i + (8 if i > 1 else 0), -3 + 4.4 * i + (8 if i > 1 else 0), 0, 6 + 1.3 * (i % 3), paint(f"house {(i + 2) % 7}", walls[(i + 2) % 7], 0.95))
            for k in range(4): box(a - s * 0.04 - 0.02, a - s * 0.04 + 0.02, -6.6 + 4.4 * i + (8 if i > 1 else 0) + k * 0.95, -6.0 + 4.4 * i + (8 if i > 1 else 0) + k * 0.95, 2.4, 3.6, paint("house glass", "#5c7079", 0.3))
    # the wall on the near side (left out when the camera stands behind it)
    box(-30, 30, -3.4, -3.2, 0, 2.3, paint("yard wall", "#bda98c", 0.95), name="near wall")
    box(-30, 30, -3.44, -3.16, 2.3, 2.42, paint("yard wall top", "#a08d73", 0.95), name="near wall")
    for i, a in enumerate((-9.5, -6.2, 6.4, 10.5)):
        trunk(a, -4.6, 3.0, 0.16, paint("bark", "#6d5a49", 0.95))
        crown(a, -4.6, 4.0, 1.9, paint("leaves b", "#6d8258", 0.95), 20 + i, 6)
    box(-60, 60, 45, 45.2, -5, 40, paint("sky", "#d3dfe3", 1, 0.86), name="sky")
    for s in (-1, 1): box(min(s * 48, s * 48.2), max(s * 48, s * 48.2), -30, 46, -5, 40, paint("sky", "#d3dfe3", 1, 0.86), name="sky")
    # trees on both pavements
    bark, leaf = paint("bark", "#6d5a49", 0.95), paint("leaves a", "#71895a", 0.95)
    for i, (a, b, h, r) in enumerate(((-4.3, 2.75, 3.3, 1.9), (5.6, 2.8, 3.1, 1.8), (-9.5, 11.4, 3.6, 2.0), (2.6, 11.5, 3.4, 1.9), (12, 11.4, 3.5, 2.1), (-15, 2.8, 3.4, 2.0))):
        trunk(a, b, h, 0.15, bark)
        crown(a, b, h + 1.1, r, leaf if i % 2 else paint("leaves b", "#6d8258", 0.95), i, 8)
    # the pole and its wires
    pole = paint("pole", "#8b8880", 0.9)
    for a in (-7.4, 7.9): disc(a, 3.05, 3.5, 0.07, pole, (0, 0, 0), 7.0); box(a - 0.6, a + 0.6, 3.01, 3.09, 6.3, 6.38, pole)
    for k, h in enumerate((6.38, 6.38, 5.9)):
        for a0, a1 in ((-7.4, 7.9), (-24, -7.4), (7.9, 24)):
            for j in range(16):
                u, w = j / 16, (j + 1) / 16
                z = lambda q: h - 0.55 * 4 * q * (1 - q)
                xa, xb, y_ = a0 + (a1 - a0) * u, a0 + (a1 - a0) * w, 3.05 + 0.0
                me = bpy.data.meshes.new("wire")
                off = (-0.5, 0.5, 0)[k] * 0.02
                me.from_pydata([(xa, y_ + off, z(u)), (xb, y_ + off, z(w)), (xb, y_ + off, z(w) + 0.014), (xa, y_ + off, z(u) + 0.014)], [], [(0, 1, 2, 3)])
                me.materials.append(paint("wire", "#4d4c4b", 0.9))
                bpy.context.scene.collection.objects.link(bpy.data.objects.new("wire", me))


def stall():
    x0, x1, y0, y1 = COUNTER
    wood, blue, dark, tin = paint("stall wood", "#8a6547", 0.7), paint("stall blue", "#4f7d8c", 0.6), paint("stall dark", "#59402f", 0.7), paint("tin", "#b4b9b8", 0.35, 0, 0.35)
    box(x0 + 0.05, x1 - 0.05, y0 + 0.06, y1 - 0.05, 0.16, TOP - 0.03, blue, 0.01)
    for i in range(7): box(x0 + 0.10 + i * 0.295, x0 + 0.35 + i * 0.295, y0 + 0.045, y0 + 0.062, 0.24, 0.86, paint("stall panel", "#5b8a99", 0.6), 0.008)
    box(x0, x1, y0, y1, TOP - 0.035, TOP, tin, 0.006)
    for a in (x0 + 0.06, x1 - 0.06):
        for b in (y0 + 0.08, y1 - 0.08): box(a - 0.028, a + 0.028, b - 0.028, b + 0.028, 0, 2.32, dark, 0.004)
    for a in (x0 + 0.35, x1 - 0.35): disc(a, y0 + 0.10, 0.20, 0.20, paint("wheel", "#3c3a3a", 0.8), (math.pi / 2, 0, 0), 0.05); disc(a, y0 + 0.07, 0.20, 0.06, tin, (math.pi / 2, 0, 0), 0.05)
    # the cloth roof, striped, sagging a little
    N, M, v = 30, 10, []
    for j in range(M + 1):
        for i in range(N + 1):
            a, b = i / N, j / M
            v.append((x0 - 0.30 + (x1 - x0 + 0.60) * a, y0 - 0.55 + (y1 - y0 + 0.85) * b, 2.30 + 0.20 * b - 0.07 * math.sin(math.pi * ((a * 3) % 1)) - 0.05 * math.sin(math.pi * b)))
    f = [(j * (N + 1) + i, j * (N + 1) + i + 1, (j + 1) * (N + 1) + i + 1, (j + 1) * (N + 1) + i) for j in range(M) for i in range(N)]
    o = cloth("roof", v, f, paint("roof a", "#b65c45", 0.95))
    o.data.materials.append(paint("roof b", "#e2d6bd", 0.95))
    for k, p in enumerate(o.data.polygons): p.material_index = ((k % N) // 2) % 2
    q = []
    for i in range(N + 1):
        a = i / N
        for z in (0, 1): q.append((x0 - 0.30 + (x1 - x0 + 0.60) * a, y0 - 0.555, 2.305 - 0.07 * math.sin(math.pi * ((a * 3) % 1)) - z * (0.16 + 0.035 * abs(math.sin(math.pi * a * N / 4)))))
    o = cloth("roof edge", q, [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(N)], paint("roof a", "#b65c45", 0.95))
    o.data.materials.append(paint("roof b", "#e2d6bd", 0.95))
    for k, p in enumerate(o.data.polygons): p.material_index = (k // 2) % 2
    # the board
    box(1.45, 2.45, y0 + 0.020, y0 + 0.046, 0.34, 0.76, paint("chalk board", "#3b4441", 0.95), 0.004)
    words("CHAI  10", 1.95, y0 + 0.016, 0.62, 0.17, paint("chalk", "#ece6d6", 0.95))
    words("BISCUIT  5", 1.95, y0 + 0.016, 0.44, 0.10, paint("chalk", "#ece6d6", 0.95))
    # shelf under the roof, with packets
    box(x0 + 0.06, x1 - 0.06, y1 - 0.20, y1 - 0.02, 1.86, 1.885, wood, 0.003)
    rnd = random.Random(3)
    a = x0 + 0.12
    while a < x1 - 0.25:
        w = rnd.uniform(0.07, 0.13)
        box(a, a + w, y1 - 0.18, y1 - 0.05, 1.885, 1.885 + rnd.uniform(0.11, 0.22), paint(f"packet {int(a * 7) % 6}", ("#b5483a", "#d1a544", "#4d7a63", "#466a8c", "#a8713d", "#d9d2c0")[int(a * 7) % 6], 0.6), 0.004)
        a += w + rnd.uniform(0.01, 0.05)
    # glass jars with biscuits
    for i, (a, b, col) in enumerate(((2.55, 0.95, "#c08a4e"), (2.72, 1.02, "#a8693c"), (2.89, 0.94, "#d3aa67"), (2.66, 1.26, "#b97f45"), (2.86, 1.25, "#8d5a38"))):
        disc(a, b, TOP + 0.085, 0.066, paint(f"biscuits {i}", col, 0.9), (0, 0, 0), 0.15)
        disc(a, b, TOP + 0.095, 0.074, paint("jar", "#cfd9d6", 0.15), (0, 0, 0), 0.012)
        disc(a, b, TOP + 0.175, 0.060, paint(f"lid {i % 2}", ("#b5483a", "#4d7a63")[i % 2], 0.5), (0, 0, 0), 0.03)
    # the stove and a big pan
    box(1.72, 2.30, 0.86, 1.34, TOP, TOP + 0.10, paint("stove", "#5a5d5f", 0.5), 0.008)
    for a in (1.86, 2.15): disc(a, 1.10, TOP + 0.11, 0.085, paint("burner", "#2f3032", 0.6), (0, 0, 0), 0.02)
    disc(1.86, 1.10, TOP + 0.19, 0.125, paint("pan", "#9aa0a0", 0.35, 0, 0.4), (0, 0, 0), 0.14)
    disc(1.86, 1.10, TOP + 0.262, 0.116, paint("boiling tea", "#a8693f", 0.5), (0, 0, 0), 0.004)
    box(1.60, 1.75, 1.085, 1.115, TOP + 0.225, TOP + 0.245, dark, 0.004)
    # the gas bottle beside the stall, a crate, a bucket
    disc(3.34, 1.15, 0.30, 0.16, paint("gas", "#a8483c", 0.5), (0, 0, 0), 0.56)
    disc(3.34, 1.15, 0.62, 0.07, paint("gas", "#a8483c", 0.5), (0, 0, 0), 0.08)
    for k in range(4): box(3.10, 3.62, 0.34, 0.72, 0.05 + 0.085 * k, 0.11 + 0.085 * k, wood, 0.003)
    # the bench at the edge of the pavement, for the guests
    box(-3.15, -1.65, 2.20, 2.52, 0.42, 0.46, wood, 0.006)
    for a in (-3.0, -1.8): box(a - 0.03, a + 0.03, 2.24, 2.48, 0, 0.42, dark, 0.004)
    c.soft_shadow(2.0, 1.05, 1.6, 0.85, 0.72).location.z = 0.006
    c.soft_shadow(-2.4, 2.36, 0.95, 0.36, 0.62).location.z = 0.006


def light():
    w = bpy.context.scene.world.node_tree.nodes["Background"].inputs
    w[0].default_value, w[1].default_value = rgb("#cdd7da"), 0.62
    d = bpy.data.lights.new("day sun", "SUN")
    d.energy, d.angle, d.color = 2.5, 0.06, (1.0, 0.95, 0.86)
    o = bpy.data.objects.new("day sun", d)
    o.rotation_euler = (math.radians(44), 0, math.radians(-34))
    bpy.context.scene.collection.objects.link(o)


if __name__ == "__main__":
    out = sys.argv[sys.argv.index("--") + 1:]
    s = c.scene()
    street()
    stall()
    light()
    c.camera(1150, 640, 330, 1.5)
    s.camera.location = (-0.3, -5.2, 1.5)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(out[0]))
    print("RESULT stall, objects", len(s.objects), flush=True)
    if len(out) > 1:
        for o in s.objects:
            if o.name.startswith("near wall"): o.hide_render = True
        s.render.resolution_percentage = 60
        s.render.filepath = os.path.abspath(out[1])
        bpy.ops.render.render(write_still=True)
        s.camera.location, s.camera.rotation_euler = (0.9, 0.0, 1.5), (math.pi / 2, 0, math.radians(72))
        for o in s.objects: o.hide_render = False
        s.render.filepath = os.path.abspath(out[1]).replace(".png", "-left.png")
        bpy.ops.render.render(write_still=True)
        s.camera.location, s.camera.rotation_euler = (-1.0, -0.3, 1.5), (math.pi / 2, 0, math.radians(-70))
        s.render.filepath = os.path.abspath(out[1]).replace(".png", "-right.png")
        bpy.ops.render.render(write_still=True)
