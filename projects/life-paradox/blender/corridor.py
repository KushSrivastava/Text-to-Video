# The hospital corridor of Life Paradox, shot 3, as a real 3D set. Same measures as the drawn one, in metres:
# x across (-1.5 left wall, 1.5 right wall), y away from the camera, z up.
# Run: blender -b --python corridor.py -- <picture.png> <set.blend>
import math, os, sys, time
import bpy

HIGH, NEAR, END, LAMPS = 2.8, -1.2, 21.0, (0, 3, 6, 9, 12, 15, 18)


def rgb(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return [v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in c] + [1]


def touch(t, b, colour=None, source=None, far=0.55, dark=0.42):
    # Darker where things meet: under the bench, in corners, along the rail.
    ao, mx = t.nodes.new("ShaderNodeAmbientOcclusion"), t.nodes.new("ShaderNodeMix")
    ao.inputs["Distance"].default_value, ao.samples = far, 8
    mx.data_type, mx.blend_type = "RGBA", "MIX"
    lo, hi = mx.inputs[6], mx.inputs[7]
    if source:
        k = t.nodes.new("ShaderNodeMix")
        k.data_type, k.blend_type = "RGBA", "MULTIPLY"
        k.inputs[0].default_value, k.inputs[7].default_value = 1, (dark, dark * 1.06, dark * 1.05, 1)
        t.links.new(source, k.inputs[6])
        t.links.new(k.outputs[2], lo)
        t.links.new(source, hi)
    else:
        lo.default_value, hi.default_value = [colour[0] * dark, colour[1] * dark * 1.06, colour[2] * dark * 1.05, 1], colour
    t.links.new(ao.outputs["AO"], mx.inputs[0])
    t.links.new(mx.outputs[2], b.inputs["Base Color"])


def paint(name, colour, rough=0.8, glow=0.0, metal=0.0):
    m = bpy.data.materials.get(name)
    if m: return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = rgb(colour)
    if not glow: b.inputs["Base Color"].links or touch(m.node_tree, b, rgb(colour))
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if glow:
        b.inputs["Emission Color"].default_value = rgb(colour)
        b.inputs["Emission Strength"].default_value = glow
    return m


def box(x0, x1, y0, y1, z0, z1, mat, round_=0.0, name="part"):
    v = [(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)]
    me = bpy.data.meshes.new(name)
    me.from_pydata(v, [], [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)])
    me.update()
    me.materials.append(mat)
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    if round_:
        b = o.modifiers.new("round", "BEVEL")
        b.width, b.segments = round_, 3
    return o


def disc(x, y, z, r, mat, turn, deep=0.02):
    bpy.ops.mesh.primitive_cylinder_add(vertices=40, radius=r, depth=deep, location=(x, y, z), rotation=turn)
    bpy.context.object.data.materials.append(mat)


def tiles():
    # Large floor tiles with thin joints, slightly uneven in tone, and a soft shine.
    m = bpy.data.materials.new("floor")
    m.use_nodes = True
    t = m.node_tree
    b, co, mp, br = t.nodes["Principled BSDF"], t.nodes.new("ShaderNodeTexCoord"), t.nodes.new("ShaderNodeMapping"), t.nodes.new("ShaderNodeTexBrick")
    br.offset = 0
    for n, v in (("Color1", rgb("#a9b8b1")), ("Color2", rgb("#a0b0a9")), ("Mortar", rgb("#71837e")), ("Scale", 1), ("Mortar Size", 0.004), ("Brick Width", 0.75), ("Row Height", 0.75)):
        br.inputs[n].default_value = v
    t.links.new(co.outputs["Object"], mp.inputs[0])
    t.links.new(mp.outputs[0], br.inputs["Vector"])
    touch(t, b, source=br.outputs["Color"], far=0.7, dark=0.5)
    b.inputs["Roughness"].default_value = 0.5
    # Slightly see-through: the mirrored copy below it is the reflection. More of it shows at a low angle.
    see, mix, lw, amount = t.nodes.new("ShaderNodeBsdfTransparent"), t.nodes.new("ShaderNodeMixShader"), t.nodes.new("ShaderNodeLayerWeight"), t.nodes.new("ShaderNodeMapRange")
    lw.inputs[0].default_value = 0.5
    amount.inputs[3].default_value, amount.inputs[4].default_value = 0.05, 0.34
    t.links.new(lw.outputs["Facing"], amount.inputs[0])
    t.links.new(amount.outputs[0], mix.inputs[0])
    t.links.new(b.outputs[0], mix.inputs[1])
    t.links.new(see.outputs[0], mix.inputs[2])
    t.links.new(mix.outputs[0], t.nodes["Material Output"].inputs[0])
    return m


def door(side, y0, y1, lit=False):
    x = 1.5 * side
    span = lambda a, b: (min(x - side * a, x - side * b), max(x - side * a, x - side * b))
    box(*span(-0.05, 0.045), y0 - 0.08, y1 + 0.08, 0, 2.16, paint("frame", "#e4ebe4"), 0.008)
    box(*span(-0.05, 0.055), y0, y1, 0, 2.08, paint("door", "#8fa899", 0.55), 0.004)
    a, b = y0 + (y1 - y0) * 0.3, y0 + (y1 - y0) * 0.7
    box(*span(0, 0.062), a - 0.03, b + 0.03, 1.22, 1.88, paint("frame", "#e4ebe4"), 0.004)
    box(*span(0, 0.066), a, b, 1.25, 1.85, paint("lit window", "#f0ffe6", 0.4, 0.9) if lit else paint("window", "#4b6766", 0.15))
    box(*span(0, 0.075), y0 + 0.02, y1 - 0.02, 0.03, 0.27, paint("steel", "#aab6b4", 0.35, 0, 0.6))
    box(*span(0.06, 0.11), y0 + 0.08, y0 + 0.2, 0.99, 1.02, paint("steel", "#aab6b4", 0.35, 0, 0.6), 0.008)
    box(*span(0, 0.015), y1 + 0.25, y1 + 0.6, 1.5, 1.72, paint("sign", "#f4f7f0"), 0.004)
    box(*span(0, 0.018), y1 + 0.29, y1 + 0.56, 1.63, 1.67, paint("sign words", "#4f7f86"))


def bench(a=2.55, b=4.4):
    seat, back, leg = paint("seat", "#7398a6", 0.45), paint("seat back", "#648a99", 0.45), paint("steel", "#aab6b4", 0.35, 0, 0.6)
    w = (b - a) / 3
    for i in range(3):
        y0, y1 = a + i * w + 0.025, a + (i + 1) * w - 0.025
        box(-1.40, -0.93, y0, y1, 0.41, 0.45, seat, 0.018)
        o = box(-1.445, -1.41, y0, y1, 0.53, 0.92, back, 0.016)
        o.rotation_euler.y = 0
    box(-1.22, -1.17, a - 0.02, b + 0.02, 0.36, 0.41, leg, 0.006)
    for y in (a + 0.2, b - 0.2):
        box(-1.22, -1.17, y - 0.025, y + 0.025, 0.03, 0.36, leg, 0.006)
        box(-1.44, -0.95, y - 0.03, y + 0.03, 0.0, 0.035, leg, 0.01)
        box(-1.46, -1.43, y - 0.02, y + 0.02, 0.38, 0.6, leg, 0.006)


def corridor():
    floor = box(-1.5, 1.5, NEAR, END, -0.004, 0, tiles(), name="floor")
    floor.visible_shadow = False
    box(-1.5, 1.5, NEAR, END, HIGH, HIGH + 0.1, paint("ceiling", "#dfe7e1", 0.95, 0.2))
    joint = paint("joint", "#b3c1bb", 0.95)
    for y in range(int(NEAR), int(END), 1): box(-1.5, 1.5, y - 0.006, y + 0.006, HIGH - 0.004, HIGH, joint)
    for x in (-0.5, 0.5): box(x - 0.006, x + 0.006, NEAR, END, HIGH - 0.004, HIGH, joint)
    for s in (-1, 1):
        def wall(d, z0, z1, mat, r=0.0): return box(min(1.6 * s, (1.5 - d) * s), max(1.6 * s, (1.5 - d) * s), NEAR, END, z0, z1, mat, r)
        wall(0, 0, HIGH, paint("wall", "#d3ded7", 0.9))
        wall(0.006, 0.1, 1.05, paint("green wall", "#7fa89d", 0.6))
        wall(0.012, 1.05, 1.09, paint("white line", "#f0f5f0", 0.7))
        wall(0.02, 0, 0.1, paint("skirting", "#4e6763", 0.5))
        wall(0.05, 0.84, 0.95, paint("rail", "#cdbf9f", 0.45), 0.012)
    for side, a, b, lit in ((1, 13.4, 14.4, 0), (1, 8.6, 9.6, 0), (1, 4.5, 5.5, 0), (-1, 14.6, 15.6, 0), (-1, 9.8, 10.8, 0), (-1, 5.8, 6.8, 0)): door(side, a, b, lit)
    # the swing doors at the far end
    box(-1.5, 1.5, END, END + 0.1, 0, HIGH, paint("wall", "#d3ded7"))
    box(-1.03, 1.03, END - 0.03, END, 0, 2.22, paint("frame", "#e4ebe4"))
    for m in (-1, 1):
        box(min(0.01 * m, 0.96 * m), max(0.01 * m, 0.96 * m), END - 0.06, END - 0.03, 0, 2.15, paint("door", "#8fa899", 0.55))
        disc(0.47 * m, END - 0.07, 1.55, 0.19, paint("frame", "#e4ebe4"), (math.pi / 2, 0, 0))
        disc(0.47 * m, END - 0.075, 1.55, 0.16, paint("lit window", "#f0ffe6", 0.4, 0.9), (math.pi / 2, 0, 0))
    # small things that make it a real place
    box(-1.5, -1.47, 7.4, 8.6, 1.3, 2.0, paint("board", "#8a765c"), 0.006)
    for i, (y, z, h, c) in enumerate(((7.5, 1.62, 0.3, "#f7f6ee"), (7.8, 1.4, 0.42, "#dfeaf0"), (8.08, 1.6, 0.28, "#f3e9c9"), (8.32, 1.45, 0.36, "#f7f6ee"))):
        box(-1.475, -1.464, y, y + 0.21, z, z + h, paint(f"paper {i}", c))
    box(1.42, 1.5, 6.3, 6.42, 1.15, 1.4, paint("dispenser", "#eef2ef", 0.35), 0.015)
    disc(1.4, 7.9, 0.75, 0.075, paint("red", "#b04a44", 0.4), (0, 0, 0), 0.5)
    bench()
    soft_shadow(-1.12, 3.45, 0.62, 1.35, 0.78)
    for i, y in enumerate(LAMPS):
        box(-0.34, 0.34, y, y + 1.4, HIGH - 0.03, HIGH + 0.01, paint("lamp frame", "#aab8b2"))
        box(-0.29, 0.29, y + 0.05, y + 1.35, HIGH - 0.035, HIGH, paint("lamp", "#f7fffb", 0.5, 2.2), name=f"lamp {i}")
        d = bpy.data.lights.new(f"light {i}", "AREA")
        d.shape, d.size, d.size_y, d.energy, d.color = "RECTANGLE", 0.6, 1.3, 2.3, (0.96, 1.0, 0.975)
        o = bpy.data.objects.new(f"light {i}", d)
        o.location = (0, y + 0.7, HIGH - 0.06)
        bpy.context.scene.collection.objects.link(o)


def soft_shadow(x, y, wide, deep, dark=0.6):
    # A soft patch of shade on the floor, for the bench and for feet.
    m = bpy.data.materials.new("shade")
    m.use_nodes = True
    t = m.node_tree
    t.nodes.clear()
    co, g, k, see, black, mix, o = (t.nodes.new(v) for v in ("ShaderNodeTexCoord", "ShaderNodeTexGradient", "ShaderNodeMapRange", "ShaderNodeBsdfTransparent", "ShaderNodeEmission", "ShaderNodeMixShader", "ShaderNodeOutputMaterial"))
    g.gradient_type, k.interpolation_type, k.inputs[4].default_value = "SPHERICAL", "SMOOTHSTEP", dark
    black.inputs[0].default_value = rgb("#1b2c2b")
    for p, q in ((co.outputs["Object"], g.inputs[0]), (g.outputs["Fac"], k.inputs[0]), (k.outputs[0], mix.inputs[0]), (see.outputs[0], mix.inputs[1]), (black.outputs[0], mix.inputs[2]), (mix.outputs[0], o.inputs[0])): t.links.new(p, q)
    m.surface_render_method = "BLENDED"
    bpy.ops.mesh.primitive_plane_add(size=2, location=(x, y, 0.004))
    s = bpy.context.object
    s.name, s.scale, s.visible_shadow = "shade", (wide, deep, 1), False
    s.data.materials.append(m)
    return s

def mirror(things, name="reflection"):
    # The same things once more, upside down under the floor.
    c = bpy.data.collections.new(name)
    for o in things: c.objects.link(o)
    e = bpy.data.objects.new(name, None)
    e.instance_type, e.instance_collection, e.scale = "COLLECTION", c, (1, 1, -1)
    bpy.context.scene.collection.objects.link(e)
    return c


def camera(F=860, vx=760, vy=262, high=1.35):
    # The same lens and the same vanishing point as the drawn shot (its page is 1280 x 720).
    c = bpy.data.cameras.new("camera")
    c.sensor_width, c.lens, c.shift_x, c.shift_y, c.clip_start = 36, F / 1280 * 36, -(vx - 640) / 1280, -(360 - vy) / 1280, 0.05
    o = bpy.data.objects.new("camera", c)
    o.location, o.rotation_euler = (0, 0, high), (math.pi / 2, 0, 0)
    bpy.context.scene.collection.objects.link(o)
    bpy.context.scene.camera = o
    return o


def scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    names = [e.identifier for e in type(s.render).bl_rna.properties["engine"].enum_items]
    s.render.engine = next(e for e in names if "EEVEE" in e)
    s.render.resolution_x, s.render.resolution_y, s.render.fps = 1920, 1080, 24
    s.view_settings.view_transform = "Standard"
    s.eevee.taa_render_samples = 32
    # Ray tracing is off: on this graphics chip its light adds up with every sample, so the picture would get brighter with quality and flicker in a film.
    s.eevee.use_raytracing = False
    s.eevee.use_shadows = True
    s.eevee.shadow_ray_count, s.eevee.shadow_step_count = 2, 6
    s.world = bpy.data.worlds.new("air")
    s.world.use_nodes = True
    s.world.node_tree.nodes["Background"].inputs[0].default_value = rgb("#b9cbc4")
    s.world.node_tree.nodes["Background"].inputs[1].default_value = 0.36
    return s


if __name__ == "__main__":
    out = sys.argv[sys.argv.index("--") + 1:]
    s = scene()
    corridor()
    mirror([o for o in s.objects if o.type == "MESH" and not o.name.startswith(("floor", "shade"))])
    camera()
    s.render.filepath = os.path.abspath(out[0])
    t = time.time()
    bpy.ops.render.render(write_still=True)
    print("RESULT picture", round(time.time() - t, 1), "s, objects", len(s.objects), flush=True)
    if len(out) > 1: bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(out[1]))
