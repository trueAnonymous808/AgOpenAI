"""What was measured at a joint, said aloud: "left twelve centimetres wider, right three narrower". Only the languages that the machine hears by itself (knowledge/speech.json, "here").

A number on the wrong side, or the wrong way, would set the implement wrong. So only sentences are taken in which each side has one number and one only; which way it is out is left open (0) when the words
do not say it plainly, and the driver touches it on the card. Everything else is None: a question like any other."""
import re
import unicodedata

MOST = 100              # cm


# Serbian is written in two ways, one letter for one sound; what it is known by here is in Latin letters.
LATIN = dict(zip("абвгдђежзијклљмнњопрстћуфхцчџш", ["a", "b", "v", "g", "d", "đ", "e", "ž", "z", "i", "j", "k", "l", "lj", "m", "n", "nj", "o", "p", "r", "s", "t", "ć", "u", "f", "h", "c", "č", "dž", "š"]))
LATIN = str.maketrans(LATIN | {c.upper(): to.capitalize() for c, to in LATIN.items()})


# One sign for all that stand inside a word: "пʼять" and "п’ять" are "п'ять".
QUOTES = str.maketrans(dict.fromkeys("’ʼ‘ʹ′`´", "'"))


def fold(text):
    """Small letters without accents, and no hyphen inside a word."""
    text = "".join(c for c in unicodedata.normalize("NFD", text.lower()) if not unicodedata.combining(c))
    return re.sub(r"(?<=\w)[-‐‑](?=\w)", " ", text.replace("ß", "ss").replace("ł", "l").translate(QUOTES))


def _count(ones, teens, tens, together):
    """{word: number} up to 99. ones: 0 to 9, teens: 10 to 19, tens: 20 to 90; together(ten, one) puts a ten and a one together."""
    out = {w: n for n, words in enumerate(ones + teens) for w in words.split("/")}
    for n, ten in enumerate(tens, 2):
        for t in ten.split("/"):
            out[t] = 10 * n
            for one in range(1, 10):
                for o in ones[one].split("/"):
                    out[together(t, o)] = 10 * n + one
    return {fold(w): n for w, n in out.items()}


_hu = "nulla egy kettő/két három négy öt hat hét nyolc kilenc".split()
_en = "zero/nothing one two three four five six seven eight nine".split()
_de = "null/nichts eins/ein/eine/einen/einem zwei drei vier fünf sechs sieben acht neun".split()
_pl = "zero jeden/jedna/jedną dwa/dwie/dwóch/dwu trzy/trzech cztery/czterech pięć/pięciu sześć/sześciu siedem/siedmiu osiem/ośmiu dziewięć/dziewięciu".split()
_uk = "нуль один/одна/одну два/дві/двох три/трьох чотири/чотирьох п'ять/пять/п'яти/пяти шість/шести сім/семи вісім/восьми дев'ять/девять/дев'яти/девяти".split()
_uk10 = "десять/десяти одинадцять/одинадцяти дванадцять/дванадцяти тринадцять/тринадцяти чотирнадцять/чотирнадцяти п'ятнадцять/пятнадцять/п'ятнадцяти/пятнадцяти шістнадцять/шістнадцяти сімнадцять/сімнадцяти вісімнадцять/вісімнадцяти дев'ятнадцять/девятнадцять/дев'ятнадцяти/девятнадцяти".split()
NUMBERS = {
    "hu": _count(_hu, "tíz tizenegy tizenkettő/tizenkét tizenhárom tizennégy tizenöt tizenhat tizenhét tizennyolc tizenkilenc".split(), "húsz harminc negyven ötven hatvan hetven nyolcvan kilencven".split(),
                 lambda t, o: ("huszon" if t == "húsz" else t) + o) | {"eggy": 1, "neggy": 4, "hussz": 20, "masfel": 1.5},
    "en": _count(_en, "ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split(), "twenty thirty forty fifty sixty seventy eighty ninety".split(), lambda t, o: f"{t} {o}"),
    "de": _count(_de, "zehn elf zwölf dreizehn vierzehn fünfzehn sechzehn siebzehn achtzehn neunzehn".split(), "zwanzig dreißig vierzig fünfzig sechzig siebzig achtzig neunzig".split(),
                 lambda t, o: f"{o}und{t}") | {f"{fold(w)}einhalb": n + 0.5 for n, all_ in enumerate(_de + "zehn elf zwölf dreizehn vierzehn fünfzehn sechzehn siebzehn achtzehn neunzehn zwanzig".split()) for w in all_.split("/") if n > 1} | {"eineinhalb": 1.5, "anderthalb": 1.5},
    "pl": _count(_pl, "dziesięć/dziesięciu jedenaście/jedenastu dwanaście/dwunastu trzynaście/trzynastu czternaście/czternastu piętnaście/piętnastu szesnaście/szesnastu siedemnaście/siedemnastu osiemnaście/osiemnastu dziewiętnaście/dziewiętnastu".split(),
                 "dwadzieścia/dwudziestu trzydzieści/trzydziestu czterdzieści/czterdziestu pięćdziesiąt/pięćdziesięciu sześćdziesiąt/sześćdziesięciu siedemdziesiąt/siedemdziesięciu osiemdziesiąt/osiemdziesięciu dziewięćdziesiąt/dziewięćdziesięciu".split(), lambda t, o: f"{t} {o}") | {"poltora": 1.5},
    "uk": _count(_uk, _uk10, "двадцять/двадцяти тридцять/тридцяти сорок/сорока п'ятдесят/пятдесят/п'ятдесяти/пятдесяти шістдесят/шістдесяти сімдесят/сімдесяти вісімдесят/вісімдесяти дев'яносто/девяносто/дев'яноста/девяноста".split(), lambda t, o: f"{t} {o}") | {"півтора": 1.5},
}
# "one" is an article or stands for a thing ("the left one") more often than for a number: it counts only with a unit behind it.
ONE = {"hu": "egy", "en": "one", "de": "ein|eine|einen|einem", "pl": "jeden|jedna|jedną", "uk": "один|одна|одну"}
END = {"hu": "(?:[a-z]?[ae]l)?"}            # tizenkettővel, öttel
# "Two and a half", and in most languages "two hectares and a half", too. Gujarati, Tamil and Urdu put it before the number or into its word.
# Recognisers tear long words apart: "negyven két centi", "tizen nyolcas láb".
TORN = {"hu": re.compile(r"(?<!\w)(tizen|huszon|harminc|negyven|otven|hatvan|hetven|nyolcvan|kilencven)\s+(?=(?:egy|ket(?:to)?|harom|negy|ot|hat|het|nyolc|kilenc)(?:[a-z]{0,3})?(?!\w))")}
HALF = {"hu": r"\s+es\s+fel", "en": r"\s+and\s+(?:a|one|1)\s+half", "pl": r"\s+i\s+pol", "uk": r"\s+з\s+половиною", "de": r"\s+und\s+(?:1|ein(?:en?)?)\s+halb\w*", "bg": r"\s+и\s+половина", "cs": r"\s+a\s+pul", "da": r"\s+(?:og\s+)?(?:en|et)\s+halv\w*",
        "es": r"\s+y\s+medi[oa]", "et": r"\s+ja\s+pool", "fi": r"\s+ja\s+puoli", "fr": r"\s+et\s+demie?", "hr": r"\s+i\s+po(?:la?)?", "it": r"\s+e\s+mezz[oa]", "ja": r"\s*半", "lt": r"\s+(?:su|ir)\s+puse", "lv": r"\s+(?:ar|un)\s+pus\w*", "nl": r"\s+en\s+een\s+hal(?:f|ve)",
        "no": r"\s+og\s+(?:en|et)\s+halv\w*", "pt": r"\s+e\s+mei[oa]", "pt-BR": r"\s+e\s+mei[oa]", "ro": r"\s+si\s+jumatate", "ru": r"\s+с\s+половинои", "sk": r"\s+a\s+pol", "sl": r"\s+in\s+pol", "sr": r"\s+i\s+po(?:la?)?", "sv": r"\s+och\s+(?:en|ett)\s+halv\w*",
        "tr": r"\s+bucuk", "vi": r"\s+ruoi", "zh-Hans": r"\s*个?半"}
UNIT = {"cm": r"cm\b|centi|zentimet|centym|сантим|см\b", "in": r"inch|\bins?\b|zoll|\bcol(?:l\w*)?\b|huvelyk|\bcal(?:a|e|i|ow)?\b|дюйм"}
# Lengths that nobody measures a joint in, and numbers beyond ninety-nine: rather nothing than a tenth or ten times of it.
OTHER = r"\bmm\b|mil+imet|міліметр|\bm\b|\bmet(?:er|re|r)|\bмет|\bf(?:oo|ee)t\b|\bfuss\b|\blab\b|\bstop|hundred|\bszaz|hundert|\bsto\b|\bsetk|\bсто\b|\bсот|percent|prozent|szazalek|procent|відсот|[%°]|degree|\bfok\b|\bgrad\b|stopni|градус"
ASKS = {"hu": r"\b(?:miert|hogy|hogyan|mennyi\w*|mikor|hol|hova|mit?|melyik|milyen|lehet|kell)\b", "en": r"\b(?:why|how|what|when|where|which|who|can|does|do)\b", "de": r"\b(?:warum|wieso|wie|was|wann|wo|welche\w*|wer|kann|soll)\b",
        "pl": r"\b(?:dlaczego|czemu|jak|co|kiedy|gdzie|ktor\w+|czy|ile)\b", "uk": r"\b(?:чому|як|що|коли|де|якии|яка|чи|скільки)\b"}
SIDES = {
    "hu": (r"bal(?:ra|rol|on|nal)?|bal\s?(?:oldal|kez|fel)\w*", r"jobb(?:ra|rol|on|nal)?|jobb\s?(?:oldal|kez|fel)\w*"), "en": ("left", "right"),
    "de": (r"links|linke[nrs]?", r"rechts|rechte[nrs]?"), "pl": (r"lew(?:a|ej|y|ym|ego|o|e)", r"praw(?:a|ej|y|ym|ego|o|e)"), "uk": (r"зліва|ліворуч|лів\w+", r"справа|праворуч|прав(?:а|ии|іи|ому|ого|ои|ою|о)"),
}
# The joint is a gap (more of it: wider) or an overlap (more of it: narrower); and is there more or less of it?
GAP, LAP, MORE, LESS, NOT, FITS = range(6)
WORDS = {
    "hu": (r"hezag|res(?:e|t|nyi)?\b|kihagy|kimarad", r"atfed|rafed", r"szeles|nagy|tag|tobb|tavol", r"keskeny|szuk(?:ebb|en)?\b|kis(?:ebb)?\b|kics|keves|kozel", r"nem\b|nincs|sem\b", r"jo\b|pontos\b|rendben\b|egyenes\b"),
    "en": (r"gap", r"overlap", r"wid|big|large|more\b|apart\b|far\b", r"narrow|small|less\b|tight|close\b|short", r"not?\b|\w+n't\b", r"good\b|fine\b|exact\b|okay\b|ok\b|perfect\b"),
    "de": (r"luck|spalt", r"uberlapp|uberdeck", r"breit|weit|gross|mehr\b", r"schmal|eng|klein|wenig|knapp", r"nicht\b|kein", r"passt\b|stimmt\b|gut\b"),
    "pl": (r"przerw|luk|odstep|szczelin", r"zakla|nakla|nachodz", r"szer|wieks|wiec|duz", r"wez|waz|wask|mniej|mal|za malo", r"nie\b|brak|bez\b", r"dobrze\b|rowno\b|idealnie\b"),
    "uk": (r"проміж|розрив|щілин|зазор", r"перекрит|нахлест|внахлест|накладан", r"шир|більш|велик|завелик", r"вуж|вузьк|менш|мал|замал", r"не\b|нема|без\b", r"добре\b|рівно\b|точно\b"),
}
PLACE = {"hu": r"\b(?:{n})\.?\s+hely\w*", "en": r"\b(?:the\s+)?(?:{n})\.?\s+(?:place|spot)\b|\b(?:place|spot)\s+(?:number\s+)?(?:{n})\b", "de": r"\b(?:{n})\.?\s+stelle\b|\bstelle\s+(?:nummer\s+)?(?:{n})\b",
         "pl": r"\b(?:{n})\.?\s+miejsc\w+|\bmiejsc\w+\s+(?:numer\s+)?(?:{n})\b", "uk": r"\b(?:{n})\.?\s+місц\w+|\bмісц\w+\s+(?:номер\s+)?(?:{n})\b"}
NTH = {"hu": ("1|elso|egyes", "2|masodik|kettes", "3|harmadik|harmas"), "en": ("1|first|one", "2|second|two", "3|third|three"), "de": ("1|erste[nr]?|eins", "2|zweite[nr]?|zwei", "3|dritte[nr]?|drei"),
       "pl": ("1|pierwsz\\w+|jeden", "2|drugi\\w*|dwa", "3|trzeci\\w*|trzy"), "uk": ("1|перш\\w+|один", "2|друг\\w+|два", "3|трет\\w+|три")}
CUT = r"[,;.:]\s|\s(?:es|meg|and|und|i|a|та|і|и|а)\s"       # where one side ends and the other begins


def _folded(table):
    return {lang: tuple(fold(w) for w in all_) if isinstance(all_, tuple) else fold(all_) for lang, all_ in table.items()}


ONE, HALF, SIDES, WORDS, PLACE, NTH, ASKS = map(_folded, (ONE, HALF, SIDES, WORDS, PLACE, NTH, ASKS))
UNIT, OTHER = {n: fold(w) for n, w in UNIT.items()}, fold(OTHER)


def _way(part, lang):
    """1 wider, -1 narrower, 0: not said plainly."""
    has = [bool(re.search(r"\b(?:" + words + ")", part)) for words in WORDS[lang]]
    if has[NOT] or has[GAP] and has[LAP] or has[MORE] and has[LESS] or not any(has[:4]):
        return 0
    return (-1 if has[LAP] else 1) * (-1 if has[LESS] else 1)


def whole(text, lang):
    """The folded text with the words together that are one number."""
    return TORN[lang].sub(r"\1", text) if lang in TORN else text


def joints(text, lang, inches=False):
    """{"joints": {"left": [how far, 1 wider, -1 narrower or 0 when that was not said plainly], "right": ...}, what of it was said, in cm or in the terminal's inches; "place": 1 to 3 or None}.
    {"joints": None} when it is something else."""
    nothing = {"joints": None}
    if lang not in WORDS:
        return nothing
    text, place = whole(fold(text), lang), None
    if "?" in text or re.search(ASKS[lang], text) or re.search(OTHER, text):
        return nothing
    for n, words in enumerate(NTH[lang], 1):
        if found := re.search(PLACE[lang].replace("{n}", words), text):
            place, text = n, text[:found.start()] + " " + text[found.end():]
            break
    unit = "|".join(UNIT.values())
    numbers = "|".join(sorted(map(re.escape, NUMBERS[lang]), key=len, reverse=True))
    marks = []                          # (where, where it ends, "left" | "right" | number)
    for m in re.finditer(rf"\b(\d+(?:[.,]\d+)?)|\b({numbers}){END.get(lang, '')}\b({HALF.get(lang, '(?!)')}\b)?", text):
        if m[2] and re.fullmatch(ONE[lang], m[0]) and not re.match(rf"\s+(?:{unit})", text[m.end():]):
            continue
        marks.append((m.start(), m.end(), float(m[1].replace(",", ".")) if m[1] else NUMBERS[lang][m[2]] + (0.5 if m[3] else 0)))
    for side, words in zip(("left", "right"), SIDES[lang]):
        marks += [(m.start(), m.end(), side) for m in re.finditer(rf"\b(?:{words})\b", text)]
    marks.sort()
    is_side = [isinstance(what, str) for *_, what in marks]
    if is_side == [True, False, True]:
        # "left twelve wider, right is good": that one is nought
        rest = text[marks[-1][1]:]
        fits, other = re.search(rf"\b(?:{WORDS[lang][FITS]})", rest), re.search(rf"\b(?:{'|'.join(WORDS[lang][:FITS])})", rest)
        if fits and not other:
            marks.append((marks[-1][1] + fits.start(), marks[-1][1] + fits.end(), 0))
            is_side.append(False)
    if is_side not in ([True, False], [False, True], [True, False, True, False], [False, True, False, True]):
        return nothing
    pairs = [marks[i:i + 2] for i in range(0, len(marks), 2)]
    if len(pairs) == 2:
        between = list(re.finditer(CUT, text[pairs[0][1][1]:pairs[1][0][0]]))
        cut = pairs[0][1][1] + between[-1].start() if between else None
        parts = [text[:cut], text[cut:]] if between else [text[:pairs[1][0][0]], text[pairs[0][1][1] if is_side[1] else pairs[1][0][0]:]]
    else:
        parts = [text]
    out = {}
    for pair, part in zip(pairs, parts):
        side, far = sorted((what for *_, what in pair), key=lambda w: not isinstance(w, str))
        used = [name for name, words in UNIT.items() if re.search(words, part)]
        if len(used) > 1 or side in out:
            return nothing
        if used and (used[0] == "in") != inches:
            far = far * 2.54 if used[0] == "in" else far / 2.54
        if not 0 <= far <= (MOST / 2.54 if inches else MOST):
            return nothing
        far = round(far, 1)
        out[side] = [int(far) if far == int(far) else far, _way(part, lang) if far else 0]
    return {"joints": out, "place": place}
