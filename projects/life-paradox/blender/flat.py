# Aarav's rented room as a real 3D set, in metres: x across, y away from the camera, z up. The bed stands with its head at the back wall,
# the bedside table (made in morning.py) on his right side, the window in the left wall.
# Run: blender -b --factory-startup --python flat.py -- <flat.blend> [picture.png]
import math, os, random, sys
import bpy
from mathutils import Vector, noise
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import corridor as c
from corridor import box, disc, paint, rgb

LEFT, RIGHT, BACK, NEAR, HIGH = -1.95, 1.95, 2.25, -2.4, 2.75
WINDOW = (0.55, 1.65, 0.95, 2.10)          # y from, y to, z from, z to
MATTRESS = 0.47


def cloth(name, v, f, mat, fine=1):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(p) for p in v], [], f)
    me.materials.append(mat)
    for p in me.polygons: p.use_smooth = True
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    if fine:
        s = o.modifiers.new("fine", "SUBSURF")
        s.levels = s.render_levels = fine
    return o


def cushion(name, at, wide, deep, high, mat, seed=0.0, turn=0.0, tilt=0.0, creases=0.010):
    """A stuffed bag: pillow, or a heap of clothes."""
    N, v, f = 26, [], []
    for side in (1, -1):
        for j in range(N + 1):
            for i in range(N + 1):
                a, b = i / N * 2 - 1, j / N * 2 - 1
                k = max(0, (1 - abs(a) ** 2.8) * (1 - abs(b) ** 2.8)) ** 0.5
                n = noise.noise(Vector((a * 2.2 + seed, b * 2.2, side))) + 0.5 * noise.noise(Vector((a * 5 + seed, b * 5, side + 3)))
                x, y, z = a * wide / 2 * (1 - 0.06 * b * b), b * deep / 2 * (1 - 0.06 * a * a), side * k * high / 2 * (1 if side > 0 else 0.55) + creases * n * k
                y, z = y * math.cos(tilt) - z * math.sin(tilt), y * math.sin(tilt) + z * math.cos(tilt)
                v.append((at[0] + x * math.cos(turn) - y * math.sin(turn), at[1] + x * math.sin(turn) + y * math.cos(turn), at[2] + z))
    w = N + 1
    for s in (0, 1):
        for j in range(N):
            for i in range(N):
                q = (s * w * w + j * w + i, s * w * w + j * w + i + 1, s * w * w + (j + 1) * w + i + 1, s * w * w + (j + 1) * w + i)
                f.append(q if s == 0 else q[::-1])
    return cloth(name, v, f, mat, 0)


def hanging_shirt(x, y, z, mat, dark):
    """His slate-blue shirt on a hook."""
    N, M, v, f = 16, 22, [], []
    for j in range(M + 1):
        b = j / M
        half = 0.045 + 0.15 * min(1, b / 0.16) ** 0.7 + 0.015 * b
        for i in range(N + 1):
            a = i / N * 2 - 1
            fold = 0.016 * math.sin(a * 9 + 1.2 * math.sin(b * 4)) * min(1, b * 3) + 0.010 * noise.noise(Vector((a * 3, b * 5, 2)))
            v.append((x + a * half, y - 0.030 - 0.030 * (1 - a * a) - fold, z - 0.60 * b - 0.03 * a * a * (b < 0.2)))
    f = [(j * (N + 1) + i, (j + 1) * (N + 1) + i, (j + 1) * (N + 1) + i + 1, j * (N + 1) + i + 1) for j in range(M) for i in range(N)]
    cloth("shirt on the hook", v, f, mat)
    for s in (1, -1):
        v = []
        for j in range(15):
            b = j / 14
            for i in range(9):
                a = i / 8 * 2 - 1
                v.append((x + s * (0.165 + 0.055 * b + a * 0.048), y - 0.030 - 0.026 * (1 - a * a) - 0.008 * math.sin(a * 5 + b * 7), z - 0.055 - 0.50 * b - 0.02 * a * s))
        cloth("sleeve on the hook", v, [(j * 9 + i, (j + 1) * 9 + i, (j + 1) * 9 + i + 1, j * 9 + i + 1) for j in range(14) for i in range(8)], mat)
    box(x - 0.004, x + 0.004, y - 0.065, y, z - 0.012, z - 0.004, dark, 0.002)


def room():
    wall, trim, wood, dark = paint("flat wall", "#c9c5ba", 0.95), paint("flat trim", "#a9a598", 0.8), paint("bed wood", "#7d5c45", 0.55), paint("dark wood", "#59402f", 0.55)
    box(LEFT, RIGHT, NEAR, BACK, -0.05, 0, paint("flat floor", "#8f867b", 0.7))
    for i in range(1, 9): box(LEFT, RIGHT, NEAR + i * 0.52 - 0.003, NEAR + i * 0.52 + 0.003, 0, 0.0012, paint("floor joint", "#746c62"))
    for i in range(1, 8): box(LEFT + i * 0.52 - 0.003, LEFT + i * 0.52 + 0.003, NEAR, BACK, 0, 0.0012, paint("floor joint", "#746c62"))
    box(LEFT, RIGHT, NEAR, BACK, HIGH, HIGH + 0.1, paint("flat ceiling", "#d8d5cb", 0.95))
    box(LEFT - 0.1, RIGHT + 0.1, BACK, BACK + 0.12, 0, HIGH, wall)
    box(RIGHT, RIGHT + 0.12, NEAR, BACK, 0, HIGH, wall)
    y0, y1, z0, z1 = WINDOW
    for q in ((NEAR, y0, 0, HIGH), (y1, BACK, 0, HIGH), (y0, y1, 0, z0), (y0, y1, z1, HIGH)): box(LEFT - 0.12, LEFT, *q, wall)
    for q in ((y0 - 0.05, y0 + 0.01, z0, z1), (y1 - 0.01, y1 + 0.05, z0, z1), (y0, y1, z0 - 0.05, z0), (y0, y1, z1, z1 + 0.05), ((y0 + y1) / 2 - 0.02, (y0 + y1) / 2 + 0.02, z0, z1), (y0, y1, 1.50, 1.53)): box(LEFT - 0.04, LEFT + 0.03, *q, trim, 0.004)
    box(LEFT, RIGHT, BACK - 0.014, BACK, 0, 0.09, trim)
    box(RIGHT - 0.014, RIGHT, NEAR, BACK, 0, 0.09, trim)
    # the bed
    for x in (-0.52, 0.52):
        box(x - 0.03, x + 0.03, 0.05, 2.18, 0.20, 0.33, wood, 0.008)
        for y in (0.10, 2.12): box(x - 0.035, x + 0.035, y - 0.035, y + 0.035, 0, 0.36, dark, 0.006)
    box(-0.55, 0.55, 2.13, 2.19, 0.20, 0.98, wood, 0.015)
    for x in (-0.36, -0.12, 0.12, 0.36): box(x - 0.09, x + 0.09, 2.118, 2.14, 0.52, 0.90, dark, 0.006)
    box(-0.50, 0.50, 0.08, 2.12, 0.26, MATTRESS, paint("mattress", "#cfcabd", 0.95), 0.045)
    cushion("pillow", (0.02, 1.88, MATTRESS + 0.055), 0.66, 0.40, 0.15, paint("pillow", "#d9d9d3", 0.95), 1.3, 0.05, 0.10, 0.014)
    # a chair that carries the laundry
    x, y = 1.36, 1.62
    for a in (-0.19, 0.19):
        for b in (-0.18, 0.18): box(x + a - 0.018, x + a + 0.018, y + b - 0.018, y + b + 0.018, 0, 0.92 if b > 0 else 0.43, dark, 0.004)
    box(x - 0.22, x + 0.22, y - 0.21, y + 0.21, 0.42, 0.455, wood, 0.01)
    box(x - 0.20, x + 0.20, y + 0.17, y + 0.195, 0.62, 0.90, wood, 0.01)
    for i, (dx, dy, z, w, d, h, col, turn) in enumerate(((0.02, -0.02, 0.50, 0.50, 0.44, 0.17, "#5d6b7a", 0.2), (-0.07, 0.02, 0.60, 0.42, 0.38, 0.15, "#b9b4a6", -0.5), (0.08, -0.04, 0.69, 0.38, 0.34, 0.14, "#8d5146", 0.7), (0.00, 0.03, 0.77, 0.30, 0.30, 0.11, "#6f7d63", 0.1))):
        cushion("laundry", (x + dx, y + dy, z), w, d, h, paint(f"laundry {i}", col, 0.95), 3.7 * i, turn, 0.12 * (-1) ** i, 0.040)
    o = cushion("sleeve over the chair", (x - 0.17, y - 0.12, 0.40), 0.13, 0.40, 0.045, paint("laundry 0", "#5d6b7a", 0.95), 8.1, 0.1, 1.35, 0.012)
    # on the walls
    hanging_shirt(0.86, BACK, 1.74, paint("slate shirt", "#6d8499", 0.9), dark)
    box(1.22, 1.70, BACK - 0.012, BACK, 1.30, 1.92, paint("poster edge", "#e4dfd2"), 0.002)
    box(1.245, 1.675, BACK - 0.014, BACK, 1.325, 1.895, paint("poster sky", "#6f8f9e"))
    for i, (a, h, col) in enumerate(((1.36, 0.27, "#55707d"), (1.55, 0.34, "#47606c"))):       # mountains he has never been to
        w = 0.16 - 0.02 * i
        a = min(max(a, 1.245 + w), 1.675 - w)
        me = bpy.data.meshes.new("mountain")
        me.from_pydata([(a - w, BACK - 0.016 - 0.001 * i, 1.325), (a + w, BACK - 0.016 - 0.001 * i, 1.325), (a, BACK - 0.016 - 0.001 * i, 1.325 + h)], [], [(0, 1, 2)])
        me.materials.append(paint(f"mountain {i}", col))
        bpy.context.scene.collection.objects.link(bpy.data.objects.new("mountain", me))
    box(-0.42, 0.36, BACK - 0.17, BACK, 1.50, 1.525, wood, 0.004)          # the shelf over the bed
    rnd, x = random.Random(4), -0.38
    for i in range(11):
        w, h = rnd.uniform(0.018, 0.038), rnd.uniform(0.15, 0.21)
        if x + w > 0.10: break
        box(x, x + w - 0.002, BACK - 0.15, BACK - 0.02, 1.525, 1.525 + h, paint(f"book {i}", rnd.choice(["#7b4b40", "#4f6470", "#a58a55", "#5f6b52", "#8b8378", "#3f4a5c"])), 0.002)
        x += w
    disc(0.24, BACK - 0.09, 1.575, 0.042, paint("pot", "#a0674a"), (0, 0, 0), 0.10)
    rnd = random.Random(9)
    for i in range(15):
        a, up = rnd.uniform(0, 6.28), rnd.uniform(0.05, 0.17)
        p0, d = Vector((0.24, BACK - 0.09, 1.62)), Vector((math.cos(a) * 0.09, math.sin(a) * 0.055 - 0.01, up))
        side = Vector((-math.sin(a), math.cos(a), 0)) * 0.014
        me = bpy.data.meshes.new("leaf")
        me.from_pydata([p0, p0 + d * 0.55 + side, p0 + d, p0 + d * 0.55 - side], [], [(0, 1, 2, 3)])
        me.materials.append(paint("leaf", "#66794f", 0.7))
        bpy.context.scene.collection.objects.link(bpy.data.objects.new("leaf", me))
    # things on the floor
    box(0.72, 1.62, -0.55, 0.85, 0, 0.012, paint("rug", "#7a5148", 0.98), 0.004)
    cushion("sock", (0.80, 0.95, 0.03), 0.20, 0.09, 0.05, paint("sock", "#d8d4c8", 0.95), 2.2, 0.7, 0, 0.02)
    c.soft_shadow(0.0, 1.10, 0.78, 1.45, 0.75).location.z = 0.006
    c.soft_shadow(1.36, 1.62, 0.38, 0.36, 0.70).location.z = 0.006
    c.soft_shadow(-0.82, 1.69, 0.42, 0.44, 0.75).location.z = 0.007


def light():
    w = bpy.context.scene.world.node_tree.nodes["Background"].inputs
    w[0].default_value, w[1].default_value = rgb("#c2ccd3"), 0.34
    def area(name, at, turn, size, power, colour):
        d = bpy.data.lights.new(name, "AREA")
        d.shape, d.size, d.size_y, d.energy, d.color = "RECTANGLE", *size, power, colour
        o = bpy.data.objects.new(name, d)
        o.location, o.rotation_euler = at, turn
        bpy.context.scene.collection.objects.link(o)
    area("window light", (LEFT + 0.10, 1.10, 1.52), (0, -math.pi / 2, 0), (1.1, 1.0), 2.6, (0.93, 0.97, 1.0))
    area("fill", (0.2, -0.9, HIGH - 0.1), (0, 0, 0), (2.2, 1.6), 4, (1.0, 0.98, 0.94))
    d = bpy.data.lights.new("morning sun", "SUN")
    d.energy, d.angle, d.color = 2.6, 0.012, (1.0, 0.88, 0.68)
    o = bpy.data.objects.new("morning sun", d)
    o.rotation_euler = (math.radians(60), 0, math.radians(-66))
    bpy.context.scene.collection.objects.link(o)


if __name__ == "__main__":
    out = sys.argv[sys.argv.index("--") + 1:]
    s = c.scene()
    room()
    light()
    c.camera(860, 640, 330, 1.3)
    s.camera.location = (0.0, -2.2, 1.3)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(out[0]))
    print("RESULT flat, objects", len(s.objects), flush=True)
    if len(out) > 1:
        s.render.filepath = os.path.abspath(out[1])
        bpy.ops.render.render(write_still=True)
