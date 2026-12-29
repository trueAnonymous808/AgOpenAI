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
    """What the fault does, compared with the same tractor without it: 0 nothing that anybody could notice, 1 hardly anything, 2 clearly something. A sensor's zero that is one degree
    out is learnt by the program and does nothing on the line: it is no fault."""
    a, b = one["sums"], sound["sums"]
    if one["offs"] or one["rms"] is None:
        return 2
    behind = 10 ** a["behind"], 10 ** b["behind"]

    def more_than(times, cm, aside, wheels, zero, jump):
        return (one["rms"] > sound["rms"] * times + cm / 100 or abs(one["mean"] - sound["mean"]) > aside / 100 or behind[0] > 1.3 * behind[1] + wheels
                or abs(a["learntOffset"] - b["learntOffset"]) > zero or a["jump"] > b["jump"] + jump or a["frozen"] > b["frozen"] + 0.3 or a["rtk"] < b["rtk"] - 0.2)
    return 2 if more_than(1.4, 0.5, 2.5, 0.6, 2, 0.45) else 1 if more_than(1.2, 0.3, 1.5, 0.2, 1.5, 0.3) else 0


def hide(sums, tractor):
    """How the driver begins the passes says nothing of the tractor. And not every page tells which method steers: with every fifth tractor it is not known."""
    for n in list(sums or ()):
        if n.startswith(("begin", "own")):
            del sums[n]
        elif n.startswith("method") and tractor % 5 == 0:
            sums[n] = 0


def holds(d, best=None):
    """Whether somebody would call it sound: it stays on the line, and its wheels do not swing. Under the methods that plan ahead the angle asked for moves so much by itself that the wheels of
    every fourth sound tractor run more than 2 degrees behind it: there they may do so as far as those of the same tractor at its best."""
    if not d["sums"] or d["offs"] or d["rms"] is None or d["rms"] >= 0.055 or abs(d["mean"]) >= 0.02:
        return False
    behind = 10 ** d["sums"]["behind"]
    return behind < 2 or d is best or bool(best and best["sums"] and behind < 1.4 * 10 ** best["sums"]["behind"])


def read(folder):
    """(names of the sums, sums, causes, which tractor)"""
    tractors = collections.defaultdict(dict)
    for path in sorted(pathlib.Path(folder).glob("sums*.jsonl")):
        for line in path.open(encoding="utf-8"):
            d = json.loads(line)
            t, k, cause = d["name"].split("-", 2)
            hide(d["sums"], int(t[1:]))
            tractors[int(t[1:])][int(k)] = d | {"cause": cause, "sums": d["sums"] and more(d["sums"])}
    names, x, y, who, left = None, [], [], [], collections.Counter()
    for t, all_ in tractors.items():
        for k, d in all_.items():
            best, sound = all_.get(0), all_.get(1 if k > 4 else 0)         # steer/make.py: the same tractor as sound as can be, and without the fault
            cause = d["cause"]
            if not d["sums"]:
                left["too little seen: " + cause] += 1
                continue
            if cause in ("fine", "nearly"):
                if not holds(d, best):
                    left["not sound"] += 1
                    continue
                cause = "fine"
            elif not sound or not holds(sound, best):
                left["the sound one is not sound"] += 1
                continue
            elif (much := harm(d, sound)) < 2:
                if much or not holds(d, best):
                    left["hardly any harm: " + cause] += 1
                    continue
                cause = "fine"                          # what does nothing is no fault to anybody
            names = names or list(d["sums"])
            x.append([d["sums"].get(n, 0) for n in names])
            y.append(CAUSES.index(cause))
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
    # The screen shows the line held with a roll that is counted the wrong way round, and there is hardly another sign of it: made to count as much as the others, it was seen in every
    # fourth sound tractor on a slope. So it has to show itself clearly.
    weight[CAUSES.index("roll-inverted")] = weight[CAUSES.index("fine")]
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
