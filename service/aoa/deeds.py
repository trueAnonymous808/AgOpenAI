"""What the driver wants done, not known: "switch the steering on", "five centimetres to the right". See docs/PLAN-DEEDS.md.

Something moves because of it, so nothing here guesses. A sentence is a deed when the whole of it is one of the ways to say it that stand in knowledge/deeds/<language>.json: every word counts, but
for those that say nothing ("please"). When it is that but for a small mistake of hearing, it is asked back. Everything else is a question like any other.

In those files [a|b] stands for a or b, [|a] for a or nothing, and {n} for a length: "five centimetres", "5 cm"."""
import itertools
import re

from . import said, search

# Letting go of the steering may never take a second try: near enough is enough.
OFF = {"steer-off"}
ALL = ("steer-on", "steer-off", "sections-on", "sections-off", "turns-on", "turns-off", "turn-left", "turn-right", "line-left", "line-right", "line-here", "line-next", "line-before",
       "contour-on", "contour-off", "headland-on", "headland-off", "flag", "night", "day")
MOST = 200              # cm: further than that nobody shifts a line by a word; it was heard wrong
WORDS = 14              # a longer sentence is no order
ASKED, SHORT, SLIP = 6, 6, 2     # one sign in so many may be wrong when it is asked back; a shorter one has to be right; so many when it is done at once
SMALL = 3               # a word of so few signs has to be right
DENSE = ("ja", "zh-Hans")                # written without spaces
LONG = "0n"              # stands for a length


def ways(text):
    """Every sentence that a line with [a|b] in it stands for."""
    parts = re.split(r"\[([^\]]*)\]", text)
    return [" ".join("".join(p).split()) for p in itertools.product(*(p.split("|") if i % 2 else [p] for i, p in enumerate(parts)))]


def off(a, b, most):
    """How many signs have to be changed to make a into b; most + 1 when it is more than that."""
    if a == b or abs(len(a) - len(b)) > most:
        return 0 if a == b else most + 1
    # What is the same at both ends needs no looking at: a thousand ways are compared for one sentence.
    from_, to = 0, 0
    shorter = min(len(a), len(b))
    while from_ < shorter and a[from_] == b[from_]:
        from_ += 1
    while to < shorter - from_ and a[-1 - to] == b[-1 - to]:
        to += 1
    a, b = a[from_:len(a) - to], b[from_:len(b) - to]
    if len(a) < 2 and len(b) < 2 or not a or not b:
        return min(most + 1, max(len(a), len(b)))
    if most < 2:
        return most + 1
    row = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        last, row[0] = row[0], i
        for j, y in enumerate(b, 1):
            last, row[j] = row[j], min(row[j] + 1, row[j - 1] + 1, last + (x != y))
        if min(row) > most:
            return most + 1
    return min(row[-1], most + 1)


class Deeds:
    def __init__(self, know, lang):
        self.dense = lang in DENSE
        self.drop = sorted({w for text in know.get("drop", []) for w in search.words(text)}, key=len, reverse=True)
        self.ways = {}
        for deed in ALL:
            for text in know.get("deeds", {}).get(deed, {}).get("say", []):
                for way in ways(text):
                    kept = self._kept(search.words(way.replace("{n}", f" {LONG} ")))
                    self.ways.setdefault("".join(kept), (deed, kept))
        self.answers = {w: yes for name, yes in (("yes", True), ("no", False)) for text in know.get(name, []) for w in ("".join(search.words(text)), "".join(self._kept(search.words(text)))) if w}
        joined = lambda w: " ".join(search.words(w))
        self.numbers = {joined(w): n for w, n in said.NUMBERS.get(lang, {}).items()}
        self.units = {joined(w): name for name in ("cm", "in") for w in know.get(name, [])}
        either = lambda all_: "|".join(sorted(map(re.escape, all_), key=len, reverse=True)) or "(?!)"
        begins, ends = ("", "") if self.dense else (r"(?<!\w)", r"(?!\w)")
        self.length = re.compile(rf"{begins}(?:(\d+(?:p\d+)?)|({either(self.numbers)}){said.END.get(lang, '')})(?:\s*({either(self.units)}){ends}|{ends})")

    def _kept(self, words):
        if not self.dense:
            return [w for w in words if w not in self.drop]
        key = "".join(words)
        for w in self.drop:
            key = key.replace(w, "")
        return [key]

    def answer(self, text):
        """True for a plain yes, False for a plain no, None for anything else."""
        words = search.words(text)
        whole = self.answers.get("".join(words), self.answers.get("".join(self._kept(words)) or None))
        if whole is None and words and len(each := {self.answers.get(w) for w in words}) == 1:
            whole = each.pop()
        return whole

    def _near(self, kept, long, most):
        """[(how many signs are wrong, deed), ...] of the ways that come so near, for each deed the nearest.
        Word by word, since one word more may be a "not"; in one piece only for words that were heard as one, or cut in two, and there one sign may be wrong."""
        said, near, seen = "".join(kept), {}, {}

        def word(a, b):
            if (a, b) not in seen:          # a thousand ways are made of a hundred words
                may = min(most, 1 + len(b) // 4)
                far = off(a, b, may)
                seen[a, b] = far if min(len(a), len(b)) > SMALL and far <= may else most + 1       # "on", "not", "left": right, or not at all
            return seen[a, b]

        for key, (deed, way) in self.ways.items():
            if (LONG in key) != long or abs(len(key) - len(said)) > most:
                continue
            if self.dense or len(kept) != len(way):
                may = most if self.dense else 1
                far = off(said, key, may)
            else:
                may, far = most, 0
                for a, b in zip(kept, way):
                    if a != b and (far := far + word(a, b)) > most:
                        break
            if far <= may:
                near[deed] = min(far, near.get(deed, far))
        return sorted((far, deed) for deed, far in near.items())

    def heard(self, text, inches=False):
        """{"id": deed, "cm": how far or None, "sure": do it, or ask first}; None when it is no deed."""
        words, found = search.words(re.sub(r"(?<=\d)[.,](?=\d)", "p", text)), []
        if not words or len(words) > WORDS or len(text) > search.MOST:
            return None

        def length(m):
            unit = self.units.get(m[3], "in" if inches else "cm")
            found.append((float(m[1].replace("p", ".")) if m[1] else self.numbers[m[2]]) * (2.54 if unit == "in" else 1))
            return f" {LONG} "

        # "One" is a number, and a small word like any other: "put a flag here".
        tried = [(self._kept(words), None)]
        with_length = self.length.sub(length, " ".join(words))
        if len(found) == 1 and 0 < found[0] <= MOST:
            tried.append((self._kept(with_length.split()), round(found[0], 2)))
        asks = any(c in text for c in "?\uff1f\u061f")
        for kept, cm in tried:
            if way := self.ways.get("".join(kept)):
                return {"id": way[0], "cm": cm, "sure": way[0] in OFF or not asks}
        kept, cm = tried[-1]
        size = len("".join(kept))
        if asks or size < SHORT or len(found) > 1:
            return None
        order = self._near(kept, cm is not None, size // ASKED)
        if not order or len(order) > 1 and order[1][0] == order[0][0]:
            return None             # as near to "on" as to "off"
        far, deed = order[0]
        return {"id": deed, "cm": cm, "sure": deed in OFF and far <= SLIP}
