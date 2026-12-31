"""Video speech of the free collection made ready for teaching: prepare.py <name> [name...], one process each.
Short neighbours of one video are joined to 2-14 s. Out: <name>.pcm (int16, 16 kHz) and <name>.json [[start, samples, text, video]]"""
import os, pathlib
os.chdir(pathlib.Path(__file__).resolve().parents[1] / "trial/work/hear")
import io, json, pathlib, re, sys, tarfile, wave, numpy as np
BAD = re.compile(r"[\[\]\(\)♪♫#@<>{}*_/\\|]|https?:|www\.")
def lines(name):
    out = {}
    for l in open(f"yodas/{name}.txt", encoding="utf8"):
        k, _, t = l.strip().partition(" ")
        out[k] = re.sub(r"\s+", " ", t).strip()
    return out
def sound(raw):
    with wave.open(io.BytesIO(raw)) as w:
        x = np.frombuffer(w.readframes(w.getnframes()), "<i2").reshape(-1, w.getnchannels()).mean(1); r = w.getframerate()
    if r != 16000:
        n = int(len(x) * 16000 / r)
        if r > 16000:
            k = np.sinc(np.arange(-32, 33) * 16000 / r) * np.hamming(65); x = np.convolve(x, k / k.sum(), "same")
        x = np.interp(np.arange(n) * r / 16000, np.arange(len(x)), x)
    return np.clip(x, -32768, 32767).astype("<i2")
def main(name):
    text, index, at, kept, skipped = lines(name), [], 0, [], 0
    with open(f"yodas/{name}.pcm", "wb") as f, tarfile.open(f"yodas/{name}.tar.gz", "r|gz") as t:
        for m in t:
            if not m.name.endswith(".wav"): continue
            k = pathlib.PurePosixPath(m.name).stem; s = text.get(k, "")
            if not s or BAD.search(s) or sum(c.isalpha() for c in s) < 3: skipped += 1; continue
            x = sound(t.extractfile(m).read())
            if not 0.6 * 16000 < len(x) < 14 * 16000: skipped += 1; continue
            f.write(x.tobytes()); p = k.rsplit("-", 2); kept.append([at, len(x), s, k.rsplit("-", 3)[0], int(p[1]), int(p[2])]); at += len(x)
    json.dump(kept, open(f"yodas/{name}.json", "w", encoding="utf8"), ensure_ascii=False)
    print(name, len(kept), "kept", skipped, "skipped", round(at / 16000 / 3600, 2), "hours", len({k[3] for k in kept}), "videos", flush=True)
if __name__ == "__main__":
    for n in sys.argv[1:]: main(n)
