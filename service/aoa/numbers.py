"""Numbers and their units in what was said: "háromszázszor kétszáz méter" is 300 and 200 m. Digits in every language; number words in those that the machine hears by itself."""
import re

from .said import HALF, NUMBERS, fold

_u9 = {lang: [[w for w, n in all_.items() if n == one] for one in range(10)] for lang, all_ in NUMBERS.items()}
_hundreds = lambda lang, word: {o + gap + word: 100 * n for n in range(1, 10) for o in _u9[lang][n] for gap in ("", " ")} | {word: 100}
_listed = lambda *words: {fold(w): 100 * n for n, all_ in enumerate(words, 1) for w in all_.split("/")}
HUNDREDS = {"hu": _hundreds("hu", "szaz"), "en": _hundreds("en", "hundred") | {"a hundred": 100}, "de": _hundreds("de", "hundert"),
            "pl": _listed("sto/stu", "dwieście/dwustu", "trzysta/trzystu", "czterysta/czterystu", "pięćset/pięciuset", "sześćset/sześciuset", "siedemset/siedmiuset", "osiemset/ośmiuset", "dziewięćset/dziewięciuset"),
            "uk": _listed("сто/ста", "двісті/двохсот", "триста/трьохсот", "чотириста/чотирьохсот", "п'ятсот/пятсот", "шістсот", "сімсот", "вісімсот", "дев'ятсот/девятсот")}
THOUSAND = {"hu": "ezer", "en": "(?:a )?thousand", "de": "tausend", "pl": "tysi(?:ac(?:e|a)?|ecy)", "uk": "тисяч[аіу]?"}
AND = {"en": r"and\s+", "de": r"und\s*"}
POINT = {"hu": "egesz|vesszo", "en": "point", "de": "komma|punkt", "pl": "przecinek|i|kropka", "uk": "кома|цілих|ціла|крапка"}
POINT = {lang: fold(words) for lang, words in POINT.items()}
PARTS = {"hu": "tized|szazad", "uk": "десят\\w+|сот\\w+", "pl": "dziesiat\\w+|setn\\w+"}
TIMES = {"hu": "(?:sz[oe]r)?", "de": "(?:mal)?"}        # háromszázszor, fünfmal
ENDS = {"hu": "(?:[a-z]{0,3})?"}
DOT = {"en", "ja", "zh-Hans", "ta", "gu", "ur"}          # these write 1,200.5 and the others 1.200,5


def _any(words):
    return "(?:" + "|".join(sorted(map(re.escape, words), key=len, reverse=True)) + ")"


def _spoken(lang):
    small = {w: n for w, n in NUMBERS[lang].items() if n == int(n)}
    u, h, k = _any(small), _any(HUNDREDS[lang]), THOUSAND[lang]
    and_ = f"(?:{AND[lang]})?" if lang in AND else ""
    below = rf"(?:(?P<h{{0}}>{h})\s*{and_})?(?P<u{{0}}>{u})?"
    one = rf"(?:(?:{below.format('k')}\s*)?(?P<k>{k})\s*{and_})?{below.format('')}"
    return small, re.compile(rf"(?<!\w)(?=\w){one}{TIMES.get(lang, '')}(?P<end>{ENDS.get(lang, '')})(?!\w)"), {w: n for w, n in NUMBERS[lang].items() if n != int(n)}


SPOKEN = {lang: _spoken(lang) for lang in NUMBERS}
SUFFIX = {"hu": re.compile(r"(?:[a-z]?[ae]l|[oea]s|r[ae]|[oea]n|t|[oea]t|b[ae]n?|h[oe]z|n[ae]k|n|[ae]d|bol|rol|tol|)")}      # what a number may end with; anything else is another word: "egyik", "hatalmas"


def digits(text, lang):
    """The folded text with the spoken numbers in digits."""
    text = fold(text)
    # 1 200 and 1.200 are one number, 1,5 is one and a half
    text = re.sub(r"(?<![\d.,])(\d{1,3}) (\d{3})(?![\d])", r"\1\2", text)
    text = re.sub(r"(?<![\d.,])(\d{1,3})," r"(\d{3})(?![\d])" if lang in DOT else r"(?<![\d.,])(\d{1,3})\.(\d{3})(?![\d])", r"\1\2", text)
    text = re.sub(r"(\d),(\d)", r"\1.\2", text)
    text = re.sub(r"(\d)\s*[x×*]\s*(?=\d)", r"\1 x ", text)
    if lang not in SPOKEN:
        return text
    small, pattern, broken = SPOKEN[lang]
    for w, n in broken.items():
        text = re.sub(rf"(?<!\w){re.escape(w)}(?!\w)", str(n), text)

    def number(m):
        if not any(m[g] for g in ("k", "h", "u")) or lang in SUFFIX and not SUFFIX[lang].fullmatch(m["end"] or ""):
            return m[0]
        below = lambda g: HUNDREDS[lang].get(m["h" + g] or "", 0) + small.get(m["u" + g] or "", 0)
        return f"{(below('k') or 1) * 1000 * bool(m['k']) + below('')} "
    text = re.sub(r"\s+", " ", pattern.sub(number, text))
    text = re.sub(rf"(?<![\d.])(\d+) (?:{POINT[lang]}) (\d+)(?! ?\d)(?: (?:{PARTS.get(lang, '(?!)')}))?", r"\1.\2", text)
    return re.sub(rf"(?<![\d.])(\d+)(?:{HALF.get(lang, '(?!)')})(?!\w)", r"\1.5", text)


class Units:
    """words: {"m": ["méter", ...], ...}: what a unit is called; its sign ("m", "kg/ha") is known in every language."""

    def __init__(self, words, signs, lang=None):
        self.all = []
        for unit in signs:
            for w in {fold(unit), *map(fold, words.get(unit, ())), *(digits(w, lang).strip() for w in words.get(unit, ()) if " " in w)}:    # "auf einen Hektar" is read as "auf 1 hektar"
                whole = len(w) <= 3 or w == fold(unit)
                self.all.append((w, unit, re.compile(r"\s*-?" + re.escape(w).replace(r"\ ", r"\s+") + (r"(?![\w²/])" if whole and w.isascii() else ""))))
        self.all.sort(key=lambda x: -len(x[0]))

    def found(self, text, lang):
        """[(number, unit or None)] in the order in which they were said."""
        text, out, end = digits(text, lang), [], 0
        for m in re.finditer(r"(?<![\w.])(\d+(?:\.\d+)?)", text):
            if m.start() < end:                                       # the 1 of "auf 1 hektar"
                continue
            unit, end = next(((u, x.end()) for _, u, p in self.all if (x := p.match(text, m.end()))), (None, m.end()))
            out.append((float(m[1]), unit))
        return out
