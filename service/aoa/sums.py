"""The sums of the field: hectares from length and width, litres per hectare from a nozzle, kilos of seed. Worked out by rule, never by a model. What was said fills the card, and the driver sees every
number that it was worked out with, and can put it right."""
import math

import itertools
import re

from .aloud import front
from .deeds import NOT, NOT_IN
from .numbers import LAND, NO_AR, DENSE, DOT, MIDST, MIDST_AFTER, NO_UNIT, THOUSAND, WORD, Units, digits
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
          "da": "i stedet|aendr|ændr|ret ", "no": "i stedet|endre|rett ", "sv": "i stallet|istallet|andra|ratta", "pl": "zamiast|zmien|popraw", "cs": "misto|zmen|oprav", "sk": "namiesto|zmen|oprav", "sl": "namesto|spremen|poprav", "hr": "umjesto|promijen|isprav", "sr": "umesto|promen|isprav", "bg": "вместо|промен|поправ|смен", "ru": "вместо|измен|помен|исправ", "uk": "замість|змін|помін|виправ", "lt": "vietoj|pakeis|pataisy",
          "lv": "nevis|vieta|nomain|main|izlabo", "et": "asemel|muuda|paranda", "fi": "sijaan|sijasta|vaihda|muuta|korjaa", "tr": "yerine|degistir|duzelt|yap|yanlis", "gu": "બદલ|નહિ|ખોટ", "ta": "பதிலாக|மாற்ற|அல்ல|தவறு", "ur": "بجائے|بدل|غلط", "vi": "thay|đoi|sua|sai", "ja": "ではなく|じゃなく|でなく|代わり|変え|直し", "zh-Hans": "不是|而是|改成|改为|换成|代替"}
# The beginnings of other words for how long, how wide and how high something is: "200 wide and 400 long".
LIKE = {"bg": "дълъг дълг дълж|широк шир шири|висок висо", "cs": "dlouh delk dél|sirok sirk šíř|vysok vysk výš", "da": "lang læng|bred tværs|høj", "de": "lang läng|breit quer|hoch höh",
        "en": "long length lengthwise|wide width across broad breadth|high height tall deep", "es": "larg longitud|anch|alt", "et": "pikk|lai|kõrg", "fi": "pitk pituu|leve levy|korke korku", "fr": "long|larg|haut",
        "gu": "લાંબ લંબ|પહોળ|ઊંચ", "hr": "dug dulj duž|širok širin|visok visin", "hu": "hossz|széles széle szélt kereszt|magas", "it": "lung|larg|alt", "ja": "長 縦 奥行|幅 横|高", "lt": "ilg|plot plač ploč ploci plat|aukšt aukšč",
        "lv": "gar|plat|augst", "nl": "lang leng|breed bred|hoog hog", "no": "lang leng|bred brei|høy", "pl": "dług wzdłuż|szerok wszerz|wysok wzwyż", "pt": "comprid compriment extens|larg|alt",
        "pt-BR": "comprid compriment extens|larg|alt", "ro": "lung|lat lăț|înalt înălț", "ru": "длин вдоль|широк шири поперек|высок высот вышин", "sk": "dlh dĺž|širok šírk naprieč|vysok výšk",
        "sl": "dolg dolž|širok širin|visok višin", "sr": "dug duž|širok širin|visok visin", "sv": "lång läng|bred brett|hög höj", "ta": "நீள|அகல|உயர", "tr": "uzun boy|geniş eni enin enli en$|yüksek",
        "uk": "довж довг завдовж вздовж|широк шири завширш впоперек|висок висот заввиш", "ur": "لمب طول طویل|چوڑ عرض|اونچ بلند", "vi": "dài|rộng ngang|cao", "zh-Hans": "长|宽|高"}
LIKE = {lang: [set(map(fold, w.split())) for w in all_.split("|")] for lang, all_ in LIKE.items()}
CHANGE = {lang: re.compile(("" if lang in DENSE else r"(?<!\w)") + f"(?:{fold(all_)})") for lang, all_ in CHANGE.items()}
NOT_AFTER = {"tr", "ta", "gu", "ur", "ja"}            # "300 değil 400": the "not" stands behind what is wrong
PUT = {"en": "replac|swap|exchang|substitut", "de": "ersetz|tausch|austausch|getauscht", "hu": "kicserel|lecserel|csere", "fr": "substitu|echang", "es": "reemplaz|remplaz|sustitu", "it": "sostitu", "pt": "substitu", "pt-BR": "substitu", "ro": "inlocu", "nl": "vervang|verwissel", "da": "erstat|udskift|skift|byt", "no": "erstatt|bytt|skift(?!e)|skifte ut",
       "sv": "ersatt|byt", "pl": "zamie|zastap|podmie", "cs": "nahrad|vymen|zamen", "sk": "nahrad|vymen|zamen", "sl": "zamenj|nadomest", "hr": "zamijen|zamjen", "sr": "zamen", "bg": "замен|замест", "ru": "замен", "uk": "замін", "lt": "pakeit|pakeič|sukeisk", "lv": "aizstaj|aizviet|samain", "et": "asenda|vaheta", "fi": "korvaa", "ta": "மாற்று", "ja": "置き換え|替え|取り替え", "zh-Hans": "替换|换(?!算)"}          # "replace 200 by 250"
CHANGE = {lang: re.compile(r.pattern[:-1] + "|" + fold(PUT[lang]) + ")") if lang in PUT else r for lang, r in CHANGE.items()}
# The verb of drying: on a full card "and if I dry it to 15 percent" is what is wanted, and not what there is.
DRYING = {"en": "dry|drie|down to", "de": "trockn", "hu": "szarit|szazalekra|%-?ra", "fr": "sech|descend", "es": "sec[aoó]|seque", "it": "essic|asciug|secc", "pt": "sec[aoo]|sequ", "pt-BR": "sec[aoo]|sequ", "ro": "usuc|usca", "nl": "droog|drog", "da": "tørr", "no": "tørk", "sv": "tork", "pl": "susz", "cs": "sus",
          "sk": "sus", "sl": "sus", "hr": "sus", "sr": "sus", "bg": "суш", "ru": "суш", "uk": "суш", "lt": "džiov", "lv": "kalt|žāv", "et": "kuiv", "fi": "kuiva", "tr": "kurut", "gu": "સૂકવ|સુકવ", "ta": "உலர|காய", "ur": "خشک|سکھا", "vi": "sấy|phơi", "ja": "乾燥|乾か", "zh-Hans": "烘|晒|干燥|干到"}
DRYING = {lang: re.compile(("" if lang in DENSE else r"(?<!\w)\w{0,6}") + f"(?:{fold(w)})") for lang, w in DRYING.items()}           # "usuším", "просушить", "heruntertrocknen"
# ... and with these words it is what there was: anywhere in the sentence, right before the number, right behind it.
WAS = {"en": ("before|prior to", "from", ""), "de": ("vor|bevor|vorher", "von|ab", ""), "hu": ("elott|mielott|elotte", "", "szazalekrol|%-?rol"), "fr": ("avant", "depuis|de|a partir de", ""), "es": ("antes", "de|desde|del", ""), "it": ("prima", "da|dal", ""), "pt": ("antes", "de|desde|dos", ""), "pt-BR": ("antes", "de|desde|dos", ""), "ro": ("inainte", "de la|din", ""),
       "nl": ("voordat|voor het|voor t|vooraf", "van|vanaf", ""), "da": ("før|inden", "fra", ""), "no": ("før|innen", "fra", ""), "sv": ("före|innan", "från", ""), "pl": ("przed|zanim", "z|ze|od", ""), "cs": ("před|než", "z|ze|od", ""), "sk": ("pred|než|kým", "z|zo|od", ""), "sl": ("pred|preden", "z|s|iz|od", ""), "hr": ("prije", "s|sa|iz|od", ""), "sr": ("pre|prije", "s|sa|iz|od", ""),
       "bg": ("преди", "от", ""), "ru": (r"до \w*суш|перед|прежде", "с|со|от", ""), "uk": (r"до \w*суш|перед|перш ніж", "з|із|від", ""), "lt": ("prieš", "nuo|iš", ""), "lv": ("pirms", "no", ""), "et": ("enne", "", "protsendilt|%-?lt"), "fi": ("ennen", "", "prosentista|%-?st"), "tr": ("önce", "", "'?(?:den|dan|ten|tan)"), "gu": ("પહેલ", "", "ટકાથી|% ?થી"), "ta": ("முன்", "", "சதவீதத்தில"),
       "ur": ("پہلے", "", "فیصد سے|% سے"), "vi": ("trước", "từ", ""), "ja": ("前", "", "(?:%|パーセント)から"), "zh-Hans": ("前", "从", "")}
WAS = {lang: tuple(w and re.compile((a if lang in DENSE else r"(?<!\w)" + a if i < 2 else a) + f"(?:{fold(w)})" + b) for i, (w, a, b) in enumerate(zip(all_, ("", "", r"\d\s*"), ("", r"\s*$", "")))) for lang, all_ in WAS.items()}
INSTEAD = {"en": "instead of", "de": "statt|anstatt", "fr": "au lieu de", "es": "en vez de|en lugar de", "it": "invece di|al posto di", "pt": "em vez de", "pt-BR": "em vez de", "ro": "in loc de", "nl": "in plaats van", "da": "i stedet for", "no": "i stedet for", "sv": "i stallet for|istallet for", "pl": "zamiast", "cs": "misto", "sk": "namiesto", "sl": "namesto",
           "hr": "umjesto", "sr": "umesto", "bg": "вместо", "ru": "вместо", "uk": "замість", "vi": "thay vi"}          # before the one that goes; in the others behind it
INSTEAD_AFTER = {"hu": "helyett", "tr": "yerine", "lt": "vietoj", "lv": "vieta", "et": "asemel", "fi": "sijaan|sijasta", "gu": "બદલે|ના બદલે", "ta": "பதிலாக", "ur": "کی بجائے|کے بجائے", "ja": "の代わり|ではなく|じゃなく|でなく"}
INTO = {"it": "in", "nl": "in", "de": "in", "ro": "in"}             # "cambia 300 in 400": no inches
# "50 metres more" is not the new length, and of what it is more nobody said. Right before the number, right behind it, and "longer" on either side; "*" stands for any end of the word.
MORE = {"en": ("add|plus|minus|another|subtract|take off", "more|less|extra", "longer|wider|higher|taller|shorter|narrower|lower|deeper|broader"), "hu": ("plusz|minusz|meg|adj hozza|tegyel hozza|vegyel le", "tobb|tobbel|kevesebb|kevesebbel|hozza|pluszban", "hosszabb*|szelesebb*|magasabb*|rovidebb*|keskenyebb*|alacsonyabb*"),
        "de": ("plus|minus|weitere|addiere|zusätzlich", "mehr|weniger|dazu|extra|zusätzlich|drauf", "langer|breiter|hoher|kurzer|schmaler|niedriger"), "fr": ("plus|moins|ajoute*|rajoute*|encore|enleve*|retire*", "de plus|en plus|de moins|en moins|supplementaires", "plus (?:long|larg|haut|court|etroit)*|moins (?:long|larg|haut)*"),
        "es": ("mas|menos|anad*|agreg*|suma*|quita*|otros", "mas|menos|adicionales", "(?:mas|menos) (?:larg|anch|alt|cort|estrech)*"), "it": ("piu|meno|aggiung*|somma*|togli*|altri", "piu|meno|in piu|in meno|di piu|di meno", "(?:piu|meno) (?:lung|larg|alt|cort|strett)*"),
        "pt": ("mais|menos|acrescent*|adicion*|soma*|some|tira|tire|outros", "mais|menos|a mais|a menos", "(?:mais|menos) (?:comprid|larg|alt|curt|estreit)*"), "ro": ("plus|minus|adaug*|inca|scade", "mai mult*|mai putin*|in plus|in minus", "mai (?:lung|lat|inalt|scurt|ingust)*"),
        "nl": ("plus|min|nog|extra|voeg", "meer|minder|erbij|extra|eraf", "langer|breder|hoger|korter|smaller|lager"), "da": ("plus|minus|læg|yderligere|tilføj", "mere|mindre|ekstra", "længere|bredere|højere|kortere|smallere"), "no": ("pluss|plus|minus|legg til|ytterligere", "mer|mindre|ekstra", "lengre|bredere|høyere|kortere|smalere"),
        "sv": ("plus|minus|lägg till|ytterligare", "mer|mindre|extra", "längre|bredare|högre|kortare|smalare"), "pl": ("plus|minus|dodaj|jeszcze|odejmij", "więcej|mniej", "dluzsz*|szersz*|wyzsz*|krotsz*|wezsz*|nizsz*"), "cs": ("plus|minus|přidej|ještě|uber", "víc|více|míň|méně|navíc", "delsi|sirsi|vyssi|kratsi|uzsi|nizsi"),
        "sk": ("plus|minus|pridaj|ešte|uber", "viac|menej|navyše", "dlhsi*|sirsi*|vyssi*|kratsi*|uzsi*|nizsi*"), "sl": ("plus|minus|dodaj|še|odštej", "več|manj", "daljs*|sirs*|visj*|krajs*|ozj*|nizj*"), "hr": ("plus|minus|dodaj|još|oduzmi", "više|manje", "duz[iae]|dulj[iae]|sir[iae]|vis[ia]|krac[iae]|uz[iae]"),
        "sr": ("plus|minus|dodaj|još|oduzmi", "više|manje", "duz[iae]|sir[iae]|vis[ia]|krac[iae]|uz[iae]"), "bg": ("плюс|минус|добави*|още|извади", "повече|по малко", "по (?:дълг|дълъг|широк|висок|къс|тесен|тясн)*"),
        "ru": ("плюс|минус|добав*|ещё|прибав*|убав*|отними", "больше|меньше", "длиннее|шире|выше|короче|ниже"), "uk": ("плюс|мінус|додай*|ще|відніми", "більше|менше", "довш*|ширш*|вищ*|коротш*|вужч*"), "lt": ("plius|minus|pridėk*|dar|atimk*", "daugiau|mažiau", "ilgesn*|platesn*|aukstesn*|trumpesn*|siauresn*|ilgiau|placiau"),
        "lv": ("plus|mīnus|pieliec*|vēl|atņem*", "vairāk|mazāk", "garak*|platak*|augstak*|isak*|saurak*"), "et": ("pluss|miinus|lisa|veel", "rohkem|vähem|juurde", "pikem*|laiem*|korgem*|luhem*|kitsam*"), "fi": ("plus|miinus|lisää|vielä", "enemmän|vähemmän|lisää", "pidemp*|pitemp*|leveamp*|korkeamp*|lyhyemp*|kapeamp*"),
        "tr": ("artı|arti|eksi|ekle", "daha|fazla|eksik|ekle*|daha fazla", "daha (?:uzun|genis|yuksek|kısa|kisa|dar)*"), "gu": ("વધુ|બીજા|હજુ", "વધુ|વધારે|ઓછ*|ઉમેર*", ""), "ta": ("கூடுதலாக|மேலும்", "கூடுதல*|அதிக*|குறை*|சேர்*", ""), "ur": ("مزید|جمع|منفی", "زیادہ|مزید|کم|اضافی", ""),
        "vi": ("thêm|cộng|trừ|bớt", "nữa|hơn", "(?:dai|rong|cao|ngan|hep|thap) hon"), "ja": ("プラス|マイナス|あと|もう|さらに", "足し*|増や*|減ら*|長く|広く|短く|狭く|多く|追加", "もっと(?:長|広|高|短|狭)く?"), "zh-Hans": ("再加|加上|多|减|少|加|再", "更长|更宽|更高|更短|更窄", "(?:更|加|缩)(?:长|宽|高|短|窄)")}
MORE["pt-BR"] = MORE["pt"]


def _more(lang):
    """One pattern for all of it: # stands for the number and its unit."""
    edge, end, gap = ("", "", r"\s*") if lang in DENSE else (r"(?<!\w)", r"(?!\w)", r"\s+")
    before, after, than = ("(?:" + "|".join(w[:-1] + (r"[^\W\d]*" if lang not in DENSE else "") if w.endswith("*") else w for w in re.split(r"\|(?![^(]*\))", fold(x))) + ")" if x else "(?!)" for x in MORE[lang])
    by = r"(?:[^\W\d]{1,3}\s+)?" if lang not in DENSE else ""
    both = re.compile(rf"{edge}(?:{after}|{before})(?:{gap}[^\W\d]{{1,5}})?{gap}(?:{after}|{before}){end}") if lang not in DENSE else None           # "more or less", "plus minus"
    return both, re.compile(rf"{edge}{before}{gap}#|#{gap}{after}{end}|{edge}{than}{gap}{by}#|#{gap}{by}{than}{end}")


MORE = {lang: _more(lang) for lang in MORE}
# "At least 250 wide", and the Turkish "daha doğrusu", to be exact
LEAST = re.compile(fold(r"(?<!\w)(?:al menos|por lo menos|a lo menos|como mas|au moins|du moins|au plus|pelo menos|ao menos|no mais|per lo meno|al meno|cel putin|cel mult|at most|daha dogrusu|daha doğrusu|не менше|не меньше|не больше|не більше|nicht mehr als|nicht weniger als|no more than|no less than)(?!\w)|至少|最多|最少|差不多"))
# "Not 200 wide but 250": whatever stands between, the first one goes.
BUT = {"en": "but", "de": "sondern", "hu": "hanem", "fr": "mais", "es": "sino|si no", "it": "ma|bensi", "pt": "mas|e sim|sim", "pt-BR": "mas|e sim|sim", "ro": "ci", "nl": "maar", "da": "men", "no": "men", "sv": "utan", "pl": "tylko|lecz|ale", "cs": "ale|nybrz", "sk": "ale", "sl": "ampak|temvec", "hr": "nego|vec", "sr": "nego|vec", "bg": "а|ами", "ru": "а", "uk": "а",
       "lt": "o|bet", "lv": "bet", "et": "vaid", "fi": "vaan", "vi": "ma"}
BUT = {lang: re.compile(rf"(?<!\w)(?:{fold(w)})(?!\w)(?:\s+[^\W\d]{{1,8}}){{0,2}}\s*$") for lang, w in BUT.items()}
# "300 by 250": two of them, and not the one in the place of the other.
BY = {"en": "by|times|and|to", "de": "mal|auf|und", "hu": "sz[oe]r|es", "fr": "sur|par|fois|et|a", "es": "por|y|a", "it": "per|e", "pt": "por|e|para", "pt-BR": "por|e|para", "ro": "pe|ori|cu|si", "nl": "bij|keer|maal|en|op", "da": "gange|gang|pa|og", "no": "ganger|gange|gang|pa|og", "sv": "ganger|gang|pa|och", "pl": "na|razy|i", "cs": "krat|na|a", "sk": "krat|na|a", "sl": "krat|na|in",
      "hr": "puta|na|sa?|i", "sr": "puta|na|sa?|i", "bg": "на|по|и", "ru": "на|и", "uk": "на|і|та", "lt": "ant|is|ir", "lv": "reiz|uz|un", "et": "korda|ja", "fi": "kertaa|ja", "tr": "e|a|ye|ya|carpı|carpi|ve", "gu": "બાય|ગુણ્યા|અને", "ta": "க்கு|பெருக்கல்|மற்றும்", "ur": "ضرب|بائی|اور|بٹا", "vi": "nhan|va", "ja": "かける|掛ける|と", "zh-Hans": "乘以|乘|和"}
# What keeps two measures apart: "3 m and length 8 m". Not the small words that stand before the name of one, too: "250 m på bredden".
APART = {lang: ({w for part in BY[lang].split("|") for w in fold(part).split("|") if w.isalpha()} | {fold(w) for table, i in ((MIDST, 1), (MIDST_AFTER, 0)) if lang in table for w in table[lang][i].split("|")} | {"x"}) - {"na", "pa", "на", "a", "по", "to", "op", "sa", "cu", "auf", "fois", "para", "to"} for lang in BY}
BY = {lang: re.compile(rf"[^\W\d]{{0,6}}[\s\-]*(?:x|×|\*|{fold(w)})\s*|\s*(?:x|×|\*|{fold(w)})\s*") for lang, w in BY.items()}
INSTEAD, INSTEAD_AFTER = ({lang: re.compile(("" if lang in DENSE else r"(?<!\w)") + f"(?:{fold(all_)})") for lang, all_ in table.items()} for table in (INSTEAD, INSTEAD_AFTER))
# "4 trailers of 10 tonnes"
OF_EACH = {"en": "of|with|at|a|each", "de": "zu|mit|a|von|je", "fr": "de|a", "es": "de|con", "it": "da|di|con", "pt": "de|com", "pt-BR": "de|com", "nl": "van|met|a", "da": "a|med|pa", "no": "a|med|pa", "sv": "a|med|pa", "pl": "po", "cs": "po", "sk": "po", "sl": "po", "hr": "po|od", "sr": "po|od", "hu": "", "tr": "", "bg": "по", "ru": "по", "uk": "по", "ro": "de|cu|a", "lt": "po", "lv": "pa"}
EACH = {"en": "each|apiece|per (?:trailer|load|truck|wagon|cart|bag|bale)", "de": "je|jeweils|jede[rsn]?|pro (?:anhanger|wagen|fuhre|sack|ballen)", "hu": "egyenkent|darabonkent|mindegyik\\w*|kocsinkent|potkocsinkent|balankent|zsakonkent|fordulonkent", "fr": "chacune?|chaque|par (?:remorque|benne|sac|balle)", "es": "cada un[oa]|cada|por (?:remolque|saco|paca)", "it": "ciascun[oa]|ognun[oa]|l'un[oa]|per (?:rimorchio|carro|sacco|balla)",
        "pt": "cada|cada um[a]?|por reboque", "pt-BR": "cada|cada um[a]?|por (?:carreta|reboque)", "ro": "fiecare", "nl": "elk|ieder|per stuk|per (?:wagen|kar|zak|baal)", "da": "hver|pr\\.? (?:vogn|læs|sæk)", "no": "hver|pr\\.? (?:henger|lass|sekk)", "sv": "vardera|varje|var|styck", "pl": "kazd[aey]\\w*", "cs": "kazd[yae]\\w*", "sk": "kazd[yae]\\w*", "sl": "vsak[aio]?", "hr": "svak[aio]", "sr": "svak[aio]", "bg": "всек[иао]\\w*", "ru": "кажд\\w*",
        "uk": "кожн\\w*", "lt": "kiekvien\\w*", "lv": "katr[aāsu]\\w*", "et": "iga\\w*", "fi": "kukin|jokainen|jokaisessa|kussakin|per (?:karry|sakki|kuorma)", "tr": "her|her bir\\w*", "gu": "દરેક\\w*", "ta": "ஒவ்வொ\\w*", "ur": "ہر|فی", "vi": "moi", "ja": "ずつ|それぞれ|各", "zh-Hans": "每|各"}
EACH = {lang: re.compile(fold(w) if lang in DENSE or lang in ("gu", "ta", "ur") else rf"(?<!\w)(?:{fold(w)})(?!\w)") for lang, w in EACH.items()}
TIMES = {"en": "times|x", "de": "mal|x", "hu": "sz[oe]r|x", "fr": "fois|x", "es": "veces|por|x", "it": "volte|per|x", "pt": "vezes|x", "pt-BR": "vezes|x", "ro": "ori|x", "nl": "keer|maal|x", "da": "gange|x", "no": "ganger|x", "sv": "ganger|x", "pl": "razy|x", "cs": "krat|x", "sk": "krat|x", "sl": "krat|x", "hr": "puta|x", "sr": "puta|x", "bg": "пъти|по|x", "ru": "раза?|по|x", "uk": "разів|рази|по|x", "lt": "kartus|x", "lv": "reiz(?:es)?|x",
         "et": "korda|x", "fi": "kertaa|x", "tr": "kere|kez|defa|carpı|x", "gu": "વખત|x", "ta": "முறை|x", "ur": "بار|مرتبہ|x", "vi": "lan|x|nhan", "ja": "かける|x", "zh-Hans": "乘以|乘|x"}
TIMES = {lang: fold(w) for lang, w in TIMES.items()}
BASES = (0.001, 0.01, 0.1)           # ha: "5 kg on 100 m2", "50 kg on 1000 m2" say how much goes on one
BEHIND = {"ja", "zh-Hans", "tr", "hu", "fi", "et", "gu", "ta", "ur"}          # here the area stands first: "10アールに100リットル"
CLOSE = 12              # signs: so near its word a number without a unit is of that field: "area 40"
WORDS, STOP = 3, 20        # with so many other words a number without a unit is one for the card; a comma keeps two words so many signs apart
# What is sown, and what it weighs: "350 grains per square metre, thousand grain weight 45 grams" names the first with a word of the second, and the 1000 is a part of a name.
SEED = {"bg": "семен|зърн", "cs": "semen|semin|zrn", "da": "frø|korn|kerne", "de": "korn|samen|saat", "en": "seed|grain|kernel", "es": "semilla|grano", "et": "seemne|seeme|tera|teri", "fi": "siemen|jyv", "fr": "grain|semence", "gu": "બીજ|દાણ", "hr": "zrn|sjemenk|sjemen", "hu": "szem|mag$|magok|magot|magbol", "it": "sem|gran|chicch",
        "ja": "粒|種", "lt": "sekl|grud", "lv": "sekl|graud", "nl": "zaad|zaden|korrel", "no": "frø|korn", "pl": "nasion|nasien|ziaren|ziarn", "pt": "semente|grao", "pt-BR": "semente|grao", "ro": "boab|semint", "ru": "семян|семен|зерен|зерн", "sk": "semien|semen|zrn", "sl": "zrn|semen", "sr": "zrn|semen", "sv": "fro|korn|karn",
        "ta": "விதை|மணி|தானிய", "tr": "tohum|tane|dane", "uk": "насін|зерен|зерн", "ur": "دان|بیج", "vi": "hat", "zh-Hans": "粒|籽|种"}
WEIGHT = {"bg": "мас|тегл", "cs": "hmotn|hts|vah", "da": "vægt|tkv", "de": "gewicht|masse|tkg|tkm", "en": "weight|weigh|mass|tgw|tkw|tsw", "es": "peso|pesa|pmg|masa", "et": "mass|kaal|tkm", "fi": "paino|tjp|tsp", "fr": "poids|pmg|pese|masse", "gu": "વજન", "hr": "mas|tezin", "hu": "ezermag|ezerszem|tomeg|suly|emt", "it": "peso|pesa|pmg|massa",
          "ja": "千粒重|粒重|重", "lt": "mas|svor|tgm", "lv": "mas|svar|tgm", "nl": "gewicht|dkg|tkg", "no": "vekt|tkv", "pl": "mas|wag|mtz|mtn", "pt": "peso|pesa|pmg|massa", "pt-BR": "peso|pesa|pmg|massa", "ro": "mas|greutat|mmb", "ru": "масс|вес|мтс", "sk": "hmotn|hts|vah", "sl": "mas|tez", "sr": "mas|tezin", "sv": "vikt|tkv",
          "ta": "எடை", "tr": "ağırlı|agirli|kütle", "uk": "мас|ваг|мтз|мтн", "ur": "وزن", "vi": "trong luong|khoi luong|nang", "zh-Hans": "千粒重|粒重|重"}
# What comes up of what was sown.
COMES = {"en": "germinat|emergen|viab|sprout", "de": "keim|aufgang", "hu": "csiraz|csirakep|kikel|keles", "fr": "germinat|levee|emergen", "es": "germina|nascen|emergen", "it": "germina|nascit|emergen", "pt": "germina|nascen|emergen", "pt-BR": "germina|nascen|emergen", "ro": "germina|rasar", "nl": "kiem|opkomst", "da": "spire|fremspir", "no": "spire|oppspir", "sv": "grobar|gronin|grodd|uppkom", "pl": "kiełk|wschod",
         "cs": "klíč|vzejd|vzcház", "sk": "klíč|vzíd|vzchádz", "sl": "kaliv|kalj|vznik", "hr": "klij|nikn|nican", "sr": "klij|nikn|nican", "bg": "кълн|поник", "ru": "всхож|прораст", "uk": "схож|пророст", "lt": "daig|sudyg|dygim", "lv": "dīg|dīdz|uzdīg", "et": "idane|tarka|tärka", "fi": "itävyy|itää|itävi|orast", "tr": "çimlen|çıkış", "gu": "અંકુર|ઊગ|ઉગ", "ta": "முளை", "ur": "اگاؤ|اگنے|اگتے", "vi": "nảy mầm|mọc", "ja": "発芽|出芽", "zh-Hans": "发芽|出苗"}
# From one row to the next.
ROWS = {"en": "row|spacing", "de": "reihe", "hu": "sortav|sorkoz|sorok", "fr": "rang|ecart|interrang|interligne", "es": "linea|surco|entresurco|hilera|separacion", "it": "fila|file|interfila", "pt": "linha|entrelinha|espacament", "pt-BR": "linha|entrelinha|espacament", "ro": "rand|distanta", "nl": "rij", "da": "rækk", "no": "rad$|raden|radavst", "sv": "rad$|raden|radavst", "pl": "rzęd|rzad|miedzyrz",
        "cs": "řád|řad|rozteč|meziřád", "sk": "riad|medziriad", "sl": "vrst|medvrst", "hr": "red$|redov|redni|međured|razmak", "sr": "red$|redov|međured|razmak", "bg": "ред$|редов|междуред", "ru": "ряд|междуряд", "uk": "ряд|міжряд", "lt": "eil|tarpueil", "lv": "rind", "et": "rea|reavah|rida", "fi": "rivi", "tr": "sıra", "gu": "ચાસ|હાર", "ta": "வரிசை", "ur": "قطار", "vi": "hàng|khoảng cách", "ja": "畝|条間", "zh-Hans": "行"}
SEED, WEIGHT, COMES, ROWS = ({lang: [fold(w) for w in words.split("|")] for lang, words in all_.items()} for all_ in (SEED, WEIGHT, COMES, ROWS))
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
    "sum-crop": ([("mass", "heavy", 0.01, 100000), ("area", "area", 0.01, 10000)], lambda mass, area: {"a": (mass / area, "crop")} if mass / area <= 300 else None),            # no field gives more: "十亩收了一万二" has no unit
    "sum-dry": ([("mass", "heavy", 0.001, 100000), ("wet", "part", 1, 95), ("dry", "part", 1, 95)], lambda mass, wet, dry: {"a": (mass * (100 - wet) / (100 - dry), "heavy"), "b": (mass - mass * (100 - wet) / (100 - dry), "heavy")} if wet >= dry else None),
    "sum-slip": ([("free", "long", 1, 1000), ("pull", "long", 1, 1000)], lambda free, pull: {"a": (100 * (free - pull) / free, "part")} if free >= pull else None),
    "sum-slope": ([("rise", "long", 0.01, 5000), ("along", "long", 0.1, 50000)], _slope),
    "sum-fuel": ([("tank", "tank", 0.1, 10000), ("area", "area", 0.01, 10000)], lambda tank, area: {"a": (tank / area, "burn")}),
    "sum-round": ([("across", "long", 0.1, 100), ("length", "long", 0.1, 200)], lambda across, length: {"a": (math.pi / 4 * across * across * length, "water")}),
    "sum-rain": ([("rain", "rain", 0.1, 1000), ("area", "area", 0.01, 10000)], lambda rain, area: {"a": (rain * area * 10, "water"), "b": (rain, "count")}),
    "sum-units": ([], None)}
SIGNS = list(dict.fromkeys(u for all_ in SIZES for u in all_)) + ["%", "°C", "°F", "°"]


def written(n, lang, exact=False):
    """A number as one writes it there, as exactly as anybody needs it. exact: what one of a measure is, with four figures."""
    n = float(f"{n:.4g}") if exact else round(n * (1 + 1e-12), 0 if abs(n) >= 100 else 1 if abs(n) >= 10 else 2 if abs(n) >= 0.1 else 4)
    text = f"{n:.4f}".rstrip("0").rstrip(".")
    return text if lang in DOT else text.replace(".", ",")


class Sums:
    """texts: knowledge/sums/<language>.json"""

    def __init__(self, texts, lang, count=()):
        """count: the words for 1 to 16, as in knowledge/deeds: "two||second"."""
        self.texts, self.lang = texts, lang
        self.nots = NOT_IN[lang] if lang in DENSE else [*fold(NOT.get(lang, "")).split(), *(["eika"] if lang == "fi" else [])]
        self.own = {u: (x["is"], x["of"]) for u, x in texts.get("own", {}).items()}            # measures that only this country has
        self.units = Units({u: x if isinstance(x, list) else [x] for u, x in texts["units"].items()} | {u: x["words"] for u, x in texts.get("own", {}).items()}, SIGNS + list(self.own), lang,
                           KINDS["area"] | {u: n * KINDS["area"][of] for u, (n, of) in self.own.items() if of in KINDS["area"]}, {w: n for n, all_ in enumerate(count, 1) for w in all_.split("||")[0].split("|")})
        self.areas = [*KINDS["area"], *(u for u, (_, of) in self.own.items() if of in KINDS["area"])]
        self.called = {id_: sorted((self.units.figures(name).strip() for name in texts["sums"][id_]["names"].values()), key=len, reverse=True) for id_ in SUMS if id_ in texts.get("sums", {})}            # as they stand on the card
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
        if id_ == "sum-seed" and self.lang not in DENSE:
            sown = tuple(w.rstrip("$") for w in SEED.get(self.lang, SEED["en"]))
            words["grain"] = {w for w in words["grain"] if not w.startswith(sown) and not any(s.startswith(w) for s in sown)} | set(WEIGHT.get(self.lang, WEIGHT["en"]))
            words["seeds"] = (words["seeds"] | set(SEED.get(self.lang, SEED["en"]))) - {w for w in words["seeds"] if w.startswith(tuple(WEIGHT.get(self.lang, WEIGHT["en"])))}
        if "comes" in words:
            words["comes"] |= set(COMES.get(self.lang, ()))
        measure = lambda w: any(m[0].startswith(w) for m in self.units.all)             # "Litres per hectare"
        return {f: [w for w in all_ if not measure(w) and not any(w in more for g, more in words.items() if g != f)] for f, all_ in words.items()}

    def _word(self, w):
        """Where it begins a word; the whole of it with a "$" behind."""
        return re.escape(w) if self.lang in DENSE else rf"(?<!\w){re.escape(w[:-1])}(?!\w)" if w.endswith("$") else rf"(?<!\w){re.escape(w)}"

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

    def _per(self, id_, text, said, not_it=()):
        """Which area a rate was said of, "per acre", and at which number: (unit, place in said), or None. not_it: those that are something else, by their names."""
        amounts = {"spray": ("l", "gal"), "spread": ("kg", "t", "lb", "g")}
        rate = next((k for _, k, *_ in SUMS[id_][0] if k in amounts), None)
        areas = self.units.alone(text, said, set(self.areas))
        if len(areas) > 1:
            areas = [a for a in areas if a[0] != "ha"] or areas           # "ha" is a word like any other in some languages
        may = [i for i, x in enumerate(said) if rate and i not in not_it and (x[1] is None or "/" not in x[1] and self._in(RATES[rate], x[1]))]
        near = [(self._apart(text, a, said[i]), said[i][1] is None, i, unit, a) for unit, *a in areas for i in may]
        # "2000 litres, 150 per hectare": right beside it, and only when no other number with its measure is there.
        between = lambda x: text[said[x[2]][3]:x[4][0]] if said[x[2]][2] < x[4][0] else text[x[4][1]:said[x[2]][2]]
        beside = [x for x in near if re.fullmatch(r"[^\d,;:.，。、；：]{0,7}", between(x).strip()) and said[x[2]][0] != 1]
        near = [x for x in near if not x[1] or x in beside and all(o[1] for o in beside) and not any("/" in (u or "") and self._in(rate, u) for _, u, *_ in said)]
        if not near:
            return (areas[0][0], None) if areas else None
        best = min(near)
        # Between two amounts it belongs to one of them: "3000 litres dekara 20 litres", and the smaller one is the rate where the language may say it before.
        around = [next((x for x in order if x[4] == best[4]), None) for order in ([x for x in sorted(near, key=lambda x: -x[2]) if said[x[2]][3] <= best[4][0]], [x for x in sorted(near, key=lambda x: x[2]) if said[x[2]][2] >= best[4][1]])]
        if all(around) and all(x[0] < CLOSE for x in around):
            of, (least, most) = (lambda x: self._in(rate, (said[x[2]][1] or next((u for _, u, *_ in said if u and u != NO_UNIT and "/" not in u and self._in(RATES[rate], u)), next(iter(KINDS[RATES[rate]])))) + "/" + x[3])), next((a, b) for _, k, a, b in SUMS[id_][0] if k == rate)
            size = lambda x: said[x[2]][0] * (of(x) or (None, 1))[1]
            best = min(around, key=size) if self.lang in BEHIND or not least <= size(around[0]) <= most else around[0]
        return best[3], best[2]

    def _apart(self, text, word, number):
        """How many signs stand between a word (begins, ends) and a number; a comma counts for many."""
        a, b = (word[1], number[2]) if word[0] < number[2] else (number[3], word[0])
        between = text[a:b]
        return len(between.strip()) + STOP * len(re.findall(r"[,;:。，、；：]|\.(?!\d)", between)) + CLOSE * bool(APART[self.lang] & set(between.split()))           # "3 m and length 8 m"

    def heard(self, id_, text, have=None):
        """{field: [number, unit]}: what was said, as far as it is clear which number is for what. have: what stands on the card already; it is only added to then, and a sentence with nothing but a number
        somewhere in it is a question."""
        fields, text = SUMS[id_][0], NO_AR[self.lang].sub("aar", text) if self.lang in NO_AR else text
        empty = [f for f, *_ in fields if have is None or not (have.get(f) or [None])[0]]
        if id_ == "sum-seed" and (self.units.tally or self.lang in THOUSAND):          # "масса тысячи сорок семь грамм": the weight of a thousand is 47, and not of 1047
            text = re.sub(rf"((?:{'|'.join(self._word(w) for w in WEIGHT.get(self.lang, WEIGHT['en']))})\w*\s+(?:\w{{1,5}}\s+){{0,2}}(?:{'|'.join(map(re.escape, self.units.tally.thousand)) if self.units.tally else THOUSAND[self.lang]})\w*)(?=\s+\w)", r"\1,", fold(text))
        read = self.units.without_taken_back(self.units.read(text, self.lang))
        changes = bool(have and self.lang in CHANGE and CHANGE[self.lang].search(read[0]))
        # "No, 300 by 250 metres", "no, 3 m across and 9 m long": both are said anew, and the "no" is none of a number
        both = not changes and len(read[1]) == 2 and (BY[self.lang].fullmatch(read[0][read[1][0][3]:read[1][1][2]]) or len(self._named(id_, *read, lambda f, i: True)) == 2)
        if have and not both and self._changes(read[0]):
            # "Statt 300 400" is no 300,400, and "cambia 300 in 400" no 300 inches
            for way in (text, re.sub(rf"(?<=\d)(\s?[^\W\d]*\s)(?:{INTO[self.lang]}|în)\s(?=\d)", r"\1, ", text) if self.lang in INTO else text, re.sub(r"(?<=\d)\s(?=\d{3}(?!\d))", " , ", text)):
                text_, said = self.units.read(way, self.lang, ranges=False)
                if (new := self._instead(id_, text_, said, have)) is not None:
                    return new
            if len(read[1]) > 1 and (gone := self._denied(*read)) is not None:          # "not 250, 400 long"
                read = read[0], [x for i, x in enumerate(read[1]) if i != gone]
        if have and not empty and len(read[1]) == 1 and self._more(id_, *read):
            return {}
        if changes and len(read[1]) == 1 and len(named := self._are_named(id_, read[0])) == 1 and (read[1][0][1] is None or self._in(kind := next(k for f, k, *_ in fields if f == named[0]), read[1][0][1])):           # "the width was wrong, 250"
            return {named[0]: [read[1][0][0], self._in(kind, read[1][0][1])[0] if read[1][0][1] else None]}
        # "1 km 200 m wide" is one measure where only one is asked for, and two where that leaves a field empty; so is "25 metres 80".
        apart = [("km", "m")] + [("m", "cm")] * all(kind == "long" for f, kind, *_ in fields if f in empty)
        # "10 km 6 m wide" are two: nobody says ten kilometres and six metres for one.
        far = len(read[1]) == 1 and read[1][0][1] == "km" and 0 < round(read[1][0][0] % 1, 6) < 0.1
        if len(read[1]) < len(empty) and (far or len(self._are_named(id_, read[0])) != 1) and len((two := self.units.read(text, self.lang, apart=apart))[1]) == len(empty):
            got = self._heard(id_, *two, have)
            if all(f in got and least <= got[f][0] * (self._in(kind, got[f][1]) or (None, 1))[1] <= most for f, kind, least, most in fields if f in empty):
                return got
        return self._heard(id_, *read, have)

    def _more(self, id_, text, said):
        """Is it so much more or less than before: "50 metres more", "10 metres longer"? "250, more or less" is 250."""
        (_, _, a, b), (both, more) = said[0], MORE[self.lang]
        for name in self.called[id_]:           # "Lado más largo 330" is its name
            text = re.sub(re.escape(name) if self.lang in DENSE else rf"(?<!\w){re.escape(name)}(?!\w)", lambda m: " " * len(m[0]), text)
        text = text[:a] + "#" + (text[b:] if self.lang in DENSE else re.sub(r"^\w+", "", text[b:]))
        return bool(more.search(LEAST.sub(" ", both.sub(" ", text) if both else text)))

    def _changes(self, text):
        """Is one number to be put in the place of another one?"""
        return bool(self.lang in CHANGE and CHANGE[self.lang].search(text)) or (any(w in text for w in self.nots) if self.lang in DENSE else bool(set(self.nots) & set(WORD.findall(text))))

    def _denied(self, text, said):
        """Which of the numbers is the one that is wrong: "not 300", "300 değil", "instead of 300"; None when that is not said."""
        if len(said) == 2 and self.lang in BUT and BUT[self.lang].search(text[said[0][3]:said[1][2]]) and set(self.nots) & set(WORD.findall(text[:said[0][2]])):
            return 0
        spots = [(m.span(), self.lang in NOT_AFTER) for w in self.nots for m in re.finditer(re.escape(w) if self.lang in DENSE else rf"(?<!\w){re.escape(w)}(?![\w\u0900-\u0dff])", text)]
        spots += [(m.span(), False) for m in INSTEAD[self.lang].finditer(text)] if self.lang in INSTEAD else []
        spots += [(m.span(), True) for m in INSTEAD_AFTER[self.lang].finditer(text)] if self.lang in INSTEAD_AFTER else []
        gone = {i for (a, b), behind in spots for i, (_, _, begins, ends) in enumerate(said) if re.fullmatch(r"[^\W\d]{0,3}\W?[^\W\d]{0,2}\s*" if behind else r"\s*(?:[^\W\d]{1,5}\s+){0,2}", text[ends:a] if behind else text[b:begins]) and (ends <= a if behind else b <= begins)}
        return gone.pop() if len(gone) == 1 else None

    def _are_named(self, id_, text):
        """The fields of which a word stands in it."""
        return [f for f, words in self.names.get(id_, {}).items() if any(re.search(self._word(w), text) for w in words) or self.units.figures(self.texts["sums"][id_]["names"][f]).strip() in text]

    def _whole_names(self, id_, text, said, kinds):
        """"Tank 3000 litres, litres per hectare 200": the names as they stand on the card, each before its number, or each behind it. ({field: where its number begins}, the text and the numbers without the names)"""
        names = sorted(((self.units.figures(name).strip(), f) for f, name in self.texts["sums"][id_]["names"].items()), key=lambda x: -len(x[0]))
        at = {f: m for name, f in names if (m := re.search(re.escape(name) if self.lang in DENSE else rf"(?<!\w){re.escape(name)}(?!\w)", text))}
        before = bool(at) and min(m.start() for m in at.values()) < min((x[2] for x in said if not any(m.start() <= x[2] < m.end() for m in at.values())), default=0)
        if at and not before and not self.lang in DENSE:          # "350 Körner TKG 45 Feldaufgang 90": two names between two numbers, so each of the others has its name in front of it
            rest = text
            for m in at.values():
                rest = rest[:m.start()] + " " * (m.end() - m.start()) + rest[m.end():]
            for m in at.values():
                i = next((i for i, x in enumerate(said) if x[3] <= m.start() and not text[x[3]:m.start()].strip()), 0)
                between = rest[said[i - 1][3]:said[i][2]] if i else ""
                before |= any(re.match(r"[\s:=,\-–]{0,4}\d", text[m.end():]) for m in at.values()) and sum(any(re.search(self._word(w), between) for w in words) for words in self.names.get(id_, {}).values()) > 1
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
        if id_ == "sum-seed":
            sown, weight = ("(?:" + "|".join(self._word(w) for w in all_[self.lang]) + r")[^\W\d]*" for all_ in (SEED, WEIGHT))
            gap = r"[\s-]*" if self.lang in DENSE else r"[\s-]+"
            behind = re.compile(rf"[\s-]*(?:[^\W\d]{{1,4}}{gap})??{sown}(?:{gap}{weight}|\s*(?:[:=,-]|[^\W\d]{{1,5}}\s)?\s*(?P<next>\d))")
            before = re.compile(rf"{weight}(?:{gap}[^\W\d]{{1,4}}){{0,2}}{gap}?$")
            light = {a for _, u, a, _ in said if u and u != NO_UNIT and self._in("light", u)}
            in_name = lambda a, b: (m := behind.match(text, b)) and (m["next"] is None or m.start("next") in light) or before.search(text[:a])
            said = [s for s in said if s[0] != 1000 or s[1] is not None or not in_name(s[2], s[3])]
        if id_ in ("sum-spray", "sum-nozzle") and any(s[1] for s in said):           # "one of the nozzles gives ..."
            said = [s for s in said if s[0] != 1 or s[1] is not None]
        for name in self.texts["sums"][id_]["names"].values():
            in_name = {float(n) for n in re.findall(r"(?<![\w.])\d+(?![\w.])", self.units.figures(name))} | {1.0}
            stems = [w[:-2] if len(w) > 5 else w for w in WORD.findall(fold(name)) if len(w) > (0 if self.lang in DENSE else 3)]
            said = [s for s in said if s[1] is not None or s[0] not in in_name or not any(text[s[3]:].lstrip().startswith(w) for w in stems)]
        return said

    def _heard(self, id_, text, said, have):
        fields, out = SUMS[id_][0], {}
        kinds = {f: kind for f, kind, *_ in fields}
        said = self._own_numbers(id_, text, said)
        if id_ == "sum-plants":                 # "90 000 pieds" are plants, and no feet
            said = [(n, None if u == "ft" and n >= 1000 else u, a, b) for n, u, a, b in said]
        whole, text, said = self._whole_names(id_, text, said, kinds)
        said = self._each(kinds, text, said if any(kinds[f] in RATES for f in whole) else self._based(kinds, text, said))
        said = self._of_some_land(kinds, text, said)
        called = {f: i for f, at in whole.items() for i, x in enumerate(said) if x[2] == at}
        others = len("".join(WORD.findall(text))) / 3 if self.lang in DENSE else len(WORD.findall(text))
        if have is not None and others > WORDS and not (id_ == "sum-dry" and len(said) == 1 and self.lang in DRYING and DRYING[self.lang].search(text)) and not any(self._in(kind, u) for _, u, *_ in said if u for _, kind, *_ in fields) and not (said and (whole or self.named(id_, text) or id_ == "sum-plants" and any(re.search(self._word(w), text) for w in ROWS.get(self.lang, ())))):
            return {}
        per = self._per(id_, text, said, {i for f, i in called.items() if kinds[f] not in RATES})
        units = [u for _, u, *_ in said]
        for at, (n, unit, *_) in enumerate(said):
            if unit is None:                # 300 by 200 m, 250 m long and 120 wide: the same unit
                near = [u for u in units[at + 1:at + 2] + units[max(0, at - 1):at] if u and sum(bool(self._in(kind, u)) for kind in kinds.values()) > 1]
                units[at] = near[0] if near else None
                if near and (kind := next((k for k in kinds.values() if self._in(k, near[0])), None)) and n * self._in(kind, near[0])[1] > next(most for _, k, _, most in fields if k == kind):
                    units[at] = next(iter(KINDS[kind]))         # "300 by 1.5 km": no field is 300 km long
        if per and per[1] is not None and (per[0] != "ha" or said[per[1]][1] is None):
            rate = RATES[next(k for k in kinds.values() if k in ("spray", "spread"))]
            units[per[1]] = (said[per[1]][1] or next((u for _, u, *_ in said if u and u != NO_UNIT and "/" not in u and self._in(rate, u)), next(iter(KINDS[rate])))) + "/" + per[0]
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
        wet = [i for i, u in enumerate(units) if i not in taken and (u == "%" or u is None and len(said) == 1)] if id_ == "sum-dry" and have and not empty("wet") and not empty("dry") and "dry" not in out and self.lang in DRYING and DRYING[self.lang].search(text) else []
        was, from_, since = WAS[self.lang]
        if len(wet) == 1 and not (was.search(text) or from_ and from_.search(text[:said[wet[0]][2]]) or since and since.search(text)) and said[wet[0]][0] <= have["wet"][0]:          # "and if I dry it to 15 percent?"
            units[wet[0]] = "%"
            put("dry", wet[0])
        for i in range(len(said)):
            places = [f for f in kinds if f not in out and fits(f, i)] if i not in taken else []
            if id_ == "sum-passes" and len(said) == 1 and len(places) == 2 and not any(map(empty, places)):           # "and with a 24 metre sprayer": not the field of 300 metres
                size = lambda f, n, u: n * (self._in(kinds[f], u) or (None, 1))[1]
                places.sort(key=lambda f: abs(math.log(max(size(f, said[i][0], units[i]), 1e-6) / size(f, *have[f]))))
            if places := [f for f in places if empty(f)] or places:
                put(places[0], i)
        left, bare = [f for f in kinds if f not in out], [i for i in range(len(said)) if i not in taken and units[i] is None and said[i][1] is None]
        left = free if len(bare) == len(free := [f for f in left if empty(f)]) else left
        counts = [f for f in left if kinds[f] == "count"]
        if id_ == "sum-plants" and len(bare) == 1 and not any(map(empty, kinds)):           # 50 are no plants on a hectare, but the way from row to row
            counts = [f for f, _, least, most in fields if f in left and least <= said[bare[0]][0] <= most][:1] or counts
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
        """"4 trailers of 10 tonnes" are 40, and so are "4 trailers, 10 tonnes each" and "4 times 10 tonnes". How much is on them is not known when something else stands between."""
        kind = next((k for k in kinds.values() if k in ("heavy", "mass")), None)
        for i, (n, unit, a, b) in enumerate(said[:-1]):
            m, its, c, d = said[i + 1]
            if not kind or unit not in (NO_UNIT, None) or not its or its == NO_UNIT or not self._in(kind, its):
                continue
            between, each = text[b:c], self.lang in EACH and EACH[self.lang].search(text[b:])
            if unit is None:                    # "4 times 10 tonnes", "4-szer 10 tonna", "4 x 10 tonnes"
                if self.lang in TIMES and re.fullmatch(rf"[\s-]*(?:{TIMES[self.lang]})\s*", between):
                    return [*said[:i], (round(n * m, 6), its, a, d), *said[i + 2:]]
            elif self.lang in OF_EACH and re.fullmatch(rf"\w*\s*(?:{fold(OF_EACH[self.lang])})\s*", between) or each and re.fullmatch(r"[^\d]{0,8}" if self.lang in DENSE else r"[^\d.;:]{0,22}", between):
                return [*said[:i], (round(n * m, 6), its, a, d), *said[i + 2:]]
            elif between.strip() and not re.search(r"[,;.:、，。]", between):
                return [*said[:i], (n, NO_UNIT, a, b), (m, NO_UNIT, c, d), *said[i + 2:]]
        return said

    def _based(self, kinds, text, said):
        """"50 kg on 1000 m2", "10アールあたり50キロ": so much of it on a hectare."""
        rate = next((RATES[k] for k in kinds.values() if k in RATES), None)
        if counted := next((of for f, of in PER.items() if f in kinds), None):            # "10アールあたり7000本", "7000 plants on 1000 m2"
            spots = [(i, n * of[1]) for i, (n, u, *_) in enumerate(said) if u and u != NO_UNIT and "/" not in u and (of := self._in("area", u)) and (n == 1 or any(abs(n * of[1] - b) < 0.01 * b for b in BASES))]
            free = [i for i, x in enumerate(said) if x[1] is None]
            if len(spots) != 1 or not free or self.units.alone(text, said, set(self.areas)):
                return said
            at, size = spots[0]
            i = min(free, key=lambda j: (abs(j - at), (j < at) == (self.lang in BEHIND)))
            n = said[i][0] * self._in("area", counted)[1] / size
            return [(round(n, 0 if n >= 100 else 1), *x[1:]) if j == i else (x[0], NO_UNIT, *x[2:]) if j == at else x for j, x in enumerate(said)]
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
        # "Tank 500 litres, 100 litres on 1000 m2": which of two that stand beside it is not told by how near they are, but by a comma, and by the way in which the language says "on".
        at, last = small[0], self.lang in BEHIND
        cut = lambda j: bool(re.search(r"[,;:、，；：。]", text[said[min(j, at)][3]:said[max(j, at)][2]]))
        base, i = said[at], min(much, key=lambda j: (abs(j - at), cut(j), (j < at) == last))
        n, unit = said[i][0] / (base[0] * self._in("area", base[1])[1]), next(u for u in (said[i][1] + "/ha",))
        kind = next(k for k in kinds.values() if k in RATES)
        if not (of := self._in(kind, unit)):
            return said
        return [(round(n, 4), of[0], min(said[i][2], base[2]), max(said[i][3], base[3])) if j == i else s for j, s in enumerate(said) if j != at]

    def _of_some_land(self, kinds, text, said):
        """"Fifty kilos a bigha": nobody knows how large that is, so it is not said how much goes on a hectare."""
        rate, counted = next((RATES[k] for k in kinds.values() if k in RATES), None), any(f in PER for f in kinds)
        spots = [m for m in LAND[self.lang].finditer(text)] if self.lang in LAND and (rate or counted) and not self.units.alone(text, said, set(self.areas)) else []
        for m in spots:
            number = next((x for x in said if x[2] < m.end() and m.start() < x[3] or x[3] <= m.start() and not text[x[3]:m.start()].strip()), None)
            if number and number[0] != 1:
                continue
            may = [i for i, x in enumerate(said) if x is not number and (x[1] is None if counted else x[1] and "/" not in x[1] and x[1] != NO_UNIT and self._in(rate, x[1]))]
            if may:
                i = min(may, key=lambda i: self._apart(text, m.span(), said[i]))
                said = [(x[0], NO_UNIT, *x[2:]) if j == i else x for j, x in enumerate(said)]
        return said

    def _instead(self, id_, text, said, have):
        """"Not 300 but 400", "change 300 to 400": of two numbers one stands on the card, and the other is to stand there. None when it is not that."""
        kinds = {f: kind for f, kind, *_ in SUMS[id_][0]}
        said = [(n, None if u == "s" and not any(self._in(kind, u) for kind in kinds.values()) else u, a, b) for n, u, a, b in said]           # "zamijeni 200 s 250": "with", and no seconds
        if len(said) != 2 or any(u == NO_UNIT for _, u, *_ in said) or len(named := self._named(id_, text, said, lambda f, i: said[i][1] is None or self._in(kinds[f], said[i][1]))) == 2:
            return None
        size = lambda f, n, u: n * (self._in(kinds[f], u) or (None, 1))[1]
        unit = lambda f, u: u or have[f][1]
        stands = [(f, i) for i, (n, u, *_) in enumerate(said) for f in kinds if have.get(f) and have[f][0] is not None and (u is None or self._in(kinds[f], u)) and abs(size(f, n, unit(f, u)) - size(f, *have[f])) < 1e-6 * max(1, abs(n))]
        gone = self._denied(text, said)
        if gone is None and self.units.alone(text, said, set(self.areas)):
            return None                     # "change 200 by 250 metres to acres"
        if gone is None and not (self.lang in CHANGE and CHANGE[self.lang].search(text)):
            return None                     # "No, 300, 250": nothing is said of what goes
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
        names = {f: [m.span() for w in words for m in re.finditer(self._word(w) + ("" if self.lang in DENSE else r"\w*"), text)] for f, words in self.names.get(id_, {}).items()}
        # "The weight of 1000 grains 45": these are none of the seeds that are sown
        thousand = id_ == "sum-seed" and not any(n == 1000 for n, *_ in said)
        spots = [(a, b, f) for f, all_ in names.items() for a, b in all_ if not (thousand and f == "seeds" and re.search(r"(?<!\d)1000\W*$", text[:a]))]
        if not spots or not said:
            return []
        first = min(spots)[0] < said[0][2]                         # "length 300, width 200", or "300 long and 200 wide"?
        near = sorted((self._apart(text, (a, b), s) + (5 if (a < s[2]) != first else 0), order, i, f) for order, (a, b, f) in enumerate(sorted(spots)) for i, s in enumerate(said) if (how := may(f, i)) and (how != 2 or self._apart(text, (a, b), s) < CLOSE or len(said) == 1 and len({f for *_, f in spots}) == 1))           # "latimea trebuie să fie 250"
        costs = {}
        for far, order, i, f in near:
            if far < STOP:
                costs.setdefault((f, i), (far, order))
        best, out = None, {}
        fields = list(dict.fromkeys(f for f, _ in costs))
        for places in itertools.product(*[[None, *(i for g, i in costs if g == f)] for f in fields]) if len(costs) <= 12 else ():
            pairs = [(f, i) for f, i in zip(fields, places) if i is not None]
            if len({i for _, i in pairs}) == len(pairs) and (best is None or (worth := (-len(pairs), sum(costs[p][0] for p in pairs), sorted(costs[p] for p in pairs))) < best):
                best, out = (-len(pairs), sum(costs[p][0] for p in pairs), sorted(costs[p] for p in pairs)), dict(pairs)
        return sorted(out.items(), key=lambda x: costs[x])

    def named(self, id_, text):
        """Is there a word in it for something on this card: "and it is 200 wide"?"""
        return any(re.search(self._word(w), fold(text)) for all_ in self.names.get(id_, {}).values() for w in all_)

    def _unit(self, kind, inches):
        return INCHES.get(kind) if inches and kind in INCHES else next(iter(KINDS[kind]))

    def card(self, id_, values, inches=False):
        """What the page shows: the fields with what is known, and the result when all is there and can be."""
        fields, reckon = SUMS[id_]
        t, shown, known = self.texts["sums"].get(id_, {}), [], {}
        for f, kind, least, most in fields:
            n, unit = values.get(f) or (None, None)
            unit, size = self._in(kind, unit) or (lambda u: (u, KINDS[kind][u]))(self._unit(kind, inches))
            own = [u for u in self.own if not self.texts["own"][u].get("seldom")]          # what is only understood, but not offered
            units = [u for u in KINDS[kind] if u] + [u for u in own if self._in(kind, u)]
            if kind in RATES and not any("/" in u for u in self.own):           # "kg/dekar", where one reckons so
                units += [f"{next(iter(KINDS[RATES[kind]]))}/{u}" for u in self.areas if u in own]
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

    def _makes(self, a, b):
        """How many of the unit b one of a is; None where they measure something else."""
        (many, a), (other, b) = self.own.get(a, (1, a)), self.own.get(b, (1, b))
        kind = next((k for k in SIZES if a in k and b in k), None)
        return kind and many * kind[a] / (other * kind[b])

    def same(self, text):
        """[[what was said, the same in another unit], ...]: 12 acres are 4.86 ha. Where no number is said both ways round: "how many square metres is an acre"."""
        out, show = [], lambda n, u, exact=False: f"\u2068{written(n, self.lang, exact)} {u}\u2069"
        text, said = self.units.read(text, self.lang, True)
        alone = [(u, text[a:b].strip()) for u, a, b in self.units.alone(text, said, {u for _, u, _ in self.units.all})]
        # One letter is mostly none, and the English "in" no inch.
        named = list(dict.fromkeys(u for u, w in alone if w != "in" and (len(w) > 1 or self.lang in DENSE and not w.isascii())))
        for n, unit, *_ in said:
            if unit == "°":                 # "20 degrees in Fahrenheit" are Celsius
                unit = "°F" if "°C" in named and "°F" not in named else "°C"
            if n < 0 and unit not in ("°C", "°F"):
                n = -n
            if unit in ("°C", "°F"):
                out.append([show(n, unit), show(n * 1.8 + 32, "°F") if unit == "°C" else show((n - 32) / 1.8, "°C")])
                continue
            to = [u for u in named if u != unit and n * (self._makes(unit, u) or 0) >= 0.01] or ([self.own[unit][1]] if unit in self.own else [p[p[0] == unit] for p in SAME if unit in p][:2])
            out += [[show(n, unit), show(n * self._makes(unit, u), u, n == 1)] for u in to]
        if not out:
            for i, a in enumerate(named):
                for b in named[i + 1:]:
                    if many := self._makes(a, b):
                        out += [[show(1, x), show(n, y, True)] for x, y, n in sorted(((a, b, many), (b, a, 1 / many)), key=lambda p: -p[2]) if n >= 0.01]
        return out


def _cut(text):
    out, at = [], 0
    while (a := text.find("{", at)) >= 0:
        b = text.index("}", a) + 1
        out += [text[at:a], text[a:b]]
        at = b
    return out + [text[at:]]
