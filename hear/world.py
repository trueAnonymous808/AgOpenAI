"""How a voice reaches the recogniser in a cab: from near or from afar, through an echo, an engine, a fan, and a microphone that may be a bad one. All of it changes every time.
spoil(x) for the lessons; world.py sounds: makes the banks ready from ../hear2 (rooms and noises that were recorded: RIRS_NOISES, Apache 2.0; DEMAND, CC-BY 4.0)."""
import os, pathlib
os.chdir(pathlib.Path(__file__).resolve().parents[1] / "trial/work/hear")
import io, math, random, sys, wave, zipfile, numpy as np
R = 16000; APART = ("TBUS",)            # a noise that is only measured with
BANK = {}
def bank(name):
    if name not in BANK: f = pathlib.Path(f"world/{name}.npy"); BANK[name] = np.load(f, mmap_mode="r") if f.exists() else None
    return BANK[name]
def loud(x): e = np.abs(x); return np.sqrt((x[e > 0.05 * e.max()] ** 2).mean()) + 1e-9 if e.max() > 0 else 1e-9            # of the voice, not of the silence round it
def through(x, h): N = len(x) + len(h); F = 1 << (N - 1).bit_length(); return np.fft.irfft(np.fft.rfft(x, F) * np.fft.rfft(h, F), F)[:len(x)]
def shaped(x, gain):
    """gain(frequencies) -> dB"""
    F = 1 << (len(x) - 1).bit_length(); return np.fft.irfft(np.fft.rfft(x, F) * 10 ** (gain(np.fft.rfftfreq(F, 1 / R)) / 20), F)[:len(x)]
def room(x, r, n, far):
    """far 0: a hand's breadth, 1: from the door of the shed. The further, the more of it is echo and the duller it is."""
    b = bank("rooms")
    if b is not None and r.random() < 0.7: h = np.array(b[r.randrange(len(b))], "f8"); k = int(np.abs(h).argmax()); h = h[k:]; k = 40
    else: t = r.uniform(0.1, 0.25 + 0.5 * far); m = int(t * 12000); h = n.normal(size=m) * np.exp(-6.9 * np.arange(m) / (t * R)); k = r.randint(16, 160); h[:k] = 0; h[0] = 1
    near, rest = (h[:k] ** 2).sum(), (h[k:] ** 2).sum(); h[k:] *= math.sqrt(near / (rest + 1e-12) * 10 ** (-(r.uniform(6, 15) - 16 * far) / 10)); x = through(x, h)
    return shaped(x, lambda f: -far * r.uniform(2, 8) * np.maximum(0, np.log2(np.maximum(f, 1) / 1000))) if far > 0.3 else x
def engine(size, r, n):
    """Made: a motor with its harmonics that hunts a little, the rumble of the road, and a fan."""
    f = np.fft.rfftfreq(size, 1 / R); z = np.fft.irfft(np.fft.rfft(n.normal(size=size)) / np.maximum(f, 40) ** r.uniform(0, 1.2), size); z /= z.std() + 1e-9
    turns = 2 * np.pi * np.cumsum(r.uniform(22, 70) * (1 + 0.02 * np.sin(np.arange(size) / R * r.uniform(1, 6)))) / R; fall = r.uniform(0.3, 1)
    one = np.exp(1j * turns); wave_, m = np.ones_like(one), 0
    for k in range(1, 25): wave_ = wave_ * one; a = r.random() * 6; m = m + (wave_.imag * math.cos(a) + wave_.real * math.sin(a)) / k ** fall
    z += m / m.std() * r.uniform(0, 1.2)
    if r.random() < 0.3: w = r.uniform(300, 2500); z += np.sin(2 * np.pi * w * np.arange(size) / R + 3 * np.sin(np.arange(size) / R * r.uniform(.5, 4))) * r.uniform(0.05, 0.4)     # the whine of a gear or an alternator
    return z / z.std()
def noise(size, r, n, name="noises"):
    b = bank(name)
    if b is None or name == "noises" and r.random() < 0.45: return engine(size, r, n)
    row = b[r.randrange(len(b))]; at = r.randrange(max(1, len(row) - size)); z = np.array(row[at:at + size], "f8"); z = np.pad(z, (0, size - len(z)), "wrap"); return z / (z.std() + 1e-9)
def microphone(x, r, n, bad):
    """bad 0: a good one; 1: behind a cover, with hum and hiss, too quiet or driven too hard, and what a slow machine drops."""
    if r.random() < 0.3 + 0.7 * bad:
        low, high = r.uniform(60, 60 + 340 * bad), r.uniform(7800 - 5000 * bad, 7900); steep = r.uniform(6, 24); bumps = [(r.uniform(200, 6000), r.uniform(-9, 9) * (0.3 + 0.7 * bad), r.uniform(0.15, 0.8)) for _ in range(3)]
        x = shaped(x, lambda f: np.maximum(-60, -steep * (np.maximum(0, np.log2(low / np.maximum(f, 1))) + np.maximum(0, np.log2(np.maximum(f, 1) / high))) + sum(g * np.exp(-(np.log2(np.maximum(f, 20) / c) / w) ** 2) for c, g, w in bumps)))
    v = loud(x)
    if r.random() < 0.2 + 0.6 * bad: x = x + n.normal(size=len(x)) * v * 10 ** (-r.uniform(12, 40) / 20)
    if r.random() < 0.3 * bad: t = np.arange(len(x)) / R; x = x + sum(np.sin(2 * np.pi * 50 * k * t + r.random() * 6) / k for k in (1, 2, 3, 5, 7)) * v * 10 ** (-r.uniform(8, 25) / 20)
    if r.random() < 0.35:                                   # it turns itself up in the pauses, as browsers and cheap sound cards do
        c = np.cumsum(np.pad(x * x, (801, 799))); e = np.sqrt(np.maximum(0, c[1600:] - c[:-1600]) / 1600)[:len(x)] + 0.1 * v; x = x * (v / e) ** r.uniform(0.2, 0.7)
    if r.random() < 0.35 * bad: top = np.abs(x).max() * r.uniform(0.15, 0.6); x = np.clip(x, -top, top)
    if r.random() < 0.25 * bad: s = np.abs(x).max() / 2 ** r.uniform(5, 9); x = np.round(x / s) * s
    if r.random() < 0.15 * bad:
        x = x.copy(); s = r.choice((128, 256, 512)); lose = r.uniform(0.01, 0.08)
        for i in range(0, len(x) - s, s):
            if r.random() < lose: x[i:i + s] = 0
    return x
def spoil(x, r, n, far=None, bad=None, db=None, name="noises"):
    """r: random.Random, n: numpy's generator. far, bad: 0 to 1; db: how much louder the voice is than the noise, inf for none. What is not given is drawn."""
    far = (r.random() ** 2 if r.random() < 0.7 else 0) if far is None else far; bad = (r.random() if r.random() < 0.6 else 0) if bad is None else bad
    if db is None: u = r.random(); db = math.inf if u < 0.25 else r.uniform(8, 25) if u < 0.6 else r.uniform(0, 8) if u < 0.92 else r.uniform(-4, 0)
    x = np.asarray(x, "f8"); long = 5 if len(x) < 40000 and r.random() < 0.5 else 1             # a short answer stands in a longer silence
    x = np.concatenate([np.zeros(r.randint(0, 6400 * long)), x, np.zeros(r.randint(0, 9600 * min(long, 3)))])
    if far or r.random() < 0.5: x = room(x, r, n, far)
    if db < math.inf: x = x + noise(len(x), r, n, name) * loud(x) * 10 ** (-db / 20)
    x = microphone(x, r, n, bad); return (x / (np.abs(x).max() + 1e-9) * r.uniform(0.03 if bad else 0.1, 0.9)).astype("f4")
SOUND = {}
def sound(n, at, count):
    if n not in SOUND: SOUND[n] = np.memmap(f"yodas/{n}.pcm", "<i2", "r")
    return SOUND[n][at:at + count].astype("f4") / 32768
def lesson(seed, pieces):
    """The sounds of one batch as they reach the microphone; runs in another process."""
    r, n = random.Random(seed), np.random.default_rng(seed); return [spoil(other(sound(*q[:3]), r), r, n) for q in pieces]
def other(x, r):
    """Half of the time another voice: quicker and higher, as of a smaller person, or slower and deeper."""
    if r.random() < 0.5: return x
    n = int(len(x) * r.uniform(0.87, 1.15)); f = np.fft.rfft(x)[:n // 2 + 1]; return np.fft.irfft(np.pad(f, (0, n // 2 + 1 - len(f))), n) * n / len(x)
def read(raw):
    """A .wav of 16, 24 or 32 bits, one track of it, 16 kHz"""
    import soundfile
    x, rate = soundfile.read(io.BytesIO(raw), dtype="float32", always_2d=True); assert rate == R, rate; return x[:, 0]
def sounds():
    W = pathlib.Path("world"); W.mkdir(exist_ok=True); S = pathlib.Path("../hear2"); r = random.Random(1)
    parts = {"noises": [], "apart": []}
    for z in sorted((S / "demand").glob("*.zip")):
        with zipfile.ZipFile(z) as f:
            for i in (n for n in sorted(f.namelist()) if n.endswith(("ch01.wav", "ch09.wav"))): parts["apart" if z.stem in APART else "noises"].append(read(f.read(i))[:R * 290])
    with zipfile.ZipFile(S / "rirs/rirs.zip") as f:
        all_ = [n for n in f.namelist() if n.endswith(".wav")]; made = [n for n in all_ if "simulated_rirs/" in n and ("smallroom" in n or "mediumroom" in n)]; real = [n for n in all_ if "real_rirs" in n and "noise" not in n.lower().split("/")[-1]]
        print("rooms: made", len(made), "real", len(real), "point noises", sum("pointsource" in n for n in all_)); rooms = np.zeros((2400 + len(real), 9600), "f4"); k = 0
        for n in r.sample(made, 2400) + real:
            h = read(f.read(n)); a = int(np.abs(h).argmax()); h = h[max(0, a - 8):][:9600] / (np.abs(h).max() + 1e-9); rooms[k, :len(h)] = h; k += 1
    np.save(W / "rooms.npy", rooms)
    for n, p in parts.items():
        if p: long = min(map(len, p)); np.save(W / f"{n}.npy", np.stack([(x[:long] / (np.abs(x[:long]).max() + 1e-9)) for x in p]).astype("f4")); print(n, len(p), "of", long / R, "s")
if __name__ == "__main__" and sys.argv[1:] == ["sounds"]: sounds()
