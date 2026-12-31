"""Which tensor of the packed file is which one of the library's: found by their numbers, not by their names -> names.json {packed: [library's, turned]}"""
import os, pathlib
os.chdir(pathlib.Path(__file__).resolve().parents[1] / "trial/work/hear")
import json, numpy as np, struct
from safetensors import safe_open
from parts import parts
w, at = parts("f16.bin"); f = open("f16.bin", "rb"); out = {}; left = []
with safe_open("big/model.safetensors", "np") as s:
    keys = {k: tuple(s.get_slice(k).get_shape()) for k in s.keys()}; by = {}
    for k, sh in keys.items(): by.setdefault(int(np.prod(sh)), []).append(k)
    first = {}
    def head(k):
        if k not in first: first[k] = s.get_tensor(k).astype("f4").ravel()
        return first[k]
    for n, (o, t, d) in at.items():
        c = int(np.prod(d)); f.seek(o); x = np.frombuffer(f.read(c * (4 if t == 0 else 2)), "<f4" if t == 0 else "<f2").astype("f4"); hit = None
        for k in by.get(c, []):
            sh = keys[k]
            if len(sh) == 2 and sh[0] != sh[1]: same = np.allclose(head(k)[:64], x[:64], atol=2e-3, rtol=2e-3)
            else: same = np.allclose(head(k)[:64], x[:64], atol=2e-3, rtol=2e-3)
            if same and np.abs(head(k) - x).max() < 0.02 + 2e-3 * np.abs(x).max(): hit = k; break
        if hit: out[n] = hit; by[c].remove(hit); first.pop(hit, None)
        else: left.append((n, d, t))
json.dump(out, open("names.json", "w"), indent=0); print(len(at), "found", len(out), "left", left[:20], "of the library left", [k for v in by.values() for k in v][:20])
