# Shot 3: how the doctor walks up and speaks, and how the man takes it. Taken over from the approved test.
import math
import bpy
import numpy as np
from mathutils import Vector
from act import *

SECONDS = 9
LEGS = 0.030                             # how gently her legs come to full stretch

# ---------- the doctor ----------
LAND = [3.3 - (4.25 - k / 2) / 0.86 for k in range(0, 9)]  # her steps, on the moments of the finished sound
SPEED, AHEAD, STOP, FINAL = 1.04, 0.30, (0.62, 3.45), -64


def doctor(b, clips, sag=None):
    """Without sag: only measures how far the hips must sink so that both feet reach the floor. With it: makes the pictures."""
    need = []
    path = Path((0.70, 9.2), (1.02, 6.4), (1.04, 4.35), STOP)
    tA, T = LAND[8], 2 * AHEAD / SPEED
    def way(t):
        if t <= tA: return -AHEAD - SPEED * (tA - t)
        k = min(t - tA, T)
        return -AHEAD + SPEED * k - SPEED * k * k / (2 * T)
    def look(t): return mix(path.look(way(t)), FINAL, ease(t, 2.45, 3.75))
    plan = {"L": [], "R": []}
    left = lambda a: np.array([math.cos(rad(a)), math.sin(rad(a))])
    front = lambda a: np.array([math.sin(rad(a)), -math.cos(rad(a))])
    for k, t in enumerate(LAND[:8]):
        side = "R" if k % 2 == 0 else "L"
        w = way(t) + AHEAD
        a = path.look(w)
        plan[side].append((t, tuple(path.at(w) + left(a) * (0.052 if side == "L" else -0.052)), a + (4 if side == "L" else -4), 1.0))
    end = np.array(STOP)
    plan["R"].append((tA, tuple(end - left(FINAL) * 0.078 + front(FINAL) * 0.015), FINAL + 8, 0.7))
    plan["L"].append((3.56, tuple(end + left(FINAL) * 0.078 - front(FINAL) * 0.015), FINAL + 9, 0.35))
    feet = Steps(b, plan)
    # where in the loop of the library walk the left foot lands
    ys = [b.heads(*[clips.at("Walk_Formal_Loop", i / 32)[0], Vector()])[0]["L_Foot"].y for i in range(32)]
    lands = ys.index(min(ys)) / 32
    A = [None, "A", "I"]
    SAY = [(0, "", 0), (1, "I", .25), (3, "A", .62), (5, "A", .35), (6.6, "", 0), (7.6, "I", .28), (10, "O", .60), (12, "O", .55), (14, "E", .30), (16.5, "I", .50), (19, "", 0), (23.5, "", 0), (24.6, "U", .45), (26.5, "I", .58), (28, "I", .30), (29.3, "I", .50), (31.5, "I", .12), (34, "E", .66), (36, "", .05), (38, "I", .48), (40, "E", .15), (43, "I", .55), (45, "U", .32), (46.3, "I", .40), (48, "", .02), (51, "U", .55), (53.5, "E", .16), (56.5, "", 0)]
    first = 0
    for f in range(0, SECONDS * FPS + 1):
        t = f / FPS
        a, w = look(t), way(t)
        xy = path.at(w)
        cyc = lands + (t - LAND[3]) / (2 * (LAND[1] - LAND[0]))
        W, hw = clips.at("Walk_Formal_Loop", cyc)
        S, hs = clips.at("Idle_Loop", t / 2.9)
        still = ease(t, 2.95, 3.75)
        D = blend(W, S, still)
        for side in "LR": b.fingers(D, side, 13)  # loose hands, the library makes fists
        # standing: calm and upright, not the ready stance of a game figure
        breath = math.sin(t * 2 * math.pi / 3.6)
        sway = 0.010 * hum(t, 1.0, 0.55) * still
        up = {"C_Hips": rz(1.5 * hum(t, 3, 0.4)), "C_Spine": rx(1), "C_Chest": rx(1.5 + 0.5 * breath), "C_UpperChest": rx(4 + 0.9 * breath)}
        for n, q in up.items(): D[n] = W[n].slerp(q, still)
        # she leans in a little when she says it, and lets her head sink afterwards
        say, sink = soft(t, 4.4, 5.0) * (1 - 0.5 * soft(t, 7.4, 8.6)), soft(t, 7.3, 8.5)
        for n, k in (("C_Spine", 1.5), ("C_Chest", 3), ("C_UpperChest", 5)): D[n] = D[n] @ rx(k * say)
        # her eyes find him early, the head follows, the body comes last
        man = Vector((-1.16, 3.42, 1.10)) - Vector((xy[0], xy[1], 1.45))
        to = math.degrees(math.atan2(man.x, -man.y)) - a
        seen = soft(t, 0.9, 2.2)
        yaw = clamp(to + 19 * soft(t, 2.6, 3.8), -52, 52) * seen  # the face stays open to the camera, the eyes do the rest
        down = math.degrees(math.atan2(-man.z, math.hypot(man.x, man.y)))
        nod = down * 0.55 * seen + keys(t, [(4.3, 0), (4.75, 3), (5.05, -1), (5.35, 5), (5.75, 2), (6.0, 0), (6.35, -2), (6.8, 6), (7.2, 5), (8.4, 17), (10, 18)])
        tilt = 5 * soft(t, 3.6, 4.6) + 1.2 * hum(t, 7, 0.6)
        shake = keys(t, [(5.7, 0), (5.95, -3), (6.2, 3), (6.45, -2), (6.75, 1.5), (7.1, 0)])  # a small "no" on: everything we could
        D["C_Neck"] = rz(yaw * 0.45 + shake * 0.5) @ rx(6 + nod * 0.4) @ ry(tilt * 0.4)
        D["C_Head"] = rz(yaw + shake) @ rx(nod) @ ry(tilt)
        for e in "LR": D[f"J_Adj_{e}_FaceEye"] = D["C_Head"] @ rz(clamp(to - yaw, -12, 12) * soft(t, 0.5, 1.2) * (1 - 0.7 * sink)) @ rx(clamp(down - nod, -6, 8) * seen + 5 * sink)
        # hips: rise and fall with the steps, weight on one leg at the end
        drop = mix(-0.020, -0.012, still)
        hip = Vector((hw.x * b.hip * (1 - still), 0, drop + hw.z * b.hip * 0.6 * (1 - still))) + Vector((0.018 * still * soft(t, 3.6, 4.6) + sway, 0, -0.004 * still))
        if sag is not None: hip.z -= sag[f]
        # feet
        turn = rz(-a)
        lack = 0
        for side in "LR":
            p, tip, toe = feet.at(side, t)
            goal = turn @ (p - Vector((xy[0], xy[1], 0)))
            bend = Vector((0.06 if side == "L" else -0.06, -1, 0))
            _, short = b.leg(D, hip, side, goal, turn @ tip, bend, turn @ toe, LEGS)
            lack = max(lack, short)
        need.append(lack)
        if sag is None: continue
        # hands: together in front of her, opening once: everything we could
        hold = ease(t, 3.25, 4.35)
        give = ease(t, 5.75, 6.35) * (1 - ease(t, 7.0, 8.0))
        low = -0.02 * sink + 0.006 * breath
        for side, m in (("L", 1), ("R", -1)):
            near = Vector((m * 0.052, -0.205 - (0.022 if side == "L" else 0), 0.905 + (0.012 if side == "L" else 0) + low))
            wide = Vector((m * 0.170, -0.245, 0.945 + low))
            wrist = near.lerp(wide, give) + Vector((sway * 0.4, 0, 0))
            # fingers point to the other side and down, palms to the body; when they open, palms turn up
            shut = frame(Vector((-m * 0.80, -0.22, -0.52)), Vector((0, 0, 1))) @ frame(Vector((m, 0, 0)), Vector((0, -1, 0))).inverted()
            wide_ = frame(Vector((m * 0.25, -0.92, -0.10)), Vector((m * 0.95, 0.15, 0.35))) @ frame(Vector((m, 0, 0)), Vector((0, -1, 0))).inverted()
            q = shut.slerp(wide_ if shut.dot(wide_) >= 0 else -wide_, give)
            b.arm_to(D, hip, side, wrist, q, Vector((m * 0.55, 0.75, -0.45)), hold, mix(17, 9, give))
        b.key(f, D, hip, (xy[0], xy[1], 0), a)
        shade = bpy.data.objects["shade doctor"]
        shade.location, shade.rotation_euler = (xy[0], xy[1], 0.004), (0, 0, rad(a))
        shade.keyframe_insert("location", frame=f); shade.keyframe_insert("rotation_euler", frame=f)
        # face
        m, x = dict.fromkeys("AIUEO", 0.0), (t - 4.7) * FPS
        for (p0, k0, v0), (p1, k1, v1) in zip(SAY, SAY[1:]):
            if p0 <= x < p1:
                g = soft(x, p0, p1)
                if k0: m[k0] += 1.35 * v0 * (1 - g)
                if k1: m[k1] += 1.35 * v1 * g
        jaw = 0.38 * (m["I"] + m["E"] + m["U"])  # seen from afar and from the side, the jaw has to help
        m["A"] += jaw
        sad = soft(t, 3.0, 4.4)
        b.look(f, BRW_Sorrow=mix(0.15, 0.72, sad) + 0.12 * sink, EYE_Sorrow=0.28 * sad, MTH_Down=0.18 * sad * (1 - clamp(sum(m.values()) * 1.4)), EYE_Close=max(blinks(t, 0.7, 2.35, 4.35, (5.55, 0.05), (7.45, 0.30), 9.2), 0.22 * sink), **{f"MTH_{k}": v for k, v in m.items()})
    return need


def smooth(need):
    """The deepest dip of the neighbouring pictures, rounded off: never too short, never sudden."""
    n = np.array(need)
    n = np.max([np.roll(np.pad(n, 6, mode="edge"), i) for i in range(-4, 5)], axis=0)
    w = np.exp(-0.5 * (np.arange(-6, 7) / 2.2) ** 2)
    return np.convolve(n, w / w.sum(), "same")[6:-6] + 0.001


# ---------- the man ----------
SEAT, FACE = (-1.225, 3.475), 78
EYES = 7  # a little down, or white shows under them


def man(b, clips):
    up_ = 0.545 - b.hip                                      # hips just above the seat
    knee = (b.H["L_LowerLeg"] - b.H["L_UpperLeg"]).length
    for f in range(0, SECONDS * FPS + 1):
        t = f / FPS
        S, _ = clips.at("Sitting_Idle_Loop", t / 3.2)
        D = dict(S)
        br = math.sin(t * 2 * math.pi / 3.9 + 0.6) * mix(1, 1.5, soft(t, 5.2, 6.6))
        see = ease(t, 2.55, 3.75)                            # he notices her and looks up
        hit = soft(t, 5.15, 5.9)                             # "sorry" arrives
        gone = ease(t, 7.0, 9.3)                             # and he sinks
        sit = mix(1.0, 0.45, see) + 0.30 * gone              # how bent he is
        hip = Vector((0, 0, up_))
        D["C_Hips"] = rx(mix(-6, -3, see))
        D["C_Spine"] = rx(14 * sit)
        D["C_Chest"] = rx(27 * sit + 0.7 * br)
        D["C_UpperChest"] = rz(3 * see) @ rx(35 * sit + 1.1 * br - 1.5 * hit)
        her = keys(t, [(2.4, -24), (3.6, -9), (10, -7)])      # follows her to where she stops
        nod = keys(t, [(0, 47), (1.6, 49), (2.55, 47), (3.7, -9), (5.2, -10), (5.75, -6), (7.0, -5), (9.3, 21), (10, 23)], ease)
        roll = 1.0 * hum(t, 2.0, 0.5) - 3 * hit * (1 - gone)
        yaw = her * mix(0.15, 1, see) * (1 - 0.6 * gone)
        D["C_Neck"] = rz(yaw * 0.5) @ rx(mix(38 * sit, nod, 0.55)) @ ry(roll * 0.4)
        D["C_Head"] = rz(yaw) @ rx(nod) @ ry(roll)
        for e in "LR": D[f"J_Adj_{e}_FaceEye"] = D["C_Head"] @ rz(6 * see * (1 - 0.6 * gone) + 1.2 * hum(t, 5, 1.7) * hit) @ rx(EYES * see + 2 * gone)
        for side, m in (("L", 1), ("R", -1)):
            D[f"{side}_Shoulder"] = D["C_UpperChest"] @ rz(-m * 6) @ ry(m * (5 - 2.0 * hit - 0.8 * br))
            foot = rz(m * 7)
            ankle = Vector((m * 0.125, -knee - 0.012 + (0.030 if side == "R" else 0), b.H["L_Foot"].z))
            b.leg(D, hip, side, ankle, foot, Vector((m * 0.10, -1, 0.35)))
            # hands hang together between the knees, the arms rest on the legs
            tight = 0.010 * hit
            shiver = 0.0016 * hum(t, 11 + m, 6) * soft(t, 5.4, 6.4)
            wrist = Vector((m * (0.062 - tight), -knee + 0.045 - (0.018 if side == "L" else 0), 0.640 + (0.010 if side == "L" else 0) + shiver))
            hand = frame(Vector((-m * 0.42, -0.62, -0.62)), Vector((-m * 0.30, -0.55, 0.70))) @ frame(Vector((m, 0, 0)), Vector((0, -1, 0))).inverted()
            b.arm_to(D, hip, side, wrist, hand, Vector((m * 0.85, 0.35, -0.30)), 1.0, mix(15, 21, hit))
        b.key(f, D, hip, (*SEAT, 0), FACE)
        b.look(f, BRW_Sorrow=keys(t, [(0, 0.35), (2.6, 0.35), (3.7, 0.50), (5.2, 0.50), (6.2, 0.95), (10, 1.0)]), EYE_Sorrow=mix(0.15, 0.45, hit), EYE_Spread=0.06 * hit * (1 - gone), MTH_Sorrow=mix(0.25, 0.55, hit), EYE_Close=max(blinks(t, 1.2, 2.5, 4.4, 5.95, (7.35, 0.18), (8.9, 0.10)), mix(0.30, 0.02, see) + 0.34 * gone))
