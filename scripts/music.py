"""Compose a soft background track with code. Nothing is sampled, so nobody else owns it."""
import sys

import numpy as np
import soundfile as sf

mood, seconds, out = sys.argv[1], int(sys.argv[2]), sys.argv[3]
RATE = 44100
# Beats a minute, then chords as semitones from A3.
bpm, chords = {
    "calm": (66, [[-9, -5, -2, 3], [-12, -9, -5, 0], [-4, 0, 3, 8], [-2, 2, 5, 10]]),
    "happy": (104, [[-9, -5, -2, 3], [-2, 2, 5, 10], [-12, -9, -5, 0], [-4, 0, 3, 8]]),
    "curious": (84, [[-12, -9, -5, 2], [-7, -4, 0, 5], [-9, -5, -2, 2], [-5, -2, 2, 7]]),
}[mood]
rng = np.random.default_rng(len(mood))
track = np.zeros(RATE * (seconds + 6))
beat = 60 / bpm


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


at, bar = 0.0, 0
while at < seconds:
    chord = chords[bar % 4]
    for tone in chord:
        add(at, tone, 4 * beat + 1.2, 0.1, True)
    add(at, chord[0] - 12, 4 * beat + 0.8, 0.14, True)
    for step in range(8):
        if rng.random() < (0.85 if mood == "happy" else 0.5):
            add(at + step * beat / 2, chord[[0, 2, 1, 3, 2, 3, 1, 2][step]] + 12, 1.6, 0.11, False)
    at, bar = at + 4 * beat, bar + 1

track = track[: seconds * RATE]
fade = min(2 * RATE, len(track) // 3)
track[-fade:] *= np.linspace(1, 0, fade)
sf.write(out, 0.6 * track / np.abs(track).max(), RATE)