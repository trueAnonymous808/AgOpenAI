"""Looks whether the lessons and the exam are whole, and that no sentence of the exam stands in the lessons.   python mind/check.py [exam folder]"""
import collections
import pathlib
import sys
import unicodedata

from lessons import IDS, KNOW, LANGS, TOP, read

WANTS = set(IDS) | {"more", "same"}
plain = lambda s: "".join(c for c in s.casefold() if c.isalnum() or unicodedata.category(c)[0] == "M")


def follows(all_, many):
    say = []
    if len(all_) != many:
        say.append(f"{len(all_)} that follow")
    say += [f"no such entry: {f}" for f in all_ if f["after"] not in IDS or f["want"] not in WANTS or not f["say"].strip()]
    return say


def lesson(lang):
    d, old, say = read(TOP / "mind" / "ways" / f"{lang}.json"), read(KNOW / "lang" / f"{lang}.json"), []
    if set(d["asked"]) != set(IDS):
        say.append(f"missing {sorted(set(IDS) - set(d['asked']))[:5]}, unknown {sorted(set(d['asked']) - set(IDS))[:5]}")
    seen = collections.defaultdict(set)
    for i, all_ in d["asked"].items():
        for a in all_:
            seen[plain(a)].add(i)
        fresh = {plain(a) for a in all_} - {plain(a) for a in old.get(i, {}).get("ask", [])}
        if len(fresh) < 12:
            say.append(f"{i}: only {len(fresh)} new")
    if twice := {k: v for k, v in seen.items() if len(v) > 1}:
        say.append(f"{len(twice)} sentences in two entries, such as {next(iter(twice.values()))}")
    return say + ([f"{len(d['unknown'])} unknown"] if len(set(map(plain, d["unknown"]))) != 60 else []) + follows(d["follow"], 60), set(seen) | set(map(plain, d["unknown"]))


def further(lang, taught):
    """mind/more: what lies close together, what nothing answers, what leans on the answer before (mind/MORE.md)."""
    d, say = read(TOP / "mind" / "more" / f"{lang}.json"), []
    if len(d["asked"]) != 28 or set(d["asked"]) - set(IDS):
        say.append(f"{len(d['asked'])} ids, unknown {sorted(set(d['asked']) - set(IDS))}")
    say += [f"{i}: {len(set(map(plain, all_)))} different" for i, all_ in d["asked"].items() if len(set(map(plain, all_))) < 8]
    new = [plain(a) for all_ in d["asked"].values() for a in all_]
    if old := [a for a in new if a in taught]:
        say.append(f"{len(old)} are there already")
    if (n := len(set(map(plain, d["unknown"])))) != 240:
        say.append(f"{n} different that nothing answers")
    if both := set(map(plain, d["unknown"])) & (taught | set(new)):
        say.append(f"{len(both)} that nothing answers and an entry does")
    many = collections.Counter(f["want"] for f in d["follow"])
    if many["more"] != 45 or many["same"] != 35 or len(many) < 40:
        say.append(f"{many['more']} more, {many['same']} the same, {len(many) - 2} other entries")
    return ["more: " + x for x in say + follows(d["follow"], 150)], set(new) | set(map(plain, d["unknown"]))


def reasons(lang, taught):
    """mind/why: sentences that ask why (mind/WHY.md)."""
    d, say = read(TOP / "mind" / "why" / f"{lang}.json"), []
    if len(d["asked"]) != 45 or set(d["asked"]) - set(IDS):
        say.append(f"{len(d['asked'])} ids, unknown {sorted(set(d['asked']) - set(IDS))}")
    say += [f"{i}: {len(all_)}" for i, all_ in d["asked"].items() if len(set(map(plain, all_))) != (6 if i in ("weaves", "slow-steer", "beside-line", "no-steer") else 3)]
    new = [plain(a) for all_ in d["asked"].values() for a in all_] + [plain(a) for a in d["unknown"]]
    if twice := [a for a, n in collections.Counter(new).items() if n > 1]:
        say.append(f"{len(twice)} twice, such as {twice[0]}")
    if old := [a for a in new if a in taught]:
        say.append(f"{len(old)} are there already")
    return ["why: " + x for x in say + ([f"{len(d['unknown'])} that nothing answers"] if len(d["unknown"]) != 20 else [])], set(new)


def main(folder):
    why = read(folder / "why.json") if (folder / "why.json").exists() else {}
    for lang in LANGS:
        say, taught = [], {plain(a) for e in read(KNOW / "lang" / f"{lang}.json").values() for a in e["ask"]}
        if (TOP / "mind" / "ways" / f"{lang}.json").exists():
            say, new = lesson(lang)
            taught |= new
        else:
            say.append("no lessons yet")
        if (TOP / "mind" / "more" / f"{lang}.json").exists():
            wrong, new = further(lang, taught)
            say += wrong
            taught |= new
        else:
            say.append("no further lessons yet")
        if (TOP / "mind" / "why" / f"{lang}.json").exists():
            wrong, new = reasons(lang, taught)
            say += wrong
            taught |= new
        else:
            say.append("no lessons that ask why yet")
        if d := why.get(lang):
            if len(d["asked"]) != 45 or len(d["unknown"]) != 10 or ({i for a in d["asked"].values() for i in a["also"]} | set(d["asked"])) - set(IDS):
                say.append("the exam that asks why is not whole")
            if same := [a["say"] for a in d["asked"].values() if plain(a["say"]) in taught]:
                say.append(f"{len(same)} of the exam that asks why stand in the lessons")
        if (folder / f"{lang}.json").exists():
            d = read(folder / f"{lang}.json")
            if set(d["asked"]) != set(IDS) or len(d["unknown"]) != 14:
                say.append("the exam is not whole")
            say += follows(d["follow"], 12) + [f"no such entry: {i}" for a in d["asked"].values() for i in a["also"] if i not in IDS]
            if same := [a["say"] for a in d["asked"].values() if plain(a["say"]) in taught]:
                say.append(f"{len(same)} of the exam stand in the lessons: {same[:3]}")
        else:
            say.append("no exam yet")
        print(lang, "; ".join(say) or "whole")


if __name__ == "__main__":
    main(pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else TOP / "mind" / "exam")
