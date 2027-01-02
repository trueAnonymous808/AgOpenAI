"""What the driver wants done, not known: "switch the steering on", "five centimetres to the right". See docs/PLAN-DEEDS.md.

Something moves because of it, so nothing here guesses. A sentence is a deed when the whole of it is one of the ways to say it that stand in knowledge/deeds/<language>.json: every word counts, but
for those that say nothing ("please"). When it only sounds like one of them, and like no other as much, it is asked back. Everything else is a question like any other.

In those files [a|b] stands for a or b, [|a] for a or nothing, and {n} for a length: "five centimetres", "5 cm". With one section and with the rows that are skipped {n} is a count: "section three", "the third
section"; "count" holds the words for 1 to 16: how many, then after "||" which one ("two||second")."""
import itertools
import re
import unicodedata

from . import said, search

# Letting go of the steering may never take a second try: near enough is enough.
OFF = {"steer-off"}
ALL = ("steer-on", "steer-off", "sections-on", "sections-off", "turns-on", "turns-off", "turn-left", "turn-right", "line-left", "line-right", "line-here", "line-next", "line-before",
       "contour-on", "contour-off", "headland-on", "headland-off", "flag", "night", "day", "sim-on", "sim-off", "sim-go", "sim-stop",
       "section-on", "section-off", "skip", "skip-off", "pick-on", "pick-off", "tram-on", "tram-off", "line-zero", "zoom-in", "zoom-out", "flat", "deep")
COUNTED = {"section-on": 64, "section-off": 64, "skip": 9}            # these have a number and no centimetres: the third section, two rows. No more than so many
# "Eine Teilbreite aus": one of them, or the first? In these languages the word for one may be either, so with a section it is asked back.
ARTICLES = {search.plain(w) for w in "едно един една едната jedna jednu jeden jedną jedan ena eno én en et ett eine ein een un una uno une unu um uma üks yksi yks egy vieną viena viens vienu один одна одну bir một ஒன்று ஒண்ணு એક ایک".split()}
VIEW = {"zoom-in", "zoom-out", "flat", "deep"}            # only where the page can do it
TRACTOR = {"sim-go", "sim-stop"}          # only while the simulator is on: a real tractor neither drives off nor stops at a word, and nobody may think so
MOST = 200              # cm: further than that nobody shifts a line by a word; it was heard wrong
WORDS = 14              # a longer sentence is no order
ASKED, SHORT, SLIP = 6, 6, 2     # one sign in so many may be wrong when it is asked back; a shorter one has to be right; so many when it is done at once
SMALL = 3               # a word of so few signs has to be right
LOOSE, ALIKE = 8, 0.3    # heard badly it may still be asked back: a sentence of so many signs, with no more than this share of them wrong
LIGHT = {"line-left", "line-right", "line-here", "line-next", "line-before", "sections-off", "turns-off", "contour-off", "headland-on", "headland-off", "flag", "night", "day", "sim-off", "sim-go", "sim-stop",
         "tram-on", "tram-off", "pick-off"} | VIEW
MOVES = {"steer-on", "sections-on", "turns-on", "section-on"}
TWIN = ("start", "\u0441\u0442\u0430\u0440\u0442")          # "stop steering" was written down as "Start steering.", more than once: with this word it is asked back
PLAIN, APART = 12, 3     # one sign wrong in so many, and every other deed so much further away: these are done at once all the same. They start neither steering nor a turn nor spraying
# "Not" makes the opposite of it. In Czech and its neighbours it is a part of the word, too, and there far enough away.
NOT = {"bg": "не недей недейте", "cs": "ne není", "da": "ikke", "de": "nicht kein keine", "en": "not don no never dont doesnt didnt cant cannot wont shouldnt mustnt", "es": "no", "et": "ei ära ärge mitte", "fi": "ei älä älkää", "fr": "ne pas n", "gu": "નહીં ના ન", "hr": "ne nije nemoj nemojte", "hu": "ne nem",
       "it": "non no", "lt": "ne", "lv": "ne nav", "nl": "niet geen", "no": "ikke", "pl": "nie", "pt": "não", "pt-BR": "não", "ro": "nu", "ru": "не", "sk": "nie ne", "sl": "ne ni nikar", "sr": "ne nije nemoj nemojte", "sv": "inte ej",
       "ta": "வேண்டாம் இல்லை", "tr": "değil", "uk": "не", "ur": "نہیں مت نہ", "vi": "không đừng chớ"}
DENSE = ("ja", "zh-Hans")                # written without spaces
NOT_IN = {"ja": ("ない", "しな", "なくて", "無し", "るな", "くな", "すな", "つな"), "zh-Hans": ("别", "不", "勿", "没")}          # there it is looked for as a sign
# "Nevypni" is "do not switch off" in one word, and so is "kapatma". What is left without that has to be a word of an order.
NOT_WITH = {"cs": r"ne(.+)", "sk": r"ne(.+)", "lv": r"ne(.+)", "lt": r"ne(.+)", "tr": r"(.+?)(?:m[ae](?:y[ıi]n(?:[ıi]z)?)?)"}
AGAIN = {"cs": "zapínej zapínejte vypínej vypínejte", "sk": "zapínaj zapínajte vypínaj vypínajte"}          # the other form of the word, which these languages use with "not"
NUMBER = {search.plain(w) for w in "nolu numara numaralı num no number nummer numero número numéro номер நம்பர் எண் નંબર નંબરનું નંબરના نمبر".split()}          # "2 numaralı bölüm" is "section number 2"
# So far one section and more of them are the same word: "2 szakaszt". Where the word is another one, "2 секцию" can only be the second.
ONE_FORM = {"hu": 99, "tr": 99, "gu": 99, "ur": 99, "ta": 99, "cs": 99, "lv": 99, "pl": 4}
SIGN = r"(?<!\w)(?:n\.?\s?[º°]|n\.\s?o|no(?=\.)|(?<=section )no|nr|num|nro|č|št|br|бр|№|#)(?![^\W\d])\.?\s*(?=\d)"          # "no" alone is "not", too: "no 3 cm left"
# "5 cm too far left" tells where it is, and not where to go.
TOO = {"bg": "твърде прекалено", "cs": "příliš moc", "da": "for", "de": "zu", "en": "too", "es": "demasiado", "et": "liiga", "fi": "liian", "fr": "trop", "gu": "વધારે વધુ", "hr": "previše", "hu": "túl túlságosan", "it": "troppo", "lt": "per", "lv": "pārāk",
       "nl": "te", "no": "for", "pl": "za zbyt", "pt": "demasiado demais", "pt-BR": "demais", "ro": "prea", "ru": "слишком", "sk": "príliš", "sl": "preveč", "sr": "previše", "sv": "för", "ta": "அதிகமாக அதிகம்", "tr": "fazla çok", "uk": "занадто надто", "ur": "زیادہ", "vi": "quá"}
# The same where it takes more than one word, or where the word alone stands in an order, too.
TOO_IN = {"ja": ("すぎ", "過ぎ"), "zh-Hans": ("太", "过于", "偏左", "偏右"), "de": ("zu weit", "zu sehr", "zu viel"), "da": ("for langt", "for meget"), "no": ("for langt", "for mye"), "lt": ("per toli", "per daug"), "vi": ("quá xa", "quá nhiều")}
MAYBE_TOO = {"vi": re.compile(r"\bquá\b")}            # "too", but for its accent the same as "to the"
METRES = re.compile(r"(?<![^\W_])\d[\dp]* ?(?:(?:m|mm|km|dm|м|мм|км|дм)(?![^\W\u3000-\u9fff])|(?:米|公尺|毫米|公里|千米|分米|メートル|ミリ|キロ)|(?:મી|મીમી|કિમી|மீ|மிமீ|கிமீ|میٹر|ملی|کلو)(?![\w\u0900-\u0dff]))")           # with these it is no number of centimetres
RUNS = {"steer-off", "sections-off", "section-off", "turns-off", "sim-stop"}             # what ends by it
AGAINST = {d: d[:-2] + "off" if d.endswith("-on") else d[:-3] + "on" for d in ALL if d.endswith(("-on", "-off")) and d != "skip-off"} | {"sim-go": "sim-stop", "sim-stop": "sim-go"}
# "So it is good" and "yes, good" are the same two words there, and only the comma tells them apart. Without one it is asked anew.
EITHER = {search.plain(w).replace(" ", "") for w in ("taip gerai", "tak dobrze", "dobrze tak", "так добре", "добре так")}
# "Giró a la izquierda" tells what it did, and but for the accent it is the order "giro a la izquierda".
PAST = {"es": "éóí", "it": "òìé", "fr": "é", "pt": "éó", "pt-BR": "éó"}
ASKS = "?\uff1f\u061f"
PART = re.compile(r"[,.!?;:，。！？、،۔।]+(?:\s+|(?=[^\s\d])|$)")           # between "no" and "stop it"
SEVERAL = ("个", "個", "段", "分段", "つ")
LONG = "0n"              # stands for a length
NEARLY = 2               # signs: so little apart, two words sound nearly the same


def ways(text):
    """Every sentence that a line with [a|b] in it stands for."""
    parts = re.split(r"\[([^\]]*)\]", text)
    return [" ".join("".join(p).split()) for p in itertools.product(*(p.split("|") if i % 2 else [p] for i, p in enumerate(parts)))]


def signs(text):
    """Only what is heard of a text, with its accents: "Không, đừng!" is "khôngđừng"."""
    return "".join(c for c in unicodedata.normalize("NFC", text).lower() if c.isalnum() or unicodedata.category(c)[0] == "M")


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


def apart(a, places, long):
    """off() for a sentence that is compared with a thousand others: places has a bit for each place of a sign in it, long is its length (Myers 1999)."""
    all_ = (1 << long) - 1
    more, less, far, last = all_, 0, long, 1 << (long - 1)
    for c in a:
        same = places.get(c, 0)
        side = same | less
        over = (((same & more) + more) ^ more) | same
        up, down = less | ~(over | more) & all_, more & over
        far += 1 if up & last else -1 if down & last else 0
        up, down = (up << 1 | 1) & all_, down << 1 & all_
        more, less = down | ~(side | up) & all_, up & side
    return far


# Twenty to fifty, as they are said where no table of said.py has them; one to sixteen stand in "count". As a length they count only with a unit behind them.
TENS = {"bg": "двадесет тридесет четиридесет петдесет", "cs": "dvacet třicet čtyřicet padesát", "da": "tyve tredive fyrre halvtreds", "es": "veinte treinta cuarenta cincuenta", "et": "kakskümmend kolmkümmend nelikümmend viiskümmend",
        "fi": "kaksikymmentä kolmekymmentä neljäkymmentä viisikymmentä", "fr": "vingt trente quarante cinquante", "gu": "વીસ ત્રીસ ચાલીસ પચાસ", "hr": "dvadeset trideset četrdeset pedeset", "it": "venti trenta quaranta cinquanta",
        "ja": "二十 三十 四十 五十", "lt": "dvidešimt trisdešimt keturiasdešimt penkiasdešimt", "lv": "divdesmit trīsdesmit četrdesmit piecdesmit", "nl": "twintig dertig veertig vijftig", "no": "tjue tretti førti femti", "pt": "vinte trinta quarenta cinquenta",
        "pt-BR": "vinte trinta quarenta cinquenta", "ro": "douăzeci treizeci patruzeci cincizeci", "ru": "двадцать тридцать сорок пятьдесят", "sk": "dvadsať tridsať štyridsať päťdesiat", "sl": "dvajset trideset štirideset petdeset",
        "sr": "dvadeset trideset četrdeset pedeset", "sv": "tjugo trettio fyrtio femtio", "ta": "இருபது முப்பது நாற்பது ஐம்பது", "tr": "yirmi otuz kırk elli", "ur": "بیس تیس چالیس پچاس", "vi": "hai_mươi ba_mươi bốn_mươi năm_mươi", "zh-Hans": "二十 三十 四十 五十"}
ONCE = {"line-left", "line-right", "zoom-in", "zoom-out", "skip", "turn-left", "turn-right"}          # said twice, this may be meant twice


# "Ja, gleich": not yet. In an order the same word is one that says nothing.
SOON = {"gleich", "zaraz", "straks"}
# These say "at once" as well as "in a moment": with nothing but a yes beside them they start nothing either, "yes, switch it on now" does.
MAYBE_SOON = set("сейчас зараз rögtön hned hneď tūlīt enseguida હમણાં ابھی 马上".split())


class Deeds:
    def __init__(self, know, lang):
        self.lang, self.dense, self.metric = lang, lang in DENSE, lang != "en"
        self.drop = sorted({w for text in know.get("drop", []) for w in search.words(text)}, key=len, reverse=True)
        self.nots, self.not_in = set(search.words(NOT.get(lang, ""))), tuple(search.plain(w) for w in NOT_IN.get(lang, ()))
        self.ways, self.alike, self.written = {}, {}, set()
        for deed in ALL:
            for text in know.get("deeds", {}).get(deed, {}).get("say", []):
                for way in ways(text):
                    self.written |= set(re.findall(r"\w+", way.lower()))
                    # "AB" is written down as it sounds, too.
                    for heard in [way] + [re.sub(r"\bAB\b", ab, way) for ab in know.get("ab", []) if "AB" in way]:
                        kept = self._kept(search.words(heard.replace("{n}", f" {LONG} ")))
                        self.ways.setdefault("".join(kept), (deed, kept))
                        self.alike.setdefault("".join(kept).replace(LONG, ""), (deed, kept))
        self.with_not = re.compile(NOT_WITH[lang]) if lang in NOT_WITH else None
        self.vocabulary = {w for _, kept in self.ways.values() for w in kept} - {LONG}
        # The words that say what is to be switched, or where to: they belong to one thing, or two. "Switch", "on" and "off" belong to many.
        about = {}
        for deed, kept in self.ways.values():
            for w in kept:
                about.setdefault(w, set()).add(re.sub(r"-(on|off|left|right|next|before|go|stop|in|out)$", "", deed))
        self.things = {w for w, of in about.items() if len(of) < 3 and not w.isdigit()} - {LONG}
        self.forms = self.vocabulary | set(search.words(AGAIN.get(lang, "")))
        self.too = set(search.words(TOO.get(lang, ""))) - self.vocabulary - set(self.drop)
        self.alike = {key: (deed, self._denied(kept)) for key, (deed, kept) in self.alike.items()}
        self.near_by = {}                # the same by what is quickly looked at: which "not" and how many signs; and for each its different signs, as bits
        self.bits = {c: 1 << i for i, c in enumerate(sorted({c for key in self.alike for c in key}))}
        for key, (deed, nots) in self.alike.items():
            self.near_by.setdefault((nots, len(key)), []).append((sum(self.bits[c] for c in set(key)), key, deed))
        self.answers = {w: yes for name, yes in (("yes", True), ("no", False)) for text in know.get(name, []) for w in ("".join(search.words(text)), "".join(self._kept(search.words(text)))) if w}
        # What is said when it asks: yes, no, and in short on, off and stop. By heart, each of them whole: of "leave it" and "keep steering" nothing may be left over that sounds like "switch it off".
        short = know.get("short", {})
        self.also = [[*search.words(w)] for w in short.get("also", [])]
        self.no_ = set(search.words(next(iter(know.get("no", [])), "")))               # "no" itself: in many languages it is "not", too
        self.replies, self.plain = {}, {}
        self.little = {w for n in ("on", "off") for text in short.get(n, []) for w in search.words(text.replace("|", " ").replace("[", " ").replace("]", " "))}          # "it", "them"
        self.just_yes = "".join(search.words(next(iter(know.get("yes", [])), "yes")))             # "yes" itself, and none of the words that can also say that all is well
        for name, all_ in [*((n, short.get(n, [])) for n in ("stop", "on", "off")), ("no", know.get("as-is", [])), *((n, know.get(n, [])) for n in ("no", "yes"))]:            # "fine as it is" is a no, and its end alone, "fine", none that was heard badly
            for text in all_:
                for way in ways(text):
                    meant = self.replies.setdefault(signs(way), name)
                    for key in {"".join(search.words(way)), "".join(self._kept(search.words(way)))} - {""}:
                        self.plain[key] = meant if self.plain.get(key, meant) == meant else None       # without its accents "dừng", stop, is "đừng", don't
        for i, w in enumerate(again := search.words(AGAIN.get(lang, ""))):
            self.plain.setdefault(w, "off" if i >= len(again) // 2 else "on")
        self.far = {deed for key, (deed, _) in self.ways.items() if LONG in key and deed not in COUNTED}             # those that a length belongs to
        self.denies = {key: self._denied(kept) for key, (_, kept) in self.ways.items()}
        joined = lambda w: " ".join(search.words(w))
        self.numbers = {joined(w): n for w, n in said.NUMBERS.get(lang, {}).items()}
        self.loose = not self.numbers              # the words for the numbers are only those below: without a unit they are no length
        if self.loose:
            self.numbers = {joined(w): n for n, all_ in enumerate(know.get("count", []), 1) for w in all_.split("||")[0].split("|") if w} | {joined(w.replace("_", " ")): 10 * n for n, w in enumerate(TENS.get(lang, "").split(), 2)}
        self.units = {joined(w): name for name in ("cm", "in") for w in know.get(name, [])}
        either = lambda all_: "|".join(sorted(map(re.escape, all_), key=len, reverse=True)) or "(?!)"
        begins, ends = ("", "") if self.dense else (r"(?<![\w\u0900-\u0dff])", r"(?![\w\u0900-\u0dff])")            # in Indian writings the sign of a vowel is no letter to \w: "six" is no beginning of "leave out"
        self.sign = re.compile(rf"{SIGN}(?!\d+\s*(?:{either({x for name in ('cm', 'in') for u in know.get(name, []) for x in (u, joined(u))})})(?!\w))", re.I)
        self.length = re.compile(rf"{begins}(?:(\d+(?:p\d+)?)|({either(self.numbers)}){said.END.get(lang, '')})(?P<half>{said.HALF.get(lang, '(?!)')}{ends})?(?:\s*({either(self.units)}){ends}|{ends})")

        # "Three", "third" and "3rd" are the same section.
        self.counts = {joined(w): n for n, all_ in enumerate(know.get("count", []), 1) for w in all_.split("|") if w}
        self.many = {joined(w) for all_ in know.get("count", []) for w in all_.split("||")[0].split("|")}
        after = lambda deed: {way[way.index(LONG) + 1] for d, way in self.ways.values() if d == deed and LONG in way[:-1]}
        self.all = {w for deed, way in self.ways.values() if deed in ("sections-on", "sections-off") for w in way}
        self.nouns = (after("section-on") & after("section-off")) - NUMBER
        self.count = re.compile(rf"{begins}(?:(\d+)(?: ?(?:{either({joined(w) for w in know.get('count-ends', [])})}))?|({either(self.counts)})){ends}")

    def _kept(self, words):
        if not self.dense:
            return [w for w in words if w not in self.drop]
        key = "".join(words)
        for w in self.drop:
            key = key.replace(w, "")
        return [key]

    def answer(self, text, asked=None, cm=None):
        """True for a plain yes, False for a plain no, None for anything else. asked: the deed that it was asked about, and cm how far, or which one.
        A text: behind the yes or the no stands an order for something else, or with another number ("no, section four off"). That one counts."""
        got = self._answer(text, asked, cm)
        return None if got and (SOON & set(search.words(text)) or got is True and self._maybe_soon(text)) else got

    def _maybe_soon(self, text):
        """"Igen, rögtön": a yes with a word beside it that may as well put it off."""
        if self.dense:
            return any(w in text and self._reply(text.replace(w, "")) == "yes" for w in MAYBE_SOON)
        words = re.findall(r"[\w\u0300-\u0dff]+", unicodedata.normalize("NFC", text).lower())
        return bool(MAYBE_SOON & set(words)) and self._reply(" ".join(w for w in words if w not in MAYBE_SOON)) == "yes"

    def _head(self, words):
        """What the first words of a sentence say that has no comma behind them: "yes", "no", "not" ("don't", "nem kell", "auf keinen Fall": that denies what comes next), "either" where "no" and "not" are one word; or None."""
        if (said := self._reply(" ".join(words))) not in ("yes", "no"):
            return None
        said_, nots = [w for w in search.words(" ".join(words)) if w not in self.drop], self.nots - self.no_
        if said == "yes":
            return None if self.nots.intersection(said_) else "yes"
        while said_ and said_[0] in self.no_:
            said_ = said_[1:]
            if not said_:
                return "either" if self.no_ & self.nots else "no"
        # "Nein danke" is a no, and polite; "nej låt bli" goes on with a "leave it".
        return "not" if self.no_ & self.nots or nots.intersection(said_) or said_[:1] == search.words(" ".join(words))[:1] or self._reply(" ".join(said_)) == "no" or not self.no_.intersection(search.words(" ".join(words))) else "no"

    def _not(self, text):
        """"Don't switch it off": "not off". Where "no" and "not" are the same word it may also be "no, switch it off": "maybe off"."""
        if self.dense:
            return None
        words = search.words(text)
        if nots := self.nots.intersection(words):
            what = self._reply(" ".join(w for w in words if w not in nots and not (self.lang == "en" and w in ("t", "do"))))
            return f"{'not' if nots - self.no_ else 'maybe'} {what}" if what in ("on", "off", "stop") else None
        for i, w in enumerate(words if self.with_not else []):
            if not (m := self.with_not.fullmatch(w)):
                continue
            rest = [*words[:i], *words[i + 1:]]
            what = self._reply(" ".join([*words[:i], m[1], *words[i + 1:]])) or (self.plain.get(m[1]) if all(x in self.little or x in self.drop for x in rest) else None)
            if what in ("on", "off", "stop"):
                return f"not {what}"
        return None

    def _answer(self, text, asked, cm=None):
        either = "".join(search.words(text)) in EITHER
        if either and not PART.search(text.strip().rstrip(".!")):
            return None
        said = None if either else self._reply(text)
        parts = [said] if said else [self._reply(p) or self._not(p) for p in PART.split(text) if search.words(p)]
        if len(parts) > 1 and None in parts and len(more := [p for p in PART.split(text) if self._kept(search.words(p)) or self._reply(p)]) < len(parts):           # "please, ..."
            return self._answer(", ".join(more), asked, cm) if more else None
        if not self.dense and (len(parts) == 1 and parts[0] is None or len(parts) > 1 and None in parts):           # "yes switch it off", "ja ja": without a comma
            words = PART.sub(" ", text).split()
            heads = [(head, " ".join(words[:i]), " ".join(words[i:])) for i in range(1, len(words)) if (head := self._head(words[:i]))]
            split = [(head, self._reply(rest) or self._not(rest)) for head, _, rest in heads]
            # "Nem kell kikapcsolni", "dont switch it off": no "no" with an order behind it.
            denied = next((b for head, b in split if head == "not" and b in ("on", "off", "stop")), None)
            two = ["no", f"not {denied}"] if denied else next((["no" if a == "not" else a, b] for a, b in split if b), None)
            if two and two[0] == "either":
                if two[1] in ("on", "off", "stop"):
                    return None                 # "no apagar": is it "no, switch it off", or "do not"?
                two[0] = "no"
            parts = two or parts
            # "No section four off", without a comma.
            if not two and len(parts) == 1 and asked and (first := next((x for x in heads[:3] if x[0] != "either" or self.lang == "en"), None)):
                if first[0] == "not":               # "Nicht die Lenkung einschalten!"
                    deed = self._heard(first[2], False, None, True)
                    return False if deed and deed["id"] == asked else None
                text = f"{first[1]}, {first[2]}"
                parts = ["yes" if first[0] == "yes" else "no", None]
        if not parts:
            return None
        # "No, no lo apagues": behind a "no" the second one is a "not".
        parts = [p and p.replace("maybe", "not") if parts[0] == "no" and i else p for i, p in enumerate(parts)]
        means = {"yes": True, "no": False} | ({"stop": asked in RUNS} if asked else {"stop": False})
        if asked in AGAINST:
            means |= {"on": asked.endswith("-on") or asked == "sim-go", "off": asked.endswith("-off") or asked == "sim-stop"}
        if None in parts and parts[0] in ("yes", "no") and (first := PART.search(text)) and (rest := text[first.end():]).strip():
            deed = self._heard(rest, False, None, True)
            deed, much = (deed["id"], deed["cm"]) if deed and deed["sure"] else (None, None)
            if asked and deed and (deed == asked or parts[0] == "no" and (asked not in COUNTED or deed != AGAINST.get(asked))) and (deed != asked or much is not None and much != cm) and not (asked in RUNS and asked not in COUNTED and deed == AGAINST[asked]):
                return rest
            # "No, leave it on", "no, keep steering": whatever it is, it is no yes. An order behind it is looked at as one; "yes, switch the steering off" and "no, stop steering" say the same as was asked.
            if deed == asked and (parts[0] == "yes" or asked in RUNS):
                return True
            return False if parts[0] == "no" and (deed is None or asked in RUNS and deed == AGAINST[asked]) else None
        got = [(False if means.get(p[4:]) else None) if p and p.startswith("not ") else means.get(p) for p in parts]
        if None in got:
            return None
        if len(set(got)) == 1:
            return got[0]
        # "No, stop it!" and "no, switch it off!" mean the steering, and not the question. Nothing is started that way, and "yes, switch it on" is no answer to whether it is to be switched off.
        if asked not in RUNS or parts[0] != "no" or not all(got[1:]):
            return None
        # "No, that's fine" is a no: the words for yes say there that all is well. Only behind "no, yes" nobody knows.
        return True if {"stop", "off"} & set(parts[1:]) else None if "".join(search.words(text)).endswith(self.just_yes) else False

    def _reply(self, text):
        """Which of the short answers it is, the whole of it: "yes", "no", "on", "off", "stop"; or None."""
        if said := self.replies.get(signs(text)):
            return said
        words = search.words(text)
        for known in (words, self._kept(words)):
            if (key := "".join(known)) in self.plain:
                return self.plain[key]
        for more in self.also:
            for i in range(len(words) - len(more), -1, -1):
                if words[i:i + len(more)] == more:
                    words = words[:i] + words[i + len(more):]
        for known in (words, self._kept(words)):
            if said := self.plain.get("".join(known)):
                return said
        each = {self.plain.get(w) for w in words}
        return each.pop() if len(each) == 1 else None

    def _words_of(self, deed):
        return {w for d, way in self.ways.values() if d == deed for w in way}

    def nearly_no(self, text):
        """Is it a yes that sounds like a no: "do it" like "don't", or "csináld" like "ne csináld", of which the beginning was not heard?"""
        said = "".join(search.words(text))
        return bool(self.answer(text)) and any(off(said, no, 1) <= 1 or len(said) > SMALL and no.endswith(said) for no, yes in self.answers.items() if not yes)

    def nearly_off(self, text, asked, doubt):
        """"Switch it on" was heard, one word of it hardly, and with another word that sounds nearly like it the same would be "off"? "Kapcsold be" and "kapcsold le" are one sign apart. Only for what starts something."""
        if asked not in MOVES or self.dense or self._reply(text) != "on":
            return False
        words, doubt = search.words(text), {w for d in doubt for w in search.words(d)}
        others = {w for d in ("steer-off", "sections-off") for deed, way in self.ways.values() if deed == d for w in way} | {w for key in self.replies if self.replies[key] in ("off", "stop") for w in (search.plain(key),)}
        return any(self._reply(" ".join([*words[:i], other, *words[i + 1:]])) in ("off", "stop") for i, word in enumerate(words) if word in doubt for other in others
                   if other != word and (off(other, word, NEARLY) <= NEARLY or len(word) > SMALL and other.endswith(word)))          # of "deactivate" the beginning may not have been heard

    def _denied(self, kept):
        """Which "not" is in it. With another one it is no slip of the ear or the finger, but the opposite."""
        if self.dense:
            return frozenset(w for w in self.not_in if w in "".join(kept))
        return frozenset(self.nots.intersection(kept)) | {"-" for w in kept if self.with_not and (m := self.with_not.fullmatch(w)) and (m[1] in self.forms or w not in self.vocabulary and len(m[1]) > SMALL and any(off(v, m[1], 1) <= 1 for v in self.forms))}

    def _which(self, text, joined, m):
        """Is it which one, "the second section" and "section two", or how many, "two sections"? None: how many, but beside what is counted, where it may be either."""
        if m[1]:
            which = m[0] != m[1] or re.search(rf"(?<!\d){m[1]}\.(?=\s*\w)", text)
        else:
            which = m[2] not in self.many
        if self.dense:
            return bool(which) or joined[:m.start()].endswith("第") or bool(re.match(r"\w?目", joined[m.end():])) or (None if joined.startswith(SEVERAL, m.end()) else False)
        return bool(which) or (None if (not m[1] or int(m[1]) <= ONE_FORM.get(self.lang, 0)) and set(joined[m.end():].split()[:1]) & self.nouns else False)

    def _another_end(self, kept, deed):
        """Is it a way of this deed, but for the last sign of one word? "Moved the line", "moves the line": that is told, and no order."""
        return any(d == deed and len(way) == len(kept) and [abs(len(a) - len(b)) < 2 and a[:max(len(a), len(b)) - 1] == b[:max(len(a), len(b)) - 1] for a, b in zip(kept, way) if a != b] == [True] for d, way in self.ways.values())

    def _in_a_word(self, kept, deed):
        """Is it a way of this deed, but for one sign in one longer word? A small word more may be an "is": "the line's 5 cm to the left" tells where it is."""
        return any(d == deed and len(way) == len(kept) and [min(len(a), len(b)) > SMALL for a, b in zip(kept, way) if a != b] == [True] for d, way in self.ways.values())

    def _near(self, kept, long, most, hidden):
        """[(how many signs are wrong, deed), ...] of the ways that come so near, for each deed the nearest.
        Word by word, since one word more may be a "not"; in one piece only for words that were heard as one, or cut in two, and there one sign may be wrong."""
        said, near, seen, denied = "".join(kept), {}, {}, self._denied(kept)

        def word(a, b):
            if (a, b) not in seen:          # a thousand ways are made of a hundred words
                may = min(most, 1 + len(b) // 4)
                far = off(a, b, may)
                seen[a, b] = far if min(len(a), len(b)) > SMALL and far <= may else most + 1       # "on", "not", "left": right, or not at all
            return seen[a, b]

        for key, (deed, way) in self.ways.items():
            if (LONG in key) != long or abs(len(key) - len(said)) > most or deed in hidden or self.denies[key] != denied:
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

    def _alike(self, kept, hidden):
        """[(how many signs are wrong, deed), ...], the nearest first, of the whole sentence in one piece: heard badly, words run together or come apart.
        Of the deeds after the first only those that matter: as near as the first, or nearer than APART."""
        said, near = "".join(kept).replace(LONG, ""), {}
        size, nots, places = len(said), self._denied(kept), {}
        if self.dense or not LOOSE <= size:
            return []
        for i, c in enumerate(said):
            places[c] = places.get(c, 0) | 1 << i
        most = max(int(size * ALIKE), APART)
        signs, others = sum(self.bits.get(c, 0) for c in places), sum(c not in self.bits for c in places)
        for long in sorted(range(size - most, size + most + 1), key=lambda n: abs(n - size)):
            for its, key, deed in self.near_by.get((nots, long), ()):
                if deed in hidden:
                    continue
                # Each sign that only one of the two has is a mistake at least: most need no closer look.
                may = min(near.get(deed, most + 1), most + 1)
                if abs(long - size) < may and bin(its & ~signs).count("1") < may and bin(signs & ~its).count("1") + others < may and (far := apart(key, places, size)) < may:
                    near[deed] = far
                    most = min(most, max(far, APART))
        return sorted((far, deed) for deed, far in near.items() if far <= most)

    def _other(self, words, doubt, deed):
        """One of these words was hardly heard, and another one that sounds nearly like it would make another deed of it: "be" or "le", on or off. A number may always have been another one."""
        for i, word in enumerate(words):
            if word not in doubt:
                continue
            if any(c.isdigit() for c in word) or word in self.numbers or word in self.counts or any(len(n) > 1 and off(n, word, 1) == 1 for n in self.nots):          # "now" may have been "not", and "na" "ne"
                return True
            for other in self.vocabulary:
                if other != word and off(other, word, NEARLY) <= NEARLY:
                    for number in (self.length, self.count):
                        way = self.ways.get("".join(self._kept(number.sub(f" {LONG} ", " ".join([*words[:i], other, *words[i + 1:]])).split())))
                        if way and way[0] != deed:
                            return True
        return False

    def heard(self, text, inches=False, sim=None, doubt=(), view=False, faint=()):
        """{"id": deed, "cm": how far, or how many (COUNTED), or None, "sure": do it, or ask first}; None when it is no deed. sim: the simulator is on, or off; None where the page can not say.
        doubt: the words that the recogniser was not sure of; faint: those of them that it mostly guessed. view: the page can bring the map nearer and tilt it."""
        found = self._found(text, inches, sim, doubt, view, faint)
        if found and found["sure"] or not (less := self._less(text)):
            return found
        less, twice = less
        if again := self._found(less, inches, sim, doubt, view, faint):
            again["sure"] = again["sure"] and again["id"] not in MOVES and not (twice and again["id"] in ONCE) and (again["id"] in OFF or not any(c in text for c in ASKS))          # "sections off right now?"
        return again if again and again["sure"] else found or again

    def _less(self, text):
        """The same without "at once", and once when it was said twice: that is how one says it when it is urgent. (text, whether it was said twice), or None when there is nothing to leave out."""
        parts = []
        for part in PART.split(text):
            if self.dense:
                for w in sorted(("".join(w) for w in self.also), key=len, reverse=True):
                    part = part.replace(w, "")
                parts.append([part.strip()] if part.strip() else [])
                continue
            words = part.split()
            plain = ["".join(search.words(w)) for w in words]
            for more in self.also:
                for i in range(len(words) - len(more), -1, -1):
                    if plain[i:i + len(more)] == more:
                        del words[i:i + len(more)], plain[i:i + len(more)]
            parts.append(words)
        parts = [p for p in parts if search.words(" ".join(p))]
        same = lambda all_: len({"".join(search.words(" ".join(p))) for p in all_}) == 1
        twice = len(parts) > 1 and same(parts)
        words = parts[0] if twice else [w for p in parts for w in p]
        for n in (3, 2):
            if not twice and len(words) % n == 0 and len(words) > n and same([words[i:i + len(words) // n] for i in range(0, len(words), len(words) // n)]):
                words, twice = words[:len(words) // n], True
        less = " ".join(words)
        return (less, twice) if less and search.words(less) != search.words(text) else None

    def _found(self, text, inches, sim, doubt, view, faint):
        found = self._heard(text, inches, sim, view)
        if found and found["id"] in ("line-left", "line-right", "turn-left", "turn-right"):
            if self.too.intersection(search.words(text)) or any(t in text.lower() for t in TOO_IN.get(self.lang, ())):
                return None
            if self.lang in MAYBE_TOO and MAYBE_TOO[self.lang].search(text.lower()):
                found["sure"] = False
        if found and found["id"] not in OFF and self.lang in PAST and any(w[-1] in PAST[self.lang] and w not in self.written and search.plain(w) in self.vocabulary for w in re.findall(r"\w+", unicodedata.normalize("NFC", text).lower())):
            found["sure"] = False
        if found and found["sure"] and doubt and found["id"] not in OFF and self._other(self._words(text), {w for d in doubt for w in self._words(d)}, found["id"]):
            found["sure"] = False
        # From afar "contour" comes out as "steering", and "to me" as "to left". What moves the line or turns the tractor has to be heard well; the rest better than a guess.
        # The steering is let go at once all the same: of the two mistakes that one does the least harm.
        if found and found["sure"] and found["id"] not in OFF and self.things.intersection(w for f in (doubt if found["id"].startswith(("line-", "turn-")) else faint) for w in self._words(f)):
            found["sure"] = False
        return found

    def _words(self, text):
        """"right10 cm" is "right 10 cm", 2.5 stays one number, and "no. 3" is just 3."""
        text = self.sign.sub(" ", text)
        return search.words(re.sub(r"(?<=\d)[.,](?=\d)", "p", re.sub(r"(?<=[^\W\d_])(?=\d)", " ", text)))

    def _heard(self, text, inches, sim, view):
        hidden = (TRACTOR | {"sim-on", "sim-off"} if sim is None else set() if sim else TRACTOR) | (set() if view else VIEW)
        words, found, strange, bare, spare, torn = self._words(text), [], [], [], [], []
        if not words or len(words) > WORDS or len(text) > search.MOST:
            return None

        def length(m):
            if self.loose and m[2] and not m[4]:
                spare.extend([m.end()] * (self.numbers[m[2]] > 1))         # "a 7 centimetres"
                return m[0]
            torn.append(any(0 <= m.start() - end <= 4 for end in spare))
            unit = self.units.get(m[4], "in" if inches else "cm")
            strange.append(unit == "in" and not inches and self.metric)
            found.append(((float(m[1].replace("p", ".")) if m[1] else self.numbers[m[2]]) + (0.5 if m["half"] else 0)) * (2.54 if unit == "in" else 1))
            bare.append(not m[4])
            return f" {LONG} "

        if METRES.search(" ".join(words)):
            return None
        # "One" is a number, and a small word like any other: "put a flag here".
        tried = [(self._kept(words), None)]
        with_length = self.length.sub(length, " ".join(words))
        if any(torn):
            return None                     # "twenty", and then "five centimetres"
        if len(found) == 1 and 0 < found[0] <= MOST:
            tried.append((self._kept(with_length.split()), round(found[0], 2)))
        # Without spaces a word that is left out may have a number in it: 一下, "a little", is no one.
        asks, joined = any(c in text for c in ASKS), "".join(self._kept(words)) if self.dense else " ".join(words)
        # Each number for itself: in Urdu "two" is a part of "switch on", too.
        numbers = [(int(m[1]) if m[1] else self.counts[m[2]], m[2] in ARTICLES, self._which(text, joined, m), self._kept(f"{joined[:m.start()]} {LONG} {joined[m.end():]}".split())) for m in self.count.finditer(joined)]
        if not numbers and self.lang == "en":               # "skip a row": elsewhere "a" and "one" are the same word
            spoken = search.words(text)
            numbers = [x for x in ((1, True, False, self._kept([*spoken[:i], LONG, *spoken[i + 1:]])) for i, w in enumerate(spoken) if w == "a") if self.ways.get("".join(x[3]), ("",))[0] == "skip"]
        fits = [x for x in numbers if self.ways.get("".join(x[3]), ("",))[0] in COUNTED]
        many, article, counted = [x[0] for x in fits or numbers], any(x[1] for x in fits), fits[0][3] if len(fits) == 1 else numbers[0][3] if len(numbers) == 1 else None
        if counted and (way := self.ways.get("".join(counted))) and way[0] in COUNTED:
            which = (fits or numbers)[0][2]
            if way[0] == "skip" and which:
                return None                     # "skip the third row" is not "skip three rows"
            return {"id": way[0], "cm": many[0], "sure": not asks and not ((article or which is None) and way[0] != "skip") and not (way[0] in MOVES and any(w.startswith(TWIN) for w in counted))} if 0 < many[0] <= COUNTED[way[0]] else None
        for kept, cm in tried:
            if (way := self.ways.get("".join(kept))) and way[0] not in hidden and way[0] not in COUNTED:
                return {"id": way[0], "cm": cm, "sure": way[0] in OFF or not asks and not (cm and any(strange)) and not (way[0] in MOVES and any(w.startswith(TWIN) for w in kept))}          # inches where all else is metric: heard wrong, more likely
        # Nearly "the third section off": looked for before the rest, or "third" would be a mistake in "the sections off".
        if counted and not asks and (size := len("".join(counted))) >= SHORT and (order := self._near(counted, True, size // ASKED, hidden | set(ALL) - set(COUNTED))) and 0 < many[0] <= COUNTED[order[0][1]]:
            return None if len(order) > 1 and order[1][0] == order[0][0] or order[0][1] == "skip" and (fits or numbers)[0][2] else {"id": order[0][1], "cm": many[0], "sure": False}
        hidden |= set(COUNTED)
        kept, cm = tried[-1]
        size = len("".join(kept))
        if asks or size < SHORT or len(found) > 1:
            return None
        order = self._near(kept, cm is not None, size // ASKED, hidden)
        # "Switch off x section": the word that was heard wrong was the number of one, and all of them are not meant.
        lost = any(self.ways.get("".join([*kept[:i], LONG, *kept[i + 1:]]), ("",))[0] in COUNTED and not any(len(v) > 3 and off(v, w, 1) == 1 for v in self.all) for i, w in enumerate(kept))
        letting_go = bool(order) and order[0][1] in OFF and order[0][0] <= SLIP and not lost
        # Heard badly, a number is one only with its centimetres: "five metres" is no order. "One" without them is the small word, and a number that is left over was lost.
        alike = [] if found and bare[0] and found[0] != 1 or cm is None and any(c.isdigit() for w in kept for c in w) else self._alike(tried[0][0] if found and bare[0] else kept, hidden)
        if cm is not None and not (found and bare[0]):
            alike = [o for o in alike if o[1] in self.far]             # "5 cm" has no place in "the sections off"
        if not order and (order := [o for o in alike if o[0] <= size * ALIKE]) and bare == [True]:
            cm = None
        if not order or len(order) > 1 and order[1][0] == order[0][0]:
            return None             # as near to "on" as to "off"
        deed = order[0][1]
        if lost and deed in ("sections-on", "sections-off"):
            return None
        # "Slå på styringa" is near to "slå av styringen", too, but it has the word that makes it the opposite.
        if deed in AGAINST and not self.dense and (self._words_of(AGAINST[deed]) - self._words_of(deed)) & set(kept) and not (self._words_of(deed) - self._words_of(AGAINST[deed])) & set(kept):
            return None
        # A length that was lost must not become the usual step, unasked.
        plain = deed in LIGHT and (cm is not None and not any(strange) or not deed.startswith(("line-left", "line-right"))) and size >= PLAIN and alike and alike[0] == (1, deed) and (len(alike) < 2 or alike[1][0] > APART) and not (deed.startswith("line-") and self._another_end(kept, deed)) and (deed not in ("line-left", "line-right") or self._in_a_word(kept, deed))
        return {"id": deed, "cm": cm, "sure": letting_go or bool(plain) and not lost}
