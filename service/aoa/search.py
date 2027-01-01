"""Finds the ready entry that a question means, on the machine, without internet and without a model.

Words are cut into short pieces, so endings and small mistakes of typing or hearing do little harm, and pieces that stand in many
entries count little. Nothing here knows a language; only what a word is differs between scripts."""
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


def pieces(text):
    out = collections.Counter()
    for w in words(text):
        if DENSE.search(w):
            for n in (1, 2):
                for i in range(len(w) - n + 1):
                    out[w[i:i + n]] += 1
            continue
        w = "^" + w + "$"
        for n in (3, 4, 5):
            for i in range(len(w) - n + 1):
                # The beginning of a word says most about it.
                out[w[i:i + n]] += 1.5 if i == 0 else 1
    return out


class Index:
    def __init__(self, asks, near=()):
        """asks: {id: [ways to ask]}; near: the ids that are asked for more often than the others"""
        self.near = set(near)
        rows = [(i, pieces(a)) for i, ways in asks.items() for a in ways]
        seen = collections.defaultdict(set)
        for i, p in rows:
            for k in p:
                seen[k].add(i)
        self.most = len(asks) + 1
        self.weight = {k: math.log(self.most / len(ids)) for k, ids in seen.items()}
        self.rows = [i for i, _ in rows]
        self.ways = collections.Counter(self.rows)
        # For every piece the ways of asking that have it: only those are looked at.
        self.where = collections.defaultdict(list)
        for n, (_, p) in enumerate(rows):
            v, size = self._vector(p)
            for k, x in v.items():
                if x:
                    self.where[k].append((n, x / size))

    def _vector(self, p):
        # A piece that no entry has still counts in the length: a question about something else then fits nothing well.
        v = {k: math.sqrt(n) * self.weight.get(k, math.log(self.most)) for k, n in p.items()}
        return v, math.sqrt(sum(x * x for x in v.values())) or 1.0

    def find(self, text, most=4, least=0.08):
        """[(id, how well 0..1)], the best first; [] when nothing fits."""
        q, long = self._vector(pieces(text))
        fits = collections.defaultdict(float)
        for k, x in q.items():
            for n, y in self.where.get(k, ()):
                fits[n] += x * y / long
        best, all_ = collections.defaultdict(float), collections.defaultdict(float)
        for n, s in fits.items():
            i = self.rows[n]
            best[i] = max(best[i], s)
            all_[i] += s
        # The best way of asking counts, the others help a little. What is asked word for word as it stands with an entry means that one.
        good = {i: 1.0 if s > 0.999 else min(0.99, (0.8 * s + 0.2 * all_[i] / self.ways[i]) * (NEAR if i in self.near else 1)) for i, s in best.items()}
        return [(i, round(s, 4)) for i, s in sorted(good.items(), key=lambda x: (-x[1], x[0])) if s >= least][:most]
