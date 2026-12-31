"""Numbers and their units in what was said: "háromszázszor kétszáz méter" is 300 and 200 m. Digits in every language; number words in those that the machine hears by itself."""
import re

from .said import HALF, NUMBERS, fold

_small = {lang: [[w for w, n in all_.items() if n == one] for one in range(20)] for lang, all_ in NUMBERS.items()}
# "Fifteen hundred", "tizenötszáz" and "fünfzehnhundert" are as usual as "one thousand five hundred".
_hundreds = lambda lang, word: {o + gap + word: 100 * n for n in range(1, 20) if n != 10 for o in _small[lang][n] for gap in ("", " ")} | {word: 100}
_listed = lambda *words: {fold(w): 100 * n for n, all_ in enumerate(words, 1) for w in all_.split("/")}
HUNDREDS = {"hu": _hundreds("hu", "szaz"), "en": _hundreds("en", "hundred") | {"a hundred": 100}, "de": _hundreds("de", "hundert"),
            "pl": _listed("sto/stu", "dwieście/dwustu", "trzysta/trzystu", "czterysta/czterystu", "pięćset/pięciuset", "sześćset/sześciuset", "siedemset/siedmiuset", "osiemset/ośmiuset", "dziewięćset/dziewięciuset"),
            "uk": _listed("сто/ста", "двісті/двохсот", "триста/трьохсот", "чотириста/чотирьохсот", "п'ятсот/пятсот", "шістсот", "сімсот", "вісімсот", "дев'ятсот/девятсот")}
THOUSAND = {"hu": "ezer", "en": "(?:a )?thousand", "de": "tausend", "pl": "tysi(?:ac(?:e|a)?|ecy)", "uk": "тисяч[аіу]?"}
AND = {"en": r"and\s+", "de": r"und\s*"}
POINT = {"hu": "egesz|vesszo", "en": "point", "de": "komma|punkt", "pl": "przecinek|i|kropka", "uk": "кома|цілих|ціла|крапка"}
POINT = {lang: fold(words) for lang, words in POINT.items()}
PARTS = {"hu": ("tized", "szazad", "ezred"), "uk": ("десят\\w+", "сот\\w+", "тисячн\\w+"), "pl": ("dziesiat\\w+", "setn\\w+", "tysieczn\\w+")}         # "egy egész öt század" is 1.05
# "70 thousand", "3.5 million": digits with a word behind them, in every language.
MANY = {"bg": {"хиляд[аи]|хил": 1e3, "милион\\w*|млн": 1e6}, "cs": {"tisic\\w*|tis": 1e3, "milion\\w*|mil": 1e6}, "da": {"tusind\\w*": 1e3, "million\\w*|mio": 1e6}, "de": {"tausend": 1e3, "million(?:en)?|mio": 1e6}, "en": {"thousand": 1e3, "lakh": 1e5, "million": 1e6},
        "es": {"mil": 1e3, "millon(?:es)?(?: de)?": 1e6}, "et": {"tuhat|tuhande\\w*": 1e3, "miljon\\w*": 1e6}, "fi": {"tuhat\\w*|tuhan\\w*": 1e3, "miljoon\\w*": 1e6}, "fr": {"mille": 1e3, "millions?(?: de)?": 1e6}, "gu": {"હજાર": 1e3, "લાખ": 1e5}, "hr": {"tisuc\\w*|hiljad\\w*": 1e3, "milijun\\w*|milion\\w*": 1e6},
        "hu": {"ezer": 1e3, "millio": 1e6}, "it": {"mila|mille": 1e3, "milion[ei](?: di)?": 1e6}, "ja": {"千": 1e3, "万": 1e4}, "lt": {"tukst\\w*": 1e3, "milijon\\w*": 1e6}, "lv": {"tukst\\w*": 1e3, "miljon\\w*": 1e6}, "nl": {"duizend": 1e3, "miljoen": 1e6}, "no": {"tusen": 1e3, "million\\w*": 1e6},
        "pl": {"tys\\w*": 1e3, "milion\\w*|mln": 1e6}, "pt": {"mil": 1e3, "milh(?:ao|oes)(?: de)?": 1e6}, "pt-BR": {"mil": 1e3, "milh(?:ao|oes)(?: de)?": 1e6}, "ro": {"mii|mie": 1e3, "milio\\w*": 1e6}, "ru": {"тысяч\\w*|тыс": 1e3, "миллион\\w*|млн": 1e6}, "sk": {"tisic\\w*|tis": 1e3, "milion\\w*|mil": 1e6},
        "sl": {"tisoc\\w*": 1e3, "milijon\\w*": 1e6}, "sr": {"hiljad\\w*": 1e3, "milion\\w*": 1e6}, "sv": {"tusen": 1e3, "miljon\\w*": 1e6}, "ta": {"ஆயிரம்": 1e3, "லட்சம்|இலட்சம்": 1e5}, "tr": {"bin": 1e3, "milyon": 1e6}, "uk": {"тисяч\\w*|тис": 1e3, "мільион\\w*|млн": 1e6}, "ur": {"ہزار": 1e3, "لاکھ": 1e5},
        "vi": {"nghin|ngan": 1e3, "trieu": 1e6}, "zh-Hans": {"千(?![克米瓦])": 1e3, "万": 1e4}}
MANY = {lang: {fold(words): n for words, n in all_.items()} for lang, all_ in MANY.items()}
# A part of one, only with a measure right behind it: "half a hectare".
PIECES = {"hu": {"haromnegyed": 0.75, "negyed": 0.25, "fel": 0.5}, "en": {r"(?:three|3)[ -]quarters(?: of)?(?: an?)?": 0.75, r"(?:a )?quarter(?: of)?(?: an?)?": 0.25, r"half(?: of)?(?: an?)?": 0.5}, "de": {r"(?:drei|3 ?)viertel": 0.75, "viertel": 0.25, r"halb(?:e[nmrs]?)?": 0.5},
          "pl": {"(?:trzy|3) czwarte": 0.75, "cwierc": 0.25, "pol": 0.5}, "uk": {"(?:три|3) чверті": 0.75, "чверть": 0.25, "пів|половин\\w*": 0.5}, "bg": {"половин": 0.5}, "cs": {"pul": 0.5}, "da": {"(?:en |et )?halvt?": 0.5}, "es": {"medi[oa]": 0.5}, "et": {"pool": 0.5}, "fi": {"puoli": 0.5}, "fr": {"(?:une? )?demie?": 0.5},
          "hr": {"pola?": 0.5}, "it": {"mezz[oa]": 0.5}, "ja": {"半": 0.5}, "lt": {"puse|pus": 0.5}, "lv": {"pus\\w*": 0.5}, "nl": {"(?:een )?hal(?:f|ve)": 0.5}, "no": {"(?:en |et )?halvt?": 0.5}, "pt": {"mei[oa]": 0.5}, "pt-BR": {"mei[oa]": 0.5}, "ro": {"jumatate(?: de)?": 0.5}, "ru": {"пол|половин\\w*": 0.5}, "sk": {"pol": 0.5},
          "sl": {"pol": 0.5}, "sr": {"pola?": 0.5}, "sv": {"(?:en |ett )?halvt?": 0.5}, "tr": {"yarim": 0.5}, "vi": {"nua": 0.5}, "zh-Hans": {"半": 0.5}}
PIECES = {lang: {fold(words): n for words, n in all_.items()} for lang, all_ in PIECES.items()}
MINUS = fold("minusz|miinus|minus|минус|мінус|menos|meno|moins|eksi|âm|零下|负|マイナス|氷点下|માઈનસ|மைனஸ்|منفی|مائنس")
SIGNS = "\u0e00-\u0eff\u3040-\u30ff\u4e00-\u9fff"           # writings that put no space between two words
START = rf"(?:(?<![\w.])|(?<=[{SIGNS}]))"
# Two measures one behind the other that are one: "1 minute 12 seconds", "2 m 50 cm".
JOINED = {("h", "min"): 1 / 60, ("min", "s"): 1 / 60, ("m", "cm"): 0.01, ("ft", "in"): 1 / 12, ("t", "kg"): 0.001}
TIMES = {"hu": "(?:sz[oe]r)?", "de": "(?:mal)?"}        # háromszázszor, fünfmal
ENDS = {"hu": "(?:[a-z]{0,3})?"}
DOT = {"en", "ja", "zh-Hans", "ta", "gu", "ur"}          # these write 1,200.5 and the others 1.200,5
DENSE = {"ja", "zh-Hans"}                 # no space between two words
ENDS_WORD = r"(?!\w)"
WORD = re.compile(r"(?:[^\W\d_]|[\u0900-\u0dff])+")           # in Indian writings the sign of a vowel is no letter to \w


def _any(words):
    return "(?:" + "|".join(sorted(map(re.escape, words), key=len, reverse=True)) + ")"


def _spoken(lang):
    small = {w: n for w, n in NUMBERS[lang].items() if n == int(n)}
    u, h, k = _any(small), _any(HUNDREDS[lang]), THOUSAND[lang]
    and_ = f"(?:{AND[lang]})?" if lang in AND else ""
    below = rf"(?:(?P<h{{0}}>{h})(?:\s*{and_}(?={u})|))?(?P<u{{0}}>{u})?"         # a space belongs to the number only when it goes on behind it
    one = rf"(?:(?:{below.format('k')}\s*)?(?P<k>{k})(?:\s*{and_}(?={h}|{u})|))?{below.format('')}"
    return small, re.compile(rf"(?<!\w)(?=\w){one}{TIMES.get(lang, '')}(?P<end>{ENDS.get(lang, '')})(?!\w)"), {w: n for w, n in NUMBERS[lang].items() if n != int(n)}


SPOKEN = {lang: _spoken(lang) for lang in NUMBERS}
SUFFIX = {"hu": re.compile(r"(?:[a-z]?[ae]l|[oea]s|r[ae]|[oea]n|t|[oea]t|b[ae]n?|h[oe]z|n[ae]k|n|bol|rol|tol|)")}      # what a number may end with; anything else is another word: "egyik", "hatalmas", "negyed"


def digits(text, lang):
    """The folded text with the spoken numbers in digits."""
    text = re.sub("[\u00a0\u202f]", " ", fold(text))
    # 1 200 and 1.200 are one number, 1,5 is one and a half, and 0.125 is less than one everywhere
    for mark in (" ", "'", "," if lang in DOT else r"\."):
        text = re.sub(rf"(?<![\d.,])[1-9]\d{{0,2}}(?:{mark}\d{{3}})+(?!\d)", lambda m: re.sub(r"\D", "", m[0]), text)
    text = re.sub(r"(\d),(\d)", r"\1.\2", text)
    for sign, part in (("½", ".5"), ("¼", ".25"), ("¾", ".75")):
        text = re.sub(rf"(?<=\d)\s?{sign}", part, text).replace(sign, "0" + part)
    text = re.sub(r"(\d)\s*[x×*]\s*(?=\d)", r"\1 x ", text)
    if lang not in SPOKEN:
        return _many(_half(text, lang), lang)
    small, pattern, broken = SPOKEN[lang]
    for w, n in broken.items():
        text = re.sub(rf"(?<!\w){re.escape(w)}(?=(?:{THOUSAND[lang]})?(?!\w))", str(n), text)
    # "Két és fél ezer" would be read as two, a half and a thousand.
    text = _many(re.sub(rf"(?:{HALF[lang]})\s*(?:{THOUSAND[lang]})(?!\w)", " \u00a7", text), lang)

    def number(m):
        if not any(m[g] for g in ("k", "h", "u")) or lang in SUFFIX and not SUFFIX[lang].fullmatch(m["end"] or ""):
            return m[0]
        below = lambda g: HUNDREDS[lang].get(m["h" + g] or "", 0) + small.get(m["u" + g] or "", 0)
        return f"{(below('k') or 1) * 1000 * bool(m['k']) + below('')} "
    text = re.sub(r"\s+", " ", pattern.sub(number, text))
    text = re.sub(r"(\d+) ?\u00a7", lambda m: str(int(m[1]) * 1000 + 500), text)
    parts = PARTS.get(lang, ())

    def point(m):
        """1 point 2 5 is 1.25, and 1 whole 5 hundredths 1.05."""
        part, after = next((i for i, p in enumerate(parts, 1) if m[4] and re.fullmatch(p, m[4])), 0), m[3].replace(" ", "")
        return m[0] if m[2] == "i" and not part else f"{m[1]}.{after.zfill(part)}"
    text = re.sub(rf"(?<![\d.])(\d+) ({POINT[lang]}) (\d(?: \d)*|\d+)(?!\d)(?: ({'|'.join(parts) or '(?!)'}))?", point, text)
    return _many(_half(text, lang), lang)


def _half(text, lang):
    return re.sub(rf"(?<![\d.])(\d+)(?:{HALF.get(lang, '(?!)')}){'' if lang in DENSE else ENDS_WORD}", r"\1.5", text)


def _many(text, lang):
    """70 thousand, 3.5 million, 1万5千."""
    for words, n in MANY.get(lang, {}).items():
        if lang in DENSE:
            text = re.sub(rf"(\d+(?:\.\d+)?)(?:{words})(?:(\d{{1,4}})(?![\d.]))?", lambda m: str(round(float(m[1]) * n) + int(m[2] or 0)), text)
        else:
            text = re.sub(rf"(\d+(?:\.\d+)?)\s?(?:{words}){ENDS_WORD}", lambda m: f"{round(float(m[1]) * n)} ", text)
    return text


class Units:
    """words: {"m": ["méter", ...], ...}: what a unit is called; its sign ("m", "kg/ha") is known in every language."""

    def __init__(self, words, signs, lang=None):
        self.all = []
        for unit in signs:
            for w in {fold(unit), *map(fold, words.get(unit, ())), *(digits(w, lang).strip() for w in words.get(unit, ()) if " " in w)}:    # "auf einen Hektar" is read as "auf 1 hektar"
                whole = len(w) <= 3 or w == fold(unit) and w not in map(fold, words.get(unit, ()))              # "10 holdra" is 10 hold
                self.all.append((w, unit, re.compile(r"\s*-?" + re.escape(w).replace(r"\ ", r"\s+") + (r"(?![\w²/])" if whole and w.isascii() else ""))))
        self.all.sort(key=lambda x: -len(x[0]))

    def _at(self, text, at):
        """(unit, where its word ends) of the unit that is named there."""
        return next(((u, m.end()) for _, u, p in self.all if (m := p.match(text, at))), (None, at))

    def read(self, text, lang, signed=False):
        """(the text with its numbers in digits, [(number, unit or None, where it begins, where it ends)] in the order in which they were said). signed: "minus five" is less than nothing."""
        text, out, end = digits(text, lang), [], 0
        for words, n in PIECES.get(lang, {}).items():
            text = re.sub(("" if lang in DENSE else r"(?<!\w)(?:1 )?") + f"(?:{words})", lambda m: f"{n} " if self._at(m.string, m.end())[0] and not re.search(r"\d$", m.string[:m.start()].rstrip()) else m[0], text)
        for m in re.finditer(rf"((?<!\S)[-−–]\s?|(?:{MINUS})\s*)?{START}(\d+(?:\.\d+)?)" if signed else rf"(){START}(\d+(?:\.\d+)?)", text):
            if m.start() < end:                                       # the 1 of "auf 1 hektar"
                continue
            unit, end = self._at(text, m.end())
            n = float(m[2])
            if unit and n == int(n) and (half := re.compile(HALF.get(lang, "(?!)") + ("" if lang in DENSE else ENDS_WORD)).match(text, end)):          # "2 hectares et demi"
                n, end = n + 0.5, half.end()
            if out and (part := JOINED.get((out[-1][1], unit))) and n * part < 1 and re.fullmatch(r"\s*(?:\w{1,3}\s+)?" if unit in ("min", "s") else r"\s*", text[out[-1][3]:m.start()]):
                out[-1] = (out[-1][0] + n * part, out[-1][1], out[-1][2], end)
                continue
            out.append((-n if m[1] else n, unit, m.start(), end))
        return text, out

    def found(self, text, lang):
        """[(number, unit or None)] in the order in which they were said."""
        return [(n, unit) for n, unit, *_ in self.read(text, lang)[1]]

    def alone(self, text, said, units):
        """[(unit, where it begins, where it ends)]: those of units that are named without a number, "per acre". text and said as read() gave them."""
        out = []
        for w, unit, pattern in self.all:
            if unit not in units:
                continue
            for m in re.finditer(re.escape(w) if re.search(f"[{SIGNS}]", w) else rf"(?<!\w){re.escape(w)}", text):
                if (hit := pattern.match(text, m.start())) and not any(a < hit.end() and m.start() < b for _, _, a, b in said) and not any(a < hit.end() and m.start() < b for _, a, b in out):
                    out.append((unit, m.start(), hit.end()))
        return sorted(out, key=lambda x: x[1])
