"""A made cab noise: the firing of a diesel with its overtones, wind and fan, a hydraulic whine and jolts.

It is not a recording. What is measured with it is a first sign only; a recording from a real cab can take its place (run.py --noise)."""
import math
import random

import numpy as np

RATE = 16000


def cab(seconds, seed=0, rpm=1900, cylinders=6):
    """Floats, loudness about 1 (root of the mean square)."""
    r = random.Random(seed)
    n = int(seconds * RATE)
    fire = rpm / 60 * cylinders / 2
    tones = [(fire * k / 2, 1 / k ** 0.9, r.uniform(0, 6.3)) for k in range(1, 17)] + [(1130, 0.10, 0), (2260, 0.05, 1)]
    out, low, lower, jolt, wander = [0.0] * n, 0.0, 0.0, 0.0, 0.0
    phases = [p for _, _, p in tones]
    for i in range(n):
        if i % 1600 == 0:
            wander = 0.8 * wander + 0.2 * r.uniform(-0.03, 0.03)        # the speed of the engine is never quite steady
        x = 0.0
        for j, (f, a, _) in enumerate(tones):
            phases[j] += 2 * math.pi * f * (1 + wander) / RATE
            x += a * math.sin(phases[j])
        white = r.gauss(0, 1)
        low += 0.12 * (white - low)
        lower += 0.02 * (white - lower)
        if r.random() < 1.2 / RATE:
            jolt = r.uniform(2, 5)
        jolt *= 0.9994
        out[i] = 0.45 * x + 2.2 * low + 5 * lower + 0.12 * white + jolt * low
    size = math.sqrt(sum(v * v for v in out) / n)
    return [v / size for v in out]


def loudness(samples, part=0.02):
    """Of the speech itself: the pauses are left out."""
    step = max(1, int(part * RATE))
    x = np.asarray(samples, dtype=np.float64)
    levels = np.mean(x[:len(x) // step * step].reshape(-1, step) ** 2, axis=1)
    if not levels.size or levels.max() <= 0:
        return 0.0
    return float(math.sqrt(levels[levels > levels.max() / 1000].mean()))


def mix(speech, noise, db):
    """16 bit samples of speech with noise that is db quieter than it. db None: without noise. The noise begins half a second before and ends after,
    as when a button is pressed and let go."""
    x = np.pad(np.asarray(speech, dtype=np.float64) / 32768, RATE // 2)
    if db is not None:
        x = x + loudness(x) / 10 ** (db / 20) * np.resize(np.asarray(noise, dtype=np.float64), len(x))
    top = np.abs(x).max(initial=0)
    return np.rint(x * 32767 * (0.9 / top if top > 0.9 else 1)).astype(np.int16)


def to_rate(samples, rate):
    """To 16 kHz. What the new rate can not carry is cut off first."""
    x = np.asarray(samples, dtype=np.float64)
    if rate == RATE or not len(x):
        return np.asarray(samples, dtype=np.int16)
    n = int(len(x) * RATE / rate)
    waves = np.fft.rfft(x)[:n // 2 + 1]
    return np.clip(np.rint(np.fft.irfft(waves, n) * n / len(x)), -32768, 32767).astype(np.int16)
