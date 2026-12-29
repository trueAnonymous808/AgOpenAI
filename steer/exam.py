"""Counts the exam of the fault finder, and proves the adviser's settings on tractors that nobody was taught with.

  python steer/exam.py faults <rig> <work folder> [exam3] [method]     steer/exam3.json, or an earlier one: is the likeliest cause the right one? With a number the program steers by
                                                               that method (6 is Automatic), and the tractors are handed over as real drivers do it, or turn by themselves
  python steer/exam.py settings <rig> <work folder> [many] [first]   drives with what somebody had set, then the same tractor with what is proposed
  python steer/exam.py sample <rig> <work folder>              writes tests/drive.json: two minutes of a tractor whose gain is far too high, for the tests and the demo

It is counted with what the terminal runs: ui/drive.js and service/aoa/steer.py."""
import csv
import json
import pathlib
import random
import statistics
import subprocess
import sys
import time

TOP = pathlib.Path(__file__).resolve().parent.parent
sys.path[:0] = [str(TOP / "service"), str(TOP / "steer")]
from aoa import steer  # noqa: E402
import make  # noqa: E402


def drive(rig, cases, folder, jobs=8, clear=True):
    """{name: what the rig and ui/drive.js tell}"""
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "cases.json").write_text(json.dumps(cases), encoding="utf-8")
    subprocess.run([str(pathlib.Path(rig).resolve()), str(folder / "cases.json"), str(folder / "out"), "--jobs", str(jobs)], check=True, stdout=subprocess.DEVNULL)
    (folder / "sums.jsonl").unlink(missing_ok=True)
    subprocess.run(["node", str(TOP / "steer" / "sums.cjs"), str(folder / "out"), str(folder / "sums.jsonl"), *["--clear"] * clear], check=True)
    return {d["name"]: d for d in map(json.loads, (folder / "sums.jsonl").read_text(encoding="utf-8").splitlines())}


def faults(rig, work, which="exam3", method=None):
    judge, answers = steer.Judge(TOP / "knowledge" / "steer.json"), json.loads((TOP / "steer" / f"{which}-answers.json").read_text(encoding="utf-8"))
    cases = json.loads((TOP / "steer" / f"{which}.json").read_text(encoding="utf-8"))
    if method is not None:
        for c in cases:
            c.setdefault("settings", {})["autosteer.steerMethod"] = int(method)
            make.driven(c, random.Random(c["name"]))
        if int(method):         # the look-ahead does nothing under the other methods: such a tractor is a sound one
            answers = {n: a | {"also": [*a.get("also", []), "fine"]} if a["cause"] in ("look-short", "look-long") else a for n, a in answers.items()}
    told = drive(rig, cases, work)
    right, second, sound, took, sure = 0, 0, [0, 0], [], [0, 0]
    for name, a in answers.items():
        start = time.perf_counter()
        said = judge.causes(told[name]["sums"]) if told[name]["sums"] else [("nothing seen", 1.0)]
        took.append(time.perf_counter() - start)
        good = {a["cause"], *a.get("also", [])}
        right += said[0][0] in good
        second += bool(good & {c for c, _ in said[:2]})
        if a["cause"] == "fine":
            sound = [sound[0] + (said[0][0] == "fine"), sound[1] + 1]
        if said[0][1] >= steer.SURE:
            sure = [sure[0] + (said[0][0] in good), sure[1] + 1]
        if said[0][0] not in good:
            print(name, a["cause"], "->", ", ".join(f"{c} {100 * p:.0f} %" for c, p in said[:3]))
    broken = len(answers) - sound[1]
    print(f"right {right} of {len(answers)}: faults {right - sound[0]} of {broken}, sound tractors {sound[0]} of {sound[1]}; among the first two {second}; where it was sure {sure[0]} of {sure[1]}; {1000 * max(took):.0f} ms at most")


def settings(rig, work, many=150, first=900000):
    judge, adviser, cases = steer.Judge(TOP / "knowledge" / "steer.json"), steer.Adviser(TOP / "knowledge" / "advise.json"), []
    for n in range(int(first), int(first) + int(many)):
        r = random.Random(n)
        c = make.tractor(r)
        c["ground"]["rough"], c["seconds"] = min(c["ground"]["rough"], 0.5), round(r.uniform(150, 260))
        c["settings"].setdefault("autosteer.integralGain", 0)
        cases.append({"name": f"p{n}-0-set", "seed": n, **(c | {"settings": make.settings(c, r)})})
    before, again, took = drive(rig, cases, work / "before"), [], []
    for c in cases:
        d = before[c["name"]]
        if not d["sums"]:
            continue
        start = time.perf_counter()
        cause = judge.causes(d["sums"])[0][0]       # as in service/aoa/helper.py: what is broken is mended first
        new, stays = adviser.propose(d["sums"], cause) if cause in steer.SETTING else ({}, 1.0)
        took.append(time.perf_counter() - start)
        if new and 1 - stays >= steer.WORTH and (d["rms"] is None or 100 * d["rms"] >= steer.LEAST):
            again.append((c | {"settings": c["settings"] | {"autosteer." + steer.SETS[k][0]: b for k, (_, b) in new.items()}}, stays, new))
    after = drive(rig, [c for c, *_ in again], work / "after")
    # A drive in which AutoSteer let go before anything could be measured counts as 40 cm.
    off = lambda d: 0.4 if d["rms"] is None else d["rms"]
    ratio, a, b, worse = [], [], [], []
    for c, stays, new in again:
        x, y = before[c["name"]], after[c["name"]]
        a.append(100 * off(x)), b.append(100 * off(y)), ratio.append(off(y) / off(x))
        if ratio[-1] > 1.1:
            worse.append((c["name"], f"{a[-1]:.1f} -> {b[-1]:.1f} cm", {k: f"{p:g} -> {q:g}" for k, (p, q) in new.items()}))
    print(f"{len(cases)} tractors, {len(again)} got other settings proposed; {1000 * max(took):.0f} ms at most")
    print(f"nearer to the line: {sum(x < 1 for x in ratio)} of {len(ratio)}; clearly worse (over 10 %): {len(worse)}; in the middle {statistics.median(a):.1f} cm before, {statistics.median(b):.1f} cm after; "
          f"all together {statistics.fmean(a):.1f} before, {statistics.fmean(b):.1f} after; went off by itself: {sum(before[c['name']]['offs'] for c, *_ in again)} times before, {sum(after[c['name']]['offs'] for c, *_ in again)} after")
    for w in worse[:12]:
        print("  worse:", *w)


def sample(rig, work):
    judge, adviser = steer.Judge(TOP / "knowledge" / "steer.json"), steer.Adviser(TOP / "knowledge" / "advise.json")
    cases, best = [], (0, None)
    for n in range(950000, 950080):
        r = random.Random(n)
        cases.append(make.broken(make.tractor(r), "gain-high", r) | {"name": f"x{n}", "seed": n, "seconds": 120})
    told = drive(rig, cases, work, clear=False)
    for c in cases:
        d = told[c["name"]]
        if not d["sums"] or d["offs"] or d["sums"]["seconds"] < 65:       # it is to be one that could be driven all the time
            continue
        (first, share), (new, stays) = judge.causes(d["sums"])[0], adviser.propose(d["sums"], "gain-high")
        print(c["name"], first, f"{share:.2f}", new, f"{stays:.2f}", d["rms"])
        if first == "gain-high" and share > 0.8 and new and d["rms"] * (1 - stays) > best[0]:
            best = d["rms"] * (1 - stays), c
    c = best[1]
    names = {"xte": 4, "asked": 2, "actual": 2, "pwm": 0, "roll": 1, "imu": 2, "gps": 2, "speed": 1, "fix": 0, "engaged": 0, "line": 0}
    of = {"imu": "imuHeading", "gps": "gpsHeading"}
    rows = list(csv.DictReader((work / "out" / (c["name"] + ".csv")).open(encoding="utf-8")))
    short = lambda v, places: None if v == "" else round(float(v), places) if places else round(float(v))
    end = json.loads((work / "out" / (c["name"] + ".json")).read_text(encoding="utf-8"))["settingsAtEnd"]["autoSteer"]
    told = {"what": "Made by steer/exam.py sample: an invented tractor on an invented field, ten looks a second", "set": {steer.SETS[k][0]: end[steer.SETS[k][0]] for k in steer.SETS},
            "learnt": {"wheelbase": c["tractor"]["wheelbase"], "offset": end["learntOffset"], "dead": end["learntDeadTime"], "rate": end["learntTurnRate"], "centre": end["learntCentreCm"],
                       "method": c["settings"].get("autosteer.steerMethod", 0)},
            "names": list(names), "samples": [[short(row[of.get(k, k)], places) for k, places in names.items()] for row in rows]}
    (TOP / "tests" / "drive.json").write_text(json.dumps(told, separators=(",", ":")), encoding="utf-8")
    print("tests/drive.json", (TOP / "tests" / "drive.json").stat().st_size // 1000, "KB")


if __name__ == "__main__":
    what, rig, work, *more = sys.argv[1:]
    {"faults": faults, "settings": settings, "sample": sample}[what](rig, pathlib.Path(work), *more)
