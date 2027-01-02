# Acting for the 3D people: library movements, planted feet, placed hands, eyes, mouth.
# A pose is a turn away from the T-pose for every bone, in the space of the person (looks towards -y, z up, +x is their left).
import math
import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector

FPS = 24
I = Quaternion()
def rad(a): return math.radians(a)
def rx(a): return Quaternion((1, 0, 0), rad(a))   # plus leans forward
def ry(a): return Quaternion((0, 1, 0), rad(a))   # plus tilts towards the left shoulder
def rz(a): return Quaternion((0, 0, 1), rad(a))   # plus turns to their left
def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def soft(t, a, b): k = clamp((t - a) / (b - a)); return k * k * (3 - 2 * k)
def ease(t, a, b): k = clamp((t - a) / (b - a)); return k * k * k * (k * (6 * k - 15) + 10)
def mix(a, b, k): return a + (b - a) * k
def keys(t, pts, fn=soft):
    """Value over time from [(time, value), ...], easing between them."""
    if t <= pts[0][0]: return pts[0][1]
    for (a, u), (b, v) in zip(pts, pts[1:]):
        if t <= b: return mix(u, v, fn(t, a, b))
    return pts[-1][1]
def hum(t, seed=0.0, speed=1.0): return (math.sin(t * 1.3 * speed + seed) + 0.6 * math.sin(t * 2.17 * speed + seed * 2.3) + 0.4 * math.sin(t * 3.7 * speed + seed * 5.1)) / 2


def frame(d, e):
    """Turn whose first axis is d and whose second lies towards e."""
    d = d.normalized()
    e = (e - d * e.dot(d)).normalized()
    f = d.cross(e)
    return Matrix((d, e, f)).transposed().to_quaternion()


class Clips:
    def __init__(self, path):
        z = np.load(path)
        self.names = [str(n) for n in z["names"]]
        self.q = {k: z[k] for k in z.files if k != "names" and not k.endswith(" hips")}
        self.hip = {k: z[k + " hips"] for k in self.q}

    def at(self, name, cycle):
        """The pose at a moment of the loop (0..1) and the way the hips moved, in hip heights."""
        q, h = self.q[name], self.hip[name]
        n = len(q) - 1
        x = (cycle % 1.0) * n
        a = int(x); k = x - a; b = (a + 1) % (n + 1)
        out = {m: Quaternion(q[a, i]).slerp(Quaternion(q[b, i]), k) for i, m in enumerate(self.names)}
        return out, Vector(h[a] * (1 - k) + h[b] * k)


def blend(A, B, k):
    if k <= 0: return dict(A)
    if k >= 1: return dict(B)
    return {b: A[b].slerp(B[b], k) if A[b].dot(B[b]) >= 0 else A[b].slerp(-B[b], k) for b in A if b in B}


class Body:
    def __init__(self, arm, face):
        self.arm, self.face = arm, face
        self.bones = []
        def walk(b):
            self.bones.append(b)
            for c in b.children: walk(c)
        for b in arm.data.bones:
            if not b.parent: walk(b)
        self.R = {b.name: b.matrix_local.to_quaternion() for b in self.bones}
        self.H = {b.name[6:] if b.name.startswith("J_Bip_") else b.name: b.head_local.copy() for b in self.bones}
        self.hip = self.H["C_Hips"].z
        for p in arm.pose.bones: p.rotation_mode = "QUATERNION"
        arm.rotation_mode = "XYZ"
        self.last = {}

    def heads(self, D, hip):
        """Where every joint is, for a pose."""
        P, W = {}, {}
        for b in self.bones:
            n = b.name[6:] if b.name.startswith("J_Bip_") else b.name
            pn = None if not b.parent else (b.parent.name[6:] if b.parent.name.startswith("J_Bip_") else b.parent.name)
            W[n] = D.get(n, W[pn] if pn else I)
            P[n] = b.head_local.copy() if pn is None else P[pn] + W[pn] @ (b.head_local - b.parent.head_local)
            if n == "C_Hips": P[n] = self.H[n] + hip
        return P, W

    def limb(self, D, hip, names, target, bend, end_turn, front0, twist=0.0, soft_=0.0):
        """Two bones that reach a target. bend: where the knee or elbow points."""
        a, b, c = names
        P, _ = self.heads(D, hip)
        A0, B0, C0 = self.H[a], self.H[b], self.H[c]
        l1, l2, root = (B0 - A0).length, (C0 - B0).length, P[a]
        v = target - root
        r = clamp(v.length, abs(l1 - l2) + 0.01, (l1 + l2) * 0.9985)
        if soft_:                             # near full stretch the elbow must not snap: the reach fades out
            full = (l1 + l2) * 0.9985
            if v.length > full - soft_: r = full - soft_ * math.exp((full - soft_ - v.length) / soft_)
        d = v.normalized()
        e = (bend - d * bend.dot(d)).normalized()
        x = (l1 * l1 - l2 * l2 + r * r) / (2 * r)
        joint = root + d * x + e * math.sqrt(max(0, l1 * l1 - x * x))
        end = root + d * r
        D[a] = frame(joint - root, e) @ frame(B0 - A0, front0).inverted()
        low = end - joint
        e2 = e
        if twist and end_turn: e2 = (e * (1 - twist) + (end_turn @ front0) * twist)
        D[b] = frame(low, e2) @ frame(C0 - B0, front0).inverted()
        if end_turn: D[c] = end_turn
        return end, (v.length - r)

    def leg(self, D, hip, s, ankle, foot, bend, toe=None, soft_=0.0):
        got = self.limb(D, hip, (f"{s}_UpperLeg", f"{s}_LowerLeg", f"{s}_Foot"), ankle, bend, foot, Vector((0, -1, 0)), soft_=soft_)
        D[f"{s}_ToeBase"] = toe or foot
        return got

    def arm_to(self, D, hip, s, wrist, hand, bend, k=1.0, curl=10):
        """Bring a hand somewhere. k blends from the pose it had."""
        if k <= 0: return
        old = {n: D[n] for n in (f"{s}_UpperArm", f"{s}_LowerArm", f"{s}_Hand")}
        self.limb(D, hip, tuple(old), wrist, bend, hand, Vector((0, 1, 0)), 0.5, 0.030)
        for n, q in old.items():
            if q.dot(D[n]) < 0: q = -q
            D[n] = q.slerp(D[n], k)
        self.fingers(D, s, curl, k)

    def fingers(self, D, s, curl, k=1.0):
        m = 1 if s == "L" else -1
        for i, f in enumerate(("Index", "Middle", "Ring", "Little")):
            for j in (1, 2, 3):
                n, q = f"{s}_{f}{j}", D[f"{s}_Hand"] @ ry(m * (curl * (1 + 0.12 * i)) * j)
                D[n] = (D[n] if D[n].dot(q) >= 0 else -D[n]).slerp(q, k) if n in D and k < 1 else q
        for j in (1, 2, 3): D[f"{s}_Thumb{j}"] = D[f"{s}_Hand"] @ rz(-m * 8 * (j - 1)) @ ry(m * 6 * j)

    def key(self, f, D, hip, at, look):
        W = {}
        for b in self.bones:
            n = b.name[6:] if b.name.startswith("J_Bip_") else b.name
            pn = None if not b.parent else (b.parent.name[6:] if b.parent.name.startswith("J_Bip_") else b.parent.name)
            up = W[pn] if pn else I
            W[n] = D.get(n, up)
            if n not in D: continue
            R = self.R[b.name]
            q = R.inverted() @ up.inverted() @ W[n] @ R
            if n in self.last and self.last[n].dot(q) < 0: q = -q
            self.last[n] = q
            p = self.arm.pose.bones[b.name]
            p.rotation_quaternion = q
            p.keyframe_insert("rotation_quaternion", frame=f)
        # the hip bone is tied to the root and cannot be moved, so the whole figure moves with the hips
        self.arm.location, self.arm.rotation_euler = Vector(at) + rz(look) @ hip, (0, 0, rad(look))
        self.arm.keyframe_insert("location", frame=f)
        self.arm.keyframe_insert("rotation_euler", frame=f)

    def look(self, f, **k):
        """Face keys: short names as in the model, for example BRW_Sorrow."""
        for b in self.face.data.shape_keys.key_blocks:
            n = b.name.split("Fcl_")[-1]
            if n in k:
                b.value = clamp(k[n])
                b.keyframe_insert("value", frame=f)


def blinks(t, *times):
    """Eyelids: closes fast, opens a little slower. A time can be (time, how long it stays closed)."""
    v = 0
    for b in times:
        a, hold = b if isinstance(b, tuple) else (b, 0.04)
        v = max(v, min(soft(t, a, a + 0.09), 1 - soft(t, a + 0.09 + hold, a + 0.25 + hold)))
    return v


# ---------- walking ----------
PITCH = [(0.0, -15), (0.10, 0), (0.36, 0), (0.50, 17), (0.62, 44), (0.74, 26), (0.88, -8), (1.0, -15)]  # the foot after it lands: heel first, flat, up on the toes, through the air


class Steps:
    """Feet that stay where they land. plan: per side [(time, (x, y), look, how big the roll is)], z is the floor."""
    def __init__(self, body, plan, high=0.03):
        self.b, self.plan, self.high = body, plan, high
        self.h = body.H["L_Foot"].z
        self.ball, self.heel = Vector((0, -0.105, -self.h)), Vector((0, 0.045, -self.h))

    def planted(self, spot, look, pitch):
        """The ankle, when the foot is tipped but still touches the floor."""
        base = Vector((*spot, self.h))
        turn, tip = rz(look), rz(look) @ rx(pitch)
        pivot = self.ball if pitch > 0 else self.heel
        return base + turn @ pivot - tip @ pivot, tip

    def at(self, s, t):
        p = self.plan[s]
        i = max((n for n, q in enumerate(p) if q[0] <= t), default=0)
        t0, spot, look, roll = p[i]
        if i + 1 >= len(p):
            k = clamp((t - t0) / 0.14)
            pitch = PITCH[0][1] * roll * (1 - k)
            a, tip = self.planted(spot, look, pitch)
            return a, tip, rz(look) if pitch > 0 else tip
        t1, spot1, look1, roll1 = p[i + 1]
        u = clamp((t - t0) / (t1 - t0))
        r = mix(roll, roll1, soft(u, 0.4, 0.8))
        pitch = keys(u, PITCH) * r
        off = 0.62
        if u <= off:
            a, tip = self.planted(spot, look, pitch)
            return a, tip, rz(look) if pitch > 0 else tip
        a0, _ = self.planted(spot, look, PITCH[4][1] * r)
        a1, _ = self.planted(spot1, look1, PITCH[0][1] * roll1)
        k = (u - off) / (1 - off)
        g = k * k * (3 - 2 * k) * 0.6 + k * 0.4
        a = a0.lerp(a1, g)
        a.z += self.high * math.sin(math.pi * k)
        l = mix(look, look1, soft(k, 0, 1))
        tip = rz(l) @ rx(pitch)
        return a, tip, tip @ rx(-0.4 * max(0, pitch))


class Path:
    """A smooth way along the floor, measured backwards from its end."""
    def __init__(self, *p):
        p = [np.array(q, float) for q in p]
        t = np.linspace(0, 1, 600)[:, None]
        self.xy = p[0] * (1 - t) ** 3 + p[1] * 3 * t * (1 - t) ** 2 + p[2] * 3 * t * t * (1 - t) + p[3] * t ** 3
        self.s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(self.xy, axis=0), axis=1))])
        self.s -= self.s[-1]

    def at(self, s): return np.array([np.interp(s, self.s, self.xy[:, i]) for i in (0, 1)])

    def look(self, s):
        d = self.at(min(0, s + 0.05)) - self.at(min(0, s + 0.05) - 0.1)
        return math.degrees(math.atan2(d[0], -d[1]))
