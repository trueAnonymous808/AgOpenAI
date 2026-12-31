"""Many people's voices made ready: people.py <train|dev|test|other> [language]. From the free recordings of volunteers (Common Voice 22, CC0), read from their .tar as it is.
No voice may count for more than the others: at most MOST pieces of one person. 300 people of the test part are kept apart: nothing of theirs is taught, only measured with.
Out: yodas/<language>-people-<part>.pcm and .json as prepare.py writes them; for "test" also people/<language>/*.wav and people/<language>.json {file: text}, one sentence of each of the 300"""
import os, pathlib
os.chdir(pathlib.Path(__file__).resolve().parents[1] / "trial/work/hear")
import collections, csv, hashlib, io, json, random, sys, tarfile, wave, numpy as np, soundfile
from prepare import BAD
CV, MOST = pathlib.Path("../hear2/cv"), 60
def rows(part): return list(csv.DictReader(open(CV / f"{part}.tsv", encoding="utf8"), delimiter="\t", quoting=3))
def apart(l, n=300): return set(sorted({r["client_id"] for r in rows(f"{l}_test")}, key=lambda c: hashlib.sha256(c.encode()).digest())[:n])
def sound(raw):
    x, r = soundfile.read(io.BytesIO(raw), dtype="float32", always_2d=True); x = x.mean(1)
    if r != 16000:
        k = np.sinc(np.arange(-32, 33) * 16000 / r) * np.hamming(65); x = np.convolve(x, k / k.sum(), "same") if r > 16000 else x; x = np.interp(np.arange(int(len(x) * 16000 / r)) * r / 16000, np.arange(len(x)), x)
    e = np.sqrt(np.convolve(x * x, np.ones(800) / 800, "same")); loud = np.nonzero(e > 0.05 * e.max())[0]; x = x[max(0, loud[0] - 2400):loud[-1] + 4000]                    # the long silence before and after
    return (np.clip(x / (np.abs(x).max() + 1e-6) * .7, -1, 1) * 32767).astype("<i2")
def whole(t):
    """What can be read of a file that was cut off on its way."""
    try: yield from t
    except tarfile.ReadError: print("cut off:", t.name, flush=True)
def main(part, l="hu"):
    keep, r = apart(l), random.Random(3); of = collections.defaultdict(list); [of[q["client_id"]].append(q) for q in rows(f"{l}_{part}") if q["sentence"] and not BAD.search(q["sentence"])]
    measure = {}; teach = {}
    for who, q in of.items():
        r.shuffle(q)
        if who in keep: measure.update({q[0]["path"]: (q[0]["sentence"], who)} if part == "test" else {})
        else: teach.update({x["path"]: (x["sentence"], who[:16]) for x in q[:MOST]})
    out, at, bad = [], 0, 0; name = f"{l}-people-{part}"; (F := pathlib.Path(f"people/{l}")).mkdir(parents=True, exist_ok=True); told = {}
    with open(f"yodas/{name}.pcm", "wb") as f:
        for tar in sorted(CV.glob(f"{l}_{part}_?.tar")):
            with tarfile.open(tar, "r|") as t:
                for m in whole(t):
                    n = pathlib.PurePosixPath(m.name).name; q = teach.pop(n, None); w = measure.pop(n, None)
                    if not (q or w): continue
                    try: x = sound(t.extractfile(m).read())
                    except Exception: bad += 1; continue
                    if w and len(x) < 16000 * 9:
                        told[n[:-4] + ".wav"] = w[0]
                        with wave.open(str(F / (n[:-4] + ".wav")), "wb") as o: o.setnchannels(1); o.setsampwidth(2); o.setframerate(16000); o.writeframes(x.tobytes())
                    if q and 0.8 * 16000 < len(x) < 14 * 16000: f.write(x.tobytes()); out.append([at, len(x), " ".join(q[0].split()), q[1], 0, 0]); at += len(x)
    json.dump(out, open(f"yodas/{name}.json", "w", encoding="utf8"), ensure_ascii=False)
    if part == "test": json.dump(told, open(f"people/{l}.json", "w", encoding="utf8"), ensure_ascii=False)
    print(name, len(out), "pieces of", len({q[3] for q in out}), "people,", round(at / 16000 / 3600, 1), "hours; not read", bad, "; kept apart", len(told), "of", len(keep), "people", flush=True)
if __name__ == "__main__": main(*sys.argv[1:])
