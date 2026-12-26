"""Compose a soft background track with code. Nothing is sampled, so nobody else owns it."""
import json
import sys

import numpy as np
import soundfile as sf

mood, seconds, out = sys.argv[1], int(sys.argv[2]), sys.argv[3]
marks = json.loads(sys.argv[4])  # bpm, talk: [[start, end], ...] and peak: when the big event starts
RATE = 44100
# Chords as semitones from A3.
chords = {
    "calm": [[-9, -5, -2, 3], [-12, -9, -5, 0], [-4, 0, 3, 8], [-2, 2, 5, 10]],
    "happy": [[-9, -5, -2, 3], [-2, 2, 5, 10], [-12, -9, -5, 0], [-4, 0, 3, 8]],
    "curious": [[-12, -9, -5, 2], [-7, -4, 0, 5], [-9, -5, -2, 2], [-5, -2, 2, 7]],
    "epic": [[-12, -9, -5, 0], [-16, -12, -9, -4], [-9, -5, -2, 3], [-14, -10, -7, -2]],
}[mood]
rng = np.random.default_rng(len(mood))
track = np.zeros(RATE * (seconds + 6))
beat = 60 / marks["bpm"]
peak = marks.get("peak") or 0.75 * seconds


def add(at, tone, length, level, soft):
    t = np.arange(int(length * RATE)) / RATE
    f = 220 * 2 ** (tone / 12)
    if soft:  # a slow pad
        wave = sum(np.sin(2 * np.pi * f * d * t) for d in (0.997, 1, 1.003)) / 3 + 0.25 * np.sin(4 * np.pi * f * t)
        shape = np.minimum(1, t / 0.9) * np.minimum(1, (length - t) / 1.2)
    else:  # a small bell
        wave = np.sin(2 * np.pi * f * t) + 0.3 * np.sin(2 * np.pi * 3 * f * t) * np.exp(-9 * t)
        shape = np.minimum(1, t / 0.006) * np.exp(-3.2 * t)
    start = int(at * RATE)
    piece = (wave * shape * level)[: max(0, len(track) - start)]
    track[start:start + len(piece)] += piece


def lay(at, wave):
    start = max(0, int(at * RATE))
    piece = wave[: max(0, len(track) - start)]
    track[start:start + len(piece)] += piece


def drum(at, level, low=48):
    """A big soft drum: the pitch falls quickly, then the skin rings."""
    t = np.arange(int(0.9 * RATE)) / RATE
    body = np.sin(2 * np.pi * (low * t + 62 / 26 * (1 - np.exp(-26 * t)))) * np.exp(-5.5 * t)
    lay(at, level * (body + 0.25 * rng.standard_normal(len(t)) * np.exp(-70 * t)))


def string(at, tone, level):
    """A short bowed note, dark at first and brighter as the film builds."""
    t = np.arange(int(0.34 * RATE)) / RATE
    f = 220 * 2 ** (tone / 12)
    wave = sum(np.sin(2 * np.pi * f * k * t + k) / k ** (2.1 - level * 5) for k in range(1, 9))
    lay(at, level * wave * np.minimum(1, t / 0.012) * np.exp(-9 * t))


def build(at, chord):
    """One bar of the epic mood. Everything grows until the peak, and the last beat before it is empty."""
    grow = min(1.0, (at + beat) / max(peak, beat))
    calm_before = lambda when: peak - 0.9 * beat < when < peak - 0.01
    for step, weight in ((0, 1), (3, 0.45), (4, 0.8), (6, 0.5), (7, 0.6)):
        when = at + step * beat / 2
        if (step in (0, 4) or grow > 0.45) and not calm_before(when):
            drum(when, 0.5 * weight * (0.35 + 0.65 * grow))
    for step in range(8):
        when = at + step * beat / 2
        if not calm_before(when):
            string(when, chord[[0, 0, 2, 0, 1, 0, 2, 3][step]], 0.05 + 0.09 * grow)


at, bar = 0.0, 0
while at < seconds:
    chord = chords[bar % 4]
    for tone in chord:
        add(at, tone, 4 * beat + 1.2, 0.1, True)
    add(at, chord[0] - 12, 4 * beat + 0.8, 0.14, True)
    if mood == "epic":
        build(at, chord)
    for step in range(8 if mood != "epic" else 0):
        if rng.random() < (0.85 if mood == "happy" else 0.5):
            add(at + step * beat / 2, chord[[0, 2, 1, 3, 2, 3, 1, 2][step]] + 12, 1.6, 0.11, False)
    at, bar = at + 4 * beat, bar + 1

if mood == "epic":
    length = min(2 * beat, peak)
    t = np.linspace(0, 1, int(length * RATE))
    rush = np.diff(rng.standard_normal(len(t) + 1))
    lay(peak - length - 0.02, 0.07 * rush * t**3)  # a rush of air that stops dead
    drum(peak, 1.1, 34)
    drum(peak + 0.03, 0.7, 41)

track = track[: seconds * RATE]
fade = min(2 * RATE, len(track) // 3)
track[-fade:] *= np.linspace(1, 0, fade)
track = np.tanh(1.6 * track / np.abs(track).max()) if mood == "epic" else track
track = 0.6 * track / np.abs(track).max()
if marks["talk"]:  # make room for the voice, and come back up between the lines
    quiet = np.zeros(len(track) + 1)
    for start, end in marks["talk"]:
        quiet[int(max(0, start - 0.15) * RATE):int((end + 0.1) * RATE)] = 1
    total, width = np.cumsum(quiet), int(0.35 * RATE)
    held = np.clip(np.arange(len(track)) + width // 2, 0, len(track)), np.clip(np.arange(len(track)) - width // 2, 0, len(track))
    track *= 1 - 0.55 * np.clip((total[held[0]] - total[held[1]]) / width, 0, 1)
sf.write(out, track, RATE)