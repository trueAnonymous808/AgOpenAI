"""Orders said by made voices, in a quiet room and in a cab: orders.py say <lang> <voice folder> <say> <who> | orders.py judge <model>..."""
import os, pathlib
os.chdir(pathlib.Path(__file__).resolve().parents[1] / "trial/work/hear")
import json, pathlib, random, struct, subprocess, sys, os, wave, zlib, numpy as np
TOP = pathlib.Path(__file__).resolve().parents[1]; sys.path.insert(0, str(TOP / "service")); from aoa import deeds
know = lambda l: json.load(open(TOP / f"knowledge/deeds/{l}.json", encoding="utf8"))
OUT = os.environ.get("DIR_", "orders"); W = TOP / "trial/work/say"; ENV = {"runtime": str(W / "ort121/onnxruntime.dll"), "espeak": str(W / "venv/Lib/site-packages/espeakng_loader/espeak-ng.dll")}
def lines(l):
    d, out = know(l), []; r = random.Random(5)
    if os.environ.get("YN"): return [(n, None, w) for n in ("yes", "no") for w in d[n]]
    for id, x in d["deeds"].items():
        all_ = sorted({w for s in x["say"] for w in deeds.ways(s)}); n = [w for w in all_ if "{n}" in w]; p = [w for w in all_ if "{n}" not in w]
        for w in (r.sample(n, min(2, len(n))) + r.sample(p, min(3 - min(2, len(n)), len(p)))): out.append((id, 10 if "{n}" in w else None, w.replace("{n}", "10 " + d["cm"][5 if l == "hu" else 0]) if "{n}" in w else w))
    if os.environ.get("NATURAL"): import natural; out = [(a, b, natural.natural(t, r)) for a, b, t in out]
    return out
def put(f, x):
    with wave.open(str(f), "wb") as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(16000); w.writeframes((np.clip(x, -1, 1) * 32767).astype("<i2").tobytes())
if sys.argv[1] == "say":
    l, voice, say, who = sys.argv[2:6]; about = {"folder": str(TOP / "trial/work/voices-aloud" / voice), "say": say, "who": int(who), "letters": [], "threads": 3, **ENV, "data": os.environ["AOA_DATA"]}
    p = subprocess.Popen([sys.executable, "-m", "aoa.voice", json.dumps(about)], cwd=TOP / "service", stdin=subprocess.PIPE, stdout=subprocess.PIPE); r = np.random.default_rng(zlib.crc32((l + who).encode())); told = {}
    for i, (id, cm, text) in enumerate(lines(l)):
        p.stdin.write((text[0].upper() + text[1:] + ".\n").encode()); p.stdin.flush(); b = p.stdout.read(struct.unpack("<I", p.stdout.read(4))[0]); x = np.frombuffer(b[44:], "<i2") / 32768
        n = int(len(x) * 16000 / struct.unpack("<I", b[24:28])[0]); F = np.fft.rfft(x); x = np.fft.irfft(F[:n // 2 + 1], n) * n / len(x); x = np.concatenate([np.zeros(4800), x, np.zeros(6400)]); x /= np.abs(x).max()
        name = f"{l}-{voice[:5]}{who}-{i:02}"; told[name + ".wav"] = [id, cm, text]
        t = np.arange(6400); h = r.normal(size=6400) * np.exp(-6.9 * t / (0.3 * 16000)); h[:40] = 0; h *= np.sqrt(0.5 / (h * h).sum()); h[0] = 1; y = np.convolve(x, h)[:len(x)]
        f = np.fft.rfftfreq(len(y), 1 / 16000); z = np.fft.irfft(np.fft.rfft(r.normal(size=len(y))) / np.maximum(f, 40) ** 0.8, len(y)); y = y / y.std() + z / z.std() * 10 ** (-10 / 20)
        for where, s in (("clean", x), ("cab", y)): d = TOP / f"trial/work/hear/{OUT}/{l}-{where}"; d.mkdir(exist_ok=True, parents=True); put(d / (name + ".wav"), s / np.abs(s).max() * 0.6)
    p.stdin.close(); json.dump(told, open(TOP / f"trial/work/hear/{OUT}/{l}-{voice[:5]}{who}.json", "w", encoding="utf8"), ensure_ascii=False)
else:
    for l in os.environ.get("LANGS", "hu de en pl uk").split():
        told = {}; [told.update(json.load(open(f, encoding="utf8"))) for f in pathlib.Path(OUT).glob(f"{l}-*[0-9].json")]; D = deeds.Deeds(know(l), l)
        for where in ("clean", "cab"):
            for m in sys.argv[2:]:
                got = json.load(open(f"{OUT}/{m}-{l}-{where}.json", encoding="utf8")); c = dict(done=0, asked=0, question=0, wrong=0, wrong_asked=0); bad = []
                for k, (id, cm, text) in told.items():
                    if os.environ.get("YN"):
                        y = D.answer(got[k] or ""); kind = "question" if y is None else "done" if y == (id == "yes") else "wrong"; c[kind] += 1
                        if kind != "done": bad.append(f"{text} > {got[k]}" + (" = " + str(y) if y is not None else ""))
                        continue
                    a = D.heard(got[k] or ""); right = a and a["id"] == id and (cm is None or a["cm"] == cm); c["question" if not a else ("done" if a["sure"] else "asked") if right else "wrong" if a["sure"] else "wrong_asked"] += 1
                    if not right or not a["sure"]: bad.append(f"{text} > {got[k]}" + (f" = {a}" if a and not right else ""))
                print(f"{l} {where:5} {m:5} of {len(told):3}:", "  ".join(f"{n} {100 * v / len(told):.0f}" for n, v in c.items())); json.dump(bad, open(f"{OUT}/bad-{m}-{l}-{where}.json", "w", encoding="utf8"), ensure_ascii=False, indent=1)
