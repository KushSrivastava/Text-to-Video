"""The sound from 2:00 to 5:00: his room, the phone, the door; then the tea stall at the road. Every noise is made with code, the voices are the approved ones. No music.
Uses the noises of source/foley.py and puts these three minutes behind sound-120.wav.
Run: .venv/Scripts/python.exe day.py"""
import json
import pathlib
import re

import numpy as np
import soundfile as sf

here = pathlib.Path(__file__).resolve().parent
code = (here.parent / "source" / "foley.py").read_text(encoding="utf8")
old = 'plan = json.loads((here / "shots.json").read_text())'
assert code.count(old) == 1
SEC = dict(s16=9, s17=11, s18=11, s19=3, s19b=4, s20=8, s21=9, s22=9, s23=7, s24=9, s25=5, s26=10, s27=4, s27b=5, s28=5, s29=9, s30=8, s30b=6, s31=10, s32=5, s32b=5, s33=6, s34=9, s35=6, s36=7)
own, t = {"shots": [], "seconds": sum(SEC.values())}, 0
for k, v in SEC.items():
    own["shots"].append({"id": k, "start": t, "sec": v})
    t += v
assert t == 180, t
f = {"__file__": str(here.parent / "source" / "foley.py"), "__name__": "foley"}
exec(compile(code.replace(old, f"plan = {own!r}"), "foley.py", "exec"), f)
R, N, T, TAU, tt, noise, add, room, air, babble, bed, bell, birds, click, cloth, curve, hump, horn, motor, rng, soften, step, thud, whoosh, place, things, voice = (f[k] for k in "R N T TAU tt noise add room air babble bed bell birds click cloth curve hump horn motor rng soften step thud whoosh place things voice".split())
STREET, END = T["s24"], 180
far = np.zeros_like(things)                             # traffic: quieter while somebody speaks


class into:
    """Noises made inside this block go to another bus."""
    def __init__(self, bus): self.bus = bus
    def __enter__(self): self.was, f["things"] = f["things"], self.bus
    def __exit__(self, *a): f["things"] = self.was


def paper(at, d, level, pan=0.0):
    n = np.arange(0, d + 0.05, 0.04)
    add(things, at, noise(d, 1100, 7000, 2) * hump(d, 0.55) * (0.7 + 0.3 * np.interp(tt(d), n, rng.uniform(-1, 1, len(n)))), level, pan)


# ===== His room =====
q = tt(STREET)
bed(0, STREET, 130, 420, 0.0105, 0.3)
bed(0, STREET, 500, 1500, 0.0026, 0.5, 0.3)
near = np.interp(q, [0, 8.9, 9.1, T["s19b"] - 0.1, T["s19b"], T["s20"], T["s20"] + 0.1, T["s22"] - 0.1, T["s22"], STREET], [1, 1, 0.55, 0.55, 0.8, 0.8, 0.5, 0.5, 0.9, 1])      # the fan: near in the wide pictures
add(place, 0, (np.sin(TAU * 49 * q) + 0.5 * np.sin(TAU * 98 * q + 1)) * (1 + 0.25 * np.sin(TAU * 2.4 * q)) * near, 0.0045)
add(place, 0, noise(STREET, 180, 900) * (0.5 + 0.5 * np.sin(TAU * 2.4 * q)) ** 2 * near, 0.0075)
for t0, d, n in ((1.5, 2.4, 3), (12.5, 2.0, 2), (26.0, 2.2, 3), (40.5, 2.0, 2), (61.5, 2.0, 3), (66.0, 2.0, 3)): birds(t0, d, 0.0075, n)
for at, d, hz, pan in ((3.2, 0.22, 390, 0.6), (3.5, 0.34, 390, 0.6), (17.9, 0.3, 330, 0.7), (43.3, 0.2, 430, 0.5), (60.9, 0.3, 360, 0.6), (67.6, 0.25, 400, 0.5)): horn(at, d, hz, 0.0042, pan)

b = T["s16"]
paper(b + 1.05, 0.9, 0.0060, 0.3); paper(b + 4.95, 1.1, 0.0065, 0.3); paper(b + 8.0, 0.8, 0.0050, 0.3)
air(b + 4.55, 1.25, 0.013, True); air(b + 6.05, 1.45, 0.016, False, 0.12)


def buzz(at, level):
    """The phone shakes in his hand: twice."""
    for a, z in ((0.0, 0.35), (0.5, 0.75)):
        p = tt(z - a)
        w = (np.sin(TAU * 158 * p) + 0.45 * np.sin(TAU * 316 * p + 1) + 0.16 * np.maximum(0, np.sin(TAU * 158 * p)) ** 3 * noise(z - a, 300, 2200)) * np.minimum(1, np.minimum(p / 0.02, (z - a - p) / 0.03))
        add(things, at + a, room(w, 0.3, 0.1, 3000), level)


for at in (0.9, 2.9, 7.0): buzz(T["s17"] + at, 0.034)
air(T["s17"] + 5.0, 0.9, 0.010, False, 0.15)


def tap(at, level, hz):
    """A finger on the glass and the small tick of the keyboard."""
    p = tt(0.05)
    add(things, at, np.sin(TAU * 190 * p) * np.exp(-110 * p), level * 0.9)
    add(things, at + 0.004, (np.sin(TAU * hz * p) + 0.5 * np.sin(TAU * hz * 2.1 * p)) * np.exp(-230 * p) + 0.5 * noise(0.05, 2000, 7000) * np.exp(-420 * p), level * 0.75)


src = (here / "leaving.py").read_text(encoding="utf8")
LETTERS = eval(re.search(r"^LETTERS = (\[.*?\])", src, re.M).group(1))
BACK = [6.35 + i * 0.178 + 0.02 * np.sin(i * 2.3) for i in range(18)]                       # as in leaving.py
for i, at in enumerate(LETTERS): tap(T["s18"] + at, 0.034 * rng.uniform(0.8, 1.1), 1750 * rng.uniform(0.97, 1.03))
for i, at in enumerate(BACK): tap(T["s18"] + at, 0.028 * rng.uniform(0.85, 1.05), 1380)
air(T["s18"] + 4.75, 1.1, 0.012, False, 0.2)
b = T["s19"] + 0.80
tap(b, 0.036, 1750)
for late, a, z, d, g in ((0.05, 420, 980, 0.11, 1.0), (0.15, 760, 1320, 0.10, 0.7)):        # sent
    p = tt(d)
    add(things, b + late, room(np.sin(TAU * np.cumsum(np.linspace(a, z, len(p))) / R) * np.sin(np.pi * p / d) ** 2, 0.3, 0.15), 0.026 * g)
b = T["s19b"]
air(b + 0.20, 0.75, 0.014, True); air(b + 1.0, 1.35, 0.026, False, 0.15); cloth(b + 1.05, 0.7, 0.007)
b = T["s20"]
for at, d in ((1.75, 1.0), (3.95, 1.05)): add(things, b + at, noise(d, 1800, 6000, 2) * hump(d, 0.5), 0.0022)
b = T["s21"]
air(b + 3.4, 1.2, 0.011, False, 0.2)
click(b + 6.60, 0.055, 2400, 0.05); thud(b + 6.605, 0.030, 210, 0.07)
air(b + 7.3, 1.1, 0.012, True)
b = T["s22"]
air(b + 0.25, 0.9, 0.015, True)
add(things, b + 1.15, noise(1.35, 900, 5200, 2) * hump(1.35, 0.45) * (0.65 + 0.35 * np.sin(TAU * 11 * tt(1.35))), 0.0095, -0.15)
cloth(b + 5.55, 1.60, 0.022); cloth(b + 7.5, 0.7, 0.012, 0.2)
for k in range(3):                                                                            # the old bed lets him go
    p = tt(0.16)
    add(things, b + 6.05 + 0.24 * k, np.sin(TAU * np.cumsum(np.linspace(600 - 60 * k, 470 - 50 * k, len(p))) / R) * hump(0.16, 0.3) * (0.6 + 0.4 * np.sin(TAU * 58 * p)), 0.0065 / (1 + 0.5 * k), 0.1)
for at, g, pan in ((7.95, 0.045, 0.15), (8.52, 0.050, 0.3)): step(b + at, "shoe", g, pan)
b = T["s23"]
whoosh(b + 0.05, 0.80, 0.020, 150, 700, (0.7, 0.55))
thud(b + 0.85, 0.16, 74, 0.40, 0.6); thud(b + 0.855, 0.06, 190, 0.16, 0.6); click(b + 0.95, 0.040, 1900, 0.06, 0.6)
wall = np.zeros_like(things)
with into(wall):
    for k in range(7): step(b + 1.55 + 0.53 * k, "shoe", 0.085 * 0.80**k, 0.6)
for ch in (0, 1): wall[:, ch] = soften(wall[:, ch].astype(float), 420)
things += wall
paper(b + 0.95, 0.6, 0.010, 0.0); paper(b + 2.4, 0.7, 0.0055); paper(b + 3.95, 0.75, 0.020, 0.05); paper(b + 4.60, 0.85, 0.011, 0.1)
add(things, b + 5.45, noise(0.10, 700, 4200) * np.exp(-55 * tt(0.10)), 0.020, 0.1)

# ===== The street =====
D = END - STREET
bed(STREET, D, 60, 380, 0.0250, 0.35)
bed(STREET, D, 380, 1500, 0.0080, 0.45, -0.1)
bed(STREET, D, 2200, 6500, 0.0016, 0.5, 0.2)
add(place, STREET, babble(D, 9, 1) * np.minimum(1, (D - tt(D)) / 0.02), 0.0105, 0.3)         # the other guests
# the stove: loud where we stand beside it
stand = {"s24": 0.6, "s25": 1.0, "s34": 0.75, "s35": 0.9, "s36": 0.55}
g = np.zeros(int(D * R))
for k, v in SEC.items():
    if T[k] >= STREET: g[int((T[k] - STREET) * R):int((T[k] + v - STREET) * R)] = stand.get(k, 0.35)
g = np.convolve(g, np.ones(2205) / 2205, "same")
add(place, STREET, (noise(D, 500, 3200, 2) * (1 + 0.18 * np.interp(tt(D), np.arange(0, D + 1, 0.11), rng.uniform(-1, 1, len(np.arange(0, D + 1, 0.11))))) + 0.5 * noise(D, 90, 260)) * g, 0.0085, 0.35)
for t0, d, n in ((72.0, 2.5, 4), (86.0, 2.5, 3), (109.2, 2.0, 3), (127.5, 2.5, 4), (152.5, 2.5, 4), (174.5, 2.5, 4)): birds(t0, d, 0.0075, n)
t = STREET + 0.9
while t < END - 0.4:                                                                         # the ladle against the pan
    shot = max((k for k in T if T[k] <= t), key=lambda k: T[k])
    if shot != "s25":
        p = tt(0.16)
        add(far, t, sum(a * np.sin(TAU * hz * p) * np.exp(-c * p) for hz, a, c in ((1480, 1, 34), (2310, 0.6, 45), (3920, 0.35, 60))) * np.minimum(1, p / 0.001), 0.011 * stand.get(shot, 0.35) * rng.uniform(0.6, 1.1), 0.35)
    t += 1 / 0.62 * rng.uniform(0.93, 1.07) * (0.5 if rng.random() < 0.3 else 1)

# the vehicles pass when they pass in the picture
ENGINE = {"auto": (43, 1700, 0.030), "bus": (23, 620, 0.046), "tempo": (29, 800, 0.034), "car1": (38, 420, 0.014), "car2": (38, 420, 0.014), "scooter": (64, 1500, 0.020)}
LANE, EYE = {"near": (5.15, -1), "far": (8.75, 1)}, {"s25": 1.18, "s29": -0.52, "s30b": -0.52, "s33": -0.52, "s32": -0.52, "s30": 0.56, "s32b": 0.56, "s34": 0.62}
chai = (here / "chai.py").read_text(encoding="utf8")
passes = []
for part in re.split(r"^@shot\(", chai, flags=re.M)[1:]:
    shot = re.match(r'"(\w+)"', part).group(1)
    cars = re.search(r"Traffic\((\[\(.*?\)\])", part)
    for name, lane, x, v in (eval(cars.group(1)) if cars else []):
        y, way = LANE[lane]
        when = (EYE.get(shot, 0) - x) / (v * way)
        if -1.0 < when < SEC[shot] + 1.0: passes.append((T[shot] + when, name, lane, way, v))
passes += [(T["s27"] + 2.6, "auto", "far", 1, 5.0), (T["s27b"] + 3.4, "scooter", "near", -1, 6.0)]
passes.sort()
with into(far):
    for at, name, lane, way, v in passes:
        pitch, soft_, level = ENGINE[name]
        d, away = 6.0, LANE[lane][0] + 2.6
        x = np.linspace(-d / 2, d / 2, 25)
        loud = [(round(a + d / 2, 3), float(away / np.hypot(away, a * v)) ** 1.6 * np.sin(np.pi * (a + d / 2) / d) ** 0.5) for a in x]
        slide = [(a + d / 2, pitch * (1 - 0.035 * np.tanh(a * v / away))) for a in x]
        motor(at - d / 2, d, slide, loud, level * 7.5 / away, (-0.8 * way, 0.8 * way), soft_)
        add(far, at - d / 2, noise(d, 160, 1100) * np.interp(tt(d), *zip(*loud)) ** 1.5, 0.0115 * 7.5 / away * (1.7 if name == "bus" else 1), (-0.8 * way, 0.8 * way))
    for at, d, hz, lv, pan in ((72.3, 0.16, 420, 0.016, -0.5), (72.55, 0.42, 420, 0.018, -0.3), (77.9, 0.30, 350, 0.012, 0.6), (94.1, 0.18, 440, 0.011, 0.5), (106.7, 0.35, 380, 0.011, -0.6), (116.6, 0.15, 430, 0.012, 0.3), (116.8, 0.30, 430, 0.012, 0.4),
                               (129.3, 0.40, 300, 0.009, -0.5), (140.0, 0.30, 410, 0.012, 0.5), (154.3, 0.55, 340, 0.011, -0.4), (165.6, 0.2, 450, 0.010, 0.6), (174.6, 0.20, 400, 0.014, -0.5), (174.9, 0.45, 400, 0.016, -0.3), (178.6, 0.35, 360, 0.012, 0.6)): horn(at, d, hz, lv, pan)

# ===== What they do =====
b, n = T["s24"], 0
while 5.15 - 0.5517 * n > -0.2:                                                               # he comes in from the left
    at = 5.15 - 0.5517 * n
    step(b + at, "road", 0.018 + 0.030 * at / 5.15, -0.75 + 0.6 * at / 5.15)
    n += 1
step(b + 5.15 + 0.58, "road", 0.034, -0.1)
cloth(b + 2.9, 0.6, 0.008, -0.4); cloth(b + 5.8, 0.6, 0.010, -0.1)


def pour(at, d, level, pan):
    """A thin stream into a glass: the tone climbs while the glass fills."""
    p = tt(d)
    climb = np.interp(p, [0, d], [520, 1350])
    drops = sum(np.interp(p, np.arange(0, d + 0.1, 0.012), rng.uniform(0, 1, len(np.arange(0, d + 0.1, 0.012))) ** 4) * np.sin(TAU * np.cumsum(climb * m * (1 + 0.05 * np.interp(p, np.arange(0, d + 0.1, 0.02), rng.uniform(-1, 1, len(np.arange(0, d + 0.1, 0.02)))))) / R + m) * a for m, a in ((1, 1.0), (1.63, 0.6), (2.4, 0.35)))
    w = 0.75 * drops + 0.34 * noise(d, 900, 5200, 2) + 0.20 * noise(d, 250, 700)
    add(things, at, w * np.minimum(1, np.minimum(p / 0.05, (d - p) / 0.10)), level, pan)


b = T["s25"]
pour(b + 0.32, 1.72, 0.042, -0.15); pour(b + 2.68, 1.46, 0.044, 0.05)
for late in (0.02, 0.13, 0.31): click(b + 2.06 + late, 0.010, 1900, 0.05, -0.1); click(b + 4.16 + late, 0.010, 1700, 0.05, 0.05)
cloth(b + 2.1, 0.5, 0.009, 0.1)


def tink(at, level, pan=0.0, hz=2900):
    p = tt(0.35)
    add(things, at, sum(a * np.sin(TAU * hz * m * p) * np.exp(-c * p) for m, a, c in ((1, 1, 22), (1.57, 0.6, 30), (2.31, 0.4, 42))) * np.minimum(1, p / 0.0006), level, pan)


b = T["s26"]
cloth(b + 0.6, 0.9, 0.010, 0.2); cloth(b + 1.1, 0.9, 0.010, -0.2); tink(b + 1.98, 0.007, 0.0)
add(things, b + 8.30, noise(0.42, 1400, 5200, 2) * hump(0.42, 0.7), 0.0085, 0.2)                # he drinks
air(b + 9.0, 0.5, 0.008, False, 0, 0.2)
cloth(b + 7.1, 0.5, 0.009, -0.25)


def load(path):
    w, r0 = sf.read(path)
    w = w if w.ndim == 1 else w.mean(axis=1)
    return np.interp(np.arange(0, len(w), r0 / R), np.arange(len(w)), w)


def laugh(who, at, bouts, level, pan, pitch):
    """A laugh out of single 'ha' sounds of the same voice: quick, falling, breathy, softer towards the end of every breath."""
    x = load(here.parent / "takes" / f"laugh-{who}-1.wav")
    size = np.sqrt(np.convolve(x**2, np.ones(1323) / 1323, "same"))
    tops, s_ = [], size.copy()
    for _ in range(4):
        i = int(s_.argmax())
        tops.append(i)
        s_[max(0, i - 6600):i + 6600] = 0
    for t0, count, loud in bouts:
        t = t0
        for k in range(count):
            i, d = tops[rng.integers(len(tops))], rng.uniform(0.115, 0.15)
            p = pitch * (1.24 - 0.055 * k) * rng.uniform(0.97, 1.03)
            n = int(d * R)
            at_ = i - 0.45 * n * p + np.arange(n) * p
            w = np.interp(at_, np.arange(len(x)), x) * np.sin(np.pi * np.arange(n) / n) ** 0.8
            g = loud * (0.75 if k == 0 else 1) * 0.90**k * rng.uniform(0.85, 1.1)
            add(voice, at + t, room(w, 0.4, 0.05, 4500), level * g, pan)
            add(voice, at + t + d * 0.75, noise(0.10, 700, 3600, 2) * hump(0.10, 0.4), level * 0.10 * g, pan)
            t += rng.uniform(0.195, 0.235)
        air(at + t + 0.05, 0.42, 0.020 * loud, True, 0.1, pan)


b = T["s28"]
laugh("aarav", b, ((0.15, 7, 1.0), (2.15, 5, 0.75), (3.75, 3, 0.35)), 0.19, -0.2, 1.0)
laugh("nikhil", b, ((0.35, 5, 0.8), (1.75, 6, 0.9), (3.5, 3, 0.35)), 0.17, 0.2, 0.94)
laugh("aarav", T["s26"], ((7.15, 3, 0.42),), 0.15, -0.2, 0.98)
laugh("nikhil", T["s27b"], ((3.3, 4, 0.40),), 0.14, 0.1, 0.92)
cloth(b + 1.3, 0.6, 0.014, -0.2); tink(b + 1.9, 0.004, -0.1)
b = T["s30"]
p = tt(0.14)                                                                                  # the hand on his arm
add(things, b + 0.60, noise(0.14, 260, 2400) * np.exp(-48 * p) + 0.8 * np.sin(TAU * 130 * p) * np.exp(-40 * p), 0.085, 0.15)
cloth(b + 0.3, 0.6, 0.016, 0.0); cloth(b + 4.35, 0.7, 0.011, -0.15); cloth(b + 6.9, 0.8, 0.010, -0.15)
air(T["s30b"] + 4.0, 1.1, 0.010, False, 0.15, 0.1)
cloth(T["s31"] + 0.45, 1.0, 0.012, 0.2)
air(T["s31"] + 7.0, 1.2, 0.010, False, 0.1, 0.2)
air(T["s33"] + 3.9, 1.2, 0.012, False, 0.15, 0.1)
b = T["s34"]
for t0 in (2.45, 4.35):                                                                       # he pats one pocket, then the other
    for k in range(4):
        p = tt(0.10)
        add(things, b + t0 + (0.25 + 0.5 * k) / 1.55, noise(0.10, 300, 2600) * np.exp(-60 * p) + 0.5 * np.sin(TAU * 120 * p) * np.exp(-50 * p), 0.026 * rng.uniform(0.8, 1.1), -0.3)
cloth(b + 6.2, 1.2, 0.016, -0.05); cloth(b + 7.6, 0.9, 0.011, -0.05)


def coin(at, level, pan):
    """It falls on tin, jumps once, and dances on its edge until it lies."""
    def ring(t, g):
        p = tt(0.5)
        add(things, t, (sum(a * np.sin(TAU * hz * p + hz) * np.exp(-c * p) for hz, a, c in ((3180, 1, 20), (5240, 0.7, 26), (7630, 0.45, 34), (1120, 0.5, 30), (640, 0.35, 38))) + 0.5 * noise(0.5, 1500, 9000) * np.exp(-300 * p)) * np.minimum(1, p / 0.0005), level * g, pan)
    ring(at, 1.0); ring(at + 0.11, 0.55)
    t, gap, g = at + 0.19, 0.072, 0.30
    while gap > 0.016:
        ring(t, g)
        t, gap, g = t + gap, gap * 0.88, g * 0.90


b = T["s35"]
cloth(b + 0.3, 1.3, 0.016, -0.3); cloth(b + 3.2, 1.1, 0.014, -0.3)
coin(b + 2.28, 0.050, 0.0); coin(b + 2.75, 0.054, 0.05)
b = T["s36"]
for k in range(13):
    at = 0.5499 * k
    if at < 6.9: step(b + at, "road", 0.046 * np.exp(-0.23 * at), min(0.9, -0.1 + 0.2 * at))

# ===== Voices: treated as in sound.py =====
#        shot, from, loudness, side, how much of the place is in it
SAY = {"chal": ("s22", 2.95, 0.115, 0.0, 0.10), "linkedin": ("s26", 3.05, 0.125, 0.15, 0.03), "hr": ("s27", 0.75, 0.125, -0.10, 0.03), "dono": ("s27b", 0.85, 0.125, 0.10, 0.03), "project": ("s29", 2.0, 0.125, 0.0, 0.03),
       "mubarak": ("s30", 0.55, 0.130, -0.05, 0.03), "interview": ("s30", 4.70, 0.120, -0.05, 0.03), "properly": ("s31", 1.75, 0.125, 0.15, 0.03), "haan": ("s31", 5.05, 0.115, -0.15, 0.03), "pakka": ("s32", 2.35, 0.120, 0.0, 0.03),
       "kasam": ("s32b", 2.05, 0.115, 0.0, 0.03), "chai": ("s34", 0.75, 0.120, 0.30, 0.10)}
lines = []
for name, (shot, at, level, pan, wet) in SAY.items():
    w = load(here.parent / "assets" / f"line-{name}.wav")
    n, start = len(w), T[shot] + at
    fr = np.fft.rfftfreq(n, 1 / R)
    w = np.fft.irfft(np.fft.rfft(w) * (fr / 80) ** 4 / (1 + (fr / 80) ** 4), n)
    size = np.sqrt(np.convolve(w**2, np.ones(1764) / 1764, "same")) + 1e-4
    w = w * (np.maximum(size, 0.1 * size.max()) / size.max()) ** -0.25
    w = np.tanh(0.36 * w / np.sqrt(np.mean(w[np.abs(w) > 0.1 * np.abs(w).max()] ** 2))) / 0.36
    add(voice, start, room(w, 0.7, wet, 4500), level, pan)
    lines.append((start, start + n / R, name))

duck = np.ones(N)
for a, z, _ in lines: duck = np.minimum(duck, np.interp(np.arange(N) / R, [a - 0.35, a, z, z + 0.6], [1, 0.55, 0.55, 1]))
GAIN = 3.3                                              # the same level and the same soft ceiling as sound.py
back = (place * 0.55 + far) * duck[:, None]
mix = (back + things + voice) * GAIN
peak = np.abs(mix).max()
size = np.abs(mix)
mix = np.sign(mix) * np.where(size < 0.5, size, 0.5 + 0.34 * np.tanh((size - 0.5) / 0.34))
mix[:int(0.05 * R)] *= np.linspace(0, 1, int(0.05 * R))[:, None]
mix[-int(0.006 * R):] *= np.linspace(1, 0, int(0.006 * R))[:, None]                          # a hard cut at the end
first, r0 = sf.read(here / "sound-120.wav")
assert r0 == R and len(first) == 120 * R, (r0, len(first) / R)
sf.write(here / "sound-300.wav", np.concatenate([first, mix]), R, subtype="PCM_16")
db = lambda x: round(20 * np.log10(np.sqrt(np.mean(x**2)) + 1e-6), 1)
print("highest before the ceiling", round(float(peak), 2), "| seconds", round((len(first) + len(mix)) / R, 3))
print("first two minutes, 20 s each:", *(db(first[i * R:(i + 20) * R]) for i in range(0, 120, 20)))
for k in SEC: print(f"{k:5}", "all", db(mix[int(T[k] * R):int((T[k] + SEC[k]) * R)]), "| passes:", ", ".join(f"{n} {t - T[k]:.1f}" for t, n, *_ in passes if T[k] <= t < T[k] + SEC[k]))
for a, z, name in lines:
    i, j = int(a * R), int(z * R)
    print(f"{name:10} voice {db(voice[i:j] * GAIN)}  over the place {round(db(voice[i:j]) - db(back[i:j] + things[i:j]), 1)} dB")
