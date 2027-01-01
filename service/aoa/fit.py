"""Fitting the parts on a tractor, and how they work. Everything said here was read in the drawings, the firmware or the makers' papers (docs/HARDWARE.md), and is chosen by rules: never made up.
What the driver has (knowledge/fit.json, "asks") is told by touch or in words, stays on this machine, and picks what is said."""
import re

from .deeds import ARTICLES
from .numbers import COMMA, DENSE, NO, NO_NOT, PARDON, POINT, SIGNS, WORD
from .said import fold, whole

STILL = 50          # degrees of the wheels: no sensor reads beyond STILL on a real axle (the firmware stops steering there, too)


def clean(have, asks):
    """What the page says that the driver has, without what is not known here."""
    return {k: v for k, v in have.items() if v in asks.get(k, ())} if isinstance(have, dict) else {}


VOWELS = "\u0900-\u0dff"                                  # Indian writings, where the sign of a vowel is no letter to \w
# The small computer in every box is called Teensy 4.1: that says nothing of the board.
COMPUTER = r"(?:te+n[sz]\w*|тинс\w*|тінс\w*|ティーン[シジ]ー?)"
TEENSY = re.compile(COMPUTER + r"(?:\s+[^\W\d]+)?\s*\d(?:[.,]\d)?(?!\d)")
STOPS = re.compile(r"[,;:!?()\n。、，；：！？؟،۔]|\.(?!\d)")          # a new part of the sentence: what is denied in one is not in the next
NEAR = 4                 # words, or 4 signs each where there are no spaces: so near a "no" belongs to what is named
# "Or" in all languages: "no motor or a valve" denies both, "no motor but a valve" only the motor.
OTHERS = frozenset("or nor oder noch of vagy se sem ou ni o ne sau nici ani lub czy nebo alebo ali niti или ни або чи ні eller tai eika ega voi arba nei vai veya hoac".split())
# Of what a number is, when it is no pin: "12 volts".
OF = re.compile(r"[\s\-\u2010-\u2013]*(?:(?:vol[tţțd]|wolt|vôn|вол[ьт]|વોલ્ટ|வோல்ட்|وولٹ|amp|ампер|એમ્પ|ஆம்ப|ایمپ|ohm|ом|watt|ma|mm|cm)\w*|%|°|ボルト|伏|アンペア|安)", re.I)
# "12 v", "5 в": volts, but for the languages in which that letter is the word "in": there only where nothing is said behind it.
SMALL = re.compile(r"(?<![\d.,])(3[.,]3|5|6|12|24|36|48)\s?[vвVВ](?=\s*(?:$|[,;:.!?)]))|(?<![\d.,])(12|24|5)\s?[vV](?=[-\u2010-\u2013]|\s(?!kon[ek]+tor|z[aá]str|z[aá]suv|ampseal|krab|box|vti[cč]|dopln))")
# What a number belongs to when it is no pin: "the 2 wire sensor", "CAN 2".
WIRES = re.compile(r"(?<![\d.,])[2-8][\s\u2010-\u2013-]*(?:wire|core\b|conductor|vezetek|eres\b|ad[er]r?ig|draht|fils?\b|hilos?\b|fili\b|fios?\b|fire\b|zylow|przewod|vodic|zilov|ziln|zic|жилен|жилн|жиль|провод|провід|дрот|leder|ledar|tradig|draad|aderig|johti|johdin|juhtme|laid|gysl|vadu\b|dzisl|telli|damar|day\b|線|芯|线|વાયર|તાર|வயர்|கம்பி|تار|وائر)")
CAN = re.compile(r"(?<!\w)(?:can|кан|कैन)(?:[\s-]*(?:bus\w*|шин\w*))?\s*[-:]?\s*[1-3](?![\d.,]|\s*\w*\s*\d)")
PLUS = r"(?:(?<!\w)(?:plus+z?|pliusas|arti|cong|(?:o|el|il)\s+(?:mas|mais|piu)|плюс|плус)\s*|(?:\+|プラス|પ્લસ|பிளஸ்|ப்ளஸ்|پلس)\s?)"
# "2 point 4", "二点四": one number, whatever is said between, for two numbers of one sign stand on both sides of it.
POINTS = "|".join(w.replace("|i|", "|") for w in dict.fromkeys((*POINT.values(), *COMMA.values()))) + "|点|點|phay|cham"
OR = re.compile(r"\s*(?:[^\W\d]{1,8}|[-\u2010-\u2013/,])?\s*\d+(?:[.,]\d+)?" + OF.pattern, re.I)          # "12 or 24 volts"
# A plug, and a row of its pins, in all languages: "the 23 pin plug" is none of the pins, and "the third pin in row 2" is not the third.
PLUG = re.compile("|".join(map(fold, """ampseal plug connector stecker steckverbinder buchse csatlakoz dugó dugasz connecteur prise fiche conector enchufe connettor spina ficha tomada wtyczk złącz gniazd разъем разъём штекер коннектор конектор роз'єм розʼєм роз’єм роз єм куплунг съединител konektor zástrčk priključ vtič utikač mufa mufă fișă stekker stik konnektor
    kontaktdon stickpropp liitin liitti pistoke pistik jungt kištuk savienotāj spraudn soket fiş phích giắc đầu コネクタ プラグ カプラ 插头 连接器 接头 插座 પ્લગ કનેક્ટર பிளக் கனெக்டர் இணைப்பி پلگ کنیکٹر""".split())))
# "I don't know if it is the 2.4 board": then it is not known. The box burns when the pins of the other one are taken.
UNSURE = re.compile("|".join(re.escape(fold(w)) for w in """don't know|dont know|do not know|not sure|no idea|unsure|maybe|perhaps|i think|nem tudom|nem tudni|nem biztos|talán|lehet hogy|lehet, hogy|azt hiszem|weiß nicht|weiss nicht|nicht sicher|keine ahnung|vielleicht|ich glaube|ich denke
    je ne sais pas|sais pas|pas sûr|peut-être|je crois|je pense|no sé|no estoy segur|quizá|tal vez|creo que|a lo mejor|não sei|não tenho certeza|não tenho a certeza|talvez|acho que|non so|non sono sicur|forse|credo|penso|nu știu|nu sunt sigur|poate|cred că
    nie wiem|nie jestem pew|może|chyba|nevím|nejsem si jist|možná|asi|neviem|nie som si ist|možno|ne vem|nisem prepričan|mogoče|morda|ne znam|nisam sigur|možda|valjda|не знам|не съм сигур|може би|мисля|не знаю|не уверен|не впевнен|может быть|наверное|мабуть|можливо|здається|кажется
    ved ikke|ikke sikker|måske|vet ikke|usikker|kanskje|jeg tror|vet inte|inte säker|kanske|jag tror|weet niet|niet zeker|misschien|ik denk|en tiedä|en ole varma|ehkä|luulen|ei tea|pole kindel|võib-olla|arvan|nežinau|nesu tikr|galbūt|gal |manau|nezinu|neesmu pārliecin|varbūt|laikam
    bilmiyorum|emin değil|belki|galiba|sanırım|không biết|không chắc|có lẽ|có thể|わからない|分からない|知らない|たぶん|多分|かもしれ|かな|不知道|不确定|不清楚|可能|也许|大概|ખબર નથી|ચોક્કસ નથી|કદાચ|தெரியாது|தெரியவில்லை|ஒருவேளை|معلوم نہیں|پتہ نہیں|شاید""".replace("\n    ", "|").split("|")))
# Other things that have a version: "AgOpenGPS version 4.3" says nothing of the board.
PROGRAM = re.compile(r"(?<!\w)(?:agopen\w*|agio|aog|windows|android|linux|firmware\w*|software\w*|szoftver\w*|program\w*|програм\w*|прошивк\w*|приложени\w*|aplikac\w*|alkalmazas\w*|app|receiver|vevo\w*|empfanger\w*|recepteur\w*|receptor\w*|ricevitore|odbiornik\w*|приемник\w*|приимач\w*|ontvanger|modtager\w*|mottak\w*|mottagar\w*|vastaanotin\w*|prijimac\w*|prijemnik\w*|sprejemnik\w*|f9p|um98\d|gps|gnss|tra[ck]tor\w*|трактор\w*)|アプリ|ソフト|ファームウェア|受信機|固件|软件|程序|接收机")
BESIDE = re.compile(r"[^\W\d]*[\W_]*(?:[^\W\d]+[\W_]+){0,2}[^\W\d]*[\W_]*")              # so near to it
# "Ne motor ne valf", "نہ موٹر نہ والو": once it is another word, twice it says no to both.
# "The fifth pin from the right": how he looks at the plug is not known, and the numbers stand on it.
SIDE = {"bg": "отдясно|отляво|от дясно|от ляво|отгоре|отдолу|отзад", "cs": "zprava|zleva|shora|zdola|odzadu|od konce", "da": "fra (?:højre|venstre|toppen|bunden|oven|neden|enden)", "de": "von (?:rechts|links|oben|unten|hinten)|vom ende", "en": "from the (?:right|left|top|bottom|end|back)|from (?:right|left|top|bottom)|counting (?:back|down)",
        "es": "(?:desde|por|empezando por) (?:la |el )?(?:derecha|izquierda|arriba|abajo|final)", "et": "paremalt|vasakult|ülevalt|alt poolt|lõpust", "fi": "oikealta|vasemmalta|ylhäältä|alhaalta|lopusta", "fr": "(?:partant|partir|depuis) (?:de )?(?:la |le )?(?:droite|gauche|haut|bas|fin)|(?:de|par) la (?:droite|gauche)|du (?:haut|bas)",
        "gu": "જમણેથી|ડાબેથી|ઉપરથી|નીચેથી|જમણી બાજુથી|ડાબી બાજુથી", "hr": "zdesna|slijeva|odozgo|odozdo|s desna|s lijeva|s kraja", "hu": "jobbról|balról|felülről|alulról|hátulról|a végéről", "it": "da (?:destra|sinistra|sopra|sotto)|dall'alto|dal basso|dalla (?:destra|sinistra|fine)", "ja": "右から|左から|上から|下から|後ろから", "lt": "iš (?:dešinės|kairės|viršaus|apačios|galo)", "lv": "no (?:labās|kreisās|augšas|apakšas|beigām)",
        "nl": "van (?:rechts|links|boven|onder|achter)|vanaf (?:rechts|links|boven|onder)", "no": "fra (?:høyre|venstre|toppen|bunnen|enden)|ovenfra|nedenfra", "pl": "od (?:prawej|lewej|góry|dołu|końca)", "pt": "(?:da|a partir da|pela) (?:direita|esquerda)|de (?:cima|baixo)|do fim", "pt-BR": "(?:da|a partir da|pela) (?:direita|esquerda)|de (?:cima|baixo)|do fim", "ro": "din (?:dreapta|stânga)|de la (?:dreapta|stânga|coadă|capăt)|de (?:sus|jos)",
        "ru": "справа|слева|сверху|снизу|с конца", "sk": "sprava|zľava|zhora|zdola|od konca", "sl": "z desne|z leve|od zgoraj|od spodaj|s konca", "sr": "zdesna|sleva|odozgo|odozdo|здесна|слева|одозго|одоздо", "sv": "från (?:höger|vänster|slutet)|uppifrån|nedifrån", "ta": "வலமிருந்து|இடமிருந்து|வலதிலிருந்து|இடதிலிருந்து|மேலிருந்து|கீழிருந்து", "tr": "sağdan|soldan|yukarıdan|aşağıdan|sondan", "uk": "справа|зліва|зверху|знизу|з кінця",
        "ur": "دائیں سے|بائیں سے|اوپر سے|نیچے سے", "vi": "từ (?:phải|trái|trên|dưới|cuối)|bên (?:phải|trái) (?:sang|qua)", "zh-Hans": "从(?:右|左|上|下|后)"}
SIDE = re.compile("|".join(("" if re.search(f"[{SIGNS}]", p) else r"(?<!\w)") + f"(?:{fold(p)})" for p in SIDE.values()))
# The ends of "the eleventh", where a language has more of them than the count tells.
CASES = {"pl": ("y", "ego emu ym a ą ej"), "cs": ("ý", "ého ému ém ým á é ou"), "sk": ("y", "eho emu om ym a u ej ej"), "ru": ("ый", "ого ому ым ом ая ую ое ой"), "uk": ("ий", "ого ому им ім а у ої ою е"), "bg": ("и", "ия ият а о")}
TWICE = {fold(w) for w in ("ne", "نہ", "na")}
SECOND = re.compile(r"(?<![\d.,])([24])[.,]\d(?!\d|[.,]\d)(?!\s?(?:m|cm|mm|v|a|в|а|м)(?![^\W\d]))")            # another version beside a board that was named: "the 2.4 or 4.5 board"
LETTER = r"[\w\u0900-\u0dff]"           # in Indian writings the sign of a vowel is no letter to \w
BEFORE, AFTER = rf"(?:(?<![\w{VOWELS}])|(?<=[{SIGNS}]))", rf"(?![\w{VOWELS}])"


def _sign(text):
    return re.search(f"[{SIGNS}]", text)


class Fit:
    """data: knowledge/fit.json; texts: knowledge/fit/<language>.json"""

    def __init__(self, data, texts, lang=""):
        self.data, self.texts, self.lang = data, texts, lang
        begins = lambda word: (r"(?<!\d)(?<!\d[.,])" if word[:1].isdigit() else "" if _sign(word) else BEFORE) + re.escape(fold(word))         # "4 board" is no part of "2.4 board"
        # "there": ends what a "not" behind it can be said of, "motor var valf yok"; only words that are not said with a "not" beside them
        self.no, self.no_after, self.there = ({fold(w) for w in texts["words"][k]} for k in ("no", "no-after", "there"))
        self.pull = re.compile("|".join(re.escape(fold(w)) for w in texts["words"]["pull"]))
        self.words = {w: re.compile("|".join(map(begins, all_))) for w, all_ in texts["words"].items() if all_}
        self.boards = {b: re.compile(rf"(?:{self.words[b].pattern})(?:[.,]\d(?!\d))?") for b in ("v4", "v2")}          # "AiO v4.5" is a v4
        # "Version 4.5", "AiO 2", "v5", "4.5-ös panel", or nothing but "4.5". With the word for the board only what is no whole number: "the board, 5 volts" is none.
        version, board = ("(?:" + "|".join(map(begins, texts["words"][w])) + (r")[^\W\d不没非无]{0,3}" if any(map(_sign, texts["words"][w])) else r")[^\W\d]*") for w in ("version", "board"))
        whole, part, end, small = r"([1-9])(?:[.,]\d)?", r"([1-9])[.,]\d", r"(?![.,]?\d)", r"(?:\s?(?!v\b|volt|в\b|вольт)[^\W\d]{1,4})?"
        self.version = [re.compile(p) for p in (rf"(?:{version}|{BEFORE}(?:aio|in one|v))[\s.:]*{whole}{end}", rf"{board}[\s.:]*{part}{end}", rf"(?<![\d.,]){whole}[.]?{small}\s*{version}", rf"(?<![\d.,]){part}{small}(?:\s+az?)?\s*{board}",
                                                rf"^\W*(?:[^\W\d]+\W+){{0,2}}{part}\W*$")]
        # Where only an accent keeps two numbers apart (Norwegian "åttende", the 8th, and "attende", the 18th), it counts.
        all_ = [(w, n) for n, words in enumerate(texts["count"], 1) for w in words.split("|") if w]
        if lang == "hu":                        # "a hatosra", "az ötödiken"
            all_ += [(w + e, n) for w, n in all_ if w[-1] in "sk" for e in "ra re ba be ban ben on en ön hoz hez höz ról ről ból ből t at et ot öt nál nél".split()]
        if lang in CASES:
            end, more = CASES[lang]
            all_ += [(w[:-len(end)] + e, n) for w, n in all_ if n > 10 and w.endswith(end) for e in more.split() if (w[:-len(end)] + e, n) not in all_]
        alike = {}
        for w, n in all_:
            alike.setdefault(fold(w), set()).add(n)
        twice = lambda w: len(alike[fold(w)]) > 1
        self.numbers = [(way, sorted(((way(w), n) for w, n in all_ if (way is not fold) == twice(w)), key=lambda x: -len(x[0]))) for way in (str.lower, fold)]

        # "Zwei und zwanzig", "двадцать втором": 21 to 23 in two words, whatever their ends are. "Twenty" alone would be another pin.
        stem = lambda w: re.escape(w[:max(3, len(w) - 3)]) + r"\w*" if len(w) > 4 else re.escape(w) + r"\w{0,2}" if len(w) > 2 else re.escape(w) + r"(?!\w)"
        self.teens = []
        for way in () if any(_sign(w) for w, _ in all_) else (str.lower, fold):
            words = {k: "|".join(stem(way(w)) for w, n in all_ if n == k and " " not in w) for k in (1, 2, 3, 20)}
            if words[20]:
                self.teens.append((way, [(re.compile(rf"(?<!\w)(?:(?:{words[20]})[\s-]+(?:[^\W\d]{{1,3}}\s+)?(?:{words[k]})|(?:{words[k]})\s+[^\W\d]{{1,3}}\s+(?:{words[20]}))"), 20 + k) for k in (1, 2, 3) if words[k]]))
        number = "(?:" + "|".join(re.escape(w) for w in sorted({fold(w) for w, _ in all_}, key=len, reverse=True)) + ")" + ("" if any(_sign(w) for w, _ in all_) else AFTER)
        one = "|".join(re.escape(w) for w in sorted({fold(w) for w, n in all_ if n < 10}, key=len, reverse=True))
        self.digit = {fold(w): n for w, n in all_ if n < 10}
        self.point = re.compile(rf"(?<![\w.,])(\d|{one})\s*(?:{POINTS})\s*(\d|{one})" + (r"(?![\d.,])" if any(_sign(w) for w, _ in all_) else r"(?![\w.,])"))
        # "2 4-es panel", "kettő négyes panel": the 2.4 with its point lost, or two boards
        self.lost = re.compile(rf"(?<![\w.,])(?:[2-9]|{'|'.join(re.escape(w) for w in sorted((w for w, n in self.digit.items() if n > 1), key=len, reverse=True))})[\s,]*(?:[^\W\d]{{1,3}}\s+)?$")
        # "Teensy pin 23": the small computer has pins of its own.
        pin = self.words["pin"].pattern
        self.own = re.compile(rf"{COMPUTER}(?:'s)?(?:\s*4[.,]\d(?!\d))?[\s-]*(?:(?:{pin})|(?:\d{{1,2}}(?![\d.,])\W?\w{{0,4}}|{number})\s+(?:{pin}))|(?:{pin})[^\W\d]*\W*\d{{1,2}}\W+(?:[^\W\d]{{1,3}}\W+){{0,2}}{COMPUTER}(?!\w|\s*\d(?![.,]\d)|\s*\d[.,]\d\s+[^\W\d])")

        row = "(?:" + "|".join((r"(?<![\w])" if not _sign(w) else "") + re.escape(fold(w)) + (AFTER if not _sign(w) or "\u0900" <= w[0] <= "\u0dff" else "(?![吗不么动驶])") for w in texts["words"]["row"]) + ")"
        self.row = re.compile(rf"{row}[\s.:#-]*(?:\d|{BEFORE}{number})|(?<![\d.,])\d{{1,2}}[\W_]{{0,2}}[^\W\d]{{0,3}}[\W_]?{row}|{BEFORE}{number}[\s-]*{row}")
        # "The 23 pin plug", "der 23-polige Stecker"; "контакт" without an end is the 23rd one.
        self.plugs = re.compile(rf"(?<![\d.,])23[\s\u2010-\u2013-]*(?:(?!контакт(?!\w))(?:{pin})|pol|пол)")

    def _pointed(self, text):
        """The folded text with "2 point 4" as 2.4."""
        digit = lambda w: w if w.isdigit() else str(self.digit[w])
        return self.point.sub(lambda m: f"{digit(m[1])}.{digit(m[2])}", text)

    def _board(self, text):
        """The boards that are named in it, as (board, begin, end), and the text without that, as long as before: a version is no pin."""
        blank = lambda m: (" . " if len(m[0]) > 2 else ". ")[:len(m[0])].ljust(len(m[0]))
        whole = text = TEENSY.sub(blank, text)
        said, lost = [], []
        number = lambda m: m[0][:1].isdigit() and not re.match(r"\d[.,]\d", m[0]) or any(m[0].startswith(w[:max(3, len(w) - 2)]) for w in self.digit)
        for board in ("v4", "v2"):
            said += [(board, *m.span()) for m in self.boards[board].finditer(text)]
            lost += [(m.start(), before.start()) for m in self.boards[board].finditer(text) if number(m) and (before := self.lost.search(text[:m.start()]))]
            text = self.boards[board].sub(blank, text)
        for way in self.version:
            if not said or way is self.version[0]:
                lost += [(m.start(), before.start()) for m in way.finditer(text) if number(m) and (before := self.lost.search(text[:m.start()]))]
                said += [({"4": "v4", "2": "v2"}.get(m[1], "else"), m.start(1) if way is self.version[-1] else m.start(), m.end()) for m in way.finditer(text)]           # "not the 4.5": the "not" is none of the number
                text = way.sub(blank, text)
        for at, begin in lost:
            text = text[:begin] + "." + " " * (at - begin - 1) + text[at:]
        return [x for x in said if not self._programs(whole, *x[1:]) and not any(x[1] == at for at, _ in lost)], text

    def _programs(self, text, begin, end):
        """Is it the version of a program or of another part, with no board or box named near it?"""
        start, stop = max([x.end() for x in STOPS.finditer(text[:begin])], default=0), end + len(STOPS.split(text[end:], maxsplit=1)[0])
        if self.words["board"].search(text[start:stop]) or re.search(r"(?<!\w)(?:aio|in one)", text[start:stop]):
            return False
        named = re.search(r"[^\W\d]{4,}", text[begin:end])              # "version 4.3", and not "v4": that is a board in nearly every mouth
        return any(m.end() <= begin and (BESIDE.fullmatch(text[m.end():begin]) if named else not re.search(r"[^\W\d]", text[m.end():begin])) or named and end <= m.start() and BESIDE.fullmatch(text[end:m.start()]) for m in PROGRAM.finditer(text, start, stop))

    def told(self, text, one=False):
        """{"frame": "joint", ...}: what the driver says that there is on the tractor. one: in a question like "Motor or valve?" neither is what there is."""
        text, out = self._pointed(re.sub("(?<!没)有", ",", " ".join(fold(text).split()))), {}
        hits, rest = self._board(text)
        if hits:
            hits = hits + [({"4": "v4", "2": "v2"}[m[1]], *m.span()) for m in SECOND.finditer(rest) if not OF.match(rest, m.end())]
        hits += [(w, *m.span()) for ask, ways in self.data["hear"].items() if ask != "board" for w in ways if w in self.words for m in self.words[w].finditer(text)]
        for _, _, end in hits:          # "szelep nincs motor van": the "not" belongs to the first, and the second is there
            if (no := re.compile(rf"{LETTER}*\s+((?:{LETTER}|')+)(\s+)").match(text, end)) and no[1] in self.no_after and (b := next((b for _, a, b in hits if a == no.end()), None)) and (word := re.compile(rf"{LETTER}*\s+({LETTER}+)").match(text, b)) and word[1] in self.there:
                text = text[:no.start(2)] + "," + text[no.start(2) + 1:]
        there = {w for w, begin, end in hits if self._there(text, begin, end, w, hits)}
        for ask, ways in self.data["hear"].items():         # the surer word stands first: a "Keya motor" is not just any motor
            said = [w for w in ways if w in there]
            # "I swapped the Keya for a valve", "before I had a motor": which of the two is there now is told by the order of the words in some languages and by their ends in others. Then nothing is noted.
            named = [(w, a, b) for w, a, b in hits if w in ways]
            two = len({"motor" if w == "keya" else w for w, *_ in named}) > 1
            if named and any(two or min(len(text[min(s.end(), b):max(a, s.start())].split()) for _, a, b in named) < 3 for s in self.words["swap"].finditer(text)) or two and self.words["once"].search(text):
                continue
            if ask == "board" and (len(said) > 1 or said and UNSURE.search(text)):
                continue                                    # one tractor has one box: which one is not certain, and a wrong pin burns it
            if said[:1] == ["keya"] and "motor" in said:
                said.remove("motor")
            if said and not (one and len(said) > 1):
                out[ask] = said[0]
        return out

    def _there(self, text, begin, end, what, hits):
        """Is it there, or is it named to say that it is not: "no Keya motor", "ein Ventil habe ich nicht"? And wheels that are driven are not steered."""
        for w, a, b in sorted(hits, key=lambda x: -x[1]):   # "hydraulic valve" is one name in two words
            if w == what and b <= begin and len(text[b:begin].split()) < 2 and not STOPS.search(text[b:begin]):
                begin = a
        whole, start = text, max([x.end() for x in STOPS.finditer(text[:begin])], default=0)
        stop = end + len(STOPS.split(text[end:], maxsplit=1)[0])
        if what == "other" and self.pull.search(text[start:stop]):
            return False
        for part, a, b in sorted(hits, key=lambda x: x[1]):    # the words of the parts do not count: "no hydraulic valve" is as near as "no valve"
            if part != what and start <= a and b <= begin and (between := whole[b:begin].split()):
                if OTHERS & set(between) and len(between) < 4 and not self._there(whole, a, b, part, hits):
                    return False
                start = b                                   # but what stands before another part is said of that one
            text = text[:a] + " " * (b - a) + text[b:]
        before, after = text[start:begin], text[end:stop]
        if _sign(whole[start:stop]):
            before, after = before.replace(" ", ""), after.replace(" ", "")
            other = bool(self.no) and any(end < a < stop for _, a, _ in hits)          # "电机没有阀有": the "not" may be of the second
            return not (any(w in before[-4 * NEAR:] for w in self.no) or not other and any(w in after[:4 * NEAR] for w in self.no_after))
        if self.lang == "tr" and re.match(r"s[uiü]z(?!\w)", whole[end:]):            # "motorsuz"
            return False
        if self.no & set(re.sub(rf"(?!{LETTER})[^\s']", " ", before).split()[-NEAR:]) or any(w in TWICE and whole.split().count(w) > 1 for w in before.split()[-2:]):
            return False
        for m in list(re.finditer(rf"(?:{LETTER}|')+", after))[:NEAR + 1]:          # a "not" behind it, but for that of another part: "a motor and not a valve"
            if m[0] in self.there:
                break
            if m[0] in self.no_after and not (self.no and any(end + m.end() <= a < stop for _, a, _ in hits)):
                return False
        return True

    def pin(self, text):
        """The number of a pin in a question, None when there is none, or more than one. "Twelve volts" are no pin, and "a motor" is not pin one."""
        if SIDE.search(fold(text)):
            return None
        if self.lang and (new := self._put_right(text)) is not None:
            return new or None
        for volts, sign in ((" volt", "Vv\u0412"), (" amp", "Aa\u0410")):         # "12 V" and "12v"; a small letter by itself is a word in many languages
            text = re.sub(rf"(?<=\d)(?:\s?[{sign[0]}{sign[2]}]|{sign[1]})(?![^\W\u3040-\u30ff\u4e00-\u9fff])", volts, text)
        text = SMALL.sub(lambda m: f"{m[1] or m[2]} volt", text)
        plain = self._pointed(whole(fold(text), "hu"))                  # "a tizen nyolcas láb"
        plain = WIRES.sub(lambda m: m[0] if self._behind(plain, m.start()) else " . ", re.sub(PLUS + r"\d+(?![\d.,])", " . ", CAN.sub(" . ", plain)))          # "where does the plus 12 go"
        text = plain if plain != fold(text) else text
        if self.own.search(fold(text)) or self.row.search(fold(text)):
            return None
        if self.plugs.search(fold(text)) and PLUG.search(fold(text)):               # "pin 18 of the 23 pin plug"
            rest = self.plugs.sub(" . ", fold(text))
            return self.pin(rest) if any(self._behind(rest, m.start()) for m in re.finditer(r"(?<![\d.,])\d+(?![\d]|[.,]\d)", rest)) else None
        text = rest if (rest := self._board(fold(text))[1]) != fold(text) else text
        named, words = self.words["pin"].search(fold(text)), len(WORD.findall(text))
        short = len(re.findall(r"[^\W_]", text)) <= 6 if _sign(text) else words <= 3
        digits = [m for m in re.finditer(r"(?<![\d.,])\d+(?![\d]|[.,]\d)", text) if not OF.match(text, m.end()) and not (OR.match(text, m.end()) and not self._behind(text, m.start()))]
        if named and any(self._at_pin(text, m) for m in digits):                # "I have 2 antennas, what is pin 7"
            digits = [m for m in digits if self._at_pin(text, m) or not re.match(r"\s[^\W\d]{4,}", text[m.end():])]
        # "The third pin on the 2 wire sensor": a number in digits that is not at the word for a pin counts only where none in letters is.
        said = self._in_words(text, True) if named and digits and not any(self._at_pin(text, m) for m in digits) else set()
        found = said or {int(m[0]) for m in digits}
        found = {n for n in found if named or short or n > 4}               # "the two cables", "2 motors"
        if not found and (named or short):
            found = self._in_words(text, named)
        return found.pop() if len(found) == 1 and 1 <= max(found) <= 23 else None

    def _put_right(self, text):
        """"Pin five, no, six" is the sixth; 0 when nobody knows which of the two, "pin öt nem hat", and None when nothing is put right."""
        sure, either, edge = "|".join(x for x in (NO.get(self.lang), PARDON.get(self.lang)) if x), NO_NOT.get(self.lang), ("", "") if self.lang in DENSE else (r"(?<!\w)", r"(?![\w\u0900-\u0dff])")
        plain, cut = fold(text), r"\s*[,.;:!…、，。–-]\s*"
        hits = [*re.finditer(rf"{edge[0]}(?:{sure}){edge[1]}", plain)] if sure else []
        hits += re.finditer(rf"(?<={'[,.;:!…、，。]'})\s*{edge[0]}(?:{either}){edge[1]}(?={cut})", plain) if either else []
        for m in reversed(hits):
            before, after = plain[:m.start()], re.sub(r"^[\s,.;:!…、，。–-]*(?:[^\W\d]{1,3}\s+){0,3}", "", plain[m.end():])
            pin = self.words["pin"].search(before)
            if pin and 0 < len(WORD.findall(after) or re.findall(r"\d+", after)) <= 6 and self.pin(before) and (new := self.pin(after if self.words["pin"].search(after) else f"{pin[0]} {after}")):
                return new
        return None

    def _in_words(self, text, named):
        """The numbers that are written in letters, and can be that of a pin."""
        found = set()
        for way, all_ in self.teens:
            for pattern, n in all_:
                if any(not OF.match(way(text), m.end()) and (not named or self._at_pin(way(text), m)) for m in pattern.finditer(way(text))):
                    found.add(n)
        for way, all_ in () if found else self.numbers:
            text, hits = way(text), []
            for word, n in all_:
                pattern = re.escape(word) if _sign(word) else BEFORE + re.escape(word) + AFTER
                new = [(m, n, word) for m in re.finditer(pattern, text)]
                hits += new
                text = re.sub(pattern, lambda m: " " + "." * (len(m[0]) - 2) + " " if len(m[0]) > 2 else "." * len(m[0]), text) if new else text
            good = [(m, n) for m, n, word in hits if not OF.match(text, m.end()) and (self._at_pin(text, m) if named else fold(word) not in ARTICLES)]
            found |= {n for _, n in good}
            # "Pins five to eight", "az ötös és a hatos láb": more than one
            found |= {n for m, n, word in hits if fold(word) not in ARTICLES and named and not OF.match(text, m.end()) and any(re.fullmatch(r"\s*(?:[^\W\d]{1,4}\s+){1,2}|\s*[-,/]\s*", text[min(m.end(), x.end()):max(m.start(), x.start())]) for x, _ in good if x.start() != m.start())}
        return {n for n in found if 1 <= n <= 23}

    def _behind(self, text, at):
        """Does the word for a pin stand right before it? "Pin 5 and 12 volts" names a pin."""
        return any(re.fullmatch(r"[^\W\d]*[\W_]*", fold(text)[p.end():at]) for p in self.words["pin"].finditer(fold(text)[:at]))

    def _at_pin(self, text, m):
        """Does a number that was said as a word belong to the word for a pin? "Pin eighteen", "the eighteenth pin", and not "which pin do the two cables go to"."""
        for p in self.words["pin"].finditer(fold(text) if len(fold(text)) == len(text) else text):
            between = text[p.end():m.start()] if p.end() <= m.start() else text[m.end():p.start()] if m.end() <= p.start() else ""
            if len(between) <= 4 if _sign(p[0]) else len(between.split()) <= 1:
                return True
        return False

    def _line(self, code):
        mark, code = ("look", code[1:]) if code[0] == "!" else ("", code)
        return [mark, self.texts["points"][code]]

    def mine(self, have):
        """What is known of the tractor, for the first line of an answer that depends on it."""
        t = self.texts["talk"]
        return f"{t['mine']}: " + ", ".join(t[have[k]] for k in self.data["asks"] if k in have and k != "board") if any(k != "board" for k in have) else ""

    def lines(self, id_, have):
        """What belongs to an answer: everything, or, when it is known what the tractor has, only what fits it."""
        points = self.data["points"].get(id_, [])
        fits = lambda when: all(k not in have or have[k] in v for k, v in when.items())
        depends = any(k in have for _, *when in points for w in when for k in w)
        return ([["", self.mine(have)]] if depends and self.mine(have) else []) + [self._line(code) for code, *when in points if not when or fits(when[0])]

    def plan(self, have, answers):
        """What goes where, in the order in which it is done; answers: the text of each question of this subject."""
        fits = lambda when: all(have.get(k) in v for k, v in when.items())
        return [["", f"{self.texts['talk'][code[5:]]}: {answers[code[1:]]}"] if code[0] == "@" else self._line(code) for code, *when in self.data["plan"] if not when or fits(when[0])]

    def plug(self, have, pin=None):
        """The pins of the big plug for the page to draw, and what is to be said when one was asked for. Which board it is has to be known: a wrong pin burns the electronics."""
        t, boards = self.texts["plug"], self.data["plug"]
        out = {"text": {k: t[k] for k in ("side", "which", "unknown", "pin", "sure")}, "pins": {b: [[g, t[code]] for g, code in all_] for b, all_ in boards.items()}, "names": {b: self.texts["talk"][b] for b in (*boards, "else")}}
        if pin:
            name, board = t["pin"].replace("{n}", str(pin)), have.get("board")
            said = {b: out["pins"][b][pin - 1][1] for b in boards}
            out["pin"] = pin
            said = {b: s if s[-1] in ".!。！।۔" else s + "." for b, s in said.items()}
            if board in said:
                out["said"] = f"{name}: {said[board]}"
            elif len(set(said.values())) == 1 and board != "else":
                out["said"] = f"{name}: {said['v4']}"
            else:
                out["said"] = f"{name}. " + (t["unknown"] if board == "else" else " ".join(f"{out['names'][b]}: {s}" for b, s in said.items()))
        return out

    def box(self, state):
        """What the modules tell just now. Only what the program's page has: nothing is guessed."""
        t, box = self.texts["box"], state.get("box") or {}
        number = lambda k, most: box[k] if type(box.get(k)) in (int, float) and abs(box[k]) <= most else None
        side = lambda n: f"\u2066◄ {-n:.1f}°\u2069" if n <= -0.05 else f"\u2066{n:.1f}° ►\u2069" if n >= 0.05 else "\u20660.0°\u2069"
        steer, out = (state.get("modules") or {}).get("steer"), []
        if state.get("sim"):
            out.append(["look", t["sim"]])
        elif steer is False:
            return [["bad", t["silent"]]]
        elif steer:
            out.append(["good", t["answers"]])
        if (n := number("angle", 400)) is not None:
            out.append(["bad", t["angle-far"].replace("{n}", side(n))] if abs(n) > STILL else ["", t["angle"].replace("{n}", side(n))])
        if (n := number("roll", 90)) is not None:
            out.append(["", t["roll"].replace("{n}", side(n))])
        elif not state.get("sim") and "box" in state:
            out.append(["look", t["no-roll"]])
        for name, most in (("pwm", 255), ("load", 100)):
            if (n := number(name, most)) is not None:
                out.append(["", t[name].replace("{n}", f"\u2066{abs(n) / most:.0%}\u2069".replace("%", " %"))])
        return out + ([["", t["more"]]] if "box" in state and not state.get("sim") else [])
