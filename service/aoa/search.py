"""Finds the ready entry that a question means, on the machine, without internet and without a model.

Words are cut into short pieces, so endings and small mistakes of typing or hearing do little harm, and pieces that stand in many
entries count little. Nothing here knows a language; only what a word is differs between scripts."""
import array
import collections
import math
import re
import unicodedata

from .said import QUOTES

# Written without spaces between words: one and two signs are the pieces.
DENSE = re.compile(r"[\u3040-\u30ff\u3400-\u9fff]")
MOST = 400      # signs of a question that are looked at
# What is asked about this program counts a little more than all that there is to know of farming. Measured in 33 languages (trial/questions-all.json and -third.json, mind/exam/wide.json): the
# right subject is among the four that are offered in 90, 87 and 84 of 100; without this in 89, 86 and 85.
NEAR = 1.1


def plain(text):
    """Small letters, and Latin, Greek and Cyrillic ones without accents. Vowel signs of other scripts stay: they carry the sound."""
    text = unicodedata.normalize("NFKD", text[:MOST].casefold().translate(QUOTES))
    return unicodedata.normalize("NFC", re.sub("[\u0300-\u036f]", "", text)).replace("ı", "i").replace("ł", "l").replace("đ", "d").replace("ø", "o")


def words(text):
    # Marks (Mn, Mc) belong to the word: \w does not take them.
    out, word = [], ""
    for c in plain(text):
        if c.isalnum() or word and unicodedata.category(c) in ("Mn", "Mc"):
            word += c
        elif word:
            out.append(word)
            word = ""
    return out + [word] if word else out


def _cut(w):
    """The pieces of one word, and how much each counts."""
    if DENSE.search(w):
        return [(w[i:i + n], 1) for n in (1, 2) for i in range(len(w) - n + 1)]
    w = "^" + w + "$"
    # The beginning of a word says most about it.
    return [(w[i:i + n], 1.5 if i == 0 else 1) for n in (3, 4, 5) for i in range(len(w) - n + 1)]


def _count(cut):
    out = {}
    for all_ in cut:
        for k, n in all_:
            out[k] = out.get(k, 0) + n
    return out


def pieces(text):
    return _count(map(_cut, words(text)))


class Index:
    def __init__(self, asks, near=()):
        """asks: {id: [ways to ask]}; near: the ids that are asked for more often than the others"""
        self.near = set(near)
        self.rows = [i for i, ways in asks.items() for _ in ways]
        self.ways = collections.Counter(self.rows)
        self.most = len(asks) + 1
        # The same words stand in many ways of asking: each is cut once.
        cut, rows = {}, []
        for ways in asks.values():
            for a in ways:
                rows.append(all_ := words(a))
                for w in all_:
                    if w not in cut:
                        cut[w] = _cut(w)
        # For every piece: in how many entries it stands, in how many ways of asking, and the entry where it was seen last.
        seen = {}
        for i, all_ in zip(self.rows, rows):
            for k in {k for w in all_ for k, _ in cut[w]}:
                if (x := seen.get(k)) is None:
                    seen[k] = [1, 1, i]
                else:
                    if x[2] != i:
                        x[0], x[2] = x[0] + 1, i
                    x[1] += 1
        self.weight = {k: math.log(self.most / x[0]) for k, x in seen.items()}
        # For every piece the ways of asking that have it: only those are looked at. There are some 300,000, so they stand side by side as numbers, not as an object each:
        # those of a piece begin at starts[place] and end where the next one's begin.
        self.place, self.starts = {k: n for n, k in enumerate(seen)}, array.array("I", [0])
        for x in seen.values():
            self.starts.append(self.starts[-1] + x[1])
        free = self.starts[:]
        self.at, self.much = array.array("I", bytes(self.starts.itemsize * self.starts[-1])), array.array("d", bytes(8 * self.starts[-1]))
        for n, all_ in enumerate(rows):
            v, size = self._vector(_count(cut[w] for w in all_))
            for k, x in v.items():
                j = free[p := self.place[k]]
                self.at[j], self.much[j], free[p] = n, x / size, j + 1

    def _vector(self, p):
        # A piece that no entry has still counts in the length: a question about something else then fits nothing well.
        v = {k: math.sqrt(n) * self.weight.get(k, math.log(self.most)) for k, n in p.items()}
        return v, math.sqrt(sum(x * x for x in v.values())) or 1.0

    def find(self, text, most=4, least=0.08):
        """[(id, how well 0..1)], the best first; [] when nothing fits."""
        q, long = self._vector(pieces(text))
        fits = collections.defaultdict(float)
        for k, x in q.items():
            if (p := self.place.get(k)) is not None:
                a, b = self.starts[p:p + 2]
                for n, y in zip(self.at[a:b], self.much[a:b]):
                    fits[n] += x * y / long
        best, all_ = collections.defaultdict(float), collections.defaultdict(float)
        for n, s in fits.items():
            i = self.rows[n]
            best[i] = max(best[i], s)
            all_[i] += s
        # The best way of asking counts, the others help a little. What is asked word for word as it stands with an entry means that one.
        good = {i: 1.0 if s > 0.999 else min(0.99, (0.8 * s + 0.2 * all_[i] / self.ways[i]) * (NEAR if i in self.near else 1)) for i, s in best.items()}
        return [(i, round(s, 4)) for i, s in sorted(good.items(), key=lambda x: (-x[1], x[0])) if s >= least][:most]
