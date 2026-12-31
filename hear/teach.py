"""Goes on teaching the recogniser with speech from videos: teach.py <minutes> <out folder> [resume folder]
Small added matrices in every layer of the ear, and the whole part that writes; echo, noise and loudness change at every turn."""
import os, pathlib
os.chdir(pathlib.Path(__file__).resolve().parents[1] / "trial/work/hear")
import json, math, pathlib, random, sys, time, numpy as np, torch
from torch import nn
from transformers import AutoProcessor, ParakeetForTDT
import lean
import os
SECONDS = int(os.environ.get("SECONDS_", 28)); minutes, out = float(sys.argv[1]), pathlib.Path(sys.argv[2]); out.mkdir(exist_ok=True); G = "cuda"; torch.cuda.set_per_process_memory_fraction(0.75); torch.manual_seed(1); rnd = random.Random(1); nr = np.random.default_rng(1)
class Added(nn.Module):
    def __init__(s, base, r=32):
        super().__init__(); s.base = base.to(torch.bfloat16); s.a = nn.Parameter(torch.randn(r, base.in_features, device=G) / math.sqrt(r) * 0.1); s.b = nn.Parameter(torch.zeros(base.out_features, r, device=G))
    def forward(s, x): return s.base(x.to(torch.bfloat16)) + ((x.float() @ s.a.T) @ s.b.T).to(x.dtype) * 2
def build(folder=None):
    p = AutoProcessor.from_pretrained("big"); m = ParakeetForTDT.from_pretrained("big", dtype=torch.float32, device_map=G)
    for q in m.parameters(): q.requires_grad_(False)
    for name, mod in list(m.encoder.named_modules()):
        for k, c in list(mod.named_children()):
            if isinstance(c, nn.Linear) and ".layers." in "." + name + "." + k: setattr(mod, k, Added(c))
    for part in (m.decoder, m.joint): part.requires_grad_(True)
    if folder: print("taken up again:", len(m.load_state_dict(torch.load(pathlib.Path(folder) / "taught.pt", map_location=G), strict=False).unexpected_keys), "unknown")
    return p, m
def data(names):
    all_ = {}
    for n in names:
        j = pathlib.Path(f"yodas/{n}.good.json"); k = j if j.exists() else pathlib.Path(f"yodas/{n}.json")
        if k.exists(): all_.setdefault(n[:2] + ("!" if n in os.environ.get("YES", "").split() else "+" if "own" in n else ""), []).extend((n, *r) for r in json.load(open(k, encoding="utf8")))
    for k, v in all_.items():
        if k[2:]: random.Random(5).shuffle(v)
    return all_
SOUND = {}
def sound(n, at, count):
    if n not in SOUND: SOUND[n] = np.memmap(f"yodas/{n}.pcm", "<i2", "r")
    return SOUND[n][at:at + count].astype("f4") / 32768
def spoil(x):
    if rnd.random() < 0.6:                                   # echo: near or far from the microphone, dead or ringing room
        t60, d = rnd.uniform(0.12, 0.7), rnd.uniform(-6, 12); n = int(t60 * 12000); h = nr.normal(size=n) * np.exp(-6.9 * np.arange(n) / (t60 * 16000)); h[:rnd.randint(16, 160)] = 0
        h *= np.sqrt(10 ** (-d / 10) / max(1e-9, (h * h).sum())); h[0] = 1; N = len(x) + n; F = 1 << (N - 1).bit_length(); x = np.fft.irfft(np.fft.rfft(x, F) * np.fft.rfft(h, F), F)[:len(x)]
    if rnd.random() < 0.6:                                   # noise of an engine and a fan: louder the deeper
        n = len(x); f = np.fft.rfftfreq(n, 1 / 16000); s = np.fft.rfft(nr.normal(size=n)) / np.maximum(f, 40) ** rnd.uniform(0, 1.2); e = rnd.uniform(25, 60)
        z = np.fft.irfft(s, n); z /= z.std() + 1e-9; z += sum(np.sin(2 * np.pi * e * k * np.arange(n) / 16000 + rnd.random() * 6) / k for k in range(1, 9)) * rnd.random(); x = x + z / (z.std() + 1e-9) * (x.std() + 1e-6) * 10 ** (-rnd.uniform(3, 25) / 20)
    far = 5 if len(x) < 40000 and rnd.random() < 0.5 else 1             # a short answer stands in a longer silence
    x = np.concatenate([np.zeros(rnd.randint(0, 6400 * far)), x, np.zeros(rnd.randint(0, 9600 * min(far, 3)))]); return (x / (np.abs(x).max() + 1e-6) * rnd.uniform(0.05, 0.9)).astype("f4")
def main():
    p, m = build(sys.argv[3] if len(sys.argv) > 3 else None); m.train(); m.encoder.layerdrop = 0.0; [x.eval() for x in m.modules() if isinstance(x, nn.BatchNorm1d)]; [setattr(x, "p", 0.05) for x in m.modules() if isinstance(x, nn.Dropout)]
    d = data((["hu000-00000000", "hu000-00000001", "hu000-00000003", "de000-00000000", "pl000-00000000", "uk000-00000000", "en000-00000000"] + (os.environ.get("OWN", "") + " " + os.environ.get("YES", "")).split())); print({k: len(v) for k, v in d.items()}, flush=True)
    unseen = {l: [(q, spoil(sound(*q[:3]))) for q in v[-min(300, len(v) // 8):] if q[2] < 16000 * 6][:48] for l, v in d.items()}; d = {l: v[:-min(300, len(v) // 8)] for l, v in d.items()}        # what it is not taught with, always in the same noise
    lang = list(d); share = [{"hu": 6, "hu+": 4, "+": 0.7, "!": 0.7, "": 1, **json.loads(os.environ.get("SHARE", "{}"))} for _ in "1"][0]; share = [share.get(l, share[l[2:]]) for l in lang]; lower = float(os.environ.get("LOWER", 1)); blank = m.config.blank_token_id
    def lost(batch, sounds):
        t = [p.tokenizer(q[3], add_special_tokens=False).input_ids for q in batch]; f = p.feature_extractor(sounds, sampling_rate=16000, return_tensors="pt", padding=True).to(G)
        y = torch.zeros(len(t), max(map(len, t)), dtype=torch.long, device=G)
        for i, s in enumerate(t): y[i, :len(s)] = torch.tensor(s, device=G)
        with torch.autocast(G, torch.bfloat16):
            e = m.get_audio_features(input_features=f.input_features, attention_mask=f.attention_mask); have = [x.cpu() for x in lean.table(m.joint, e.pooler_output, m.decoder(torch.cat([torch.full((len(t), 1), blank, device=G), y], 1)), y, blank)]
        n = torch.tensor([len(s) for s in t]); return lean.loss(*have, e.attention_mask.sum(-1).cpu(), n) / n
    def look(step):
        m.eval(); torch.manual_seed(step)
        with torch.no_grad(): print("  not taught with, step", step, {l: round(float(np.mean([x for i in range(0, len(v), 6) for x in lost([q for q, _ in v[i:i + 6]], [s for _, s in v[i:i + 6]]).tolist()])), 3) for l, v in unseen.items()}, flush=True)
        m.train(); [x.eval() for x in m.modules() if isinstance(x, nn.BatchNorm1d)]
    small = [q for n, q in m.named_parameters() if q.requires_grad and (n.endswith(".a") or n.endswith(".b"))]; big = [q for n, q in m.named_parameters() if q.requires_grad and not (n.endswith(".a") or n.endswith(".b"))]
    print("taught numbers", sum(q.numel() for q in small + big) / 1e6, "million", flush=True)
    o = torch.optim.AdamW([{"params": small, "top": 3e-4 * lower}, {"params": big, "top": 2e-5 * lower}], lr=1e-4, betas=(0.9, 0.98), weight_decay=1e-3); look(0); start = time.time(); step = 0; seen = []
    while (gone := (time.time() - start) / 60) < minutes:
        for g in o.param_groups: g["lr"] = g["top"] * min(1, (step + 1) / 200) * (0.05 + 0.95 * 0.5 * (1 + math.cos(math.pi * min(1, gone / minutes))))
        for _ in range(2):
            l = rnd.choices(lang, share)[0]; a = rnd.choice(d[l]); near = [q for q in rnd.sample(d[l], min(600, len(d[l]))) if abs(q[2] - a[2]) < 8000]; batch, long = [a], lambda q: q[2] + (32000 if q[2] < 40000 else 0)          # with the silence around a short one
            room = long(a)
            for q in near:
                if (len(batch) + 1) * max(room, long(q)) > 16000 * SECONDS: break
                batch.append(q); room = max(room, long(q))
            loss = lost(batch, [spoil(sound(*q[:3])) for q in batch]).mean()
            if torch.isfinite(loss): (loss / 2).backward(); seen.append(loss.item())
        torch.nn.utils.clip_grad_norm_(small + big, 1.0); o.step(); o.zero_grad(set_to_none=True); step += 1
        if step % 50 == 0 or step in (3, 10): print(f"{gone:.1f} min, step {step}, loss {np.mean(seen[-100:]):.3f}, card {torch.cuda.max_memory_allocated() / 1e9:.1f} GB, {len(batch)} at once", flush=True)
        if step % 500 == 0: save(m); look(step)
    save(m); look(step); print("done", step, flush=True)
def save(m): torch.save({n: q.detach().cpu() for n, q in m.named_parameters() if q.requires_grad}, out / "taught.pt")
if __name__ == "__main__": main()
