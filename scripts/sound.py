"""Rain, wind, motor, rumble and the sound of cuts, made with code and matched to the scenes."""
import json
import sys

import numpy as np
import soundfile as sf

scenes, total, out = json.loads(sys.argv[1]), float(sys.argv[2]), sys.argv[3]  # [[start, seconds, [effects], join], ...]
RATE = 44100
size = int(total * RATE)
rng = np.random.default_rng(11)
time = np.arange(size) / RATE


def noise(low, high):
    """Noise between two pitches, in Hz, with soft edges."""
    f = np.fft.rfftfreq(size, 1 / RATE)
    shape = 1 / (1 + (low / np.maximum(f, 1)) ** 4) / (1 + (f / high) ** 4)
    wave = np.fft.irfft(np.fft.rfft(rng.standard_normal(size)) * shape, size)
    return wave / np.sqrt(np.mean(wave**2))


def when(names, fade=0.5):
    """1 while a scene with one of these effects is on screen, 0 otherwise."""
    level = np.zeros(size)
    for start, seconds, effects, _ in scenes:
        if names & set(effects):
            level = np.maximum(level, np.clip(np.minimum(time - start + fade, start + seconds + fade - time) / fade, 0, 1))
    return level


used = {e for s in scenes for e in s[2]}
track = np.zeros(size)
if "rain" in used:
    drops = np.zeros(size)
    drops[rng.integers(0, size, int(total * 260))] = rng.uniform(0.2, 1, int(total * 260))
    drops = np.convolve(drops, np.exp(-np.arange(200) / 26) * np.sin(np.arange(200) * 0.55), "same")
    track += when({"rain"}) * (0.15 * noise(900, 7000) + 0.08 * noise(150, 700) + 0.24 * drops)
if used & {"snow", "fog", "ride", "lead"}:
    gusts = 0.6 + 0.4 * np.sin(2 * np.pi * 0.23 * time) * np.sin(2 * np.pi * 0.11 * time + 1)
    track += when({"snow", "fog", "ride", "lead"}) * gusts * 0.09 * noise(180, 620)
if "engine" in used:  # a motor is a row of even pulses, so it is built from a low note and its overtones
    turn = np.cumsum(62 * (1 + 0.1 * np.sin(2 * np.pi * 0.13 * time) + 0.05 * np.sin(2 * np.pi * 0.41 * time + 2))) / RATE
    motor = sum(g * np.sin(np.pi * k * turn + 1.7 * k) for k, g in enumerate((0.5, 1, 0.6, 0.8, 0.4, 0.45, 0.25, 0.3, 0.15, 0.12), 1))
    track += when({"engine"}, 0.3) * 0.075 * np.tanh(0.9 * motor) * (1 + 0.12 * noise(8, 30))
if "dust" in used:
    level = when({"dust"}, 0.9)
    knocks = np.zeros(size)
    for start, seconds, effects, _ in scenes:
        if "dust" in effects:
            for at in rng.uniform(start, start + seconds, int(seconds * 7)):
                i, n = int(at * RATE), int(0.22 * RATE)
                hit = np.exp(-np.arange(n) / RATE * 22) * np.sin(2 * np.pi * rng.uniform(55, 140) * np.arange(n) / RATE) * rng.uniform(0.2, 0.8)
                knocks[i:i + n] += hit[: max(0, size - i)][: len(knocks[i:i + n])]
    track += level * (0.2 * noise(28, 110) + 0.05 * noise(200, 1500)) + 0.45 * knocks
if any(s[3] == "swish" for s in scenes):  # air rushing past, low first and then high, loudest on the cut
    low, high = noise(250, 900), noise(900, 4500)
    for start, _, _, join in scenes:
        if join == "swish":
            track += 0.13 * low * np.exp(-(((time - start + 0.07) / 0.1) ** 2)) + 0.1 * high * np.exp(-(((time - start) / 0.08) ** 2))
for start, _, _, join in scenes:
    if join == "hit":  # the event lands: a deep fall in pitch under a burst of earth
        t = np.maximum(0, time - start)
        blow = np.sin(2 * np.pi * (31 * t + 45 / 9 * (1 - np.exp(-9 * t)))) * np.exp(-2.4 * t) + 0.35 * noise(40, 420) * np.exp(-6 * t)
        track += np.where(time >= start, 0.75 * blow, 0)
edge = min(int(0.4 * RATE), size // 4)
track[:edge] *= np.linspace(0, 1, edge)
track[-edge:] *= np.linspace(1, 0, edge)
sf.write(out, 0.8 * np.tanh(track * 1.2) / max(1e-6, np.abs(np.tanh(track * 1.2)).max()), RATE)