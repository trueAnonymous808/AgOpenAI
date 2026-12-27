"""A made cab noise: the firing of a diesel with its overtones, wind and fan, a hydraulic whine and jolts.

It is not a recording. What is measured with it is a first sign only; a recording from a real cab can take its place (run.py --noise)."""
import array
import math
import random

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
    levels = [sum(v * v for v in samples[i:i + step]) / step for i in range(0, len(samples) - step + 1, step)]
    top = max(levels, default=0)
    loud = [v for v in levels if v > top / 1000]
    return math.sqrt(sum(loud) / len(loud)) if loud else 0.0


def mix(speech, noise, db):
    """16 bit samples of speech with noise that is db quieter than it. db None: without noise. The noise begins half a second before and ends after,
    as when a button is pressed and let go."""
    pad = RATE // 2
    x = [0.0] * pad + [v / 32768 for v in speech] + [0.0] * pad
    if db is not None:
        g = loudness(x) / 10 ** (db / 20)
        x = [v + g * noise[i % len(noise)] for i, v in enumerate(x)]
    top = max((abs(v) for v in x), default=0)
    g = 32767 * (0.9 / top if top > 0.9 else 1)
    return array.array("h", (round(v * g) for v in x))
