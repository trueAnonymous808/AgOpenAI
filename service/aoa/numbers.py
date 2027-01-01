"""Numbers and their units in what was said: "háromszázszor kétszáz méter" is 300 and 200 m. Digits in every language; number words in those that the machine hears by itself."""
import re

from .said import HALF, NUMBERS, fold, whole
from .tally import HAN, SAID, Tally, han

_small = {lang: [[w for w, n in all_.items() if n == one] for one in range(100)] for lang, all_ in NUMBERS.items()}
# "Twenty-five hundred gallons", "fifteen hundred", "tizenötszáz" and "fünfzehnhundert" are as usual as "one thousand five hundred".
_hundreds = lambda lang, word: {o + gap + word: 100 * n for n in range(1, 100) if n % 10 for o in _small[lang][n] for gap in ("", " ")} | {word: 100}
_listed = lambda *words: {fold(w): 100 * n for n, all_ in enumerate(words, 1) for w in all_.split("/")}
HUNDREDS = {"hu": _hundreds("hu", "szaz"), "en": _hundreds("en", "hundred") | {"a hundred": 100}, "de": _hundreds("de", "hundert"),
            "pl": _listed("sto/stu", "dwieście/dwustu", "trzysta/trzystu", "czterysta/czterystu", "pięćset/pięciuset", "sześćset/sześciuset", "siedemset/siedmiuset", "osiemset/ośmiuset", "dziewięćset/dziewięciuset"),
            "uk": _listed("сто/ста", "двісті/двохсот", "триста/трьохсот", "чотириста/чотирьохсот", "п'ятсот/пятсот/п'ятисот/пятисот", "шістсот/шестисот", "сімсот/семисот", "вісімсот/восьмисот", "дев'ятсот/девятсот/дев'ятисот/девятисот")}
THOUSAND = {"hu": "ezer", "en": "(?:a )?thousand", "de": "tausend", "pl": "tysi(?:ac(?:e|a)?|ecy)", "uk": "тисяч[аіу]?"}
AND = {"en": r"and\s+", "de": r"und\s*"}
POINT = {"hu": "egesz|vesszo", "en": "point", "de": "komma|punkt", "pl": "przecinek|i|kropka", "uk": "кома|цілих|ціла|крапка"}
# "Deux virgule cinq", "две целых пять десятых": where else numbers in letters are read by tally.py. Without it "deux virgule cinq hectares" was five.
COMMA = {"bg": "цял[оа] и|цели и|цял[оа]|цели|запетая|точка", "cs": "cel[aeo]|celych|carka|tecka", "da": "komma|punktum", "es": "coma|punto", "et": "koma|punkt", "fi": "pilkku|piste", "fr": "virgule|point", "gu": "પોઇન્ટ|પોઈન્ટ|દશાંશ", "hr": "zarez|cijel(?:a|e|ih|i|o)|cel(?:a|e|ih|i|o)|tocka",
         "it": "virgola|punto", "lt": "kablelis|sveik\\w+ ir|taskas", "lv": "komats|vesel\\w+ un|punkts", "nl": "komma|punt", "no": "komma|punktum", "pt": "virgula|ponto", "pt-BR": "virgula|ponto", "ro": "virgula|punct", "ru": "цел(?:ых|ая|ое|ую)(?: и)?|запятая|точка", "sk": "cel[aeo]|celych|ciarka|bodka",
         "sl": "cel(?:a|ih|o|i)|vejica|pika", "sr": "zarez|zapeta|cel(?:a|e|ih|i|o)|cijel(?:a|e|ih|i|o)|tacka", "sv": "komma|punkt", "ta": "புள்ளி|பாயிண்ட்", "tr": "virgul|nokta", "ur": "اعشاریہ|پوائنٹ", "vi": "phay|cham"}
ZERO = {"bg": "нула", "cs": "nula", "da": "nul", "es": "cero", "et": "null", "fi": "nolla", "fr": "zero", "gu": "શૂન્ય|ઝીરો", "hr": "nula", "it": "zero", "lt": "nulis", "lv": "nulle", "nl": "nul", "no": "null", "pt": "zero", "pt-BR": "zero", "ro": "zero", "ru": "ноль|нуль", "sk": "nula", "sl": "nic|nula", "sr": "nula", "sv": "noll",
        "ta": "பூஜ்ஜியம்|பூஜ்யம்", "tr": "sifir", "ur": "صفر|زیرو", "vi": "khong"}
POINT, COMMA, ZERO = ({lang: fold(words) for lang, words in all_.items()} for all_ in (POINT, COMMA, ZERO))
HAN_POINT = re.compile(f"([{''.join(HAN)}十百千万]+|\\d+)\\s?(?:点|點|コンマ|てん)\\s?([{''.join(HAN)}]+|\\d+)(?![{''.join(HAN)}十百\\d分半])")          # 二点五; and 两点五分 is five past two
PARTS = {"hu": ("tized", "szazad", "ezred"), "uk": ("десят\\w+", "сот\\w+", "тисячн\\w+"), "pl": ("dziesiat\\w+", "setn\\w+", "tysieczn\\w+"), "ru": ("десят\\w+", "сот\\w+", "тысячн\\w+"),
         "bg": ("десет[иа]\\w*", "стотни\\w*", "хилядни\\w*"), "cs": ("desetin\\w*", "setin\\w*", "tisicin\\w*"), "sk": ("desatin\\w*", "stotin\\w*", "tisicin\\w*"), "hr": ("desetin\\w*|deset(?:ih|a)", "stotin\\w*|stot(?:ih|a)", "tisucin\\w*"), "sr": ("desetin\\w*|deset(?:ih|a)", "stotin\\w*|stot(?:ih|a)", "hiljadit\\w*"), "sl": ("desetin\\w*", "stotin\\w*", "tisocin\\w*")}         # "egy egész öt század" is 1.05
# "70 thousand", "3.5 million": digits with a word behind them, in every language.
MANY = {"bg": {"хиляд[аи]|хил": 1e3, "милион\\w*|млн": 1e6}, "cs": {"tisic\\w*|tis": 1e3, "milion\\w*|mil": 1e6}, "da": {"tusind\\w*": 1e3, "million\\w*|mio": 1e6}, "de": {"tausend": 1e3, "million(?:en)?|mio": 1e6}, "en": {"thousand": 1e3, "lakh": 1e5, "million": 1e6},
        "es": {"mil": 1e3, "millon(?:es)?(?: de)?": 1e6}, "et": {"tuhat|tuhande\\w*": 1e3, "miljon\\w*": 1e6}, "fi": {"tuhat\\w*|tuhan\\w*": 1e3, "miljoon\\w*": 1e6}, "fr": {"mille": 1e3, "millions?(?: de)?": 1e6}, "gu": {"હજાર": 1e3, "લાખ": 1e5}, "hr": {"tisuc\\w*|hiljad\\w*": 1e3, "milijun\\w*|milion\\w*": 1e6},
        "hu": {"ezer": 1e3, "millio": 1e6}, "it": {"mila|mille": 1e3, "milion[ei](?: di)?": 1e6}, "ja": {"千": 1e3, "万": 1e4}, "lt": {"tukst\\w*": 1e3, "milijon\\w*": 1e6}, "lv": {"tukst\\w*": 1e3, "miljon\\w*": 1e6}, "nl": {"duizend": 1e3, "miljoen": 1e6}, "no": {"tusen": 1e3, "million\\w*": 1e6},
        "pl": {"tys\\w*": 1e3, "milion\\w*|mln": 1e6}, "pt": {"mil": 1e3, "milh(?:ao|oes)(?: de)?": 1e6}, "pt-BR": {"mil": 1e3, "milh(?:ao|oes)(?: de)?": 1e6}, "ro": {"mii|mie": 1e3, "milio\\w*": 1e6}, "ru": {"тысяч\\w*|тыс": 1e3, "миллион\\w*|млн": 1e6}, "sk": {"tisic\\w*|tis": 1e3, "milion\\w*|mil": 1e6},
        "sl": {"tisoc\\w*": 1e3, "milijon\\w*": 1e6}, "sr": {"hiljad\\w*": 1e3, "milion\\w*": 1e6}, "sv": {"tusen": 1e3, "miljon\\w*": 1e6}, "ta": {"ஆயிரம்": 1e3, "லட்சம்|இலட்சம்": 1e5}, "tr": {"bin": 1e3, "milyon": 1e6}, "uk": {"тисяч\\w*|тис": 1e3, "мільион\\w*|млн": 1e6}, "ur": {"ہزار": 1e3, "لاکھ": 1e5},
        "vi": {"nghin|ngan": 1e3, "trieu": 1e6}, "zh-Hans": {"千(?![克米瓦])": 1e3, "万": 1e4}}
MANY = {lang: {fold(words): n for words, n in all_.items()} for lang, all_ in MANY.items()}
# A part of one, only with a measure right behind it: "half a hectare".
# "12 hundred", "4 száz": digits with the word behind them. The small numbers in letters of the languages that the machine does not hear by itself stand before it, too: "quatre cents".
HUNDRED = {"en": "hundred", "de": "hundert", "hu": "szaz", "fr": "cents?", "nl": "honderd", "sv": "hundra", "no": "hundre", "da": "hundrede", "ja": "百", "zh-Hans": "百"}
PIECES = {"hu": {"haromnegyed": 0.75, "negyed": 0.25, "fel": 0.5}, "en": {r"(?:three|3)[ -]quarters(?: of)?(?: an?)?": 0.75, r"(?:a )?quarter(?: of)?(?: an?)?": 0.25, r"half(?: of)?(?: an?)?": 0.5}, "de": {r"(?:drei|3 ?)viertel": 0.75, "viertel": 0.25, r"halb(?:e[nmrs]?)?": 0.5},
          "pl": {"(?:trzy|3) czwarte": 0.75, "cwierc": 0.25, "pol": 0.5}, "uk": {"(?:три|3) чверті": 0.75, "чверть": 0.25, "пів|половин\\w*": 0.5}, "bg": {"половин": 0.5}, "cs": {"pul": 0.5}, "da": {"(?:en |et )?halvt?": 0.5}, "es": {"medi[oa]": 0.5}, "et": {"pool": 0.5}, "fi": {"puoli": 0.5}, "fr": {"(?:une? )?demie?": 0.5},
          "hr": {"pola?": 0.5}, "it": {"mezz[oa]": 0.5}, "ja": {"半": 0.5}, "lt": {"puse|pus": 0.5}, "lv": {"pus\\w*": 0.5}, "nl": {"(?:een )?hal(?:f|ve)": 0.5}, "no": {"(?:en |et )?halvt?": 0.5}, "pt": {"mei[oa]": 0.5}, "pt-BR": {"mei[oa]": 0.5}, "ro": {"jumatate(?: de)?": 0.5}, "ru": {"пол|половин\\w*": 0.5}, "sk": {"pol": 0.5},
          "sl": {"pol": 0.5}, "sr": {"pola?": 0.5}, "sv": {"(?:en |ett )?halvt?": 0.5}, "tr": {"yarim": 0.5}, "vi": {"nua": 0.5}, "zh-Hans": {"半": 0.5}}
PIECES = {lang: {fold(words): n for words, n in all_.items()} for lang, all_ in PIECES.items()}
MINUS = fold("minusz|miinus|minus|минус|мінус|menos|meno|moins|eksi|âm|零下|负|マイナス|氷点下|માઈનસ|மைனஸ்|منفی|مائنس")
SIGNS = "\u0e00-\u0eff\u3040-\u30ff\u4e00-\u9fff"           # writings that put no space between two words
START = rf"(?:(?<![\w.])|(?<=[{SIGNS}]))"
# One and a half, in letters, where else numbers are written in digits; and in the south of Asia a word before the number: "ساڑھے 3" is 3.5.
ONE_HALF = {"bg": "един и половина|една и половина|едно и половина", "cs": "jeden a pul|pul ?druheho|jednu a pul|jedna a pul", "da": "halvanden|halvandet|en og en halv|et og et halvt", "de": "eineinhalb|anderthalb|ein und ein halb|einundeinhalb", "en": "one and a half|one and one half", "es": "uno y medio|una y media|un[oa]? y medi[oa]", "et": "poolteist|pooleteise",
            "fi": "puolitoista|puolentoista", "fr": "une? et demie?", "gu": "દોઢ", "hr": "jed(?:an|na|no) i pol?|jedan i pola", "hu": "masfel|egy es fel", "it": "un[oa]? e mezz[oa]", "ja": "一つ半", "lt": "pusantr\\w+", "lv": "pusotr\\w+", "nl": "anderhalf|anderhalve?", "no": "halvannen|halvannet|en og en halv", "pl": "poltor(?:a|ej)|jeden i pol",
            "pt": "uma? e mei[oa]", "pt-BR": "uma? e mei[oa]", "ro": "un[ua] si jumatate|un[ua] jumate", "ru": "полтор\\w+", "sk": "jeden a pol|jedna a pol|pol ?druha", "sl": "en[ao]? in pol|poldrug\\w{0,3}", "sr": "jed(?:an|na|no) i po(?:la?)?", "sv": "en och en halv|ett och ett halvt|halvannan", "ta": "ஒன்றரை", "tr": "bir bucuk", "uk": "півтор\\w+", "ur": "ڈیڑھ", "vi": "mot ruoi", "zh-Hans": "一个半"}
TWO_HALF = {"gu": "અઢી", "ur": "ڈھائی|اڑھائی", "ta": "இரண்டரை"}
# Tamil puts the half into the word of the number, for every one of them.
FUSED = {"ta": {"மூன்றரை": 3.5, "நான்கரை|நாலரை": 4.5, "ஐந்தரை|அஞ்சரை": 5.5, "ஆறரை": 6.5, "ஏழரை": 7.5, "எட்டரை": 8.5, "ஒன்பதரை": 9.5, "பத்தரை": 10.5}}
# "Полтораста" is a hundred and a half, and no one and a half.
ONE_HALF["ru"], ONE_HALF["uk"] = r"полтор(?!аст)\w+", r"півтор(?!аст)\w+"
WORDS = {"ru": {r"полтораст\w+": 150, r"пол\s?(?:тысячи|тыщи)": 500}, "uk": {r"півтораст\w+": 150, r"пів\s?тисячі": 500}}
WORDS = {lang: {fold(w): n for w, n in all_.items()} for lang, all_ in WORDS.items()}
ONE_HALF, TWO_HALF = ({lang: fold(words) for lang, words in all_.items()} for all_ in (ONE_HALF, TWO_HALF))
FUSED = {lang: {fold(words): n for words, n in all_.items()} for lang, all_ in FUSED.items()}
BEFORE = {"gu": {"સાડા": 0.5, "સવા": 0.25, "પોણા": -0.25}, "ur": {"ساڑھے": 0.5, "سوا": 0.25, "پونے": -0.25}}
BEFORE = {lang: {fold(w): n for w, n in all_.items()} for lang, all_ in BEFORE.items()}
# "Two and a quarter", "2 and three quarters".
QUARTER = {"hu": ("es (?:egy )?negyed", "es haromnegyed"), "en": ("and (?:a|one|1) quarter", "and (?:three|3) quarters"), "de": ("(?:und )?ein ?viertel", "(?:und )?dreiviertel"), "pl": ("i (?:jedna )?cwierc", "i trzy czwarte"), "uk": ("з чвертю", "і три чверті"), "ru": ("с четвертью", "и три четверти"), "fr": ("(?:et )?(?:un )?quart", "(?:et )?trois quarts"),
           "es": ("y (?:un )?cuarto", "y tres cuartos"), "it": ("e (?:un )?quarto", "e tre quarti"), "pt": ("e (?:um )?quarto", "e tres quartos"), "pt-BR": ("e (?:um )?quarto", "e tres quartos"), "nl": ("en een kwart", "en drie ?kwart"), "da": ("og en kvart", "og trekvart"), "no": ("og en kvart", "og trekvart"), "sv": ("och en kvart", "och trekvart"),
           "cs": ("a ctvrt", "a tri ctvrte"), "sk": ("a stvrt", "a tri stvrte"), "bg": ("и четвърт", "и три четвърти"), "ro": ("si un sfert", "si trei sferturi"), "hr": ("i cetvrt", "i tri cetvrt(?:i|ine)"), "sr": ("i cetvrt", "i tri cetvrtine"), "sl": ("in cetrt", "in tri cetrt(?:i|ine)"), "fi": ("ja neljannes", "ja kolme neljannesta"), "et": ("ja veerand", "ja kolmveerand"),
           "lt": ("su ketvirciu", "ir trys ketvirciai"), "lv": ("ar ceturtdalu", "un tris ceturtdalas"), "tr": ("ceyrek",)}
QUARTER = {lang: tuple(map(fold, all_)) for lang, all_ in QUARTER.items()}
# Measures whose size nobody can know: a number of them is none for the card, and least of all the same number of tonnes.
STRANGE = {"": "bushel bu. hundredweight cwt quintal millilit mililit milliliit decilit centilit", "en": "ounce pint quart sack bag bale barrel trailer load roll truck", "de": "unze sack säck ballen rundballen quaderballen großballen scheffel anhänger hänger fuhre ladung rolle wagen fass fässer", "hu": "deci zsák bála körbála nagybála pótkocsi kocsi utánfutó szekér hordó láda", "fr": "once sac boisseau botte balle ballot remorque benne rouleau journau journal",
           "es": "onza saco costal fanega bala paca alpaca fardo remolque rollo arroba fanegada marjal tahulla aranzada", "it": "sacc ball rotoball rimorchi carr rotol pertich biolc giornat tornatur", "pt": "saco fardo bala rolo reboque carrada geira alqueire", "pt-BR": "fardo bala rolo reboque carreta carga caminhão caminhões bag alqueire tarefa", "ro": "sac balot remorc rulou rulo pogon pogoane", "nl": "zak baal balen kar wagen aanhanger rol gemet gemeten morgen roede", "da": "sæk balle rundballe vogn læs anhænger rulle tønde tønder",
           "no": "sekk ball rundball henger lass vogn rull", "sv": "säck bal rundbal vagn lass släp rulle", "fi": "säkki säkk säke paali paal pyöröpaal kärry peräkärry kuorma", "et": "kott koti kotti pall haagis haagist käru koorem koorma rull", "lt": "maiš bal ryšul rulon priekab", "lv": "mais ķīp rull piekab pūrviet", "pl": "worek work bel bal balot przyczep kostk mórg morg morgi", "cs": "pytel pytl balík vlek přívěs valník fůr fur korc korec",
           "sk": "vrece vriec vreci balík príves vlečk fúr", "sl": "vreč bal prikolic", "hr": "vreć bal prikolic", "sr": "vreć džak bal prikolic", "bg": "милилит чувал бал ремарке рул", "ru": "миллилит децилит мешк мешок тюк рулон прицеп телег десятин", "uk": "мілілітр децилітр мішк мішок тюк рулон причіп причеп морг десятин", "tr": "çuval torba balya römork rulo kasa evlek", "gu": "મિલી મિલિ ગુણી થેલ ગાંસડી ટ્રોલી ટ્રેલર વીઘ", "ta": "மில்லி மிலி மூட்டை கட்டு டிரெய்லர் டிராலி மா", "ur": "ملی بوری بورے گٹھ گانٹھ ٹرالی ٹریلر بیگھ بیگہ مربع",
           "vi": "xe bao kiện cuộn rơmoóc rơ-moóc sào công mẫu", "ja": "ミリリットル 袋 ロール 梱包 トレーラー 台", "zh-Hans": "毫升 袋 包 捆 卷 车 拖车 筐"}
STRANGE = {lang: re.compile(r"\s*-?\s*(?:(?:ml|dl|cl|cc|oz|мл|mi li lit)(?![a-zа-я])|(?:" + "|".join(sorted({w.replace(".", r"\.") for w in map(fold, f"{STRANGE['']} {all_}".split())}, key=len, reverse=True)) + ("))" if lang in ("ja", "zh-Hans") else r")(?! nhieu)[\w\u0900-\u0dff]{0,5}(?![\w\u0900-\u0dff]))")) for lang, all_ in STRANGE.items()}
# Percent is said before its number there.
AHEAD = {"tr": re.compile(r"(?:yuzde\s*|(?<!\d)%)$"), "zh-Hans": re.compile(r"百分之\s*$")}
# Those of them that are so much land: "50 kg a bigha" is not said of a hectare.
LAND = {"fr": "journau journal", "it": "pertich biolc giornat tornatur", "es": "fanega fanegada marjal tahulla aranzada", "pt": "geira alqueire", "pt-BR": "alqueire tarefa", "nl": "gemet gemeten morgen", "pl": "mórg morg", "ro": "pogon pogoane", "lv": "pūrviet", "vi": "sào công mẫu", "gu": "વીઘ", "ur": "بیگھ بیگہ مربعے", "ru": "десятин", "uk": "морг десятин", "cs": "korc korec", "tr": "evlek"}
LAND = {lang: re.compile(r"(?<!\w)(?:" + "|".join(sorted(map(fold, words.split()), key=len, reverse=True)) + r")[\w\u0900-\u0dff]{0,5}(?![\w\u0900-\u0dff])") for lang, words in LAND.items()}
# From so much to so much: neither of the two.
TO = {"en": "to", "de": "bis", "fr": "a", "es": "a", "it": "a", "pt": "a", "pt-BR": "a", "ro": "la", "nl": "tot", "da": "til", "no": "til", "sv": "till", "pl": "do", "cs": "az", "sk": "az", "sl": "do", "hr": "do", "sr": "do", "bg": "до", "ru": "до", "uk": "до", "lt": "iki", "lv": "lidz", "et": "kuni", "tr": "ila", "vi": "den", "ja": "から", "zh-Hans": "到|至", "gu": "થી", "ta": "முதல்", "ur": "سے"}
TO = {lang: fold(w) for lang, w in TO.items()}
WIDE = {"fr", "es", "it", "pt", "pt-BR", "ro"}           # there the word is "at", too: "6 à 8 km/h". Elsewhere "2 to 5 hectares" is plain enough
# "5 or 6 hectares", "between 150 and 180 kilos": neither of the two as well. ("between", "and", and what stands behind them where it is said there).
OR = {"bg": "или", "cs": "nebo|anebo|ci", "da": "eller", "de": "oder", "en": "or", "es": "o|u", "et": "voi", "fi": "tai", "fr": "ou", "gu": "કે|અથવા", "hr": "ili", "hu": "vagy", "it": "o|oppure", "ja": "か|または", "lt": "ar|arba", "lv": "vai", "nl": "of", "no": "eller", "pl": "albo|lub|czy", "pt": "ou", "pt-BR": "ou", "ro": "sau", "ru": "или", "sk": "alebo|ci",
      "sl": "ali", "sr": "ili", "sv": "eller", "ta": "அல்லது", "tr": "veya|ya da", "uk": "або|чи", "ur": "یا", "vi": "hoac|hay", "zh-Hans": "或|或者|还是"}
OR = {lang: fold(w) for lang, w in OR.items()}
MIDST = {"bg": ("между", "и"), "cs": ("mezi", "a"), "da": ("mellem", "og"), "de": ("zwischen", "und"), "en": ("between", "and"), "es": ("entre", "y|e"), "fr": ("entre", "et"), "hr": ("izmedu|između|izmedju", "i"), "it": ("tra|fra", "e|ed"), "lt": ("tarp", "ir"), "lv": ("starp", "un"), "nl": ("tussen", "en"), "no": ("mellom", "og"),
         "pl": ("miedzy|pomiedzy", "a|i"), "pt": ("entre", "e"), "pt-BR": ("entre", "e"), "ro": ("intre", "si"), "ru": ("между", "и"), "sk": ("medzi", "a"), "sl": ("med", "in"), "sr": ("izmedu|između|izmedju", "i"), "sv": ("mellan", "och"), "uk": ("між", "і|та|й"), "vi": ("giua|tu", "va|đen")}
MIDST = {lang: tuple(map(fold, w)) for lang, w in MIDST.items()}
MIDST_AFTER = {"hu": ("es", "kozott|kozotti|kozt"), "et": ("ja", "vahel"), "fi": ("ja", "valilla|valissa|valilta"), "tr": ("ile|ve", "arasinda|arasi"), "ja": ("と", "の間"), "zh-Hans": ("和|与", "之间"), "gu": ("અને", "વચ્ચે"), "ta": ("மற்றும்", "இடையே|இடையில்"), "ur": ("اور", "کے درمیان")}
MIDST_AFTER = {lang: tuple(map(fold, w)) for lang, w in MIDST_AFTER.items()}
NO_UNIT = "?"
# "400 in length", "80000 in 75 cm", "400 in der Länge" are no inches: "in" is one only where nothing goes on, or what one measures in inches.
INCH = re.compile(r"\s*(?:$|[,.;:!?)/]|(?:x|by|and|or|plus|wide|long|high|tall|deep|apart|across|spac\w*|row\w*|nozzle\w*|rain\w*|of rain|per|pro)(?!\w))")
# Two measures one behind the other that are one: "1 minute 12 seconds", "2 m 50 cm". In Chinese 分 is a minute and a tenth of a mu.
JOINED = {("亩", "min"): 0.1, ("h", "min"): 1 / 60, ("min", "s"): 1 / 60, ("m", "cm"): 0.01, ("ft", "in"): 1 / 12, ("t", "kg"): 0.001, ("km", "m"): 0.001}
# What stands behind it without a unit: "2 m 50", "6 foot 6", "1 km 200", "1 min 12". {unit: (the unit of it, how it is written, no more than so many of the first)}
BARE = {"m": ("cm", r"[2-9][05]", 30), "ft": ("in", r"\d|1[01]", 30), "km": ("m", r"\d00|\d50", 50), "min": ("s", r"[0-5]?\d", 60), "h": ("min", r"[0-5]\d", 24)}
# "Är" and "år", "is" and "year", are no ares once their signs are gone.
NO_AR = {"sv": re.compile(r"(?<!\w)(?:är|år)(?!\w)", re.I), "da": re.compile(r"(?<!\w)år(?!\w)", re.I), "no": re.compile(r"(?<!\w)år(?!\w)", re.I)}
OF_NAME = "in|em|ve|w|v|в|у|на|по|per|pro|pr|metrisch|en(?= (?:metros|centimetros|metres|kilom))"            # "width in metres 80" is no metre and eighty
# Somebody puts himself right in the middle of a sentence: "500, no, 600 metres". Where the same word is "not" it means that only when something is cut off behind it.
NO = {"bg": "", "cs": "", "da": "nej|ikke", "de": "nein|ne|nee|nicht", "en": "no|nope", "es": "", "et": "", "fi": "", "fr": "non", "gu": "ના", "hr": "", "hu": "", "it": "no", "ja": "いや|いえ|いいえ", "lt": "", "lv": "nē", "nl": "nee", "no": "nei", "pl": "", "pt": "", "pt-BR": "",
      "ro": "", "ru": "нет", "sk": "", "sl": "", "sr": "", "sv": "nej", "ta": "இல்லை", "tr": "hayır|yok", "uk": "ні", "ur": "نہیں", "vi": "à không|ý không", "zh-Hans": "不对|不是|不不|哦不|啊不"}
NO_NOT = {"bg": "не", "cs": "ne", "es": "no", "et": "ei", "fi": "ei|eiku", "hr": "ne", "hu": "nem", "lt": "ne", "pl": "nie", "pt": "não", "pt-BR": "não", "ro": "nu", "sk": "nie", "sl": "ne", "sr": "ne|не", "vi": "không"}
PARDON = {"bg": "извинявай|извинете|тоест|всъщност|по-точно", "cs": "pardon|vlastně|teda|chci říct|promiň", "da": "undskyld|jeg mener|rettelse", "de": "quatsch|ich meine|besser gesagt|entschuldigung|sorry|pardon|stimmt nicht|falsch", "en": "sorry|i mean|rather|make that|wait|i meant|correction",
          "es": "perdón|digo|mejor dicho|quiero decir", "et": "vabandust|tähendab|õigemini", "fi": "anteeksi|siis|tai siis|tarkoitan", "fr": "pardon|je veux dire|plutôt|enfin", "gu": "માફ કરો|એટલે કે", "hr": "pardon|oprosti|mislim|zapravo", "hu": "bocsánat|bocs|vagyis|illetve|akarom mondani|jobban mondva|mégsem|azaz|izé",
          "it": "scusa|anzi|volevo dire|cioè|pardon", "ja": "じゃなくて|じゃない|ではなく|違う|失礼|間違えた", "lt": "atsiprašau|tai yra|tiksliau", "lv": "atvainojiet|piedod|tas ir|pareizāk", "nl": "sorry|ik bedoel|pardon|of nee|wacht", "no": "unnskyld|beklager|jeg mener", "pl": "przepraszam|znaczy|to znaczy|raczej|pardon",
          "pt": "desculpa|digo|quer dizer|aliás|perdão", "pt-BR": "desculpa|digo|quer dizer|aliás|perdão", "ro": "pardon|scuze|adică|vreau să zic|mai bine zis", "ru": "то есть|вернее|точнее|извини|извините|прости|ой", "sk": "pardon|vlastne|teda|prepáč", "sl": "oprosti|mislim|pardon|pravzaprav",
          "sr": "pardon|izvini|mislim|zapravo", "sv": "förlåt|ursäkta|jag menar", "ta": "மன்னிக்கவும்|அதாவது", "tr": "pardon|yani|daha doğrusu|özür dilerim", "uk": "тобто|вірніше|точніше|вибач|вибачте|перепрошую|ой", "ur": "معاف کیجیے|میرا مطلب", "vi": "xin lỗi|ý tôi là|nhầm", "zh-Hans": "应该是|错了|说错了|我是说"}
NO, NO_NOT, PARDON = ({lang: fold(words) for lang, words in all_.items()} for all_ in (NO, NO_NOT, PARDON))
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


def _between(text, lang=None):
    """5-6, and with the language "300 to 400": a sign between the two that read() knows."""
    near = lambda most: lambda m: f"{m[1]}\u2026{m[2]}" if 1 < float(m[2]) / (float(m[1]) or 1) <= most else m[0]
    if lang is not None:
        n, unit, gap = r"(\d+(?:\.\d+)?)", r"(?:\s?(?:[^\W\d]{1,12}|[²%])){0,2}?", r"\s*" if lang in DENSE else r"\s+"
        end = r"(?![\d]|\.\d)"
        if lang in MIDST:
            text = re.sub(rf"(?<!\w)(?:{MIDST[lang][0]})\s+{n}{unit}\s+(?:{MIDST[lang][1]})\s+{n}{end}", near(5), text)
        if lang in MIDST_AFTER:
            text = re.sub(rf"(?<![\d.,]){n}\w*{unit}{gap}(?:{MIDST_AFTER[lang][0]}){gap}{n}{end}(?=[^\d,;]{{0,30}}?(?:{MIDST_AFTER[lang][1]}))", near(5), text)
        text = re.sub(rf"(?<![\d.,]){n}(?:[^\W\d]{{0,4}}|{unit}){gap}(?:{OR[lang]}){gap}{n}{end}", near(3), text)
        if lang not in WIDE:
            text = re.sub(rf"(?<![\d.,]){n}\s*(?:{TO.get(lang, '(?!)')})\s*{n}{end}", near(5), text)
    return re.sub(r"(?<![\d.,\-–])(\d+(?:[.,]\d+)?)\s?[-–—]\s?(\d+(?:[.,]\d+)?)(?![\d\-–]|[.,]\d)" if lang is None else rf"(?<![\d.,])(\d+(?:\.\d+)?)\s*(?:[-–—]|{TO.get(lang, '(?!)')})\s*(\d+(?:\.\d+)?)(?![\d]|\.\d)",
                  lambda m: f"{m[1]}\u2026{m[2]}" if 1 < float(m[2].replace(",", ".")) / (float(m[1].replace(",", ".")) or 1) <= 2 else m[0], text)


def digits(text, lang, between=False):
    """The folded text with the spoken numbers in digits. between: "5-6" is taken for what it is, neither of the two."""
    if between:
        def words(m):           # "twenty-thirty hectares"; "twenty-five" is one number
            a, b = (_digits(w, lang).strip() for w in m.groups())
            return f"{a}\u2026{b}" if all(re.fullmatch(r"\d+(?:\.\d+)?", n) for n in (a, b)) and 1 < float(b) / (float(a) or 1) <= 2 else m[0]
        text = _between(re.sub(r"(?<![\w-])([^\W\d_]+)[-–]([^\W\d_]+)(?![\w-])", words, text))
    text = _digits(text, lang)
    return _between(text, lang) if between else text


def _step(n):
    """Of what a half is one when it is said with this number: "ساڑھے تین سو" is 350, and "ba trăm rưỡi" as well."""
    return next((s for s in (1000, 100) if n and n % s == 0), 1)


def _digits(text, lang):
    text = whole(re.sub("[\u00a0\u202f]", " ", fold(text)), lang)
    for words, n in WORDS.get(lang, {}).items():
        text = re.sub(rf"(?<!\w)(?:{words})(?!\w)", f"{n} ", text)
    if lang == "en":            # "one eighty pounds per acre", "two fifty an acre": only where something goes on a measure, for "two fifty pound bags" are two
        text = re.sub(r"(?<!\w)(one|two|three|four|five|six|seven|eight|nine) ((?:ten|eleven|twelve|(?:thir|four|fif|six|seven|eigh|nine)teen|twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety)(?: (?:one|two|three|four|five|six|seven|eight|nine))?)(?= (?:\w+ )?(?:per|an|a|to the) | (?:metres|meters|litres|liters|kilos|kilograms|tonnes|tons|pounds|gallons|feet|yards|hectares|acres|seeds|grains|plants)(?!\w))", r"\1 hundred \2", text)
    edge = ("", "") if lang in DENSE else (r"(?<!\w)", r"(?!\w)")
    for words, n in ((ONE_HALF.get(lang), "1.5"), (TWO_HALF.get(lang), "2.5"), *((w, str(n)) for w, n in FUSED.get(lang, {}).items())):
        text = re.sub(f"{edge[0]}(?:{words}){edge[1]}", n, text) if words else text
    for w, n in BEFORE.get(lang, {}).items():
        text = re.sub(rf"(?<!\w){w}\s+(\d+)(?![\d.,])", lambda m: f"{int(m[1]) + n * _step(int(m[1])):g}", text)
    text = re.sub(r"(?<![\d./,])(?:(\d+)\s+)?(\d{1,2})\s?/\s?(2|3|4|8|16)(?![\d/]|[.,]\d)", lambda m: f"{int(m[1] or 0) + round(int(m[2]) / int(m[3]), 3):g}" if 0 < int(m[2]) < int(m[3]) else m[0], text)          # 1/2, 2 3/4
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
    for words, part in zip(QUARTER.get(lang, ()), (25, 75)):
        text = re.sub(rf"(?<![\d.])(\d+) ?(?:{words})(?!\w)", rf"\1.{part}", text)
    if lang == "vi":
        text = re.sub(rf"(?<![\d.])(\d+00)(?:{HALF[lang]}){ENDS_WORD}", lambda m: str(int(m[1]) + _step(int(m[1])) // 2), text)
    return re.sub(rf"(?<![\d.])(\d+)(?:{HALF.get(lang, '(?!)')}){'' if lang in DENSE else ENDS_WORD}", r"\1.5", text)


def _many(text, lang):
    """70 thousand, 3.5 million, 1万5千."""
    if lang in HUNDRED:
        text = re.sub(rf"(?<![\d.])(\d{{1,2}})\s?(?:{HUNDRED[lang]}){'' if lang in DENSE else ENDS_WORD}", lambda m: f"{int(m[1]) * 100}{'' if lang in DENSE else ' '}", text)
    for words, n in MANY.get(lang, {}).items():
        if lang in DENSE:
            text = re.sub(rf"(\d+(?:\.\d+)?)(?:{words})(?:(\d{{1,4}})(?![\d.]))?", lambda m: str(round(float(m[1]) * n) + int(m[2] or 0)), text)
        else:
            if n == 1e3:            # "3 thousand 500"
                text = re.sub(rf"(?<![\d.])(\d{{1,3}})\s?(?:{words})\s+(\d{{3}})(?![\d]|[.,]\d)", lambda m: str(int(m[1]) * 1000 + int(m[2])), text)
            text = re.sub(rf"(\d+(?:\.\d+)?)\s?(?:{words}){ENDS_WORD}", lambda m: f"{round(float(m[1]) * n)} ", text)
    return text


HOUR = re.compile(r"\s?/\s?(?:" + fold("h|c|hrs?|hours?|hod\\w*|std|stunden?|godz\\w*|uur|u|tim\\w*|t|sa|saat|val\\w*|st|stund\\w*|ч|час\\w*|г|год\\w*|tun[dnt]\\w*|uro|sat|hora|heure|ora|o|ora|giờ|કલાક|மணி|گھنٹہ|گھنٹے|時|時間|小时") + r")(?![^\W\d])")
SPEEDS = {"km": "km/h", "mi": "mph"}
# "Ten below zero": said before the zero in it is read as a number.
BELOW = re.compile("(?<![\\w])(?:" + fold(r"""(?:degrees )?below (?:zero|0|freezing)|unter (?:null|0)|(?:au |en )?dessous de (?:zéro|0)|sous (?:zéro|0)|bajo (?:cero|0)|sotto (?:lo )?(?:zero|0)|abaixo de (?:zero|0)|sub (?:zero|0)|poniżej (?:zera|0)|pod (?:nulou|nulu|ničlo|0)|ispod (?:nule|0)
    под (?:нулата|0)|ниже (?:нуля|0)|нижче (?:нуля|0)|under (?:nul|null|noll|0)|onder (?:nul|0)|alle (?:nollan|0)|alla (?:nulli|0)|pakkasta|žemiau (?:nulio|0)|zem (?:nulles|0)|sıfırın altında|dưới (?:không|0)|(?:nulla|0|fagypont) alatt|શૂન્યથી નીચે|பூஜ்யத்திற்கு கீழே|صفر سے نیچے""".replace("\n    ", "|")) + r")(?![\w\u0900-\u0dff])")
# A number of a speed stands behind the word for it, and the kilometres are short: "時速8キロ" are no kilograms.
REWRITE = {"ja": [(re.compile(r"(?:時速|毎時)\s*(?:約\s*)?(\d+(?:\.\d+)?)\s*(?:" + fold("キロメートル|キロ") + "|km)(?!/)"), r"\1 km/h")], "tr": [(re.compile(r"/\s?da(?!\w)"), "/dekar")]}


class Units:
    """words: {"m": ["méter", ...], ...}: what a unit is called; its sign ("m", "kg/ha") is known in every language."""

    def __init__(self, words, signs, lang=None, areas=(), small=None):
        """areas: the units that something can be said of, "kg/acre", and how many hectares one is; "kg/h" is no kilo. small: {word: number}, for the languages whose number words are not known here else."""
        self.lang, self.all, self.areas, self.sizes = lang, [], frozenset(areas), dict(areas) if areas else {}
        small = {fold(w): n for w, n in (small or {}).items() if not any(re.fullmatch(p, fold(w)) for p in PIECES.get(lang, {}))} if lang not in SPOKEN else {}          # Portuguese "meia" is six only where figures are told one by one
        edge = (r"(?<![一二三四五六七八九十百千两〇\d])", "") if lang in DENSE else (r"(?<!\w)", r"(?!\w)")
        self.small = (re.compile(f"{edge[0]}(?:{'|'.join(sorted(map(re.escape, small), key=len, reverse=True))}){edge[1]}"), small) if small else None
        self.tally = Tally(lang) if lang in SAID else None
        if self.tally:
            small |= {w.replace("_", " "): n for w, n in {**self.tally.ones, **self.tally.teens}.items() if lang != "vi" and 1 < n < 13 and w not in small and not any(re.fullmatch(p, w) for p in PIECES.get(lang, {}))}          # "du hektarai", where a section is only "dvi". In Vietnamese four is "automatic" without its accents
            self.small = re.compile(f"{edge[0]}(?:{'|'.join(sorted(map(re.escape, small), key=len, reverse=True))}){edge[1]}"), small
            self.few = {re.sub(r"\s+", " ", w.replace("_", " ")): n for w, n in {**self.tally.tens, **self.tally.teens, **self.tally.ones, **small}.items()} | {w: 0 for w in ZERO.get(lang, "").split("|") if w}
            few = "|".join(re.escape(w).replace(r"\ ", r"[\s-]*") for w in sorted(self.few, key=len, reverse=True))
            half, k = HALF.get(lang, "(?!)"), next((w for w, n in MANY.get(lang, {}).items() if n == 1e3), "(?!)")
            one, end = rf"(?<!\w)(?P<n>\d{{1,3}}|{few})", r"(?![\w\u0900-\u0dff])"
            self.halves = [(re.compile(p), n) for p, n in (
                (rf"{one}(?:{half})\s*(?:{k}){end}", 1000), (rf"{one}[\s-]*(?:{k})(?:{half}){end}", 1000),                     # "две с половиной тысячи", "две тысячи с половиной"
                *((rf"(?<!\w)(?:{w})\s*(?:{k}){end}", n) for w, n in ((ONE_HALF.get(lang), 1500), (TWO_HALF.get(lang), 2500), *((w, 1000 * n) for w, n in FUSED.get(lang, {}).items())) if w),
                *((rf"(?<!\w)(?:{w})\s*(?:{'|'.join(map(re.escape, self.tally.bare))}){end}", n) for w, n in ((ONE_HALF.get(lang), 150), (TWO_HALF.get(lang), 250)) if w and lang in BEFORE),           # "ڈیڑھ سو"
                *((rf"(?<!\w)(?:{w})\s*(?:{k}){end}", 500) for w, n in PIECES.get(lang, {}).items() if n == 0.5),
                (rf"(?<![\w.,])(?:{k})(?:{half}){end}", 1500))]                     # "tisuću i pol"
            self.comma = re.compile(rf"(?<![\w.,])(\d+|{few})\s+(?:{COMMA[lang]})\s+(\d+|(?:{few})(?:\s+(?:{few}))*){end}(?:\s+({'|'.join(PARTS.get(lang, ())) or '(?!)'}){end})?") if lang in COMMA else None
        for unit in signs:
            for w in {fold(unit), *map(fold, words.get(unit, ())), *(digits(w, lang).strip() for w in words.get(unit, ()) if " " in w)}:    # "auf einen Hektar" is read as "auf 1 hektar"
                # "7 частей" are no hours, and "часа" are.
                whole = len(w) <= 3 or w == fold(unit) and w not in map(fold, words.get(unit, ()))              # "10 holdra" is 10 hold
                self.all.append((w, unit, re.compile(r"\s*-?" + re.escape(w).replace(r"\ ", r"\s+") + ((("(?![a-z\\d²])" if w.endswith("m") else "(?![a-z²])") if lang in DENSE else r"(?![\w²])") if whole and w.isascii() else "(?!т)" if w == "час" else "(?!之|地)" if w == "分" and lang == "zh-Hans" else ""))))
        self.all.sort(key=lambda x: -len(x[0]))

    def _at(self, text, at):
        """(unit, where its word ends) of the unit that is named there."""
        if self.lang == "ro" and (of := re.compile(r"\s+de(?=\s)").match(text, at)):          # "25 de hectare"
            at = of.end() if any(p.match(text, of.end()) for _, _, p in self.all) or STRANGE["ro"].match(text, of.end()) else at
        unit, end = next(((u, m.end()) for _, u, p in self.all if (m := p.match(text, at)) and not (u == "in" and m[0].strip() == "in" and not INCH.match(text, m.end()))), (None, at))
        if unit is None and (m := STRANGE.get(self.lang, STRANGE[""]).match(text, at)):
            return NO_UNIT, m.end()
        if unit in SPEEDS and (over := HOUR.match(text, end)):          # "12 km/óra", "12 km/u", "8 mi/hr"
            return SPEEDS[unit], over.end()
        if unit and "/" not in unit and (over := re.compile(r"\s?/\s?(?=[^\W\d])").match(text, end)) and next((u for _, u, p in self.all if p.match(text, over.end())), None) not in self.areas:
            return NO_UNIT, end
        return unit, end

    def _before(self, text, at, units, and_=True):
        """The unit that is named right before it, without a number, and where it begins: "one metre | eighty", "a minute and | 12 seconds"."""
        from_ = max(0, at - 40)
        for w, unit, pattern in self.all:
            if unit not in units or len(w) < 2 and self.lang not in DENSE:
                continue
            for m in re.finditer(re.escape(w) if re.search(f"[{SIGNS}]", w) else rf"(?<!\w){re.escape(w)}", text[from_:at]):
                if (hit := pattern.match(text, from_ + m.start())) and re.fullmatch(r"[^\W\d]{0,6}\s*" + (r"(?:[^\W\d]{1,3}\s+)?" if and_ else ""), text[hit.end():at]) and not re.search(r"\d\s*$|[/²]\s*$", text[:from_ + m.start()]):
                    return unit, from_ + m.start()
        return None

    def _taken_back(self, text, said):
        """Which of the numbers were put right at once: of "500, no, 600 metres" the first, and both where nobody knows, "500 nem 600"."""
        gone, fill = set(), r"(?:[\s,.;:!…、，。；：–-]*[^\W\d]{1,5}){0,2}?[\s,.;:!…、，。；：–-]*"
        sure = "|".join(x for x in (NO.get(self.lang), PARDON.get(self.lang)) if x)
        either, edge = NO_NOT.get(self.lang), ("", "") if self.lang in DENSE else (r"(?<!\w)", r"(?![\w\u0900-\u0dff])")
        for i, (a, b) in enumerate(zip(said, said[1:])):
            between = text[a[3]:b[2]]
            if len(between) > 40 or a[1] and b[1] and a[1] != b[1] and (a[1], b[1]) not in JOINED and a[1].split("/")[0] not in ("kg", "t", "g", "m", "cm", "l", "m³"):
                continue
            if sure and re.fullmatch(rf"[^\W\d]{{0,8}}[\s,.;:!…、，。；：–-]*{edge[0]}(?:{sure}){edge[1]}{fill}", between) or either and re.fullmatch(rf"[^\W\d]{{0,8}}\s*[,.;:!…、，。；：–-]\s*{edge[0]}(?:{either}){edge[1]}\s*[,.;:!…、，。；：–-]{fill}", between):
                gone.add(i)
            elif either and re.fullmatch(rf"[^\W\d]{{0,8}}\s*{edge[0]}(?:{either}){edge[1]}\s*", between):
                gone |= {i, i + 1}
        return gone

    def without_taken_back(self, read):
        text, said = read
        gone = self._taken_back(text, said)
        if not gone:
            return read
        units = {i: said[i][1] for i in gone if i + 1 not in gone and i + 1 < len(said) and said[i + 1][1] is None and said[i][1]}          # "12 tonnes, no, 14"
        return text, [(n, units.get(i - 1, unit), a, b) for i, (n, unit, a, b) in enumerate(said) if i not in gone]

    def _letters(self, text, lang):
        """"Deux hectares": a small number in letters, where its unit stands behind it, or a word that makes more of it stands before it. "One" is mostly no number: "une hectare" only with a half behind it."""
        pattern, small = self.small
        if lang in HUNDRED:             # "quatre cents mètres"
            text = re.sub(rf"(?<!\w)({'|'.join(sorted(map(re.escape, small), key=len, reverse=True))})[\s-]?(?:{HUNDRED[lang]}){ENDS_WORD}", lambda m: f"{small[m[1]] * 100}", text) if lang not in DENSE else text
        def number(m):
            unit, end = self._at(text, m.end())
            half = lang in HALF and re.compile(HALF[lang]).match(text, end)
            return f"{small[m[0]]}" if half or small[m[0]] > 1 and (unit or any(text[:m.start()].rstrip().endswith(w) for w in BEFORE.get(lang, ())) or self._before(text, m.start(), BARE, False)) else m[0]
        return pattern.sub(number, text)

    def _parted(self, text):
        """"Две с половиной тысячи" is 2500 and "deux virgule cinq" 2.5: before the words in them are read by themselves."""
        plain = lambda w: int(w) if w.isdigit() else self.few[re.sub(r"[\s-]+", " ", w)] if re.sub(r"[\s-]+", " ", w) in self.few else next(n for f, n in self.few.items() if f.replace(" ", "") == re.sub(r"[\s-]+", "", w))
        for pattern, n in self.halves:
            text = pattern.sub(lambda m: f"{plain(m['n']) * 1000 + 500} " if "n" in m.groupdict() else f"{n} ", text)
        return text

    def _comma(self, text):
        plain = lambda w: w if w.isdigit() else str(self.few[w]) if w in self.few else None
        def number(m):
            first = plain(re.sub(r"[\s-]+", " ", m[1]))
            after = plain(re.sub(r"[\s-]+", " ", m[2])) or "".join(plain(w) or "?" for w in m[2].split())
            part = next((i for i, p in enumerate(PARTS.get(self.lang, ()), 1) if m[3] and re.fullmatch(p, m[3])), 0)
            return f"{first}.{after.zfill(part)}" if first is not None and after.isdigit() else m[0]
        return self.comma.sub(number, text) if self.comma else text

    def figures(self, text, ranges=False, lang=None):
        """The folded text with the numbers in it as digits."""
        lang = lang or self.lang
        if lang == "nl":
            text = re.sub(r"(?<=[^\W\d])en(?:een)?hal(?:f|ve)(?!\w)", " en een half", fold(text))           # "twaalfenhalve hectare"
        if self.small or self.tally:
            text = fold(text.replace("-", "\u00ac")).replace("\u00ac", "-")
            unit = lambda t, at: self._at(t, at)[0]
            if self.tally:
                text = self._comma(self.tally.figures(self._parted(text), unit))
            elif lang in DENSE:
                text = re.sub(f"(?<=[{''.join(HAN)}十百千])[・·](?=[{''.join(HAN)}])", "点", text)           # "十二・五"
                worth = lambda w: w if w.isdigit() else str(HAN[w]) if w in HAN else han(w, lang, lambda *_: True)
                text = han(HAN_POINT.sub(lambda m: f"{worth(m[1])}.{''.join(str(HAN.get(c, c)) for c in m[2])}" if worth(m[1]).isdigit() else m[0], text), lang, unit)
            text = self._letters(text, lang) if self.small else text
        text = digits(text, lang, ranges)
        for pattern, new in REWRITE.get(lang, ()):
            text = pattern.sub(new, text)
        return text

    def read(self, text, lang, signed=False, ranges=True, apart=()):
        """(the text with its numbers in digits, [(number, unit or None, where it begins, where it ends)] in the order in which they were said). signed: "minus five" is less than nothing.
        ranges: "5-6" is neither, and both where it is signed. apart: pairs of units that are two measures this time, "1 km and 200 m"."""
        text = NO_AR[lang].sub("aar", text) if lang in NO_AR else text
        below = signed and BELOW.search(fold(text))
        text, out, end = self.figures(BELOW.sub(" ", fold(text)) if below else text, ranges, lang), [], 0
        for words, n in PIECES.get(lang, {}).items():
            text = re.sub(("" if lang in DENSE else r"(?<!\w)(?:1 )?") + f"(?:{words})", lambda m: f"{n} " if self._at(m.string, m.end())[0] and not re.search(r"\d$", m.string[:m.start()].rstrip()) else m[0], text)
        for m in re.finditer(rf"((?<!\S)[-−–]\s?|(?:{MINUS})\s*)?{START}(\d+(?:\.\d+)?)" if signed else rf"(){START}(\d+(?:\.\d+)?)", text):
            if m.start() < end:                                       # the 1 of "auf 1 hektar"
                continue
            unit, end = self._at(text, m.end())
            n = float(m[2])
            if unit and n == int(n) and (half := re.compile(HALF.get(lang, "(?!)") + ("" if lang in DENSE else r"(?:rol|re|et|es|bol|ig|hez)?" + ENDS_WORD if lang == "hu" else ENDS_WORD)).match(text, end)) and not (half[0].endswith("po") and re.match(r"\s+[^\W\d]", text[half.end():])):          # "2 hectares et demi"; "12 hektara i po hektaru 180 kila" is no half
                n, end = n + 0.5, half.end()
            if not out or text[out[-1][3]:m.start()].strip():               # "one metre eighty", "за минуту 12 секунд": the one is not said, or only a small word
                named = self._before(text, m.start(), {a for a, b in JOINED if b == unit and a != "亩"} if unit else set() if re.search(rf"(?<!\w)(?:{OF_NAME})\s+[^\W\d]+\s*$", text[:m.start()]) else {a for a, (_, how, _) in BARE.items() if re.fullmatch(how, m[2])}, unit in ("min", "s", "kg") or unit is None and lang in ("it", "es", "pt", "pt-BR", "ro"))
                if named and named[1] >= (out[-1][3] if out else 0) and (named[0], unit or BARE[named[0]][0]) not in apart and (part := JOINED[named[0], unit or BARE[named[0]][0]]) * n < 1:
                    out.append((round(1 + n * part, 6), named[0], named[1], end if unit else m.end()))
                    continue
            if unit is None and lang in AHEAD and AHEAD[lang].search(text[:m.start()]):
                unit = "%"
            if out and unit in self.sizes and out[-1][1] in self.sizes and n * self.sizes[unit] < self.sizes[out[-1][1]] * 0.9999 and re.fullmatch(r"\s*(?:[^\W\d]{1,3}\s+)?", text[out[-1][3]:m.start()]):          # "2 acres 4 kanal"
                out[-1] = (round(out[-1][0] + n * self.sizes[unit] / self.sizes[out[-1][1]], 6), out[-1][1], out[-1][2], end)
                continue
            if out and (out[-1][1], unit) not in apart and (part := JOINED.get((out[-1][1], unit))) and n * part < 1 and re.fullmatch(r"\s*(?:\w{1,3}\s+)?" if unit in ("min", "s") or unit == "kg" else r"\s*", text[out[-1][3]:m.start()]):
                out[-1] = (out[-1][0] + n * part, out[-1][1], out[-1][2], end)
                continue
            if out and unit is None and (bare := BARE.get(out[-1][1])) and (out[-1][1], bare[0]) not in apart and out[-1][0] <= bare[2] and out[-1][0] == int(out[-1][0]) and re.fullmatch(bare[1], m[2]) and not text[out[-1][3]:m.start()].strip():
                out[-1] = (round(out[-1][0] + n * JOINED[out[-1][1], bare[0]], 6), out[-1][1], out[-1][2], m.end())
                continue
            if "\u2026" in text[m.end():m.end() + 1]:                # the first of "5-6 hectares"; what follows is the second
                unit = self._at(text, re.compile(r"\u2026\s*[\d.]*").match(text, m.end()).end())[0] if signed else NO_UNIT
            elif not signed and text[max(0, m.start() - 1):m.start()] == "\u2026":
                unit = NO_UNIT
            out.append((-n if m[1] or below and unit in ("°C", "°F", "°") else n, unit, m.start(), end))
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
