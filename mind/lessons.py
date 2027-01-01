"""What the network is taught with, what it is chosen with, and its exam."""
import json
import pathlib
import random
import re
import unicodedata

TOP = pathlib.Path(__file__).resolve().parent.parent
KNOW = TOP / "knowledge"
MADE = TOP / "trial" / "work" / "wide" / "lessons"          # the ways of mind/wide/en.json and hu.json, put into the other languages by a translator (WIDE.md); not in the repository
read = lambda p: json.loads(pathlib.Path(p).read_text(encoding="utf-8"))
IDS = [e["id"] for e in read(KNOW / "entries.json")]
# What a sentence can mean: one of the entries, nothing that the helper knows, "that did not help", "say that again".
CLASSES = IDS + ["unknown", "more", "same"]
AT = {c: n for n, c in enumerate(CLASSES)}
LEAN = 0.25         # so much more readily than it was taught it says that it does not know: chosen with the lessons that were kept back
LANGS = sorted(p.stem for p in (KNOW / "lang").glob("*.json"))


def title(lang, id_, kept={}):
    if lang not in kept:
        kept[lang] = {i: e["ask"][0] for i, e in read(KNOW / "lang" / f"{lang}.json").items()}
    return kept[lang][id_]


def moved(lang, kept={}):
    """The old sentences "that nothing answers" which have an answer since the knowledge grew: {sentence: id, or "?" where one could think either}."""
    if lang not in kept:
        kept[lang] = read(p).get("moved", {}) if (p := TOP / "mind" / "wide" / f"{lang}.json").exists() else {}
    return kept[lang]


def lessons(langs=LANGS, most=99, kept=False):
    """[(what stood before or None, what is said, class, language)]. kept: instead of these the few that are never taught, to choose limits with: every tenth
    that nothing answers, every tenth that leans on what was before, and one free question for every tenth entry."""
    out, use = [], (lambda all_, n=0: all_[n::10] if kept else [a for k, a in enumerate(all_) if k % 10 != n])
    for lang in langs:
        for i, e in read(KNOW / "lang" / f"{lang}.json").items():
            out += [] if kept else [(None, a, AT[i], lang) for a in e["ask"]]
        for folder, one in ((TOP / "mind" / "ways", 5), (TOP / "mind" / "more", 5), (TOP / "mind" / "why", 2), (TOP / "mind" / "wide", 5), (MADE, 5)):          # one: which of the sentences is kept back
            if not (path := folder / f"{lang}.json").exists():
                continue
            more = read(path)
            for k, (i, all_) in enumerate(more["asked"].items()):
                out += [(None, a, AT[i], lang) for n, a in enumerate(all_[:most]) if (n == one and k % 10 == ord(lang[0]) % 10) == kept]
            out += [(None, a, AT[now], lang) for a in use(more["unknown"]) if (now := moved(lang).get(a, "unknown")) != "?"]
            out += [(title(lang, f["after"]), f["say"], AT[f["want"]], lang) for f in use(more.get("follow", []), 3)]
    return out


def older():
    """The questions that things are chosen with: [(before, say, class, language)]"""
    return [(None, q, AT[i], lang) for name in ("questions-all", "questions-third") for lang, all_ in read(TOP / "trial" / f"{name}.json").items() for i, q in all_.items()]


def exam(lang):
    return read(TOP / "mind" / "exam" / f"{lang}.json")


def leant(net):
    net.last.bias.data[AT["unknown"]] += LEAN
    return net


BARE = re.compile("[\u0300-\u036f]")


def other(text, r):
    """The same sentence as somebody else types it, or as a recogniser writes it down."""
    if r.random() < 0.25:
        text = text.lower()
    if r.random() < 0.15:
        text = unicodedata.normalize("NFC", BARE.sub("", unicodedata.normalize("NFD", text)))
    if r.random() < 0.3:
        text = re.sub(r"[.,!?;:¿¡„”“\"]", "", text)
    if r.random() < 0.25 and len(text) > 8:
        for _ in range(r.randint(1, 1 + len(text) // 25)):
            n, how = r.randrange(1, len(text) - 1), r.random()
            text = text[:n] + (text[n + 1:] if how < 0.4 else text[n + 1] + text[n] + text[n + 2:] if how < 0.7 else text[n] + text[n:])
    return text


class Mix:
    """Sentences without end that nobody wrote: pieces of two lessons of a language put together, words left out or taken from elsewhere, and what the answers say. Only a
    network that knows already can tell what they mean, and a smaller one learns from it."""
    def __init__(self, rows, seed=2):
        self.r, self.by = random.Random(seed), {}
        for _, say, _, lang in rows:
            self.by.setdefault(lang, []).append(say)
        for lang, all_ in self.by.items():
            told = [t for e in read(KNOW / "lang" / f"{lang}.json").values() for t in re.split(r"(?<=[.!?。！？۔।]) *", e["answer"]) if "{" not in t and 8 < len(t) < 160]
            all_ += told * max(1, len(all_) // 8 // max(1, len(told)))
        self.langs = sorted(self.by)

    def one(self):
        lang, r = self.r.choice(self.langs), self.r
        cut = (lambda s: list(s)) if lang in ("ja", "zh-Hans") else str.split
        a, b, how = cut(r.choice(self.by[lang])), cut(r.choice(self.by[lang])), r.random()
        if how < 0.45:
            a = a[:r.randint(1, len(a))] + b[r.randrange(len(b)):]
        elif how < 0.65:
            a = [w for w in a if r.random() > 0.25] or a
        elif how < 0.9:
            for _ in range(r.randint(1, 1 + len(a) // 4)):
                a[r.randrange(len(a))] = r.choice(b)
        return title(lang, r.choice(IDS)) if r.random() < 0.3 else "", other(("" if cut is not str.split else " ").join(a), r)


class Draw:
    """Lessons in a new order each time round; now and then something was asked before that has nothing to do with it."""
    def __init__(self, rows, seed=1):
        self.rows, self.r = rows, random.Random(seed)

    def round(self, size):
        rows = self.rows[:]
        self.r.shuffle(rows)
        for n in range(0, len(rows) - size + 1, size):
            some = rows[n:n + size]
            before = [b if b else title(lang, self.r.choice(IDS)) if self.r.random() < 0.25 else "" for b, _, _, lang in some]
            yield before, [other(s, self.r) for _, s, _, _ in some], [c for _, _, c, _ in some]
