"""The sound of the race, made with code and timed to the eight shots. Mixed over the studio's own epic music."""
import sys

import numpy as np
import soundfile as sf

music, out = sys.argv[1], sys.argv[2]
RATE, TOTAL = 44100, 30.0
size = int(TOTAL * RATE)
rng = np.random.default_rng(5)
time = np.arange(size) / RATE
mix = np.zeros((size, 2))
C, A, D, V, R, X, F, S = 0, 3.333, 7.333, 10.666, 14.0, 20.0, 23.333, 26.667  # when each shot starts


def line(points):
    """A value over time, joined by straight lines."""
    p = sorted(points, key=lambda q: q[0])
    return np.interp(time, [q[0] for q in p], [q[1] for q in p])


def noise(low, high):
    f = np.fft.rfftfreq(size, 1 / RATE)
    shape = 1 / (1 + (low / np.maximum(f, 1)) ** 6) / (1 + (f / high) ** 6)
    wave = np.fft.irfft(np.fft.rfft(rng.standard_normal(size)) * shape, size)
    return wave / np.sqrt(np.mean(wave**2))


def lay(wave, level, side=0.0):
    """side: -1 is left, 1 is right."""
    side = np.clip(side, -1, 1)
    mix[:, 0] += wave * level * np.sqrt((1 - side) / 2) * 1.2
    mix[:, 1] += wave * level * np.sqrt((1 + side) / 2) * 1.2


def bump(at, width):
    return np.exp(-(((time - at) / width) ** 2))


def motor(pitch, load, tones, rasp):
    """A row of pulses: a low note and its overtones, rougher and brighter under load."""
    turn = np.cumsum(pitch * (1 + 0.006 * noise(3, 14))) / RATE
    body = sum(g * np.sin(2 * np.pi * k * turn + 1.7 * k) * (1 if k <= 1 else 0.45 + 0.75 * load) for k, g in tones)
    body = np.tanh(body * (0.8 + 1.1 * load))
    return body * (1 + rasp * noise(20, 90) * load) + 0.10 * load * noise(300, 2600) * (0.5 + 0.5 * np.sin(2 * np.pi * turn))


# Pitch of each engine. Two points close together are a gear change.
black_pitch = line([(0, 118), (3.3, 124), (5.4, 126), (5.68, 150), (5.72, 118), (6.05, 146), (6.09, 120), (7.33, 160), (8.2, 172), (9.36, 196), (9.41, 142), (9.96, 170), (10.0, 134),
                    (10.67, 158), (11.25, 186), (11.29, 150), (11.85, 182), (12.0, 120), (12.12, 168), (12.4, 104), (12.52, 146), (13.0, 78), (13.2, 58), (13.62, 56), (13.78, 120), (14.0, 128),
                    (14.7, 118), (15.2, 176), (16.0, 190), (16.8, 172), (17.6, 196), (18.4, 178), (19.2, 200), (20.0, 184), (20.8, 196), (21.4, 206), (21.93, 214), (21.98, 146), (23.3, 196),
                    (23.45, 188), (23.8, 122), (24.2, 150), (24.6, 196), (25.2, 182), (25.8, 204), (26.6, 214), (26.67, 176), (27.0, 206), (27.04, 148), (27.7, 200), (27.74, 144), (30, 186)])
red_pitch = line([(0, 170), (3.6, 214), (4.25, 232), (4.3, 168), (5.2, 186), (6.0, 178), (7.33, 188), (7.72, 226), (7.77, 166), (8.36, 222), (8.41, 170), (9.4, 224), (10.66, 236),
                  (11.85, 206), (12.1, 148), (12.25, 196), (12.6, 128), (13.1, 86), (13.62, 82), (13.8, 158), (14.6, 148), (15.0, 216), (15.9, 236), (16.9, 214), (17.9, 240), (18.9, 220), (20.0, 238),
                  (20.8, 226), (21.68, 262), (21.73, 178), (22.6, 238), (22.65, 182), (23.3, 214), (23.7, 150), (24.1, 190), (24.5, 244), (25.2, 224), (25.86, 262), (25.91, 184), (26.67, 224),
                  (27.14, 262), (27.19, 184), (27.9, 246), (27.94, 180), (30, 224)])
# The pitch falls as a car rushes past the camera.
black_pitch *= line([(0, 1), (20.0, 1.06), (21.3, 1.06), (21.75, 0.9), (23.3, 0.9), (23.34, 1), (30, 1)])
red_pitch *= line([(0, 1), (3.35, 1.1), (3.75, 1.1), (4.15, 0.97), (6, 1), (20.0, 1.07), (21.1, 1.07), (21.5, 0.88), (23.3, 0.88), (23.34, 1), (30, 1)])
black_level = line([(0, 0), (0.12, 0.55), (3.3, 0.8), (3.4, 0.8), (7.3, 0.85), (7.4, 0.6), (10.6, 0.75), (10.7, 1.0), (11.85, 1.0), (12.2, 0.6), (13.15, 0.3), (13.25, 0.12), (13.62, 0.12), (13.8, 0.8), (14.0, 0.7),
                    (15.2, 0.75), (20, 0.8), (20.05, 0.4), (21.2, 0.7), (21.7, 1.1), (22.3, 0.6), (23.3, 0.3), (23.36, 0.85), (26.6, 0.9), (26.7, 0.95), (28.0, 0.7), (29.3, 0.22), (30, 0.04)])
red_level = line([(0, 0), (3.2, 0), (3.36, 0.25), (3.8, 1.2), (4.3, 1.0), (5.0, 0.65), (7.3, 0.7), (7.4, 1.0), (10.6, 0.95), (10.7, 0.4), (12, 0.42), (13.15, 0.25), (13.25, 0.08), (13.62, 0.08), (13.8, 0.5),
                  (15, 0.65), (20, 0.65), (20.05, 0.45), (21.0, 0.8), (21.4, 1.25), (22.0, 0.6), (23.3, 0.28), (23.36, 0.7), (26.6, 0.65), (26.7, 0.9), (28.0, 0.65), (29.3, 0.2), (30, 0.04)])
off = line([(0, 0.62), (5.4, 0.6), (5.6, 1), (11.8, 1), (11.95, 0.25), (13.6, 0.15), (13.8, 1), (23.36, 0.9), (23.5, 0.25), (24.0, 0.3), (24.3, 1), (30, 0.9)])
black = motor(black_pitch, off, [(0.5, 0.75), (1, 1), (1.5, 0.5), (2, 0.62), (3, 0.36), (4, 0.24), (5, 0.16), (6, 0.1)], 0.22)
red = motor(red_pitch, np.clip(off + 0.1, 0, 1), [(0.4, 0.3), (0.8, 0.45), (1, 1), (1.6, 0.4), (2, 0.7), (3, 0.42), (4, 0.3), (6, 0.18), (7, 0.1)], 0.16)
lay(black, 0.17 * black_level, line([(0, -0.3), (3.3, 0), (3.4, -0.25), (7.3, -0.25), (7.4, 0.3), (10.6, -0.4), (10.7, 0), (14, 0), (20, 0.2), (20.1, -0.3), (21.4, 0.4), (23.3, 0.1), (23.4, -0.2), (24.8, -0.55), (26.6, -0.25), (26.7, -0.3), (30, 0)]))
lay(red, 0.15 * red_level, line([(0, 0.9), (3.4, 0.9), (4.4, 0.45), (7.3, 0.35), (7.4, -0.4), (10.6, 0.4), (10.7, 0.3), (14, 0.2), (20, 0.1), (20.1, 0.1), (21.4, -0.4), (23.3, -0.15), (23.4, 0.2), (24.8, 0.5), (26.6, 0.3), (26.7, 0.3), (30, 0)]))


# Tyres: a few unsteady whistling notes with torn air around them.
def squeal(level, base, side):
    wob = noise(1.2, 5)
    wave = np.zeros(size)
    for k, g in ((1, 1), (1.51, 0.5), (2.03, 0.42), (2.98, 0.2)):
        turn = np.cumsum(base * k * (1 + 0.028 * wob + 0.012 * noise(12, 40))) / RATE
        wave += g * np.sin(2 * np.pi * turn + k)
    rough = 0.62 + 0.38 * np.tanh(1.4 * noise(5, 28))
    lay(np.tanh(1.3 * wave) * rough * 0.5 + 0.5 * noise(700, 3200) * rough, level, side)


squeal(0.17 * line([(0, 0), (4.05, 0), (4.1, 0.16), (4.3, 0), (11.88, 0), (11.95, 0.55), (12.7, 0.5), (13.12, 0.2), (13.2, 0), (14.95, 0), (15.3, 0.7), (16.1, 1), (17.4, 0.85), (18.4, 1), (19.4, 0.8), (20, 0.75), (20.7, 0.7), (21.2, 0.35), (21.5, 0),
                     (23.45, 0), (23.55, 0.35), (23.85, 0.35), (24.05, 0.15), (24.4, 0.85), (25.0, 1), (25.6, 0.8), (26.1, 0.25), (26.35, 0), (30, 0)]), 930, line([(0, 0), (14, -0.1), (20, 0.2), (20.1, -0.3), (21.5, 0.3), (23.4, -0.2), (25, -0.5), (30, 0)]))
squeal(0.11 * line([(0, 0), (11.84, 0), (11.9, 0.6), (12.6, 0.5), (13.1, 0.15), (13.2, 0), (14.75, 0), (15.1, 0.7), (16, 0.9), (17, 0.75), (18.4, 0.9), (19.4, 0.7), (20.4, 0.7), (21.0, 0.2), (21.2, 0),
                    (23.4, 0), (23.5, 0.35), (23.8, 0.25), (24.2, 0.8), (24.8, 0.9), (25.4, 0.6), (25.9, 0.1), (26.1, 0), (30, 0)]), 1240, line([(0, 0.3), (20, 0.1), (20.1, 0.1), (21.4, -0.4), (23.4, 0.3), (25, 0.5), (30, 0)]))

# Air and road under everything, quiet during the held breath.
speed = line([(0, 0.8), (7.3, 0.9), (10.7, 0.75), (11.8, 0.8), (13.1, 0.25), (13.2, 0.06), (13.62, 0.06), (13.8, 0.3), (14, 0.35), (20, 0.4), (21.4, 0.7), (23.3, 0.5), (24.5, 0.5), (26.7, 0.85), (28.5, 0.6), (30, 0.15)])
lay(noise(140, 650), 0.03 * speed)
lay(noise(1400, 5200), 0.008 * speed)

# Cars and signs rushing past the camera.
for at, width, level, a, b in ((3.86, 0.13, 0.2, 1, 0.3), (11.98, 0.05, 0.07, 0.9, 0.9), (21.42, 0.13, 0.22, 0.5, -0.6), (21.72, 0.13, 0.18, 0.6, -0.4)):
    lay(noise(180, 1100) * bump(at, width) + 0.55 * noise(1100, 4200) * bump(at + 0.03, width * 0.7), level, line([(at - 0.3, a), (at + 0.3, b)]))

# Gear changes: a crack from the pipes, and air let out of the red car's turbo.
for at, car in ((5.68, "b"), (6.05, "b"), (9.38, "b"), (9.97, "b"), (21.95, "b"), (27.02, "b"), (27.72, "b"), (4.27, "r"), (7.75, "r"), (8.39, "r"), (21.7, "r"), (25.88, "r"), (27.17, "r"), (27.92, "r")):
    t = np.maximum(0, time - at)
    on = time >= at
    crack = (0.8 * np.sin(2 * np.pi * (70 * t + 2.2 * (1 - np.exp(-40 * t)))) * np.exp(-26 * t) + 0.5 * noise(500, 5000) * np.exp(-60 * t)) * on
    lay(crack, 0.16, -0.2 if car == "b" else 0.3)
    if car == "r":
        lay(noise(2600, 8000) * np.exp(-11 * t) * np.minimum(1, t / 0.02) * on, 0.028, 0.3)

# The held breath: two heartbeats, everything else far away.
for at in (13.2, 13.43):
    t = np.maximum(0, time - at)
    lay(np.sin(2 * np.pi * (46 * t + 1.1 * (1 - np.exp(-30 * t)))) * np.exp(-13 * t) * (time >= at), 0.3)

# Metal on the rail: sparks.
scrape = line([(0, 0), (24.86, 0), (24.9, 1), (25.15, 0.7), (25.36, 0.9), (25.45, 0), (30, 0)])
ring = sum(np.sin(2 * np.pi * f * time + f) for f in (2130, 3270, 4610)) / 3
lay((0.6 * noise(2200, 7500) + 0.35 * ring) * (0.6 + 0.4 * np.tanh(2 * noise(18, 70))), 0.075 * scrape, -0.75)
t = np.maximum(0, time - 24.88)
lay(np.sin(2 * np.pi * (58 * t + 1.6 * (1 - np.exp(-28 * t)))) * np.exp(-9 * t) * (time >= 24.88), 0.3, -0.5)

# Music: from the studio's own composer, with a last hit that rings out.
song, rate = sf.read(music)
song = song[:size] if rate == RATE else np.interp(time, np.arange(len(song)) / rate, song)
song = np.pad(song, (0, size - len(song)))
song *= line([(0, 1), (13.12, 1), (13.2, 0.35), (13.6, 0.35), (13.95, 1), (28.6, 1), (28.68, 0.3), (30, 0)])
lay(song, 0.62)
last = 28.667
t = np.maximum(0, time - last)
on = (time >= last) * np.clip((TOTAL - time) / 0.5, 0, 1)
hit = 1.0 * np.sin(2 * np.pi * (34 * t + 62 / 26 * (1 - np.exp(-26 * t)))) * np.exp(-3.2 * t) + 0.2 * noise(60, 900) * np.exp(-22 * t)
chord = sum(np.sin(2 * np.pi * 220 * 2 ** (n / 12) * d * t) for n in (-24, -12, -5, 0, 3) for d in (0.998, 1.002)) / 10 * np.exp(-1.6 * t) * np.minimum(1, t / 0.01)
lay((hit * 0.6 + chord * 0.8) * on, 0.5)

mix = np.tanh(mix * 1.15)
mix[: int(0.03 * RATE)] *= np.linspace(0, 1, int(0.03 * RATE))[:, None]
mix[-int(0.12 * RATE):] *= np.linspace(1, 0, int(0.12 * RATE))[:, None]
sf.write(out, 0.9 * mix / np.abs(mix).max(), RATE)
for name, a, b in (("cruise", 0, 3.33), ("arrival", 3.33, 7.33), ("duel", 7.33, 10.67), ("circle", 10.67, 13.2), ("breath", 13.2, 13.62), ("drift", 14, 20), ("exit", 20, 23.33), ("flick", 23.33, 26.67), ("sunset", 26.67, 30)):
    part = mix[int(a * RATE):int(b * RATE)]
    print(f"{name:8} {20 * np.log10(np.sqrt(np.mean(part**2))):6.1f} dB")
