"""Teaches the listener, on the graphics card. After listener/get.py and listener/speak.py:

  trial/work/gpu/Scripts/python listener/teach.py [steps] [net.pt]      writes trial/work/listener/net.pt

AOA_WIDE=96 teaches another width, AOA_STEPS=1,1,2,2,4 other layers; the programs that measure need the same."""
import json
import multiprocessing as mp
import os
import pathlib
import struct
import sys
import tarfile
import time

import numpy as np
import torch
from scenes import WIDER, Ears, Scenes
from sound import BANDS, FRAME, HOP, RATE, TICK, Net, cab
from speak import OTHER

WORK = pathlib.Path(__file__).resolve().parent.parent / "trial" / "work" / "listener"
BATCH = 512
HERE = "cuda" if torch.cuda.is_available() else "cpu"


def wav(raw):
    """Samples of a WAV, 16 bit or float, as float32. The standard library reads no float."""
    at, kind = 12, None
    while at + 8 <= len(raw):
        name, size = raw[at:at + 4], struct.unpack_from("<I", raw, at + 4)[0]
        if name == b"fmt ":
            kind, channels, rate, _, _, bits = struct.unpack_from("<HHIIHH", raw, at + 8)
        elif name == b"data" and kind:
            data = raw[at + 8:at + 8 + size]
            x = np.frombuffer(data[:len(data) // (bits // 8) * (bits // 8)], {16: "<i2", 32: "<f4", 64: "<f8"}[bits])
            assert (channels, rate) == (1, RATE), (channels, rate)
            return x / 32768 if bits == 16 else x
        at += 8 + size + size % 2
    return np.zeros(0, np.float32)


def keep(path, clips):
    np.save(path.with_suffix(".ends.npy"), np.cumsum([len(c) for c in clips]))
    np.save(path, np.concatenate(clips))


def cut(path):
    """The clips again. They stay on the disk and are looked at there, so that ten processes need no more memory than one."""
    return np.split(np.load(path, mmap_mode="r"), np.load(path.with_suffix(".ends.npy"))[:-1])


def unpack(path):
    clips = []
    try:
        with tarfile.open(path, "r|gz") as tar:
            for member in tar:
                if member.isfile() and member.name.endswith(".wav") and member.size < 8_000_000:
                    x = wav(tar.extractfile(member).read())
                    clips.append(np.clip(np.rint(x / max(np.abs(x).max(initial=0), 0.02) * 20000), -32768, 32767).astype(np.int16))
    except (EOFError, tarfile.ReadError):
        pass            # only the beginning of the archive is here; the clip that is cut off is left out
    keep(kept(path), clips)


def kept(path):
    return path.with_name(f"{path.name.removesuffix('.tar.gz')}.{path.stat().st_size // 1_000_000}.npy")          # another one when more of the archive was fetched


def people(use):
    """{language: [clips]}. Unpacked once, then kept as plain numbers."""
    paths = sorted((WORK / "people").glob(f"*.{use}.tar.gz"))
    if new := [p for p in paths if not kept(p).exists()]:
        with mp.Pool(min(len(new), 4)) as pool:
            pool.map(unpack, new, 1)
    return {p.name.split(".")[0]: cut(kept(p)) for p in paths}


def said(use):
    """{voice: {kind: [(clip, speaker, "language: text")]}}"""
    out = {}
    for path in sorted((WORK / "said" / use).glob("*.npz")):
        if path.name.endswith(".part.npz"):
            continue
        plain = path.with_suffix(".npy")
        with np.load(path) as d:
            kinds, who, texts = d["kinds"], d["who"], d["texts"]
            if not plain.exists():
                keep(plain, np.split(d["sound"], d["ends"][:-1]))
        clips = cut(plain)
        voice = out.setdefault(path.stem.split("@")[0], {"name": [], "alike": [], "talk": []})
        for i, kind in enumerate(kinds):
            read, _, text = str(texts[i]).partition(": ")
            if kind == "name" and any(word in text for lang, word in OTHER if lang == read):
                continue
            if kind != "name" or len(clips[i]) < 1.8 * RATE:
                voice[kind].append((clips[i], int(who[i]), str(texts[i])))
    return out


def level(x):
    """Loudness of the speech itself."""
    parts = np.mean(x[:len(x) // 320 * 320].reshape(-1, 320) ** 2, axis=1)
    return float(np.sqrt(parts[parts > parts.max(initial=0) / 300].mean())) if len(parts) and parts.max() > 0 else 1.0


def loss(both, ends, spoken, sure):
    """sure: of the calls that it does not hear at all, the worst few are left out; they were garbled when they were made."""
    out, voice = both[:, 0], both[:, 1]
    frames = torch.arange(out.shape[1], device=out.device)[None]
    end = ((ends - FRAME).clamp(min=0) / HOP / 2)[:, None]
    named = ends > 0
    late = frames - end
    here = (late >= -0.03 / TICK) & (late <= 0.30 / TICK)
    before = late < -0.28 / TICK
    low = lambda x, ok, k: torch.nn.functional.softplus(torch.where(ok, x, -20.0).topk(k, dim=1).values)
    both = torch.minimum(out, torch.nn.functional.pad(out[:, :-1], (1, 0), value=-20.0))       # two in a row, as Bell in ui/listen.js wants it
    got = torch.nn.functional.softplus(-torch.where(here, both, -20.0).amax(1))
    settled = frames > 0.35 / TICK          # the slow average has to settle first
    zero = torch.where(named, low(out, before & settled, 4).mean(1), low(out, settled.expand_as(out), 6).mean(1) * 1.5)
    talk = torch.nn.functional.binary_cross_entropy_with_logits(voice[:, 11:], spoken.float()[:, 11:])
    got = got[named]
    if sure:
        got = got.topk(int(len(got) * 0.95), largest=False).values
    return got.mean() + zero.mean() + 0.6 * talk


def run_over(net, ears, clips):
    """The numbers over whole clips, one after the other."""
    out = []
    with torch.no_grad():
        for c in clips:
            out.append(net(ears(torch.from_numpy(c.astype(np.float32) / 32768 * 0.3)[None].to(HERE)))[0, 0].cpu().numpy() if len(c) > 1024 else np.zeros(0))
    return out


def hide(x, r):
    """Hides a few neighbouring bands in some of the scenes: a voice must not hang on one of them."""
    first, many = torch.from_numpy(r.integers(0, BANDS, len(x))).to(HERE)[:, None], torch.from_numpy(r.integers(0, 9, len(x)) * (r.random(len(x)) < 0.4)).to(HERE)[:, None]
    band = torch.arange(BANDS, device=HERE)[None]
    return x * ((band < first) | (band >= first + many))[:, :, None]


def main(steps, to):
    torch.manual_seed(1)
    start = time.time()
    voices, others = said("teach"), people("teach")
    for v, kinds in voices.items():
        # What the machine's recogniser does not understand in a still room (listener/heard.py) was garbled when it was made: that is not the name.
        if (told := WORK / "said" / "heard" / f"{v}.json").exists():
            clear = json.loads(told.read_text(encoding="utf-8"))
            kinds["name"] = [c for i, c in enumerate(kinds["name"]) if clear.get(str(i)) is not False]
    r = np.random.default_rng(7)
    if not (WORK / "noises.npy").exists():
        np.save(WORK / "noises.npy", np.stack([cab(r, 20) for _ in range(60)]).astype(np.float32))
    clips = [c for o in others.values() for c in o]
    print(f"{len(voices)} voices, {sum(len(v['name']) for v in voices.values())} times the name, {sum(map(len, clips)) / RATE / 3600:.1f} h of people", flush=True)
    scenes = Scenes(100, voices, clips, np.load(WORK / "noises.npy", mmap_mode="r"), HERE)
    net, ears = Net().to(HERE), Ears().to(HERE)
    print(f"{sum(p.numel() for p in net.parameters())} numbers in the network, {time.time() - start:.0f} s", flush=True)
    best = torch.optim.AdamW(net.parameters(), 2e-3, weight_decay=0.01)
    pace = torch.optim.lr_scheduler.OneCycleLR(best, 6e-3, total_steps=steps, pct_start=0.15)
    kept = {k: v.clone().float() for k, v in net.state_dict().items()}
    total = torch.zeros((), device=HERE)
    for n in range(1, steps + 1):
        with torch.no_grad():
            x, ends, spoken = scenes.batch(BATCH)
            warp = torch.from_numpy(np.where(r.random(BATCH) < 0.6, r.integers(1, len(WIDER) + 1, BATCH), 0)).to(HERE)
            x = hide(ears(x, warp), r)
        wrong = loss(net(x), ends, spoken, n > steps // 3)
        best.zero_grad()
        wrong.backward()
        torch.nn.utils.clip_grad_norm_(net.parameters(), 2.0)
        best.step()
        pace.step()
        total += wrong.detach()
        with torch.no_grad():
            for k, v in net.state_dict().items():       # the average of the last ones is steadier than the last
                kept[k] += 0.005 * (v.float() - kept[k])
        if n % 200 == 0:
            print(f"{n}  {total.item() / 200:.4f}  {time.time() - start:.0f} s", flush=True)
            total.zero_()
        if n in (steps // 4, steps // 2, steps * 3 // 4):
            # What it takes for the name in what people say is shown to it again and again.
            net.eval()
            found = [(i, int(at * 2 * HOP)) for i, o in enumerate(run_over(net, ears, clips)) for at in np.flatnonzero((o > -1.5) & (np.arange(len(o)) % 6 == 0))]
            net.train()
            print(f"      {len(found)} places in what people say sound like the name to it", flush=True)
            scenes.hard = found if len(found) < 6000 else [found[i] for i in r.choice(len(found), 6000, replace=False)]
    torch.save({k: v.cpu() for k, v in kept.items()}, WORK / to)


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 12000, sys.argv[2] if len(sys.argv) > 2 else "net.pt")
