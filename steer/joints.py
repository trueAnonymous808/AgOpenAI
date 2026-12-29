"""Proves the reckoning of the joints (service/aoa/joints.py) with the rig: the joints of neighbouring passes are measured on the simulated ground, as with a tape, then the same tractor drives
with what is proposed, and they are measured again.

  python steer/joints.py <rig> <work folder> [many] [first]

Every tractor has something set wrong that no screen shows: where the antenna stands, where the implement stands behind the tractor, the zero of the roll, the implement's width."""
import csv
import json
import math
import os
import pathlib
import random
import statistics
import subprocess
import sys

TOP = pathlib.Path(__file__).resolve().parent.parent
sys.path[:0] = [str(TOP / "service"), str(TOP / "steer")]
from aoa import joints  # noqa: E402
import make  # noqa: E402

BEHIND = 1.5                    # m, the implement behind the rear axle
PLACES = (0.42, 0.55, 0.68)     # of the field's length: a good way behind the beginning of each pass


def tractors(many, first):
    out = []
    for n in range(first, first + many):
        r = random.Random(610000 + n)
        c = make.tractor(r)
        if r.random() < 0.6:
            c = make.nearly(c, r)
        c["speedKmh"] = round(r.uniform(6, 12), 1)
        c["pass"]["length"], c["pass"]["width"] = 170, round(r.uniform(3, 9), 1)
        if c["pass"].get("turns") == "own":
            c["speedKmh"] = min(10, c["speedKmh"])
        c["seconds"] = round(5 * (170 / (c["speedKmh"] / 3.6) + 28))
        c["imu"]["rollZeroDeg"] = round(r.choice([0, r.uniform(-1.5, 1.5)]), 2)
        c["settings"]["vehicle.antennaOffset"] = round(r.choice([0, r.gauss(0, 0.05)]), 3)
        wrong = {"tool": round(r.choice([0, r.gauss(0, 6)]), 1), "wide": round(r.choice([0, r.gauss(0, 5)]), 1)}
        out.append(({"name": f"j{n}", "seed": 610000 + n, **c}, wrong))
    return out


def drive(rig, cases, folder, jobs=8):
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "cases.json").write_text(json.dumps(cases), encoding="utf-8")
    subprocess.run([str(pathlib.Path(rig).resolve()), str(folder / "cases.json"), str(folder / "out"), "--jobs", str(jobs)], stdout=subprocess.DEVNULL, env=os.environ | {"DOTNET_TieredCompilation": "0"})


def across(case, wrong, folder):
    """{pass: [(m along the field, cm that the implement's middle truly lies right of the first line, as the first pass is driven)]}"""
    passes, width = {}, case["pass"]["width"]
    for row in csv.DictReader((folder / "out" / (case["name"] + ".csv")).open(encoding="utf-8")):
        if row["engaged"] != "1":
            continue
        n, away = int(row["line"]) - 1, float(row["trueXte"])
        askew = math.radians(float(row["trueHeading"]) - 30 - 180 * (n % 2))
        right = 100 * (away - BEHIND * math.sin(askew)) + wrong["tool"]
        passes.setdefault(n, []).append((float(row["trueAlong"]), 100 * width * n + (right if n % 2 == 0 else -right)))
    return passes


def gaps(case, wrong, passes, middle, at):
    """The joint to the left and to the right of a pass, as one stands in it and looks the way it was driven; None where one of the three was not driven."""
    where = []
    for n in (middle - 1, middle, middle + 1):
        near = min(passes.get(n, []), key=lambda p: abs(p[0] - at), default=None)
        if near is None or abs(near[0] - at) > 1:
            return None
        where.append(near[1])
    width = 100 * case["pass"]["width"] - wrong["wide"]
    low, high = where[1] - where[0] - width, where[2] - where[1] - width
    return (low, high) if middle % 2 == 0 else (high, low)


def tape(case, wrong, folder, r, middle=2):
    """What somebody measures at three places: to the centimetre, and a little wrong. Then the same without a mistake, everywhere: the truth."""
    passes = across(case, wrong, folder)
    all_ = [gaps(case, wrong, passes, middle, f * case["pass"]["length"]) for f in PLACES]
    if None in all_:
        return None, None
    everywhere = [g for m in (1, 2, 3) for a in range(60, 121, 4) if (g := gaps(case, wrong, passes, m, a))]
    return [tuple(round(x + r.gauss(0, 1)) for x in g) for g in all_], everywhere


def main(rig, work, many=48, first=0):
    work, all_ = pathlib.Path(work), tractors(many, first)
    # What the page would hand over of the drive goes with it: what the screen shows to one side is the steering's, not the implement's.
    drive(rig, [c for c, _ in all_], work / "before")
    subprocess.run(["node", str(TOP / "steer" / "sums.cjs"), str(work / "before" / "out"), str(work / "sums.jsonl")], check=True)
    sums = {d["name"]: d["sums"] for d in map(json.loads, (work / "sums.jsonl").read_text(encoding="utf-8").splitlines())}
    out, again = {}, []
    for c, wrong in all_:
        r = random.Random(c["name"])
        read, truth = tape(c, wrong, work / "before", r)
        if not read:
            continue
        found = joints.reckon(read, sums.get(c["name"]))
        out[c["name"]] = {"name": c["name"], "wrong": wrong, "roll": c["imu"]["rollZeroDeg"], "antenna": c["settings"]["vehicle.antennaOffset"], "height": c["tractor"]["antennaHeight"], "read": read, "truth": truth, **found}
        if (found["beside"] or found["wide"]) and not found["apart"]:
            # as the driver would set it: the implement's offset at a touch, the overlap by hand before the next field; and the ground is another one
            again.append((c | {"seed": c["seed"] + 1, "settings": c["settings"] | {"tool.offset": found["beside"] / 100, "tool.overlap": found["wide"] / 100}}, wrong))
    drive(rig, [c for c, _ in again], work / "after")
    for c, wrong in again:
        truth = tape(c, wrong, work / "after", random.Random(1))[1]
        if truth:
            out[c["name"]]["after"] = truth
    (work / "read.json").write_text(json.dumps(list(out.values())), encoding="utf-8")
    tell(out.values(), len(all_))


def tell(all_, many):
    side, wide = lambda gaps_: abs(statistics.mean((a - b) / 2 for a, b in gaps_)), lambda gaps_: abs(statistics.mean((a + b) / 2 for a, b in gaps_))
    print(f"{len(all_)} of {many} tractors drove three passes side by side")
    for name, how, key in (("to the side", side, "beside"), ("too far apart", wide, "wide")):
        those = [d for d in all_ if d.get("after") and d[key]]
        before, after = [how(d["truth"]) for d in those], [how(d["after"]) for d in those]
        if those:
            print(f"{name}: {len(those)} proposals, {sum(a < b for a, b in zip(after, before))} made the joints more even; in the middle {statistics.median(before):.1f} -> {statistics.median(after):.1f} cm")
        for d, b, a in zip(those, before, after):
            if a >= b:
                print("   worse:", d["name"], f"{b:.1f} -> {a:.1f}", d["read"], d[key], "screen", round(d["screen"], 1))
        still = [how(d["truth"]) for d in all_ if not d[key] and not d["apart"]]
        print(f"   nothing said to {len(still)}: their joints are {statistics.median(still):.1f} cm out in the middle, {max(still):.1f} at most")
    print("places too different:", [d["name"] for d in all_ if d["apart"]])


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], *map(int, sys.argv[3:5]))
