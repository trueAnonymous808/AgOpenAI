"""Teaches what is wrong with the steering, from the sums of the invented drives.

  trial/work/venv/Scripts/python steer/teach.py <folder with sums*.jsonl> [knowledge/steer.json]      writes what the service needs
  trial/work/venv/Scripts/python steer/teach.py <folder> --look                                        only tells how well it does with tractors that it was not taught with"""
import collections
import json
import pathlib
import sys

import numpy as np
import torch

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "service"))
from aoa.steer import CAUSES, more  # noqa: E402

WIDE, NETS, ROUNDS = 96, 4, 60


def harm(one, sound):
    """Whether the fault does anything that somebody could notice, compared with the same tractor without it."""
    a, b = one["sums"], sound["sums"]
    if one["offs"] or one["rms"] is None:
        return True
    worse = one["rms"] > sound["rms"] * 1.25 + 0.003 or abs(one["mean"] - sound["mean"]) > 0.025
    wheels = 10 ** a["behind"] > 1.3 * 10 ** b["behind"] + 0.02 or abs(a["learntOffset"] - b["learntOffset"]) > 1 or a["jump"] > b["jump"] + 0.3 or a["frozen"] > b["frozen"] + 0.3
    return worse or wheels or a["rtk"] < b["rtk"] - 0.2


def read(folder):
    """(names of the sums, sums, causes, which tractor)"""
    tractors = collections.defaultdict(dict)
    for path in sorted(pathlib.Path(folder).glob("sums*.jsonl")):
        for line in path.open(encoding="utf-8"):
            d = json.loads(line)
            t, k, cause = d["name"].split("-", 2)
            tractors[int(t[1:])][int(k)] = d | {"cause": cause, "sums": d["sums"] and more(d["sums"])}
    names, x, y, who, left = None, [], [], [], collections.Counter()
    for t, all_ in tractors.items():
        sound = all_.get(0)
        if not sound or not sound["sums"] or sound["offs"] or sound["rms"] is None or sound["rms"] > 0.09:
            left["the sound one is not sound"] += 1
            continue
        for d in all_.values():
            if not d["sums"]:
                left["too little seen"] += 1
            elif d["cause"] != "fine" and not harm(d, sound):
                left["does no harm: " + d["cause"]] += 1
            else:
                names = names or list(d["sums"])
                x.append([d["sums"].get(n, 0) for n in names])
                y.append(CAUSES.index(d["cause"]))
                who.append(t)
    return names, np.array(x, np.float32), np.array(y), np.array(who), left


class Net(torch.nn.Module):
    def __init__(self, many):
        super().__init__()
        self.a, self.b, self.c = torch.nn.Linear(many, WIDE), torch.nn.Linear(WIDE, WIDE // 2), torch.nn.Linear(WIDE // 2, len(CAUSES))

    def forward(self, x, drop=0.0):
        d = lambda v, p: torch.nn.functional.dropout(v, p, drop > 0)
        return self.c(d(torch.relu(self.b(d(torch.relu(self.a(d(x, drop / 2))), drop))), drop))


def middle(x):
    """What is taken off and what it is divided by, so that every sum counts alike; nothing goes further than 4 from the middle."""
    low, mid, high = np.percentile(x, [10, 50, 90], axis=0)
    return mid, np.maximum(high - low, np.maximum(x.std(0), 1e-3)) / 2


def even(x, mid, wide):
    return torch.from_numpy(np.clip((x - mid) / wide, -4, 4).astype(np.float32))


def teach(x, y, rounds=ROUNDS):
    """Several networks; what they say is averaged."""
    out, many = [], torch.bincount(torch.from_numpy(y), minlength=len(CAUSES)).float()
    weight = (many.sum() / many.clamp(min=1)) ** 0.5
    for n in range(NETS):
        torch.manual_seed(n)
        net, r = Net(x.shape[1]), torch.Generator().manual_seed(n)
        best = torch.optim.AdamW(net.parameters(), 2e-3, weight_decay=0.02)
        steps = rounds * (len(x) // 64)
        pace = torch.optim.lr_scheduler.OneCycleLR(best, 4e-3, total_steps=steps + 1)
        for _ in range(rounds):
            for some in torch.randperm(len(x), generator=r)[:len(x) // 64 * 64].view(-1, 64):
                seen = x[some] + 0.05 * torch.randn(64, x.shape[1], generator=r)
                wrong = torch.nn.functional.cross_entropy(net(seen, 0.25), torch.from_numpy(y)[some], weight / weight.mean(), label_smoothing=0.05)
                best.zero_grad()
                wrong.backward()
                best.step()
                pace.step()
        out.append(net)
    return out


def says(nets, x):
    with torch.no_grad():
        return sum(torch.softmax(n(x), 1) for n in nets) / len(nets)


def main(folder, to=None):
    torch.set_num_threads(4)
    names, x, y, who, left = read(folder)
    print(len(x), "drives,", len(set(who)), "tractors; left out:", dict(left.most_common()))
    if to is None:
        right, both, shown = [], np.zeros((len(CAUSES), len(CAUSES)), int), []
        for part in range(5):               # every fifth tractor at a time is kept back
            back = who % 5 == part
            mid, wide = middle(x[~back])
            p = says(teach(even(x[~back], mid, wide), y[~back]), even(x[back], mid, wide)).numpy()
            for a, b in zip(y[back], p):
                both[a, b.argmax()] += 1
                right.append(b.argmax() == a)
                shown.append((b.max(), b.argmax() == a))
        print(f"right {100 * np.mean(right):.1f} % of {len(right)}")
        for a, row in enumerate(both):
            if row.sum():
                print(f"{CAUSES[a]:14}{row.sum():5} {100 * row[a] / row.sum():4.0f} %  taken for", ", ".join(f"{CAUSES[b]} {row[b]}" for b in row.argsort()[::-1] if row[b] and b != a))
        shown = np.array(shown)
        for limit in (0.4, 0.5, 0.6, 0.8):
            sure = shown[:, 0] >= limit
            print(f"surer than {limit}: {100 * sure.mean():.0f} % of them, right {100 * shown[sure, 1].mean():.1f} %")
        return
    mid, wide = middle(x)
    nets = teach(even(x, mid, wide), y)
    short = lambda a: [[float(f"{v:.4g}") for v in row] for row in a.tolist()] if a.dim() == 2 else [float(f"{v:.4g}") for v in a.tolist()]
    told = {"causes": CAUSES, "sums": names, "middle": short(torch.from_numpy(mid)), "wide": short(torch.from_numpy(wide)),
            "nets": [[short(p.data) for p in (n.a.weight, n.a.bias, n.b.weight, n.b.bias, n.c.weight, n.c.bias)] for n in nets]}
    pathlib.Path(to).write_text(json.dumps(told, separators=(",", ":")), encoding="utf-8")
    print(to, pathlib.Path(to).stat().st_size // 1000, "KB")


if __name__ == "__main__":
    main(sys.argv[1], None if "--look" in sys.argv else sys.argv[2] if len(sys.argv) > 2 else "knowledge/steer.json")
