"""The same lessons in many more voices: voices.py <lesson>:<new lesson>.... A made voice says the farmer's words; here each piece gets another sound of voice.
That is always a blend of three people who are drawn anew each time, so it is nobody's own voice. The converter is OpenVoice 2 (MIT)."""
import os, pathlib, sys
TOP = pathlib.Path(__file__).resolve().parents[1]; os.chdir(TOP / "trial/work/hear")
import json, random, zlib, numpy as np, torch
sys.path.insert(0, str(TOP / "trial/work/hear2/ov")); from openvoice.models import SynthesizerTrn
from world import sound
G, S = "cuda", 22050; torch.cuda.set_per_process_memory_fraction(0.3)
def turned(x, a, b):
    n = int(len(x) * b / a); f = np.fft.rfft(x)[:n // 2 + 1]; return (np.fft.irfft(np.pad(f, (0, n // 2 + 1 - len(f))), n) * n / len(x)).astype("f4")
def spec(xs):
    x = torch.zeros(len(xs), max(map(len, xs)), device=G)
    for i, y in enumerate(xs): x[i, :len(y)] = torch.from_numpy(y).to(G)
    x = torch.nn.functional.pad(x[:, None], (384, 384), mode="reflect")[:, 0]; s = torch.stft(x, 1024, 256, 1024, torch.hann_window(1024, device=G), center=False, return_complex=True); return torch.sqrt(s.real ** 2 + s.imag ** 2 + 1e-6), torch.tensor([len(y) // 256 for y in xs], device=G)
h = json.load(open("../hear2/openvoice/config.json", encoding="utf8")); m = SynthesizerTrn(len(h.get("symbols", [])), h["data"]["filter_length"] // 2 + 1, n_speakers=h["data"]["n_speakers"], **h["model"]).to(G).eval()
print("not in the file:", m.load_state_dict(torch.load("../hear2/openvoice/checkpoint.pth", map_location=G, weights_only=True)["model"], strict=False).missing_keys[:3])
@torch.no_grad()
def colour(xs): s, n = spec(xs); return torch.cat([m.ref_enc(s[i:i + 1, :, :max(32, int(n[i]))].transpose(1, 2)) for i in range(len(xs))])
def people():
    f = pathlib.Path("../hear2/colours.pt")
    if f.exists(): return torch.load(f, map_location=G)
    r = random.Random(2); of = {}
    for name in ("hu-people-dev", "hu-people-test"):
        for q in json.load(open(f"yodas/{name}.json", encoding="utf8")):
            if 40000 < q[1] < 130000: of.setdefault(q[3], []).append((name, *q[:2]))
    out = torch.cat([colour([turned(sound(*q), 16000, S) for q in r.sample(v, min(3, len(v)))]).mean(0, keepdim=True) for v in of.values()]); torch.save(out, f); print(len(out), "people"); return out
def again(was, new, all_):
    r = random.Random(new); torch.manual_seed(zlib.crc32(new.encode())); good = pathlib.Path(f"yodas/{was}.good.json"); rows = json.load(open(good if good.exists() else f"yodas/{was}.json", encoding="utf8")); out, at = [], 0; rows.sort(key=lambda q: q[1])
    with open(f"yodas/{new}.pcm", "wb") as f, torch.no_grad():
        for i in range(0, len(rows), 12):
            some = rows[i:i + 12]; xs = [turned(sound(was, *q[:2]), 16000, S) for q in some]; share = torch.tensor(np.random.default_rng(zlib.crc32(f'{new} {i}'.encode())).dirichlet((1, 1, 1), len(some)), dtype=torch.float32, device=G)
            to = torch.stack([(share[k, :, None] * all_[r.sample(range(len(all_)), 3)]).sum(0) for k in range(len(some))])[..., None]; s, n = spec(xs); y = m.voice_conversion(s, n, sid_src=colour(xs)[..., None], sid_tgt=to, tau=r.uniform(0.2, 0.5))[0]
            for q, x, z in zip(some, xs, y[:, 0].cpu().numpy()):
                z = turned(z[:len(x)], S, 16000); z = (z / (np.abs(z).max() + 1e-9) * .7 * 32767).astype("<i2"); f.write(z.tobytes()); out.append([at, len(z), q[2]]); at += len(z)
    r.shuffle(out); json.dump(out, open(f"yodas/{new}.json", "w", encoding="utf8"), ensure_ascii=False); print(new, len(out), "pieces", round(at / 16000 / 60), "min")
if __name__ == "__main__":
    all_ = people()
    for pair in sys.argv[1:]: again(*pair.split(":"), all_)
