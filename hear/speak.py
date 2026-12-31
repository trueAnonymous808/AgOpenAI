"""Lessons of the farmer's own words: speak.py <lang> <file number> <how many> <voice folder> <say> <who,who,...>  ->  yodas/<lang>-own<number>.pcm and .json"""
import os, pathlib
os.chdir(pathlib.Path(__file__).resolve().parents[1] / "trial/work/hear")
import json, pathlib, random, re, struct, subprocess, sys, os, numpy as np
TOP = pathlib.Path(__file__).resolve().parents[1]; sys.path.insert(0, str(TOP / "service")); from aoa import deeds
l, no, many, voice, say, who = sys.argv[1:7]; r = random.Random(f"{l}{no}"); W = TOP / "trial/work/say"
d = json.load(open(TOP / f"knowledge/deeds/{l}.json", encoding="utf8")); exam = {v[2].lower() for f in pathlib.Path("orders").glob(f"{l}-*[0-9].json") for v in json.load(open(f, encoding="utf8")).values()}
orders = {k: sorted({w for s in x["say"] for w in deeds.ways(s)}) for k, x in d["deeds"].items()}
def texts(x):
    if isinstance(x, str): yield x
    else:
        for v in (x.values() if isinstance(x, dict) else x): yield from texts(v)
asks = [t for t in texts(json.load(open(TOP / f"mind/ways/{l}.json", encoding="utf8"))) if 8 < len(t) < 90]
ONLY = os.environ.get("ONLY"); orders = {k: x for k, v in orders.items() if (x := [w for w in v if re.search(ONLY, w)])} if ONLY else orders
polite = [w for w in d["drop"] if len(w) > 3]
from natural import natural; NAT = l == "hu" and os.environ.get("NATURAL")
YN = [w for n in ("yes", "no") for w in d[n]] if os.environ.get("YN") else []
def one():
    if YN: t = r.choice(YN); t = f"{t}, {t}" if len(t) < 6 and r.random() < 0.1 else t; return t[0].upper() + t[1:] + r.choice([".", ".", "!"])
    if not ONLY and r.random() < (0.1 if NAT else 0.35): t = r.choice(asks); return t[0].upper() + t[1:]
    t = r.choice(orders[r.choice(list(orders))])
    if "{n}" in t: t = t.replace("{n}", f"{r.choice([1, 2, 3, 4, 5, 6, 7, 8, 10, 12, 15, 20, 25, 30, 40, 50])} {r.choice(d['cm'][1:] or d['cm'])}")
    if t.lower() in exam: return one()
    if NAT: t = natural(t, r)
    x = r.random()
    if x < 0.15: t = f"Agronika, {t}"
    elif x < 0.25 and polite: t = f"{t} {r.choice(polite)}"
    return t[0].upper() + t[1:] + r.choice([".", ".", ".", "!"])
path = next(p for p in (TOP / "trial/work/voices-aloud" / voice, pathlib.Path("voices-more").resolve() / voice) if p.exists()); rows, at = [], 0; people = [int(w) for w in who.split(",")] if "-" not in who else list(range(*map(int, who.split("-"))))
r.shuffle(people); people = people[:12]; share = -(-int(many) // len(people)); fail = 0
with open(f"yodas/{l}-own{no}.pcm", "wb") as out:
    for p in people:
        about = {"folder": str(path), "say": say, "who": p, "letters": [], "threads": 2, "runtime": str(W / "ort121/onnxruntime.dll"), "espeak": str(W / "venv/Lib/site-packages/espeakng_loader/espeak-ng.dll"), "data": os.environ["AOA_DATA"]}
        v = subprocess.Popen([sys.executable, "-m", "aoa.voice", json.dumps(about)], cwd=TOP / "service", stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        for _ in range(share):
            t = one(); v.stdin.write((t + "\n").encode()); v.stdin.flush(); n = struct.unpack("<I", v.stdout.read(4))[0]; b = v.stdout.read(n)
            if n < 5000: fail += 1; continue
            x = np.frombuffer(b[44:], "<i2") / 32768; rate = struct.unpack("<I", b[24:28])[0]; n = int(len(x) * 16000 / rate * r.uniform(0.86, 1.16))          # quicker and higher, or slower and deeper
            F = np.fft.rfft(x)[:n // 2 + 1]; F = np.pad(F, (0, n // 2 + 1 - len(F))); y = np.fft.irfft(F, n) * n / len(x); y = (y / (np.abs(y).max() + 1e-9) * 0.7 * 32767).astype("<i2")
            out.write(y.tobytes()); rows.append([at, len(y), t]); at += len(y)
        v.stdin.close(); v.wait()
r.shuffle(rows); json.dump(rows, open(f"yodas/{l}-own{no}.json", "w", encoding="utf8"), ensure_ascii=False); print(l, no, voice, len(rows), f"{at / 16000 / 60:.0f} min, not said {fail}", rows[0][2], "|", rows[1][2], flush=True)
