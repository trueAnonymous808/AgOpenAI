"""How many questions found their entry, and how sure that is."""
import math


def share(hits, of):
    """(share, lowest, highest) at 95 %, after Wilson: right also for few questions and for all or none."""
    if not of:
        return 0.0, 0.0, 1.0
    z, p = 1.96, hits / of
    mid, half = p + z * z / 2 / of, z * math.sqrt(p * (1 - p) / of + z * z / 4 / of / of)
    return p, max(0.0, (mid - half) / (1 + z * z / of)), min(1.0, (mid + half) / (1 + z * z / of))


def table(rows, gate=0.85):
    """rows: {"lang", "noise", "id", "found": [ids]} -> {(lang, noise): {"of", "first", "three", "low", "high", "good"}}"""
    out = {}
    for r in rows:
        c = out.setdefault((r["lang"], r["noise"]), {"of": 0, "first": 0, "three": 0, "asked": set()})
        c["of"] += 1
        c["asked"].add(r["id"])
        c["first"] += r["found"][:1] == [r["id"]]
        c["three"] += r["id"] in r["found"][:3]
    for c in out.values():
        # The same question said in five ways is not five questions: the range is that of the questions.
        n = len(c.pop("asked"))
        p, c["low"], c["high"] = share(c["three"] / c["of"] * n, n)
        c["good"] = p >= gate
    return out
