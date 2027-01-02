# What happens in every hospital shot. Seconds, sizes and words come from the approved shot list (shot-list-part-1.md).
import json, math, os, re
import bpy
from mathutils import Matrix, Vector
from act import *
import film
from film import Lens, SEAT, FACE, sitting, standing, bring, shade, tear, mouth, hand_turn

ALL = {}
VOICE = json.loads(re.search(r"VOICE = (\{.*\});", open(os.path.join(film.HERE, "..", "source", "voice-data.mjs"), encoding="utf8").read()).group(1))


def shot(name, sec, lens, **k):
    def keep(fn): ALL[name] = ({"sec": sec, "lens": lens, **k}, fn); return fn
    return keep


def frames(spec): return ((f, f / FPS) for f in range(spec["sec"] * FPS + 1))


def seat_shadows():
    shade(-0.80, 3.50, 0.26, 0.24, 0.55)
    shade(-1.13, 3.475, 0.30, 0.24, 0.60, 0.4525)


# ---------- 1: a long empty corridor; he is small, off centre ----------
@shot("s01", 10, Lens((0, -2.6, 1.35), 760, vx=800, vy=292, push=(1.0, 0.012, 560, 380)), dim=(2,),
      flicker=[[1.1, 0.07], [1.25, 0.05], [1.42, 0.12], [4.6, 0.06], [4.75, 0.22], [7.9, 0.05], [8.02, 0.09], [8.2, 0.05]])
def s01(clips, spec):
    M = bring("man")
    seat_shadows()
    for f, t in frames(spec):
        # he sits sunk; once he breathes in deeply and lets his head sink further
        sigh = soft(t, 5.4, 6.8) * (1 - soft(t, 6.9, 8.4))
        sitting(M, clips, f, t, sit=1.0 - 0.10 * sigh, nod=48 - 7 * sigh + 1.5 * hum(t, 1, 0.5), yaw=-4 + 2 * hum(t, 4, 0.3), roll=1.5 * hum(t, 2, 0.4), breath=1.2, shoulders=-3 * sigh, shiver=0.8,
                face=dict(BRW_Sorrow=0.4, EYE_Sorrow=0.15, MTH_Sorrow=0.3, EYE_Close=max(0.30, blinks(t, 1.9, 5.2, 8.6))))


# ---------- 4: he looks up; no words come ----------
@shot("s04", 8, Lens((-0.86, 2.02, 1.17), 1560, see=((-1.08, 3.42, 1.14), 600, 350), push=(1.03, 0.010, 620, 350)), sun=(50, 42), blur=9, mirror=False)
def s04(clips, spec):
    M = bring("man")
    for f, t in frames(spec):
        up, down = ease(t, 0.0, 1.1), ease(t, 5.6, 7.2)
        gulp = math.sin(math.pi * clamp((t - 5.05) / 0.6))
        # twice his mouth starts a word, and closes again
        a = keys(t, [(1.4, 0), (1.9, 0.42), (2.35, 0.34), (2.9, 0), (3.7, 0), (4.05, 0.50), (4.45, 0.26), (4.75, 0.40), (5.25, 0)])
        o = keys(t, [(3.8, 0), (4.2, 0.18), (5.0, 0)])
        air = keys(t, [(1.2, 0), (1.8, 1), (2.9, 0.2), (3.5, 0.2), (4.0, 1.2), (5.3, 0)])
        sitting(M, clips, f, t, look=38, sit=0.40 + 0.10 * down, yaw=mix(10, 20, up) - 10 * down + 1.2 * hum(t, 2, 0.6), nod=mix(12, -6, up) - 1.5 * air + 17 * down + 2.5 * gulp, roll=-2.5 * soft(t, 1.4, 3) + 1.0 * hum(t, 6, 0.4),
                eyes=(5 * up * (1 - down) + 1.6 * hum(t, 9, 1.4) * up, mix(6, 3, up) + 5 * down), breath=1.4 + 0.6 * air, chest=-2.0 * air, shoulders=-3.0 * air,
                face=dict(BRW_Sorrow=mix(0.45, 0.95, soft(t, 0.3, 2.0)), BRW_Surprised=0.18 * up * (1 - down), EYE_Sorrow=0.35 + 0.15 * down, EYE_Spread=0.10 * up * (1 - down), MTH_Sorrow=0.55 * (1 - 0.5 * clamp(2 * a)) + 0.10 * down, MTH_A=a, MTH_O=o,
                          EYE_Close=max(blinks(t, 0.75, (3.1, 0.12), 5.05, (6.6, 0.35)), 0.30 * down)))


# ---------- 9: kal kar lenge ----------
@shot("s09", 10, Lens((-0.98, 2.22, 1.16), 1720, see=((-1.13, 3.40, 1.13), 640, 352), push=(1.04, 0.014, 650, 350)), sun=(50, 40), blur=11, mirror=False)
def s09(clips, spec):
    M = bring("man")
    left, right = tear(M, "L", "tear L"), tear(M, "R", "tear R", end=(0.043, 1.530))
    # main sochta raha ... kal kar lenge
    WORDS = [(0, "E"), (0.24, "O"), (0.45, "A"), (0.78, "A"), (1.02, "A"), (1.24, "A"), (1.40, "E"), (1.62, "E")]
    for f, t in frames(spec):
        lift, sink = ease(t, 2.5, 3.5), ease(t, 5.7, 7.2)
        m, v = mouth(VOICE["kal"]["open"], t - 3.6, WORDS, 0.55)
        sob = keys(t, [(6.4, 0), (6.7, 1), (7.0, 0.1), (7.4, 0.7), (7.8, 0)])
        up = lift * (1 - sink)
        sitting(M, clips, f, t, look=14, sit=0.55, yaw=mix(9, 2, up) + 1.0 * hum(t, 4, 0.5), nod=mix(20, 5, up) + 2 * v * up + 4 * sink, roll=2 + 1.4 * hum(t, 5, 0.35) - 2 * sink,
                eyes=(1.5 * hum(t, 3, 0.9), mix(9, 3, up)), breath=1.2, chest=-1.6 * sob, shoulders=-2.6 * sob,
                face=dict(BRW_Sorrow=mix(0.75, 1.0, soft(t, 0.4, 3)), EYE_Sorrow=mix(0.35, 0.6, soft(t, 0.4, 3)), MTH_Sorrow=0.60 * (1 - 0.4 * clamp(v)) + 0.15 * sink,
                          EYE_Close=max(blinks(t, 1.7, (5.8, 0.42), 8.6), mix(0.32, 0.10, up)), **m))
        left(f, keys(t, [(6.0, 0), (6.5, 0.16), (7.2, 0.20), (9.0, 0.80), (10, 0.92)]))
        right(f, keys(t, [(7.6, 0), (8.2, 0.14), (10, 0.30)]))


# ---------- 2: his hands tremble; he presses them together; they still tremble ----------
def on_him(x, y, z): return film.outside(SEAT, FACE, (x, y, z))


@shot("s02", 6, Lens(on_him(-0.05, -1.12, 0.98), 1950, yaw=FACE, pitch=-24, see=(on_him(0, -0.43, 0.590), 640, 375), push=(1.03, 0.012, 640, 400)), sun=(48, FACE + 28), blur=8, mirror=False)
def s02(clips, spec):
    M = bring("man")
    seat_shadows()
    knee = (M.H["L_LowerLeg"] - M.H["L_UpperLeg"]).length
    for f, t in frames(spec):
        k, hush = ease(t, 1.9, 2.9), 1 - 0.70 * soft(t, 2.6, 3.1) * (1 - soft(t, 3.6, 4.5))
        def shake(seed): return hush * 0.0030 * (0.6 * math.sin(t * 47 + seed) + 0.4 * math.sin(t * 61 + seed * 2.3)) * (0.7 + 0.3 * hum(t, seed, 0.8))
        hands = {}
        for side, m in (("L", 1), ("R", -1)):
            j = 0 if side == "L" else 2.7 * (1 - k)          # pressed together they shake as one
            q = Vector((shake(1 + j), shake(4 + j), shake(7 + j)))
            open_, shut = Vector((m * 0.112, -knee + 0.012, 0.682)), Vector((m * 0.060, -knee + 0.036 - (0.020 if side == "L" else 0), 0.648 + (0.012 if side == "L" else 0)))
            a = hand_turn((-m * 0.30, -0.80, -0.52), (m * 0.22, -0.52, 0.82), m)
            b = hand_turn((-m * 0.50, -0.62, -0.58), (m * 0.42, -0.62, 0.66), m)
            fl = lambda i: 26 + 5 * math.sin(i * 1.7 + m) + hush * 5.0 * math.sin(t * 43 + i * 1.9 + m)
            curl = tuple(mix(fl(i), 34 + 3 * i + 1.5 * hush * math.sin(t * 45 + i), k) for i in range(4))
            hands[side] = (open_.lerp(shut, k) + q, a.slerp(b if a.dot(b) >= 0 else -b, k), (m * 0.85, 0.35, -0.30), {"curl": curl, "spread": mix(5, 1, k), "thumb": (mix(-16, -4, k), 7), "oppose": mix(22, 34, k)})
        sitting(M, clips, f, t, sit=1.0, nod=48, breath=1.4, hands=hands)


# ---------- 3: the doctor stops one step too far away ----------
@shot("s03", 9, Lens((0, 0, 1.35), 860, vx=760, vy=262, push=(1.02, 0.006, 620, 400)))
def shot3(clips, spec):
    import s03
    D, M = bring("doctor"), bring("man")
    shade(*s03.STOP, 0.27, 0.23, 0.62).name = "shade doctor"
    seat_shadows()
    skirt, legs = bpy.data.objects["doctor coat skirt"], bpy.data.objects["doctor trousers"].copy()
    legs.name, legs.hide_render = "doctor legs", True       # keeps the coat outside the legs
    legs.modifiers.remove(legs.modifiers["ink"])
    bpy.context.scene.collection.objects.link(legs)
    q = skirt.modifiers.new("outside the legs", "SHRINKWRAP")
    q.target, q.wrap_method, q.wrap_mode, q.offset = legs, "NEAREST_SURFACEPOINT", "OUTSIDE", 0.010
    skirt.modifiers.move(len(skirt.modifiers) - 1, 1)
    sag = s03.smooth(s03.doctor(D, clips))
    sag = [a + b for a, b in zip(sag, s03.smooth(s03.doctor(D, clips, sag)))]
    lack = s03.doctor(D, clips, sag)
    print(f"RESULT her feet miss the floor by at most {max(lack) * 1000:.1f} mm; hips sink by {max(sag) * 1000:.0f} mm")
    s03.man(M, clips)


# ---------- 5: his things ----------
def pinch(m): return {"curl": ((38, 42, 30), (44, 44, 30), (50, 46, 30), (56, 48, 30)), "spread": 0, "thumb": (4, 16)}


@shot("s05", 10, Lens((-0.45, 0, 1.30), 1800, see=((-0.62, 3.46, 1.0), 640, 372), push=(1.02, 0.004, 600, 380)), sun=(48, -30), blur=3.5)
def s05(clips, spec):
    from props import Bag
    M, N = bring("man"), bring("nurse")
    seat_shadows()
    AT, LOOK = (-0.19, 3.50), -86
    shade(AT[0], AT[1], 0.25, 0.22, 0.60)
    bag = Bag()
    knee = (M.H["L_LowerLeg"] - M.H["L_UpperLeg"]).length
    WORDS = [(0, "E"), (0.30, "U"), (0.55, "A"), (0.80, "A"), (1.02, "A"), (1.25, "I")]
    for f, t in frames(spec):
        give, took, lap = ease(t, 0.7, 1.9), ease(t, 3.2, 4.3), ease(t, 5.1, 6.7)
        rest, away = ease(t, 4.9, 6.1), soft(t, 7.4, 8.6)
        # the middle of the upper edge of the bag, in the world
        carry, offer, keep = Vector((-0.485, 3.40, 0.925)), Vector((-0.595, 3.40, 0.935)), on_him(0.005, -0.415, 0.892)
        p = carry.lerp(offer, give).lerp(keep, lap) + Vector((0, 0, 0.012 * math.sin(math.pi * lap)))
        swing = 5.5 * math.sin((t - 1.2) * 5.2) * math.exp(-max(0, t - 1.6) * 0.75) * soft(t, 0.8, 1.7)
        yaw = mix(-22, -8, lap)
        B = Matrix.Translation(p) @ (rz(yaw) @ ry(swing) @ rx(-9 * lap)).to_matrix().to_4x4()
        bag.at(f, B)
        def on_bag(x, z=0.0, y=0.0): return B @ Vector((x, y, z))
        # she holds it by the edge on her side; he takes the other end, then both hands
        nh, mh = {}, {}
        for side, m in (("L", 1), ("R", -1)):
            g = film.local(AT, LOOK, on_bag(0.080 if side == "L" else 0.028, 0.010))
            turn = hand_turn((-m * 0.12, -0.80, -0.55), (m * 0.10, -0.52, 0.84), m)
            nh[side] = (g + Vector((m * 0.012, 0.074, 0.056)), turn, (m * 0.50, 0.50, -0.85), pinch(m), 1 - ease(t, 4.6, 5.6))
            q = film.local(SEAT, FACE, on_bag(-0.086 if side == "R" else -0.030, 0.010))
            turn = hand_turn((-m * 0.10, -0.86, -0.45), (m * 0.12, -0.42, 0.88), m)
            hold = q + Vector((m * 0.012, 0.078, 0.050))
            tremble = Vector((0, 0, 0.0018 * math.sin(t * 46 + m) * took))
            w0 = Vector((m * 0.062, -knee + 0.045 - (0.018 if side == "L" else 0), 0.640 + (0.010 if side == "L" else 0)))
            r = ease(t, 2.9 if side == "R" else 3.3, 4.1 if side == "R" else 4.5)
            bow = mix(0.85, 0.30, soft(r, 0, 0.5))                 # his elbows stay low
            t0 = hand_turn((-m * 0.42, -0.62, -0.62), (m * 0.30, -0.60, 0.72), m)
            c0 = {"curl": (20, 22, 24, 26), "thumb": (8, 6)}
            curl = tuple(tuple(mix(20 + 2 * i, v, soft(r, 0.65, 1)) for v in pinch(m)["curl"][i]) for i in range(4))
            mh[side] = (w0.lerp(hold, r) + Vector((0, 0, 0.05 * math.sin(math.pi * r))) + tremble, t0.slerp(turn if t0.dot(turn) >= 0 else -turn, r), (m * bow, 0.30, mix(-0.30, -0.95, soft(r, 0, 0.5))), {"curl": curl, "spread": 2, "thumb": (6, mix(6, 16, r))})
        m_, v = mouth(VOICE["samaan"]["open"], t - 2.3, WORDS, 0.50)
        nod = keys(t, [(0, 22), (0.6, 20), (1.5, 30), (2.2, 20), (2.5, 22), (3.0, 19), (3.7, 23), (4.6, 30), (5.8, 22), (7.4, 21), (8.6, 30), (10, 31)])
        standing(N, clips, f, t, AT, LOOK, lean=mix(2, 9, give) - 7 * rest, yaw=12 + 2 * hum(t, 3, 0.5), nod=nod, roll=4 * soft(t, 1.8, 3) + 1.2 * hum(t, 7, 0.6), eyes=(2, 5 - 2 * soft(t, 1.9, 2.3)), hands=nh,
                 face=dict(BRW_Sorrow=mix(0.25, 0.70, soft(t, 0.4, 1.8)), EYE_Sorrow=0.25, MTH_Down=0.15 * (1 - clamp(2 * v)), EYE_Close=max(blinks(t, 1.3, 4.6, (7.6, 0.10), 9.3), 0.20 * away), **m_))
        look = keys(t, [(0, -4), (0.8, 0), (1.9, 24), (2.4, 4), (3.0, 6), (3.7, 26), (5.2, 28), (6.8, 40), (10, 43)], ease)
        sitting(M, clips, f, t, sit=keys(t, [(0, 0.50), (2.9, 0.50), (4.2, 0.62), (5.2, 0.58), (6.8, 0.62), (10, 0.66)], ease), nod=look, yaw=mix(-6, 0, lap), roll=1.5 * hum(t, 2, 0.4), eyes=(0, 6), breath=1.2, hands=mh,
                face=dict(BRW_Sorrow=0.75, EYE_Sorrow=0.3, MTH_Sorrow=0.45, EYE_Close=max(blinks(t, 0.6, 3.2, 5.8, 8.6), mix(0.08, 0.30, soft(t, 3.4, 6.5)))))


# ---------- 6: only the diary ----------
@shot("s06", 8, Lens((-0.35, 0.35, 1.22), 2150, see=((-0.98, 3.44, 0.99), 610, 372), push=(1.02, 0.006, 600, 380)), sun=(48, -30), blur=6)
def s06(clips, spec):
    from props import Bag, Diary, W
    M = bring("man")
    seat_shadows()
    bag, book = Bag(False), Diary()
    IN = Matrix.Translation((-0.030, 0.014, -0.162)) @ (ry(6) @ rx(90)).to_matrix().to_4x4()
    for f, t in frames(spec):
        dip, pull, set_ = ease(t, 0.3, 1.45), ease(t, 1.55, 3.15), ease(t, 2.0, 3.4)
        open_, br = ease(t, 4.1, 5.5), math.sin(t * 1.6)
        # the bag stands on his lap and leans against his left leg while the diary comes out
        top = on_him(mix(0.005, 0.085, set_), -0.415, 0.892 - 0.012 * set_)
        B = Matrix.Translation(top) @ (rz(-8) @ ry(1.6 * math.sin(t * 5) * dip * (1 - pull) + 4 * set_) @ rx(-9)).to_matrix().to_4x4()
        bag.at(f, B)
        in_bag = B @ IN
        # in front of his chest, tipped towards his face; the camera sees the cover
        q = film.outside(SEAT, FACE, (-0.050 + 0.045 * open_, -0.455, 0.965 + 0.004 * br))
        up = (rz(FACE) @ rz(180) @ rz(-14) @ rx(38)).to_matrix().to_4x4()
        shown = Matrix.Translation(q) @ up
        mid = Matrix.Translation(in_bag.to_translation().lerp(q, 0.55) + Vector((0, -0.02, 0.10)))
        a, b = in_bag.to_quaternion(), shown.to_quaternion()
        rot = a.slerp(b if a.dot(b) >= 0 else -b, ease(pull, 0.35, 1.0))
        p0, p1, p2 = in_bag.to_translation(), mid.to_translation(), q
        p = p0 * (1 - pull) ** 2 + p1 * 2 * pull * (1 - pull) + p2 * pull ** 2
        K = Matrix.Translation(p) @ rot.to_matrix().to_4x4()
        book.at(f, K)
        book.opened(f, open_)
        hands = {}
        # right hand: into the bag, takes the diary by its lower corner, later holds the right side
        side, m = "R", -1
        rim = film.local(SEAT, FACE, B @ Vector((-0.080, 0, 0.012))) + Vector((-0.012, 0.078, 0.050))
        grab = film.local(SEAT, FACE, K @ Vector((W + 0.012, -0.052, -0.002))) + Vector((-0.040, 0.066, -0.035))
        deep = film.local(SEAT, FACE, K @ Vector((0.045, 0.066, 0.004))) + Vector((0, 0.060, 0.125))   # moves with the diary
        r1, r2 = dip, ease(t, 1.85, 3.25)
        wrist = rim.lerp(deep, r1).lerp(grab, r2)
        ta = hand_turn((0.10, -0.86, -0.45), (-0.12, -0.42, 0.88), m)
        tb = hand_turn((0.15, -0.35, -0.92), (-0.55, -0.75, 0.20), m)
        tc = hand_turn((0.50, -0.80, 0.32), (-0.75, -0.40, -0.52), m)
        def to(a, b, k): return a.slerp(b if a.dot(b) >= 0 else -b, k)
        turn = to(to(ta, tb, r1), tc, r2)
        curl = {"curl": tuple((mix(40, 26, r2), mix(44, 30, r2), mix(30, 20, r2)) for _ in range(4)), "spread": 1, "thumb": (mix(4, -6, r2), mix(16, 10, r2)), "oppose": 92 * r2}
        hands["R"] = (wrist, turn, (-0.40, 0.25, -0.90), curl)
        # left hand: keeps the bag, then comes to the other half of the diary
        side, m = "L", 1
        keep = film.local(SEAT, FACE, B @ Vector((-0.010, 0, 0.010))) + Vector((0.014, 0.078, 0.050))
        lx = mix(0.02, -W - 0.012, open_)
        half = film.local(SEAT, FACE, K @ Vector((lx, -0.050, 0.004 - 0.010 * open_))) + Vector((0.040, 0.066, -0.035))
        r3 = ease(t, 3.0, 4.0)
        td = hand_turn((-0.10, -0.86, -0.45), (0.12, -0.42, 0.88), m)
        te = hand_turn((-0.50, -0.80, 0.32), (0.75, -0.40, -0.52), m)
        hands["L"] = (keep.lerp(half, r3), to(td, te, r3), (0.40, 0.25, -0.90), {"curl": tuple((mix(42, 26, r3), mix(44, 30, r3), mix(30, 20, r3)) for _ in range(4)), "spread": 1, "thumb": (mix(4, -6, r3), mix(16, 10, r3)), "oppose": 92 * r3})
        sitting(M, clips, f, t, sit=mix(0.66, 0.60, pull), nod=keys(t, [(0, 42), (1.7, 44), (3.0, 27), (4.2, 25), (5.6, 30), (8, 32)], ease), yaw=mix(0, -5, pull) + 1.0 * hum(t, 3, 0.5), roll=1.2 * hum(t, 5, 0.4), eyes=(0, 6 + 1.5 * math.sin(t * 1.9) * open_), breath=1.2, hands=hands,
                face=dict(BRW_Sorrow=mix(0.6, 0.95, open_), EYE_Sorrow=mix(0.25, 0.5, open_), MTH_Sorrow=mix(0.35, 0.6, open_), EYE_Close=max(blinks(t, 1.2, 3.5, (6.6, 0.2)), 0.24)))


# ---------- 7, 8, 10: what he sees: the diary in his lap ----------
from mathutils import Matrix
DOWN = dict(sun=(34, FACE - 24), blur=7, mirror=False)
BOOK = (0.0, -0.300, 0.655)


def lap_lens(push, F=2050, x=0.0, page=(640, 350)): return Lens(on_him(x, -0.215, 1.245), F, yaw=FACE - 180, pitch=-79, see=(on_him(0.0, BOOK[1], BOOK[2]), *page), push=push)


def in_lap(shift=0.0, tip=9): return Matrix.Translation(on_him(BOOK[0] + shift, BOOK[1], BOOK[2])) @ (rz(FACE + 180) @ rx(tip)).to_matrix().to_4x4()


def holding(K, side, x, y, rise=0.0):
    """A hand at the lower corner of the diary: the fingers below it, the thumb on the page. x, y: the outer edge, in the diary's own space."""
    m = 1 if side == "L" else -1
    p = film.local(SEAT, FACE, K @ Vector((x, y, 0.0)))
    wrist = p + Vector((m * 0.024, 0.074, -0.024 + rise))
    turn = hand_turn((-m * 0.30, -0.94, -0.10), (m * 0.52, -0.22, -0.82), m)
    return wrist, turn, (m * 0.85, 0.50, -0.20), {"curl": ((0, 2, 2),) * 4, "spread": 3, "thumb": (-6, 7), "oppose": 98}


def pointing(K, x, y, z=0.0104):
    """The right hand over the page; the tip of its first finger is at x, y, z of the diary."""
    p = film.local(SEAT, FACE, K @ Vector((x, y, z)))
    d = Vector((0.42, -0.80, -0.36)).normalized()
    turn = hand_turn(d, (-0.22, -0.30, 0.90), -1)
    side_ = turn @ Vector((0, -1, 0))                      # towards the first finger
    return p - d * 0.134 - side_ * 0.026 + Vector((0, 0, 0.012)), turn, (-0.80, 0.50, 0.10), {"curl": ((10, 16, 12), (40, 52, 34), (50, 58, 38), (56, 60, 40)), "spread": 1, "thumb": (-14, 10), "oppose": 42}


def flat(K, side, x, y, z):
    """A hand that lies on the closed diary."""
    m = 1 if side == "L" else -1
    p = film.local(SEAT, FACE, K @ Vector((x, y, z)))
    d = Vector((-m * 0.46, -0.88, -0.10)).normalized()
    turn = hand_turn(d, (m * 0.18, -0.14, 0.97), m)
    return p - d * 0.105 + Vector((0, 0, 0.020)), turn, (m * 0.85, 0.50, 0.05), {"curl": ((7, 11, 8), (8, 12, 8), (9, 13, 9), (10, 14, 10)), "spread": 3, "thumb": (-22, 5), "oppose": 14}


def between(a, b, k):
    """From one way of holding to the next."""
    qa, qb = a[1], b[1]
    c = {"curl": tuple(tuple(mix(u, v, k) for u, v in zip(p, q)) for p, q in zip(a[3]["curl"], b[3]["curl"])), "spread": mix(a[3]["spread"], b[3]["spread"], k),
         "thumb": tuple(mix(u, v, k) for u, v in zip(a[3]["thumb"], b[3]["thumb"])), "oppose": mix(a[3]["oppose"], b[3]["oppose"], k)}
    return Vector(a[0]).lerp(Vector(b[0]), k), qa.slerp(qb if qa.dot(qb) >= 0 else -qb, k), Vector(a[2]).lerp(Vector(b[2]), k), c


def around(h, k):
    """Between under the diary and over the page the right hand goes around the edge, not through the paper."""
    return (h[0] + Vector((-0.062, 0.010, 0)) * math.sin(math.pi * k), *h[1:])


def shaking(h, t, seed, a=0.0011): return (h[0] + quiver(t, seed, a), *h[1:])


def reader(M, clips, f, t, hands): sitting(M, clips, f, t, sit=0.45, nod=20, breath=0.8, hands=hands)


def headless(M):
    """We look out of his eyes: his own head must not be in the way."""
    import bmesh
    for o in list(film.CAST.objects):
        if o.name in ("man face", "man hair", "man collar"): o.hide_render = True
    me = bpy.data.objects["man body"].data
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z > 1.44 and abs(v.co.x) < 0.14], context="VERTS")
    bm.to_mesh(me)
    bm.free()
    return M


def quiver(t, seed, a=0.0011): return Vector((a * math.sin(t * 47 + seed), a * math.sin(t * 53 + seed * 2), 0.5 * a * math.sin(t * 41 + seed * 3)))


@shot("s07", 7, lap_lens((1.10, 0.020, 760, 340), page=(560, 350)), **DOWN)
def s07(clips, spec):
    from props import Diary, W, H
    M, book = headless(bring("man")), Diary("title")
    K = in_lap()
    for f, t in frames(spec):
        book.at(f, K); book.opened(f, 1)
        s_ = ease(t, 0.9, 4.8)                                  # a finger goes slowly along under the words
        come = ease(t, 0.1, 1.0)
        R = pointing(K, mix(0.024, 0.086, s_) + 0.020 * (1 - come), -0.012 + 0.001 * math.sin(s_ * 9) - 0.030 * (1 - come), 0.0108 + 0.012 * (1 - come))
        reader(M, clips, f, t, {"R": shaking(R, t, 1), "L": shaking(holding(K, "L", -W, -0.050), t, 4, 0.0006)})


@shot("s08", 14, lap_lens((1.10, 0.009, 760, 345), page=(560, 350)), **DOWN)
def s08(clips, spec):
    from props import Diary, W, H
    M, book = headless(bring("man")), Diary("page3", ("page1", "page2"))
    K = in_lap()
    TURNS = [(3.6, 4.8), (7.9, 9.5)]
    for f, t in frames(spec):
        book.at(f, K); book.opened(f, 1)
        k = [ease(t, a, b) for a, b in TURNS]
        for i, q in enumerate(k): book.turned(f, i, q)
        # the right hand holds the lower corner; one finger goes under the edge of the page and pushes it over
        R = holding(K, "R", W, -0.050)
        for (a, b), q in zip(TURNS, k):
            half = a + (b - a) * 0.60
            near, back = ease(t, a - 1.0, a - 0.05), ease(t, half - 0.25, b + 0.7)
            if near > 0 and back < 1:
                tip = Diary.tip(q if q < 0.35 else 0.35 + 0.22 * math.tanh((q - 0.35) / 0.22), 0.20)
                R = around(between(R, pointing(K, tip.x + 0.006, tip.y, tip.z + 0.001), near * (1 - back)), near * (1 - back))
        point = ease(t, 10.8, 12.2)                            # with family: the finger stays there
        if point: R = around(between(R, pointing(K, mix(0.100, 0.060, ease(t, 11.6, 13.2)), 0.012, 0.0108), point), point)
        # the left thumb makes room when a page comes down on its side, then holds that page too
        off = max(ease(t, a + (b - a) * 0.20, a + (b - a) * 0.55) * (1 - ease(t, a + (b - a) * 0.80, b + 0.40)) for a, b in TURNS)
        reader(M, clips, f, t, {"R": shaking(R, t, 1), "L": shaking(holding(K, "L", -W - 0.050 * off, -0.050, 0.006 * off), t, 4, 0.0006)})


@shot("s10", 6, lap_lens((1.06, 0.012, 640, 360), page=(640, 355)), **DOWN)
def s10(clips, spec):
    from props import Diary, W, H, COVER, BLOCK, STACK, glass, mesh
    from people import lin
    M, book = headless(bring("man")), Diary("page3")
    T0, LAND, SPOT = 3.05, 3.55, (0.078, 0.020)
    drop = mesh("drop", *ball_(0.0042, 1.5), [glass("drop", "#e6f7ff", 0.75, 0.95)], line=0, smooth=True)
    wet = mesh("wet", *blob(0.0125), [glass("wet", "#3d1013", 0.80, 0.80)], line=0)
    shine = mesh("wet shine", *blob(0.0035, 0.45), [glass("wet shine", "#ffe9e4", 0.75, 0.75)], line=0)
    bits = [mesh(f"splash {i}", *ball_(0.0013), [glass("drop", "#e6f7ff", 0.8, 0.95) if i == 0 else drop.data.materials[0]], line=0, smooth=True) for i in range(5)]
    def key(o, f, p, size):
        o.location, o.scale = p, (max(size, 1e-4),) * 3
        o.keyframe_insert("location", frame=f); o.keyframe_insert("scale", frame=f)
    top = COVER * 2 + BLOCK + STACK
    for f, t in frames(spec):
        k = ease(t, 0.35, 1.75)
        K = in_lap(shift=W / 2 * ease(t, 0.5, 2.0))            # closed, it lies in the middle again
        book.at(f, K); book.opened(f, 1 - k)
        # the left hand pushes the cover over and stays on it
        a = math.pi * (1 - k)
        w = W * 0.90
        edge = K @ Vector((math.cos(a) * w, -0.048, math.sin(a) * w + 0.004))
        L0, L2 = holding(K, "L", -W, -0.050), flat(K, "L", -0.008, -0.058, top)
        stand = (film.local(SEAT, FACE, edge) + Vector((0.030, 0.085, -0.020)), hand_turn((-0.10, -0.92, 0.36), (0.97, -0.10, 0.10), 1), (0.85, 0.50, -0.10), {"curl": ((8, 12, 8),) * 4, "spread": 3, "thumb": (-6, 4), "oppose": 40})
        L = between(between(L0, stand, ease(t, 0.0, 1.0)), L2, ease(t, 0.95, 2.05))
        R = between(holding(K, "R", W, -0.050), flat(K, "R", W + 0.006, -0.058, top), ease(t, 1.5, 2.3))
        reader(M, clips, f, t, {"R": shaking(R, t, 1), "L": shaking(L, t, 4)})
        q = K @ Vector((*SPOT, top))
        fall = clamp((t - T0) / (LAND - T0))
        key(drop, f, q + Vector((0, 0, 0.30 * (1 - fall * fall) + 0.003)), 1.0 if T0 <= t < LAND else 0)
        g = 1 - (1 - clamp((t - LAND) / 0.45)) ** 3
        key(wet, f, K @ Vector((*SPOT, top + 0.0004)), g * (1 + 0.22 * soft(t, LAND + 0.3, 6)))
        key(shine, f, K @ Vector((SPOT[0] - 0.003, SPOT[1] + 0.003, top + 0.0008)), g * (1 - 0.5 * soft(t, LAND + 0.4, 6)))
        for i, o in enumerate(bits):
            u, d = clamp((t - LAND) / 0.34), i * 1.257 + 0.4
            key(o, f, q + Vector((math.cos(d) * 0.020 * u, math.sin(d) * 0.020 * u, 0.002 + 0.055 * u * (1 - u))), (1 - 0.6 * u) if 0 < u < 1 else 0)
        for o in (wet, shine):
            o.rotation_mode, o.rotation_quaternion = "QUATERNION", K.to_quaternion()


def ball_(r, long_=1.0):
    v, f, n, m = [], [], 14, 9
    for j in range(m + 1):
        a = math.pi * j / m
        for i in range(n):
            b = 2 * math.pi * i / n
            z = math.cos(a)
            w = math.sin(a) * (1 - 0.45 * max(0, z) * (long_ - 1) * 2)
            v.append((r * w * math.cos(b), r * w * math.sin(b), r * z * (long_ if z > 0 else 1)))
    f = [(j * n + i, (j + 1) * n + i, (j + 1) * n + (i + 1) % n, j * n + (i + 1) % n) for j in range(m) for i in range(n)]
    return v, f


def blob(r, flat=1.0):
    n = 40
    v = [(r * (1 + 0.045 * math.sin(3 * a + 0.7) + 0.03 * math.sin(5 * a)) * math.cos(a), r * flat * (1 + 0.08 * math.sin(2 * a + 1.3)) * math.sin(a), 0) for a in (2 * math.pi * i / n for i in range(n))]
    return v, [tuple(range(n))]


# ---------- 11: the clock goes on ----------
@shot("s11", 7, Lens((-0.10, 1.9, 1.98), 2000, yaw=-90, see=((1.5, 1.9, 2.02), 640, 338), push=(1.0, 0.032, 640, 330)), sun=(38, -128), mirror=False)
def s11(clips, spec):
    from props import clock
    from mathutils import Matrix
    turn = Matrix(((0, 0, -1), (-1, 0, 0), (0, 1, 0))).to_quaternion()
    under = shade(1.4985, 1.888, 0.215, 0.215, 0.50, 1.990)
    under.rotation_euler = (0, -math.pi / 2, 0)
    set_ = clock((1.5, 1.9, 2.02), turn)
    for f, t in frames(spec):
        n = math.floor(t + 0.5)
        u = t + 0.5 - n
        second = (41 + n) * 6 - 6 + 6 * ((1 - (1 - clamp(u / 0.07)) ** 3) * 1.35 if u < 0.09 else 1 + 0.35 * math.exp(-(u - 0.09) * 26) * math.cos((u - 0.09) * 70))
        set_(f, 83.5, 47 * 6 + (41 + n) * 0.1, second)

import waking   # 1:40 to 2:00, Aarav's room: the alarm
import leaving  # 2:00 to 3:11, his room: the messages, the promise
import chai     # 3:11 to 5:00, the tea stall
