"""The exam: questions that no lesson holds.   python mind/exam.py old | <name of a taught network>

asked    the first answer is the right one (or one that the exam calls just as right)
unknown  nothing in the helper answers it: it says so
follow   a second question that leans on the first: another entry, more, or the same again
why      asks for the reason of a trouble (exam/why.json, written later: see WHY.md); why-not: so, too, but nothing answers it
wide     about the tractor, the field, the crops, sums, first aid, fitting (exam/wide.json, written later: see WIDE.md); wide-not, wide-then: nothing answers it; a second question
now      nothing answered it when the exam was written, but something does since then"""
import collections
import pathlib
import sys

from lessons import IDS, KNOW, LANGS, TOP, exam, lessons, moved, read, title

plain = lambda s: "".join(c for c in s.casefold() if c.isalnum())


def rows():
    """[(kind, language, what stood before, what is said, the right ones)], without what a lesson says word for word."""
    seen = collections.defaultdict(set)
    for _, say, _, lang in lessons():
        seen[lang].add(plain(say))
    out, why, wide = [], *(read(p) if (p := TOP / "mind" / "exam" / f"{name}.json").exists() else {} for name in ("why", "wide"))
    for lang in LANGS:
        d = exam(lang)
        out += [("asked", lang, "", a["say"], {i, *a["also"]}) for i, a in d["asked"].items()]
        not_ = lambda kind, all_: [(kind if i == "unknown" else "now", lang, "", s, {i}) for s in all_ if (i := moved(lang).get(s, "unknown")) != "?"]
        out += not_("unknown", d["unknown"])
        out += [("follow", lang, title(lang, f["after"]), f["say"], {f["want"]}) for f in d["follow"]]
        if d := why.get(lang):
            out += [("why", lang, "", a["say"], {i, *a["also"]}) for i, a in d["asked"].items()] + not_("why-not", d["unknown"])
        if d := wide.get(lang):
            out += [("wide", lang, "", a["say"], {i, *a["also"]}) for i, a in d["asked"].items()] + [("wide-not", lang, "", s, {"unknown", d["either"].get(s, "unknown")}) for s in d["unknown"]]
            out += [("wide-then", lang, title(lang, f["after"]), f["say"], {f["want"]}) for f in d["follow"]]
    return [r for r in out if plain(r[3]) not in seen[r[1]]], out


def show(all_, got):
    """got: for each row the ids in their order, the likeliest first."""
    by = collections.defaultdict(lambda: collections.defaultdict(list))
    three = collections.defaultdict(list)
    for (kind, lang, _, _, right), order in zip(all_, got):
        by[kind][lang].append(order[0] in right)
        three[kind].append(any(i in right for i in order[:3]))
    share = lambda v: 100 * sum(v) / len(v)
    for kind, langs in by.items():
        flat = [x for v in langs.values() for x in v]
        least = sorted((round(share(v)), lang) for lang, v in langs.items())
        print(f"{kind:8} {share(flat):.1f} % of {len(flat)}" + (f", one of three {share(three[kind]):.1f} %" if kind in ("asked", "why", "wide") else ""), "| least", least[:8], f"| under 90: {sum(n < 90 for n, _ in least)}")


if __name__ == "__main__":
    use, whole = rows()
    print(f"{len(whole)} in the exam, {len(whole) - len(use)} of them stand in the lessons too and are left out")
    if sys.argv[1] == "old":
        sys.path.insert(0, str(TOP / "service"))
        from aoa import search, texts
        index = {lang: search.Index({i: e["ask"] for i, e in texts.load(KNOW, lang).items()}) for lang in LANGS}
        use = [r for r in use if r[0] == "asked"]
        show(use, [[i for i, _ in index[lang].find(say)] or ["unknown"] for _, lang, _, say, _ in use])
    else:
        from lessons import CLASSES, leant
        from teach import numbers, taught
        m, tok, _ = taught(sys.argv[1])
        p = numbers(leant(m), tok, [(b, s) for _, _, b, s, _ in use])
        order = p.argsort(1, descending=True)[:, :4].tolist()
        show(use, [[CLASSES[n] for n in o] for o in order])
