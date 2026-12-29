"""Teaches which settings would serve a tractor better, from drives of the same tractor with different ones.

  trial/work/venv/Scripts/python steer/advise.py <folder with sets*.jsonl> [knowledge/advise.json]     writes what the service needs
  trial/work/venv/Scripts/python steer/advise.py <folder> --look                                       only tells how well it does with tractors that it was not taught with

What is learnt: how much nearer to the line (the logarithm of the share) a drive would have been with other settings, from how it was with these."""
import collections
import json
import pathlib
import sys

import numpy as np
import torch

from teach import even, hide, middle, more

SETS = ("gain", "minPwm", "hold", "maxPwm", "integral")     # as ui/drive.js names them
WIDE, NETS, ROUNDS, LOST = 96, 4, 14, 0.4                   # LOST: metres off the line that count for a drive that could not be driven


def read(folder):
    tractors = collections.defaultdict(list)
    for path in sorted(pathlib.Path(folder).glob("sets*.jsonl")):
        for line in path.open(encoding="utf-8"):
            d = json.loads(line)
            hide(d["sums"], int(d["name"].split("-")[0][1:]))
            d["sums"] = d["sums"] and more(d["sums"])
            tractors[int(d["name"].split("-")[0][1:])].append(d)
    return tractors


def off(d):
    """Metres off the line, with what it costs when AutoSteer lets go."""
    return LOST if d["rms"] is None else min(LOST, d["rms"] * 1.5 ** d["offs"])


def changes(a, b):
    """The step from one set of settings to another, as the network sees it."""
    ratio = lambda n: np.log2(max(b[n], 1e-3) / max(a[n], 1e-3))
    return [ratio("gain"), ratio("minPwm"), 2 * ratio("hold"), 2 * ratio("maxPwm"), 3 * (b["integral"] - a["integral"])]


def pairs(tractors, names=None):
    x, c, y, who = [], [], [], []
    for t, all_ in tractors.items():
        for a in all_:
            if not a["sums"]:
                continue
            names = names or [n for n in a["sums"]]
            for b in all_:
                if a is b or not b["sums"]:
                    continue
                x.append([a["sums"].get(n, 0) for n in names])
                c.append(changes(a["sums"], b["sums"]))
                y.append(np.log(off(b) / off(a)))
                who.append(t)
    return names, np.array(x, np.float32), np.clip(np.array(c, np.float32), -6, 6), np.clip(np.array(y, np.float32), -2.5, 2.5), np.array(who)


class Net(torch.nn.Module):
    def __init__(self, many):
        super().__init__()
        self.a, self.b, self.c = torch.nn.Linear(many, WIDE), torch.nn.Linear(WIDE, WIDE // 2), torch.nn.Linear(WIDE // 2, 1)

    def forward(self, x, drop=0.0):
        d = lambda v, p: torch.nn.functional.dropout(v, p, drop > 0)
        return self.c(d(torch.relu(self.b(d(torch.relu(self.a(x)), drop))), drop)).squeeze(1)


def teach(x, y, who, rounds=ROUNDS):
    """Several networks, each taught without some of the tractors: where they do not agree nothing is known."""
    out, y = [], torch.from_numpy(y)
    for n in range(NETS):
        torch.manual_seed(n)
        rows = torch.from_numpy(np.flatnonzero(who % 7 != n))
        net, r = Net(x.shape[1]), torch.Generator().manual_seed(n)
        best = torch.optim.AdamW(net.parameters(), 1e-3, weight_decay=0.03)
        steps = rounds * (len(rows) // 128)
        pace = torch.optim.lr_scheduler.OneCycleLR(best, 3e-3, total_steps=steps + 1)
        for _ in range(rounds):
            for some in rows[torch.randperm(len(rows), generator=r)][:len(rows) // 128 * 128].view(-1, 128):
                seen = x[some].clone()
                seen[:, :-len(SETS)] += 0.05 * torch.randn(128, x.shape[1] - len(SETS), generator=r)
                wrong = torch.nn.functional.smooth_l1_loss(net(seen, 0.1), y[some], beta=0.3)
                best.zero_grad()
                wrong.backward()
                best.step()
                pace.step()
        out.append(net)
    return out


def says(nets, x):
    with torch.no_grad():
        p = torch.stack([n(x) for n in nets])
    return p.mean(0).numpy(), p.std(0).numpy()


def main(folder, to=None):
    torch.set_num_threads(4)
    names, x, c, y, who = pairs(read(folder))
    print(len(x), "pairs of drives,", len(set(who)), "tractors")
    put = lambda x, c, mid, wide: torch.cat([even(x, mid, wide), torch.from_numpy(c)], 1)
    if to is None:
        told = []
        for part in range(3):
            back = who % 3 == part
            mid, wide = middle(x[~back])
            m, s = says(teach(put(x[~back], c[~back], mid, wide), y[~back], who[~back]), put(x[back], c[back], mid, wide))
            told += list(zip(m, s, y[back]))
        m, s, y_ = map(np.array, zip(*told))
        print(f"together with what came: {np.corrcoef(m, y_)[0, 1]:.2f}, off by {np.abs(m - y_).mean():.2f} (guessing: {np.abs(y_ - np.median(y_)).mean():.2f})")
        for need in (0.1, 0.2, 0.4):
            sure = m + s < -need
            print(f"{100 * sure.mean():.0f} % said to be {100 * (1 - np.exp(-need)):.0f} % better: {100 * (y_[sure] < 0).mean():.0f} % were better, in the middle by {100 * (1 - np.exp(np.median(y_[sure]))):.0f} %, {100 * (y_[sure] > 0.1).mean():.1f} % clearly worse")
        return
    mid, wide = middle(x)
    nets = teach(put(x, c, mid, wide), y, who)
    short = lambda a: [[float(f"{v:.4g}") for v in row] for row in a.tolist()] if a.dim() == 2 else [float(f"{v:.4g}") for v in a.tolist()]
    told = {"sums": names, "middle": short(torch.from_numpy(mid)), "wide": short(torch.from_numpy(wide)),
            "nets": [[short(p.data) for p in (n.a.weight, n.a.bias, n.b.weight, n.b.bias, n.c.weight, n.c.bias)] for n in nets]}
    pathlib.Path(to).write_text(json.dumps(told, separators=(",", ":")), encoding="utf-8")
    print(to, pathlib.Path(to).stat().st_size // 1000, "KB")


if __name__ == "__main__":
    main(sys.argv[1], None if "--look" in sys.argv else sys.argv[2] if len(sys.argv) > 2 else "knowledge/advise.json")
