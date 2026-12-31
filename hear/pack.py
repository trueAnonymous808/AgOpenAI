"""python pack.py <folder with taught.pt | folder=share,folder=share> <out.bin> [share]: the taught numbers into the packed file of 16 bits, then packed to 4 bits. share: how much of what was learned is taken (1 = all)"""
import os, pathlib
os.chdir(pathlib.Path(__file__).resolve().parents[1] / "trial/work/hear")
import json, pathlib, shutil, subprocess, sys, numpy as np, torch
from safetensors import safe_open
from parts import parts
out, share = pathlib.Path(sys.argv[2]), float(sys.argv[3]) if len(sys.argv) > 3 else 1.0
mix = [(torch.load(pathlib.Path(f) / "taught.pt", map_location="cpu"), float(s or share)) for f, _, s in (x.partition("=") for x in sys.argv[1].split(","))]
new = mix[0][0]; name = json.load(open("names.json")); _, at = parts("f16.bin"); big = f"f16-{out.stem}.bin"; shutil.copy("f16.bin", big); done = set()
with safe_open("big/model.safetensors", "np") as s, open(big, "r+b") as f:
    def put(n, x):
        o, t, d = at[n]; assert int(np.prod(d)) == x.size, n; f.seek(o); f.write(x.astype("<f4" if t == 0 else "<f2").tobytes())
    was = lambda k: s.get_tensor(k).astype("f4")
    for n, k in name.items():
        base = k[:-7] if k.endswith(".weight") else None
        if base and base + ".a" in new: put(n, was(k) + sum(s * 2 * (q[base + ".b"].numpy() @ q[base + ".a"].numpy()) for q, s in mix)); done |= {base + ".a", base + ".b"}
        elif k in new: put(n, was(k) + sum(s * (q[k].numpy() - was(k)) for q, s in mix)); done.add(k)
    g = lambda k: was(k) + sum(s * (q[k].numpy() - was(k)) for q, s in mix) if k in new else was(k); turn = lambda x: np.concatenate([x[:640], x[640:1280], x[1920:], x[1280:1920]])
    for l in "01":
        for w in ("ih", "hh"): put(f"decoder.prediction.dec_rnn.lstm.weight_{w}_l{l}", turn(g(f"decoder.lstm.weight_{w}_l{l}"))); done.add(f"decoder.lstm.weight_{w}_l{l}")
        put(f"decoder.prediction.dec_rnn.lstm.bias_h_l{l}", turn(g(f"decoder.lstm.bias_ih_l{l}") + g(f"decoder.lstm.bias_hh_l{l}"))); done |= {f"decoder.lstm.bias_ih_l{l}", f"decoder.lstm.bias_hh_l{l}"}
print("taught", len(new), "put", len(done), "not put", sorted(set(new) - done)[:5])
q = next(pathlib.Path("../whisper").rglob("*parakeet-quantize.exe")); subprocess.run([str(q), big, str(out), "q4_0"], check=True, stdout=subprocess.DEVNULL); print(out, out.stat().st_size)
