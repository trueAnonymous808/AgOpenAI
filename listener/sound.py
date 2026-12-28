"""What the listener is made of: how sound becomes numbers, and the small network. ui/listen.js does the same, step by step, in the page.

16 kHz; a frame of 512 samples every 256; 40 bands between 80 and 7600 Hz; each band is measured against its own slow average, so a steady diesel
counts little and a voice above it counts much. Then a network that only looks back: it never needs the future, and gives two numbers every 32 ms:
whether the name has just ended, and whether somebody speaks, so that the page knows when the question is over."""
import os

import numpy as np
import torch
from torch import nn

RATE, FRAME, HOP, BANDS = 16000, 512, 256, 40
SLOW, EPS, GAIN, BIAS, ROOT = 0.04, 1e-5, 0.9, 2.0, 0.5
KERNEL, FIRST = 7, 5
STEPS = tuple(map(int, os.environ.get("AOA_STEPS", "1,1,2,2,4,1,2").split(",")))         # how far apart the moments are that each layer looks at
WIDE = int(os.environ.get("AOA_WIDE", 192))
TICK = 2 * HOP / RATE       # seconds between two numbers


def bands(warp=1.0):
    """BANDS triangles over the 257 lines of the spectrum, evenly spaced as the ear hears. warp: as if the one who speaks had a shorter or longer throat."""
    mel, hz = lambda f: 2595 * np.log10(1 + f / 700), lambda m: 700 * (10 ** (m / 2595) - 1)
    knee = 4800 * min(warp, 1)
    at = np.interp(hz(np.linspace(mel(80), mel(7600), BANDS + 2)), [0, knee / warp, 8000], [0, knee, 8000]) / (RATE / FRAME)
    lines = np.arange(FRAME // 2 + 1)
    return np.stack([np.clip(np.minimum((lines - a) / (b - a), (c - lines) / (c - b)), 0, None) for a, b, c in zip(at, at[1:], at[2:], strict=False)]).astype(np.float32)


class Ear(nn.Module):
    """Sound (batch, samples) in -1..1 -> (batch, BANDS, frames)."""
    def __init__(self):
        super().__init__()
        self.register_buffer("window", torch.hann_window(FRAME))
        self.register_buffer("bands", torch.from_numpy(bands()))

    def forward(self, x):
        power = torch.fft.rfft(x.unfold(-1, FRAME, HOP) * self.window).abs().square()
        e = (power @ self.bands.T).transpose(0, 1)
        slow, out = e[0], []
        for now in e:
            slow = slow + SLOW * (now - slow)
            out.append(slow)
        slow = torch.stack(out)
        return ((e / (EPS + slow) ** GAIN + BIAS) ** ROOT - BIAS ** ROOT).permute(1, 2, 0)


class Block(nn.Module):
    def __init__(self, step):
        super().__init__()
        self.pad = (KERNEL - 1) * step
        self.time = nn.Conv1d(WIDE, WIDE, KERNEL, dilation=step, groups=WIDE, bias=False)
        self.mix = nn.Conv1d(WIDE, WIDE, 1, bias=False)
        self.even = nn.BatchNorm1d(WIDE)

    def forward(self, x):
        return x + torch.relu(self.even(self.mix(self.time(nn.functional.pad(x, (self.pad, 0))))))


class Net(nn.Module):
    """(batch, BANDS, frames) -> (batch, 2, frames / 2), the name and the voice: above 0 it is more likely there than not."""
    def __init__(self):
        super().__init__()
        self.first = nn.Conv1d(BANDS, WIDE, FIRST, stride=2, bias=False)
        self.even = nn.BatchNorm1d(WIDE)
        self.blocks = nn.Sequential(*(Block(s) for s in STEPS))
        self.last = nn.Conv1d(WIDE, 2, 1)

    def forward(self, x):
        x = torch.relu(self.even(self.first(nn.functional.pad(x, (FIRST - 1, 0)))))
        return self.last(self.blocks(x))


def cab(r, seconds):
    """A made cab noise, another one each time (r: numpy's random generator): engine, fan and wind, whine, jolts. Loudness 1.
    Not the one of trial/noise.py: that is kept for measuring."""
    n = int(seconds * RATE)
    speed = np.interp(np.arange(n), np.linspace(0, n, 40), r.normal(0, r.uniform(0.002, 0.03), 40))
    fire = r.uniform(800, 2300) / 60 * r.choice([3, 4, 4, 6, 6]) / 2
    turn = np.cumsum(2 * np.pi * fire / 2 * (1 + speed) / RATE)
    x, fall = np.zeros(n), r.uniform(0.6, 1.4)
    for k in range(1, 40):
        if k * fire / 2 < 4000:
            x += np.sin(k * turn + r.uniform(0, 6.3)) * r.uniform(0.4, 1) / k ** fall
    for _ in range(r.integers(0, 4)):
        x += r.uniform(0.02, 0.15) * np.sin(np.cumsum(2 * np.pi * r.uniform(300, 4000) * (1 + speed) / RATE))
    x /= x.std()
    f = np.fft.rfftfreq(n, 1 / RATE) + 20
    white = lambda: np.fft.rfft(r.normal(size=n))
    wind = np.fft.irfft(white() * f ** -r.uniform(0.2, 1.1), n)
    low = np.fft.irfft(white() * f ** -1.5, n)
    jolts = np.zeros(n)
    for at in r.integers(0, n, r.poisson(seconds * r.uniform(0, 1.5))):
        some = min(n - at, int(r.uniform(0.03, 0.3) * RATE))
        jolts[at:at + some] += r.uniform(1, 5) * np.exp(-np.arange(some) / some * 4)
    x = r.uniform(0.2, 1.2) * x + r.uniform(0.2, 1.2) * wind / wind.std() + r.uniform(0.1, 1) * low / low.std() * (1 + jolts)
    return (x / x.std()).astype(np.float32)


def room(r):
    """How a small cab, and a microphone somewhere in it, changes a voice."""
    n = int(r.uniform(0.03, 0.22) * RATE)
    x = r.normal(size=n) * np.exp(-np.arange(n) / n * 6.9) * r.uniform(0.05, 0.5)
    x[0] = 1
    f = np.fft.rfftfreq(4096, 1 / RATE)
    points = np.array([0, 150, 400, 1000, 2500, 5000, 8000])
    tone = 10 ** (np.interp(f, points, np.r_[r.uniform(-25, 0), r.uniform(-12, 3), r.normal(0, 4, 4), r.uniform(-20, 5)]) / 20)
    return (np.fft.rfft(x, 4096) * tone).astype(np.complex64)
