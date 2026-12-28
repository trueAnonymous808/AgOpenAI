"""Drives tractors of the adviser's lessons again, with the settings that it proposes for them: where it was too bold it learns so.

  python steer/again.py <rig> <folder with sets*.jsonl> <first chunk> <last chunk> [tractors in a chunk]     writes sets<n>again.jsonl beside each sets<n>.jsonl

A network that is asked for the best of a thousand settings finds those where it is mistaken. So it has to see what became of its own proposals, for tractors that it was not taught with."""
import json
import pathlib
import sys
import tempfile

import make
from exam import TOP, drive, steer


def chunk(rig, folder, n, many):
    adviser, cases = steer.Adviser(TOP / "knowledge" / "advise.json"), []
    with tempfile.TemporaryDirectory() as work:
        make.sets(many, n * many, f"{work}/sets.json")
        lessons = {c["name"]: c for c in json.loads(pathlib.Path(work, "sets.json").read_text(encoding="utf-8"))}
        for line in (folder / f"sets{n}.jsonl").open(encoding="utf-8"):
            d = json.loads(line)
            new, stays = adviser.propose(d["sums"]) if d["sums"] else ({}, 1)
            if new and stays < 0.9:
                tractor, k, _ = d["name"].split("-")
                c = lessons[d["name"]]
                cases.append(c | {"name": f"{tractor}-{int(k) + 10}-set", "settings": c["settings"] | {"autosteer." + steer.SETS[s][0]: b for s, (_, b) in new.items()}})
        told = drive(rig, cases, pathlib.Path(work, "drives"), jobs=int(sys.argv[6]) if len(sys.argv) > 6 else 5)
    (folder / f"sets{n}again.jsonl").write_text("".join(json.dumps(d) + "\n" for d in told.values()), encoding="utf-8")
    print(n, len(cases), "proposals driven", flush=True)


if __name__ == "__main__":
    rig, folder, first, last, *more = sys.argv[1:]
    for n in range(int(first), int(last) + 1):
        if not pathlib.Path(folder, f"sets{n}again.jsonl").exists():
            chunk(rig, pathlib.Path(folder), n, int(more[0]) if more else 50)
