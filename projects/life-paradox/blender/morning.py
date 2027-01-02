"""The sound from 1:40 to 2:00: a phone alarm on a wooden table, a hand that looks for it, a morning outside, sheets, breath. No music.
Uses the noises of source/foley.py, and puts these 20 seconds behind the finished sound of the hospital scenes.
Run: .venv/Scripts/python.exe morning.py"""
import pathlib

import numpy as np
import soundfile as sf

here = pathlib.Path(__file__).resolve().parent
code = (here.parent / "source" / "foley.py").read_text(encoding="utf8")
old = 'plan = json.loads((here / "shots.json").read_text())'
assert code.count(old) == 1
START = {"s13": 0, "s14": 6, "s15": 14, "s15b": 16}
own = {"shots": [{"id": k, "start": v, "sec": s} for (k, v), s in zip(START.items(), (6, 8, 2, 4))], "seconds": 20}
f = {"__file__": str(here.parent / "source" / "foley.py"), "__name__": "foley"}
exec(compile(code.replace(old, f"plan = {own!r}"), "foley.py", "exec"), f)
R, N, TAU, tt, noise, add, room, air, bed, birds, click, cloth, curve, hump, horn, soften, thud, place, things = (f[k] for k in "R N TAU tt noise add room air bed birds click cloth curve hump horn soften thud place things".split())
RING, TAP = 1.15, 2.96                                  # as in waking.py

# ===== The place: a rented room, a road some streets away, birds =====
bed(0, 20, 130, 420, 0.0105, 0.3)
bed(0, 20, 500, 1500, 0.0026, 0.5, 0.3)
q = tt(20)
add(place, 0, (np.sin(TAU * 49 * q) + 0.5 * np.sin(TAU * 98 * q + 1)) * (1 + 0.25 * np.sin(TAU * 2.4 * q)), 0.0040)          # the ceiling fan
for t0, d, n in ((3.6, 2.6, 3), (6.2, 2.0, 5), (11.8, 2.2, 3), (13.9, 1.9, 5), (17.8, 2.0, 2)): birds(t0, d, 0.0085, n)
for at, d, hz, pan in ((4.55, 0.16, 390, 0.6), (4.80, 0.30, 390, 0.6), (12.7, 0.34, 330, 0.7), (18.5, 0.20, 430, 0.5)): horn(at, d, hz, 0.0045, pan)


# ===== The alarm =====
def alarm(begin, until):
    """Three quick notes, twice, from a small loudspeaker; the phone buzzes on the wood at the same time."""
    d = until - begin
    n = int(d * R)
    tone, buzz, t = np.zeros(n + R), np.zeros(n + R), 0.0
    while t < d:
        for k, hz in enumerate((1046.5, 1318.5, 1568.0, 1046.5, 1318.5, 1568.0)):
            at, p = t + k * 0.105 + (0.105 if k > 2 else 0), tt(0.20)
            w = sum(g * np.sin(TAU * hz * m * p) * np.exp(-p * c) for m, g, c in ((1, 1, 13), (2, 0.45, 18), (3, 0.30, 26), (5, 0.10, 40))) * np.minimum(1, p / 0.002)
            i = int(at * R)
            tone[i:i + len(w)] += w[: len(tone) - i]
        for a, z in ((0.0, 0.32), (0.42, 0.74)):
            p = tt(z - a)
            shake = np.maximum(0, np.sin(TAU * 158 * p)) ** 3
            w = (0.8 * np.sin(TAU * 158 * p) + 0.5 * np.sin(TAU * 316 * p + 1) + 1.1 * shake * noise(z - a, 300, 2600)) * np.minimum(1, np.minimum(p / 0.012, (z - a - p) / 0.02))
            i = int((t + a) * R)
            buzz[i:i + len(w)] += w[: len(buzz) - i]
        t += RING
    for w, level, wet in ((np.tanh(1.3 * tone), 0.082, 0.22), (buzz, 0.030, 0.15)):
        w = w[:n].copy()
        w[-int(0.006 * R):] *= np.linspace(1, 0, int(0.006 * R))
        add(things, begin, room(w, 0.45, wet, 5000), level, -0.12)


def hand(b):
    """The hand, b = the moment the alarm began: stirs, comes out, slaps the table, finds the phone, slides back."""
    cloth(b + 0.72, 0.50, 0.012, 0.35)
    cloth(b + 1.22, 0.85, 0.021, 0.30)
    thud(b + 2.18, 0.060, 118, 0.22, 0.10)
    click(b + 2.18, 0.010, 900, 0.05, 0.10)
    add(things, b + 2.26, noise(0.42, 600, 3200, 2) * hump(0.42, 0.4), 0.0085, 0.05)            # it feels its way over the wood
    thud(b + TAP - 0.01, 0.055, 160, 0.16, -0.10)
    click(b + TAP - 0.01, 0.016, 1500, 0.05, -0.10)
    p = tt(0.05)
    add(things, b + TAP + 0.03, np.sin(TAU * 210 * p) * np.exp(-60 * p), 0.030, -0.10)
    air(b + 3.18, 1.05, 0.017, False, 0.25, 0.4)                                               # that was tiring
    cloth(b + 3.98, 1.15, 0.018, 0.30)


alarm(0.0, TAP); hand(0.0)
alarm(6 + 2.2, 6 + 2.2 + TAP); hand(6 + 2.2)
for b in (6.15, 14.05):                                                                       # asleep again
    air(b, 0.95, 0.0065, True, 0.0, 0.45)
    air(b + 1.0, 0.80, 0.0060, False, 0.3, 0.45)

# ===== 8:42 =====
b = 15.80
f["whoosh"](b, 0.42, 0.085, 250, 2600, (0.4, -0.2))
cloth(b, 0.62, 0.075, 0.1)
cloth(b + 0.40, 0.75, 0.034, 0.0)
thud(b + 0.40, 0.085, 58, 0.40)
for k in range(3):                                                                            # the old bed
    p = tt(0.13)
    add(things, b + 0.36 + 0.13 * k, np.sin(TAU * np.cumsum(np.linspace(520 - 70 * k, 690 - 70 * k, len(p))) / R) * hump(0.13, 0.3) * (0.6 + 0.4 * np.sin(TAU * 61 * p)), 0.0075 / (1 + k), 0.2)
air(b + 0.22, 0.42, 0.075, True)                                                              # the gasp
for k in range(4):
    e = 0.62 ** (k * 0.55)
    air(16 + 0.595 + 0.98 * k, 0.50, 0.046 * e, False, 0.12)
    if k < 3: air(16 + 0.105 + 0.98 * (k + 1), 0.45, 0.040 * e, True, 0.10)
cloth(16 + 1.42, 0.40, 0.011, -0.15)                                                          # he turns to the phone

GAIN = 3.3                                              # the same level and the same soft ceiling as sound.py
mix = (place * 0.55 + things) * GAIN
peak = np.abs(mix).max()
size = np.abs(mix)
mix = np.sign(mix) * np.where(size < 0.5, size, 0.5 + 0.34 * np.tanh((size - 0.5) / 0.34))
mix[-int(0.12 * R):] *= np.linspace(1, 0, int(0.12 * R))[:, None]
first, r0 = sf.read(here.parent / "assets" / "part-1-sound.wav")
assert r0 == R and len(first) == 100 * R, (r0, len(first) / R)
sf.write(here / "sound-120.wav", np.concatenate([first, mix]), R, subtype="PCM_16")
db = lambda x: round(20 * np.log10(np.sqrt(np.mean(x**2)) + 1e-6), 1)
print("highest", round(float(peak), 2), "| hospital, 10 s each", *(db(first[i * R:(i + 10) * R]) for i in range(0, 100, 10)))
for name, a, z in (("alarm 1", 0, 2.96), ("after it", 3.2, 6), ("time runs", 6, 8.1), ("alarm 2", 8.2, 11.1), ("rest", 11.4, 14), ("8:42", 14, 15.7), ("bolt", 15.8, 16.5), ("breath", 16.6, 20)): print(name, db(mix[int(a * R):int(z * R)]))
