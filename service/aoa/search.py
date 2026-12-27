"""Finds the ready entry that a question means, on the machine, without internet and without a model.

Words are cut into short pieces, so endings and small mistakes of typing or hearing do little harm, and pieces that stand in many
entries count little. Nothing here knows a language; only what a word is differs between scripts."""
import collections
import math
import re
import unicodedata

# Written without spaces between words: one and two signs are the pieces.
DENSE = re.compile(r"[\u3040-\u30ff\u3400-\u9fff]")
MOST = 400      # signs of a question that are looked at


def plain(text):
    """Small letters, and Latin, Greek and Cyrillic ones without accents. Vowel signs of other scripts stay: they carry the sound."""
    text = unicodedata.normalize("NFKD", text[:MOST].casefold())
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
            for i in range(max(1, len(w) - n + 1)):
                # The beginning of a word says most about it.
                out[w[i:i + n]] += 1.5 if i == 0 else 1
    return out


class Index:
    def __init__(self, asks):
        """asks: {id: [ways to ask]}"""
        rows = [(i, pieces(a)) for i, ways in asks.items() for a in ways]
        seen = collections.defaultdict(set)
        for i, p in rows:
            for k in p:
                seen[k].add(i)
        self.most = len(asks) + 1
        self.weight = {k: math.log(self.most / len(ids)) for k, ids in seen.items()}
        self.rows = [(i, *self._vector(p)) for i, p in rows]

    def _vector(self, p):
        # A piece that no entry has still counts in the length: a question about something else then fits nothing well.
        v = {k: math.sqrt(n) * self.weight.get(k, math.log(self.most)) for k, n in p.items()}
        return v, math.sqrt(sum(x * x for x in v.values())) or 1.0

    def find(self, text, most=3, least=0.08):
        """[(id, how well 0..1)], the best first; [] when nothing fits."""
        q, long = self._vector(pieces(text))
        ways = collections.defaultdict(list)
        for i, v, size in self.rows:
            a, b = (q, v) if len(q) < len(v) else (v, q)
            ways[i].append(sum(x * b[k] for k, x in a.items() if k in b) / long / size)
        # The best way of asking counts, the others help a little.
        good = {i: 0.8 * max(s) + 0.2 * sum(s) / len(s) for i, s in ways.items()}
        return [(i, round(s, 4)) for i, s in sorted(good.items(), key=lambda x: (-x[1], x[0])) if s >= least][:most]
