"""The sums of the field: hectares from length and width, litres per hectare from a nozzle, kilos of seed. Worked out by rule, never by a model. What was said fills the card, and the driver sees every
number that it was worked out with, and can put it right."""
import math

import re

from .aloud import front
from .deeds import NOT, NOT_IN
from .numbers import DENSE, DOT, NO_UNIT, WORD, Units, digits
from .said import fold

# How much one of each is of the first.
KINDS = {
    "long": {"m": 1, "km": 1000, "cm": 0.01, "ft": 0.3048, "in": 0.0254, "mi": 1609.344}, "short": {"cm": 1, "mm": 0.1, "m": 100, "in": 2.54, "ft": 30.48},
    "area": {"ha": 1, "m²": 1e-4, "ac": 0.40468564, "km²": 100}, "speed": {"km/h": 1, "mph": 1.609344, "m/s": 3.6}, "tank": {"l": 1, "m³": 1000, "gal": 3.785411784}, "flow": {"l/min": 1, "gal/min": 3.785411784},
    "spray": {"l/ha": 1, "gal/ac": 9.35396}, "mass": {"kg": 1, "g": 0.001, "t": 1000, "lb": 0.45359237}, "heavy": {"t": 1, "kg": 0.001, "lb": 0.00045359237}, "light": {"g": 1, "kg": 1000, "lb": 453.59237},
    "spread": {"kg/ha": 1, "t/ha": 1000, "lb/ac": 1.12085}, "time": {"h": 1, "min": 1 / 60, "s": 1 / 3600}, "seconds": {"s": 1, "min": 60}, "part": {"%": 1}, "count": {"": 1}, "rain": {"mm": 1, "in": 25.4},
    "gain": {"ha/h": 1, "ac/h": 0.40468564}, "crop": {"t/ha": 1, "kg/ha": 0.001, "lb/ac": 0.00112085}, "slant": {"°": 1}, "water": {"m³": 1, "l": 0.001, "gal": 0.003785411784}, "burn": {"l/ha": 1, "gal/ac": 9.35396}}
# "Ten kilometres" is a speed where a speed is asked for, and "two hundred litres" what goes on a hectare.
MEANT = {"speed": {"km": "km/h", "mi": "mph", "m": None}, "spray": {"l": "l/ha", "gal": "gal/ac"}, "spread": {"kg": "kg/ha", "t": "t/ha", "lb": "lb/ac"}, "flow": {"l": "l/min", "gal": "gal/min"}}
# So much of something on an area: what is measured, and of what the first of the kind is one. "20 kilos per decare" is worked out from that, and so is any other area that a country has.
RATES = {"spray": "tank", "burn": "tank", "spread": "mass", "crop": "heavy"}
PER = {"plants": "ha", "seeds": "m²"}          # these are counted, on so much: said of another area they are worked over
FIRST = {"sum-slope": ("along", "rise"), "sum-passes": ("field", "width"), "sum-slip": ("free", "pull"), "sum-dry": ("wet", "dry")}           # the first can not be less than the second
ACROSS = "diamet диамет діамет ø ⌀ durchmess".split()          # known everywhere, beside the language's own word
RADII = [*map(fold, "radi|rayon|raggio|raza|raio|радиус|радіус|полупреч|sugar|halbmess|polomer|promien|poluprec|polmer|yarıçap|yaricap|spindul|raadius|säde|säteen|straal|bán kính|半径|ત્રિજ્યા|ஆரம்|نصف قطر".split("|"))]
RADIUS = re.compile(r"(?<!\w)(?:" + "|".join(w for w in RADII if w != "半径") + ")|半径")          # half of what goes across
# Words for putting one number in the place of another, beside "not": "400 instead of 300", "change 300 to 400".
CHANGE = {"en": "instead|chang|correct|wrong|should be|it was|make the", "de": "statt|anstatt|falsch|ander|korrigier", "hu": "helyett|rossz|valtoztas|cserel|modosit|javits|ird at", "fr": "au lieu|faux|remplac|chang|corrig", "es": "en vez|en lugar|cambi|corrig", "it": "invece|sbagliat|al posto|cambi|corregg", "pt": "em vez|muda|mude|alter|troca|corrig", "pt-BR": "em vez|muda|mude|alter|troca|troque|corrig", "ro": "in loc|schimb|corect", "nl": "in plaats|verander|wijzig",
          "da": "i stedet|aendr|ret ", "no": "i stedet|endre|rett ", "sv": "i stallet|istallet|andra|ratta", "pl": "zamiast|zmien|popraw", "cs": "misto|zmen|oprav", "sk": "namiesto|zmen|oprav", "sl": "namesto|spremen|poprav", "hr": "umjesto|promijen|isprav", "sr": "umesto|promen|isprav", "bg": "вместо|промен|поправ|смен", "ru": "вместо|измен|помен|исправ", "uk": "замість|змін|помін|виправ", "lt": "vietoj|pakeis|pataisy",
          "lv": "nevis|vieta|nomain|main|izlabo", "et": "asemel|muuda|paranda", "fi": "sijaan|sijasta|vaihda|muuta|korjaa", "tr": "yerine|degistir|duzelt|yap|yanlis", "gu": "બદલ|નહિ|ખોટ", "ta": "பதிலாக|மாற்ற|அல்ல|தவறு", "ur": "بجائے|بدل|غلط", "vi": "thay|đoi|sua|sai", "ja": "ではなく|じゃなく|でなく|代わり|変え|直し", "zh-Hans": "不是|而是|改成|改为|换成|代替"}
# The beginnings of other words for how long, how wide and how high something is: "200 wide and 400 long".
LIKE = {"bg": "дълъг дълг дълж|широк шир|висок висо", "cs": "dlouh delk|sirok sirk|vysok vysk", "da": "lang læng|bred|høj", "de": "lang läng|breit|hoch höh", "en": "long length|wide width|high height tall deep", "es": "larg longitud|anch|alt", "et": "pikk|lai|kõrg", "fi": "pitk pituu|leve|korke", "fr": "long|larg|haut", "gu": "લાંબ લંબ|પહોળ|ઊંચ",
        "hr": "dug dulj duž|širok širin|visok visin", "hu": "hossz|széles|magas", "it": "lung|larg|alt", "ja": "長|幅 横|高", "lt": "ilg|plot plač|aukšt", "lv": "gar|plat|augst", "nl": "lang leng|breed bred|hoog hog", "no": "lang leng|bred brei|høy", "pl": "dług|szerok|wysok", "pt": "comprid compriment|larg|alt", "pt-BR": "comprid compriment|larg|alt", "ro": "lung|lat lăț|înalt înălț",
        "ru": "длин|широк шири|высок высот", "sk": "dlh dĺž|širok šírk|vysok výšk", "sl": "dolg dolž|širok širin|visok višin", "sr": "dug duž|širok širin|visok visin", "sv": "lång läng|bred|hög höj", "ta": "நீள|அகல|உயர", "tr": "uzun boy|geniş eni|yüksek", "uk": "довж довг|широк шири|висок висот", "ur": "لمب|چوڑ|اونچ", "vi": "dài|rộng|cao", "zh-Hans": "长|宽|高"}
LIKE = {lang: [set(map(fold, w.split())) for w in all_.split("|")] for lang, all_ in LIKE.items()}
CHANGE = {lang: re.compile(("" if lang in DENSE else r"(?<!\w)") + f"(?:{fold(all_)})") for lang, all_ in CHANGE.items()}
NOT_AFTER = {"tr", "ta", "gu", "ur", "ja"}            # "300 değil 400": the "not" stands behind what is wrong
INSTEAD = {"en": "instead of", "de": "statt|anstatt", "fr": "au lieu de", "es": "en vez de|en lugar de", "it": "invece di|al posto di", "pt": "em vez de", "pt-BR": "em vez de", "ro": "in loc de", "nl": "in plaats van", "da": "i stedet for", "no": "i stedet for", "sv": "i stallet for|istallet for", "pl": "zamiast", "cs": "misto", "sk": "namiesto", "sl": "namesto",
           "hr": "umjesto", "sr": "umesto", "bg": "вместо", "ru": "вместо", "uk": "замість", "vi": "thay vi"}          # before the one that goes; in the others behind it
INSTEAD_AFTER = {"hu": "helyett", "tr": "yerine", "lt": "vietoj", "lv": "vieta", "et": "asemel", "fi": "sijaan|sijasta", "gu": "બદલે|ના બદલે", "ta": "பதிலாக", "ur": "کی بجائے|کے بجائے", "ja": "の代わり|ではなく|じゃなく|でなく"}
INTO = {"it": "in", "nl": "in", "de": "in", "ro": "in"}             # "cambia 300 in 400": no inches
# "50 metres more" is not the new length, and of what it is more nobody said.
MORE = {"en": "more|longer|wider|higher|less|shorter|narrower|add|plus|minus", "hu": "meg(?= \\d)|tobb|hosszabb|szelesebb|magasabb|kevesebb|rovidebb|keskenyebb|plusz|minusz|adj hozza", "de": "mehr|langer|breiter|hoher|weniger|kurzer|schmaler|plus|minus|dazu", "fr": "de plus|plus|moins|ajoute", "es": "mas|menos|anad|agreg|sum", "it": "in piu|piu|meno|aggiung",
        "pt": "mais|menos|acrescent|adicion|som", "pt-BR": "mais|menos|acrescent|adicion|som", "ro": "mai mult|mai putin|mai lung|mai lat|adaug|plus|minus", "nl": "meer|langer|breder|hoger|minder|korter|smaller|erbij|plus|min", "da": "mere|laengere|længere|bredere|mindre|kortere|plus|minus|laeg|læg", "no": "mer|lengre|bredere|mindre|kortere|smalere|pluss|minus|legg til",
        "sv": "mer|langre|bredare|mindre|kortare|smalare|plus|minus|lagg till", "pl": "wiecej|dluzsz|szersz|mniej|krotsz|wezsz|dodaj|plus|minus", "cs": "vic|vice|delsi|sirsi|min|mene|kratsi|uzsi|pridej|plus|minus", "sk": "viac|dlhsi|sirsi|menej|kratsi|uzsi|pridaj|plus|minus", "sl": "vec|daljs|sirs|manj|krajs|ozj|dodaj|plus|minus", "hr": "vise|duz|dulj|sir|manje|krac|uz|dodaj|plus|minus",
        "sr": "vise|duz|sir|manje|krac|uz|dodaj|plus|minus", "bg": "повече|по-дълг|по-широк|по-малко|по-къс|добави|плюс|минус", "ru": "больше|длиннее|шире|меньше|короче|уже|добавь|плюс|минус|еще", "uk": "більше|довше|ширше|менше|коротше|вужче|додай|плюс|мінус|ще", "lt": "daugiau|ilgesn|platesn|maziau|trumpesn|siauresn|pridek|plius|minus", "lv": "vairak|garak|platak|mazak|isak|saurak|pieliec|plus|minus",
        "et": "rohkem|pikem|laiem|vahem|luhem|kitsam|lisa|pluss|miinus", "fi": "enemman|lisaa|pidempi|leveampi|vahemman|lyhyempi|kapeampi|plus|miinus", "tr": "daha|fazla|eksik|ekle|arti|eksi", "gu": "વધુ|વધારે|ઓછ|ઉમેર", "ta": "கூடுதல|அதிக|குறை|சேர்", "ur": "زیادہ|مزید|کم|جمع", "vi": "them|nua|dai hon|rong hon|it hon|ngan hon|bot", "ja": "もっと|長く|広く|短く|狭く|足し|増や|減ら|プラス|マイナス", "zh-Hans": "再加|加上|多|更长|更宽|减|少|短"}
INSTEAD, INSTEAD_AFTER, MORE = ({lang: re.compile(("" if lang in DENSE else r"(?<!\w)") + f"(?:{fold(all_)})") for lang, all_ in table.items()} for table in (INSTEAD, INSTEAD_AFTER, MORE))
# "4 trailers of 10 tonnes"
OF_EACH = {"en": "of|with|at|a|each", "de": "zu|mit|a|von|je", "fr": "de|a", "es": "de|con", "it": "da|di|con", "pt": "de|com", "pt-BR": "de|com", "nl": "van|met|a", "da": "a|med|pa", "no": "a|med|pa", "sv": "a|med|pa", "pl": "po", "cs": "po", "sk": "po", "sl": "po", "hr": "po|od", "sr": "po|od", "bg": "по", "ru": "по", "uk": "по", "ro": "de|cu|a", "lt": "po", "lv": "pa"}
BASES = (0.001, 0.01, 0.1)           # ha: "5 kg on 100 m2", "50 kg on 1000 m2" say how much goes on one
CLOSE = 12              # signs: so near its word a number without a unit is of that field: "area 40"
WORDS, STOP = 3, 20        # with so many other words a number without a unit is one for the card; a comma keeps two words so many signs apart
METRIC = {"long": "m", "short": "cm", "area": "ha", "speed": "km/h"}
INCHES = {"long": "ft", "short": "in", "area": "ac", "speed": "mph", "tank": "gal", "flow": "gal/min", "spray": "gal/ac", "mass": "lb", "spread": "lb/ac", "gain": "ac/h", "crop": "lb/ac", "rain": "in", "water": "gal", "burn": "gal/ac", "heavy": "lb"}
SAME = [("ha", "ac"), ("m²", "ha"), ("km²", "ha"), ("m", "ft"), ("cm", "in"), ("mm", "in"), ("km", "mi"), ("km/h", "mph"), ("m/s", "km/h"), ("l", "gal"), ("l/ha", "gal/ac"), ("m³", "l"), ("kg", "lb"), ("g", "kg"), ("t", "kg"), ("kg/ha", "lb/ac"), ("t/ha", "kg/ha"), ("bar", "psi")]
SIZES = [dict(all_) for name, all_ in KINDS.items() if name not in ("count", "part", "slant", "gain")] + [{"bar": 1, "psi": 0.0689476}]


# id: ([(field, kind, least, most)], what comes out: {name in the sentence: (number, kind)})
def _seed(seeds, grain, comes): return {"a": (seeds * grain / comes, "spread")}
def _tank(tank, spray, area): return {"a": (tank / spray, "area"), "b": (math.ceil(round(area * spray / tank, 6)), "count"), "c": (area * spray, "tank")}
def _slope(rise, along): return {"a": (100 * rise / along, "part"), "b": (math.degrees(math.atan(rise / along)), "slant")}


SUMS = {
    "sum-area": ([("length", "long", 1, 50000), ("width", "long", 1, 50000)], lambda length, width: {"a": (length * width / 1e4, "area")}),
    "sum-triangle": ([("base", "long", 1, 50000), ("height", "long", 1, 50000)], lambda base, height: {"a": (base * height / 2e4, "area")}),
    "sum-gain": ([("speed", "speed", 0.1, 60), ("width", "long", 0.2, 100)], lambda speed, width: {"a": (speed * width / 10, "gain")}),
    "sum-time": ([("area", "area", 0.01, 10000), ("speed", "speed", 0.1, 60), ("width", "long", 0.2, 100)], lambda area, speed, width: {"a": (area * 10 / speed / width, "time")}),
    "sum-passes": ([("field", "long", 1, 50000), ("width", "long", 0.2, 100)], lambda field, width: {"a": (math.ceil(round(field / width, 6)), "count")}),
    "sum-speed": ([("way", "long", 1, 10000), ("time", "seconds", 1, 7200)], lambda way, time: {"a": (3.6 * way / time, "speed")}),
    "sum-seed": ([("seeds", "count", 1, 2000), ("grain", "light", 0.1, 2000), ("comes", "part", 1, 100)], _seed),
    "sum-plants": ([("plants", "count", 1000, 5000000), ("row", "short", 5, 300)], lambda plants, row: {"a": (1e8 / plants / row, "short")}),
    "sum-spray": ([("flow", "flow", 0.05, 20), ("speed", "speed", 0.5, 40), ("gap", "short", 5, 300)], lambda flow, speed, gap: {"a": (6e4 * flow / speed / gap, "spray")}),
    "sum-nozzle": ([("spray", "spray", 10, 2000), ("speed", "speed", 0.5, 40), ("gap", "short", 5, 300)], lambda spray, speed, gap: {"a": (spray * speed * gap / 6e4, "flow")}),
    "sum-tank": ([("tank", "tank", 10, 40000), ("spray", "spray", 10, 2000), ("area", "area", 0.01, 10000)], _tank),
    "sum-spread": ([("mass", "mass", 0.01, 50000), ("width", "long", 0.2, 100), ("way", "long", 1, 10000)], lambda mass, width, way: {"a": (mass * 1e4 / width / way, "spread")}),
    "sum-feed": ([("need", "spread", 1, 1000), ("holds", "part", 0.1, 100)], lambda need, holds: {"a": (100 * need / holds, "spread")}),
    "sum-all": ([("each", "spread", 0.1, 100000), ("area", "area", 0.01, 10000)], lambda each, area: {"a": (each * area, "mass")}),
    "sum-crop": ([("mass", "heavy", 0.01, 100000), ("area", "area", 0.01, 10000)], lambda mass, area: {"a": (mass / area, "crop")}),
    "sum-dry": ([("mass", "heavy", 0.001, 100000), ("wet", "part", 1, 95), ("dry", "part", 1, 95)], lambda mass, wet, dry: {"a": (mass * (100 - wet) / (100 - dry), "heavy"), "b": (mass - mass * (100 - wet) / (100 - dry), "heavy")} if wet >= dry else None),
    "sum-slip": ([("free", "long", 1, 1000), ("pull", "long", 1, 1000)], lambda free, pull: {"a": (100 * (free - pull) / free, "part")} if free >= pull else None),
    "sum-slope": ([("rise", "long", 0.01, 5000), ("along", "long", 0.1, 50000)], _slope),
    "sum-fuel": ([("tank", "tank", 0.1, 10000), ("area", "area", 0.01, 10000)], lambda tank, area: {"a": (tank / area, "burn")}),
    "sum-round": ([("across", "long", 0.1, 100), ("length", "long", 0.1, 200)], lambda across, length: {"a": (math.pi / 4 * across * across * length, "water")}),
    "sum-rain": ([("rain", "rain", 0.1, 1000), ("area", "area", 0.01, 10000)], lambda rain, area: {"a": (rain * area * 10, "water"), "b": (rain, "count")}),
    "sum-units": ([], None)}
SIGNS = list(dict.fromkeys(u for all_ in SIZES for u in all_)) + ["%", "°C", "°F", "°"]


def written(n, lang):
    """A number as one writes it there, as exactly as anybody needs it."""
    n = round(n * (1 + 1e-12), 0 if abs(n) >= 100 else 1 if abs(n) >= 10 else 2 if abs(n) >= 0.1 else 4)
    text = f"{n:.4f}".rstrip("0").rstrip(".")
    return text if lang in DOT else text.replace(".", ",")


class Sums:
    """texts: knowledge/sums/<language>.json"""

    def __init__(self, texts, lang, count=()):
        """count: the words for 1 to 16, as in knowledge/deeds: "two||second"."""
        self.texts, self.lang = texts, lang
        self.own = {u: (x["is"], x["of"]) for u, x in texts.get("own", {}).items()}            # measures that only this country has
        self.units = Units({u: x if isinstance(x, list) else [x] for u, x in texts["units"].items()} | {u: x["words"] for u, x in texts.get("own", {}).items()}, SIGNS + list(self.own), lang,
                           [*KINDS["area"], *(u for u, (_, of) in self.own.items() if of in KINDS["area"])], {w: n for n, all_ in enumerate(count, 1) for w in all_.split("||")[0].split("|")})
        self.areas = [*KINDS["area"], *(u for u, (_, of) in self.own.items() if of in KINDS["area"])]
        self.names = {id_: self._names(id_) for id_ in SUMS if id_ in texts.get("sums", {})}

    def _names(self, id_):
        """{field: [the beginnings of the words that name it, and none of the others]}"""
        stem = lambda w: w[:-2] if len(w) > 5 else w
        words = {f: {stem(w) for w in WORD.findall(fold(name)) if len(w) > (0 if self.lang in DENSE else 3) or w == fold(name)} for f, name in self.texts["sums"][id_]["names"].items()}
        if "across" in words:
            words["across"] |= set(ACROSS) | {w for w in RADII if w != "sugar" or self.lang == "hu"}
        for f, more in zip(("length", "width", "height"), LIKE.get(self.lang, ())):
            f = "length" if f == "height" and id_ == "sum-round" else f
            if f in words and not any(w.startswith(m) or m.startswith(w) or self.lang in DENSE and m in w for g, all_ in words.items() if g != f for w in all_ for m in more):
                words[f] |= more
        measure = lambda w: any(m[0].startswith(w) for m in self.units.all)             # "Litres per hectare"
        return {f: [w for w in all_ if not measure(w) and not any(w in more for g, more in words.items() if g != f)] for f, all_ in words.items()}

    def _in(self, kind, unit):
        """What one of a unit is in the first of its kind, None when it is something else."""
        unit = MEANT.get(kind, {}).get(unit, unit)
        if unit in KINDS[kind]:
            return unit, KINDS[kind][unit]
        if unit in self.own and self.own[unit][1] in KINDS[kind]:
            return unit, self.own[unit][0] * KINDS[kind][self.own[unit][1]]
        if kind in RATES and unit:                      # "5 quintals per hectare"
            much, _, area = unit.partition("/")
            much, area = self._in(RATES[kind], much), self._in("area", area or "ha")
            if much and area:
                return f"{much[0]}/{area[0]}", much[1] / area[1]
        return None

    def _per(self, id_, text, said):
        """Which area a rate was said of, "per acre", and at which number: (unit, place in said), or None."""
        amounts = {"spray": ("l", "gal"), "spread": ("kg", "t", "lb", "g")}
        rate = next((k for _, k, *_ in SUMS[id_][0] if k in amounts), None)
        areas = self.units.alone(text, said, set(self.areas))
        if len(areas) > 1:
            areas = [a for a in areas if a[0] != "ha"] or areas           # "ha" is a word like any other in some languages
        near = [(self._apart(text, a, said[i]), i, unit) for unit, *a in areas for i in range(len(said)) if rate and said[i][1] and "/" not in said[i][1] and self._in(RATES[rate], said[i][1])]
        return (areas[0][0], None) if areas and not near else min(near)[::-1][:2] if near else None

    @staticmethod
    def _apart(text, word, number):
        """How many signs stand between a word (begins, ends) and a number; a comma counts for many."""
        a, b = (word[1], number[2]) if word[0] < number[2] else (number[3], word[0])
        between = text[a:b]
        return len(between.strip()) + STOP * len(re.findall(r"[,;:。，、；：]|\.(?!\d)", between))

    def heard(self, id_, text, have=None):
        """{field: [number, unit]}: what was said, as far as it is clear which number is for what. have: what stands on the card already; it is only added to then, and a sentence with nothing but a number
        somewhere in it is a question."""
        fields = SUMS[id_][0]
        empty = [f for f, *_ in fields if have is None or not (have.get(f) or [None])[0]]
        read = self.units.read(text, self.lang)
        if have and self._changes(read[0]):
            # "Statt 300 400" is no 300,400, and "cambia 300 in 400" no 300 inches
            for way in (text, re.sub(rf"(?<=\d)(\s?[^\W\d]*\s)(?:{INTO[self.lang]}|în)\s(?=\d)", r"\1, ", text) if self.lang in INTO else text, re.sub(r"(?<=\d)\s(?=\d{3}(?!\d))", " , ", text)):
                text_, said = self.units.read(way, self.lang, ranges=False)
                if (new := self._instead(id_, text_, said, have)) is not None:
                    return new
            if len(read[1]) > 1 and (gone := self._denied(*read)) is not None:          # "not 250, 400 long"
                read = read[0], [x for i, x in enumerate(read[1]) if i != gone]
        if have and not empty and len(read[1]) == 1 and self.lang in MORE and MORE[self.lang].search(read[0]):
            return {}
        # "1 km 200 m wide" is one measure where only one is asked for, and two where that leaves a field empty; so is "25 metres 80".
        apart = [("km", "m")] + [("m", "cm")] * all(kind == "long" for f, kind, *_ in fields if f in empty)
        if len(read[1]) < len(empty) and len(self._are_named(id_, read[0])) != 1 and len((two := self.units.read(text, self.lang, apart=apart))[1]) == len(empty):
            got = self._heard(id_, *two, have)
            if all(f in got and least <= got[f][0] * (self._in(kind, got[f][1]) or (None, 1))[1] <= most for f, kind, least, most in fields if f in empty):
                return got
        return self._heard(id_, *read, have)

    def _changes(self, text):
        """Is one number to be put in the place of another one?"""
        return bool(self.lang in CHANGE and CHANGE[self.lang].search(text)) or (any(w in text for w in NOT_IN[self.lang]) if self.lang in DENSE else bool(set(fold(NOT.get(self.lang, "")).split()) & set(WORD.findall(text))))

    def _denied(self, text, said):
        """Which of the numbers is the one that is wrong: "not 300", "300 değil", "instead of 300"; None when that is not said."""
        nots = NOT_IN[self.lang] if self.lang in DENSE else fold(NOT.get(self.lang, "")).split()
        spots = [(m.span(), self.lang in NOT_AFTER) for w in nots for m in re.finditer(re.escape(w) if self.lang in DENSE else rf"(?<!\w){re.escape(w)}(?![\w\u0900-\u0dff])", text)]
        spots += [(m.span(), False) for m in INSTEAD[self.lang].finditer(text)] if self.lang in INSTEAD else []
        spots += [(m.span(), True) for m in INSTEAD_AFTER[self.lang].finditer(text)] if self.lang in INSTEAD_AFTER else []
        gone = {i for (a, b), behind in spots for i, (_, _, begins, ends) in enumerate(said) if re.fullmatch(r"[^\W\d]{0,3}\W?[^\W\d]{0,2}\s*" if behind else r"\s*(?:[^\W\d]{1,5}\s+){0,2}", text[ends:a] if behind else text[b:begins]) and (ends <= a if behind else b <= begins)}
        return gone.pop() if len(gone) == 1 else None

    def _are_named(self, id_, text):
        """The fields of which a word stands in it."""
        return [f for f, words in self.names.get(id_, {}).items() if any(re.search(re.escape(w) if self.lang in DENSE else rf"(?<!\w){re.escape(w)}", text) for w in words) or digits(self.texts["sums"][id_]["names"][f], self.lang).strip() in text]

    def _whole_names(self, id_, text, said, kinds):
        """"Tank 3000 litres, litres per hectare 200": the names as they stand on the card, each before its number, or each behind it. ({field: where its number begins}, the text and the numbers without the names)"""
        names = sorted(((digits(name, self.lang).strip(), f) for f, name in self.texts["sums"][id_]["names"].items()), key=lambda x: -len(x[0]))
        at = {f: m for name, f in names if (m := re.search(re.escape(name) if self.lang in DENSE else rf"(?<!\w){re.escape(name)}(?!\w)", text))}
        before = bool(at) and min(m.start() for m in at.values()) < min((x[2] for x in said if not any(m.start() <= x[2] < m.end() for m in at.values())), default=0)
        if at and not before:               # "20 độ ẩm" is no 20 degrees: what follows the number is the name
            behind = {m.start() for m in at.values()}
            said = [(n, None, a, end) if a < (end := a + re.match(r"(?:\d+(?:[.,]\d+)*)?", text[a:]).end()) and any(end <= b and not text[end:b].strip() for b in behind) else (n, unit, a, b_) for n, unit, a, b_ in said]
        next_to = lambda m, x: m.end() <= x[2] and re.fullmatch(r"[\s:=,\-–]{0,4}", text[m.end():x[2]]) if before else x[3] <= m.start() and not text[x[3]:m.start()].strip()
        out = {f: x[2] for f, m in at.items() for x in said if next_to(m, x) and (x[1] is None or x[1] != NO_UNIT and self._in(kinds[f], x[1]))}
        if not out:
            return {}, text, said
        for f in out:
            a, b = at[f].span()
            text, said = text[:a] + " " * (b - a) + text[b:], [x for x in said if not a <= x[2] < b]
        return out, text, said

    def _own_numbers(self, id_, text, said):
        """Those without the ones that belong to the name of a field: "thousand grain weight", "from one nozzle"."""
        for name in self.texts["sums"][id_]["names"].values():
            in_name = {float(n) for n in re.findall(r"(?<![\w.])\d+(?![\w.])", digits(name, self.lang))} | {1.0}
            stems = [w[:-2] if len(w) > 5 else w for w in WORD.findall(fold(name)) if len(w) > (0 if self.lang in DENSE else 3)]
            said = [s for s in said if s[1] is not None or s[0] not in in_name or not any(text[s[3]:].lstrip().startswith(w) for w in stems)]
        return said

    def _heard(self, id_, text, said, have):
        fields, out = SUMS[id_][0], {}
        kinds = {f: kind for f, kind, *_ in fields}
        said = self._own_numbers(id_, text, said)
        whole, text, said = self._whole_names(id_, text, said, kinds)
        said = self._each(kinds, text, said if any(kinds[f] in RATES for f in whole) else self._based(kinds, text, said))
        called = {f: i for f, at in whole.items() for i, x in enumerate(said) if x[2] == at}
        others = len("".join(WORD.findall(text))) / 3 if self.lang in DENSE else len(WORD.findall(text))
        if have is not None and others > WORDS and not any(self._in(kind, u) for _, u, *_ in said if u for _, kind, *_ in fields) and not (said and self.named(id_, text)):
            return {}
        per = self._per(id_, text, said)
        units = [u for _, u, *_ in said]
        for at, (n, unit, *_) in enumerate(said):
            if unit is None:                # 300 by 200 m, 250 m long and 120 wide: the same unit
                near = [u for u in units[at + 1:at + 2] + units[max(0, at - 1):at] if u and sum(bool(self._in(kind, u)) for kind in kinds.values()) > 1]
                units[at] = near[0] if near else None
                if near and (kind := next((k for k in kinds.values() if self._in(k, near[0])), None)) and n * self._in(kind, near[0])[1] > next(most for _, k, _, most in fields if k == kind):
                    units[at] = next(iter(KINDS[kind]))         # "300 by 1.5 km": no field is 300 km long
        if per and per[1] is not None and per[0] != "ha":
            units[per[1]] += "/" + per[0]
        fits = lambda f, i: units[i] and self._in(kinds[f], units[i])
        taken = {}

        def counted(f, n):
            """Seeds that were said of an acre, on a hectare."""
            if f in PER and per and per[0] != PER[f]:
                n *= self._in("area", PER[f])[1] / self._in("area", per[0])[1]
                n = round(n, 0 if n >= 100 else 1)
            return n

        def put(f, i):
            taken[i], out[f] = f, [said[i][0], self._in(kinds[f], units[i])[0]] if units[i] else [counted(f, said[i][0]), None]
        for f, i in called.items():
            units[i] = units[i] if fits(f, i) else None         # the neighbour's unit does not go to a number that was called by its own name
            put(f, i)
        # A rate goes to the rate, before "3000 litres" could be taken for one.
        for f, kind in kinds.items():
            if kind in RATES and f not in out and per and per[1] is not None and per[1] not in taken and fits(f, per[1]):
                put(f, per[1])
        named = self._named(id_, text, said, lambda f, i: f not in out and i not in taken and (fits(f, i) or units[i] is None and 2))
        for f, i in named:
            put(f, i)
        empty = lambda f: have is None or not (have.get(f) or [None])[0]
        for i in range(len(said)):
            places = [f for f in kinds if f not in out and fits(f, i)] if i not in taken else []
            if places := [f for f in places if empty(f)] or places:
                put(places[0], i)
        left, bare = [f for f in kinds if f not in out], [i for i in range(len(said)) if i not in taken and units[i] is None and said[i][1] is None]
        left = free if len(bare) == len(free := [f for f in left if empty(f)]) else left
        counts = [f for f in left if kinds[f] == "count"]
        if len(bare) == len(left) or counts and len(bare) == len(counts):
            for f, i in zip(left if len(bare) == len(left) else counts, bare):
                out[f] = [counted(f, said[i][0]), None]
        if id_ == "sum-tank" and not per and "tank" in out and "spray" in out and {"l", "gal"} & set(units) and "l/ha" not in units and "gal/ac" not in units and not called and out["tank"][0] * KINDS["tank"].get(out["tank"][1], 1) < out["spray"][0] and out["tank"][1] in (None, "l", "gal"):
            out["tank"][0], out["spray"][0] = out["spray"][0], out["tank"][0]
        if "across" in out and RADIUS.search(text if self.lang == "hu" else text.replace("sugar", "")):
            out["across"][0] *= 2
        if id_ in FIRST and all(f in out for f in FIRST[id_]):
            a, b = FIRST[id_]
            size = lambda f: out[f][0] * (self._in(kinds[f], out[f][1] or out[a][1] or out[b][1]) or (None, 1))[1]
            if size(a) < size(b):
                out[a], out[b] = out[b], out[a]
        return out

    def _each(self, kinds, text, said):
        """"4 trailers of 10 tonnes" are 40. How much is on them is not known when something else stands between."""
        kind = next((k for k in kinds.values() if k in ("heavy", "mass")), None)
        for i, (n, unit, a, b) in enumerate(said[:-1]):
            m, its, c, d = said[i + 1]
            if kind and unit == NO_UNIT and its and its != NO_UNIT and self._in(kind, its) and (between := re.fullmatch(r"\s*([^\W\d]{0,4})\s*", text[b:c])):
                if self.lang in OF_EACH and re.fullmatch(fold(OF_EACH[self.lang]), between[1]):
                    return [*said[:i], (round(n * m, 6), its, a, d), *said[i + 2:]]
                if between[1]:
                    return [*said[:i], (n, NO_UNIT, a, b), (m, NO_UNIT, c, d), *said[i + 2:]]
        return said

    def _based(self, kinds, text, said):
        """"50 kg on 1000 m2", "10アールあたり50キロ": so much of it on a hectare."""
        rate = next((RATES[k] for k in kinds.values() if k in RATES), None)
        if rate and self.units.alone(text, said, set(self.areas)):
            return said                     # "180 kg per hectare on 1000 m2": it was said of what
        # "1ヘクタールあたり180キロ、10アール": of one, and then how much there is
        areas = [i for i, (_, u, *_) in enumerate(said) if rate and u and u != NO_UNIT and "/" not in u and self._in("area", u)]
        ones = [i for i in areas if said[i][0] == 1]
        if len(ones) == 1 and len(areas) > 1 and (much := [i for i, (_, u, *_) in enumerate(said) if u and u != NO_UNIT and "/" not in u and self._in(rate, u)]):
            i, unit = min(much, key=lambda j: abs(j - ones[0])), said[ones[0]][1]
            return [(n, f"{u}/{unit}", a, b) if j == i else (n, u, a, b) for j, (n, u, a, b) in enumerate(said) if j != ones[0]]
        small = [i for i, (n, u, *_) in enumerate(said) if rate and u and (of := self._in("area", u)) and any(abs(n * of[1] - b) < 0.01 * b for b in BASES)]
        much = [i for i, (_, u, *_) in enumerate(said) if rate and u and u != NO_UNIT and "/" not in u and self._in(rate, u)]
        if len(small) != 1 or not much or any("/" in (u or "") and self._in(next(k for k in kinds.values() if k in RATES), u) for _, u, *_ in said):
            return said
        base, (i, at) = said[small[0]], (min(much, key=lambda j: abs(j - small[0])), small[0])
        n, unit = said[i][0] / (base[0] * self._in("area", base[1])[1]), next(u for u in (said[i][1] + "/ha",))
        kind = next(k for k in kinds.values() if k in RATES)
        if not (of := self._in(kind, unit)):
            return said
        return [(round(n, 4), of[0], min(said[i][2], base[2]), max(said[i][3], base[3])) if j == i else s for j, s in enumerate(said) if j != at]

    def _instead(self, id_, text, said, have):
        """"Not 300 but 400", "change 300 to 400": of two numbers one stands on the card, and the other is to stand there. None when it is not that."""
        kinds = {f: kind for f, kind, *_ in SUMS[id_][0]}
        if len(said) != 2 or any(u == NO_UNIT for _, u, *_ in said) or len(named := self._named(id_, text, said, lambda f, i: said[i][1] is None or self._in(kinds[f], said[i][1]))) == 2:
            return None
        size = lambda f, n, u: n * (self._in(kinds[f], u) or (None, 1))[1]
        unit = lambda f, u: u or have[f][1]
        stands = [(f, i) for i, (n, u, *_) in enumerate(said) for f in kinds if have.get(f) and have[f][0] is not None and (u is None or self._in(kinds[f], u)) and abs(size(f, n, unit(f, u)) - size(f, *have[f])) < 1e-6 * max(1, abs(n))]
        gone = self._denied(text, said)
        if gone is not None and len(named) == 1:            # "not 300 wide but 200"
            (f, _), (n, u, *_) = named[0], said[1 - gone]
            if u is None or self._in(kinds[f], u):
                return {f: [n, self._in(kinds[f], u)[0] if u else (have.get(f) or (0, None))[1]]}
        if gone is not None and stands:
            if not (stands := [x for x in stands if x[1] == gone]):
                return {}                   # "not 400 but 300", and it is 300
        elif len({i for _, i in stands}) == 2:
            return {}                       # both are there: nobody knows which one is to go
        if len(stands) != 1:
            return None
        f, i = stands[0]
        n, u, *_ = said[1 - i]
        return {f: [n, self._in(kinds[f], u)[0] if u else have[f][1]]} if u is None or self._in(kinds[f], u) else None

    def _named(self, id_, text, said, may):
        """[(field, place in said)] where a word at the number tells which it is: "2 metres in diameter"."""
        names = {f: [m.span() for w in words for m in re.finditer(re.escape(w) if self.lang in DENSE else rf"(?<!\w){re.escape(w)}\w*", text)] for f, words in self.names.get(id_, {}).items()}
        spots = [(a, b, f) for f, all_ in names.items() for a, b in all_]
        if not spots or not said:
            return []
        first = min(spots)[0] < said[0][2]                         # "length 300, width 200", or "300 long and 200 wide"?
        near = sorted((self._apart(text, (a, b), s) + (5 if (a < s[2]) != first else 0), order, i, f) for order, (a, b, f) in enumerate(sorted(spots)) for i, s in enumerate(said) if (how := may(f, i)) and (how != 2 or self._apart(text, (a, b), s) < CLOSE))
        out = {}
        for far, _, i, f in near:
            if far < STOP and f not in out and i not in out.values():
                out[f] = i
        return list(out.items())

    def named(self, id_, text):
        """Is there a word in it for something on this card: "and it is 200 wide"?"""
        return any(re.search(re.escape(w) if self.lang in DENSE else rf"(?<!\w){re.escape(w)}", fold(text)) for all_ in self.names.get(id_, {}).values() for w in all_)

    def _unit(self, kind, inches):
        return INCHES.get(kind) if inches and kind in INCHES else next(iter(KINDS[kind]))

    def card(self, id_, values, inches=False):
        """What the page shows: the fields with what is known, and the result when all is there and can be."""
        fields, reckon = SUMS[id_]
        t, shown, known = self.texts["sums"].get(id_, {}), [], {}
        for f, kind, least, most in fields:
            n, unit = values.get(f) or (None, None)
            unit, size = self._in(kind, unit) or (lambda u: (u, KINDS[kind][u]))(self._unit(kind, inches))
            units = [u for u in KINDS[kind] if u] + [u for u in self.own if self._in(kind, u)]
            if kind in RATES and not any("/" in u for u in self.own):           # "kg/dekar", where one reckons so
                units += [f"{next(iter(KINDS[RATES[kind]]))}/{u}" for u in self.areas if u in self.own]
            units += [unit] if unit and unit not in units else []
            wrong = n is not None and not least <= n * size * (1 + 1e-9) <= most * (1 + 2e-9)
            shown.append({"key": f, "name": t["names"][f], "value": n, "unit": unit, "units": units} | ({"wrong": True} if wrong else {}))
            if n is not None and not wrong:
                known[f] = n * size
        out = {"id": id_, "fields": shown}
        if len(known) == len(fields) and (got := reckon(**known)):
            signs, words = {}, {}
            for name, (n, kind) in got.items():
                unit = self._unit(kind, inches)
                n = written(n / KINDS[kind][unit], self.lang)
                signs[name], words[name] = f"\u2068{n}{' ' if unit not in ('%', '°') else ''}{unit}\u2069".replace(" \u2069", "\u2069"), self.said(n, unit)
            put = lambda all_: "".join(all_.get(p[1:-1], p) if p[:1] == "{" else p for p in _cut(t["out"]))
            out |= {"out": put(signs), "say": put(words)}
        elif len(known) == len(fields):
            out["wrong"] = True
        return out

    def said(self, n, unit):
        percent = unit == "%" and front(self.texts["units"])
        return percent + n if percent else f"{n} {self.word(unit)}".strip()

    def word(self, unit):
        """How a unit is said aloud."""
        x = self.own[unit] and self.texts["own"][unit]["words"] if unit in self.own else self.texts["units"].get(unit)
        return (x if isinstance(x, str) else x[0]) if x else unit

    def same(self, text):
        """[[what was said, the same in another unit], ...]: 12 acres are 4.86 ha."""
        out = []
        text, said = self.units.read(text, self.lang, True)
        asked = {u for u, *_ in self.units.alone(text, said, {"°C", "°F"})}
        for n, unit, *_ in said:
            show = lambda n, u: f"\u2068{written(n, self.lang)} {u}\u2069"
            if unit == "°":                 # "20 degrees in Fahrenheit" are Celsius
                unit = "°F" if asked == {"°C"} else "°C"
            if n < 0 and unit not in ("°C", "°F"):
                n = -n
            if unit in ("°C", "°F"):
                out.append([show(n, unit), show(n * 1.8 + 32, "°F") if unit == "°C" else show((n - 32) / 1.8, "°C")])
                continue
            size, unit_ = self.own[unit] if unit in self.own else (1, unit)
            for a, b in ([(unit_, unit_)] if unit in self.own else [p if p[0] == unit else p[::-1] for p in SAME if unit in p][:2]):
                kind = next(k for k in SIZES if a in k and b in k)
                out.append([show(n, unit), show(n * size * kind[a] / kind[b], b)])
        return out


def _cut(text):
    out, at = [], 0
    while (a := text.find("{", at)) >= 0:
        b = text.index("}", a) + 1
        out += [text[at:a], text[a:b]]
        at = b
    return out + [text[at:]]
