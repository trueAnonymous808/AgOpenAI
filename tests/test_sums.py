"""The numbers in what a driver says, the sums worked out from them, and what goes where on the tractor: python -m unittest discover -s tests"""
import pathlib
import re
import sys
import unittest

TOP = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(TOP / "service"))
from aoa import fit, texts  # noqa: E402
from aoa.numbers import Units  # noqa: E402
from aoa.sums import SUMS, Sums  # noqa: E402

KNOW = TOP / "knowledge"
LANGS = sorted(p.stem for p in (KNOW / "lang").glob("*.json"))
HERE = ("de", "en", "hu", "pl", "uk")               # those that this machine hears by itself: there a number may come as a word
bare = lambda s: re.sub("[\u2066-\u2069]", "", s)
SAID = [
    ("hu", "háromszázszor kétszáz méter hány hektár", [(300,None),
    (200,"m")]),
    ("hu", "kétszázötven méter hosszú és százhúsz széles", [(250,"m"),
    (120,None)]),
    ("hu", "ezerkétszáz liter tizenkét hektárra", [(1200,"l"),
    (12,"ha")]),
    ("hu", "három és fél hektár", [(3.5,"ha")]),
    ("hu", "három egész öt méter", [(3.5,"m")]),
    ("hu", "tizenkét kilométer per óra hat méteres gép", [(12,"km/h"),
    (6,"m")]),
    ("hu", "egyik hatalmas tábla", []),
    ("hu", "háromezer-négyszázötven kiló", [(3450,"kg")]),
    ("hu", "1 200 liter, 2,5 hektár", [(1200,"l"),
    (2.5,"ha")]),
    ("hu", "300x200 m", [(300,None),
    (200,"m")]),
    ("en", "three hundred by two hundred and fifty metres", [(300,None),
    (250,"m")]),
    ("en", "twelve point five hectares at 10 km/h", [(12.5,"ha"),
    (10,"km/h")]),
    ("en", "one thousand two hundred litres", [(1200,"l")]),
    ("en", "1,200 l on 6 ha", [(1200,"l"),
    (6,"ha")]),
    ("de", "dreihundert mal zweihundertfünfzig Meter", [(300,None),
    (250,"m")]),
    ("de", "tausendzweihundert Liter auf zwölf Komma fünf Hektar", [(1200,"l"),
    (12.5,"ha")]),
    ("de", "fünfundzwanzig Meter", [(25,"m")]),
    ("pl", "trzysta na dwieście pięćdziesiąt metrów", [(300,None),
    (250,"m")]),
    ("pl", "dwa tysiące litrów na dziesięć hektarów", [(2000,"l"),
    (10,"ha")]),
    ("uk", "триста на двісті п'ятдесят метрів", [(300,None),
    (250,"m")]),
    ("uk", "дві тисячі літрів на десять гектарів", [(2000,None),
    (10,"ha")]),
    ("fr", "300 m sur 1.200 m", [(300,"m"),
    (1200,"m")]),
    ("hu", "2 l/ha és 15%", [(2,"l/ha"),
    (15,"%")])]
SUM = [
    ("hu", "sum-area", "háromszázszor kétszáz méter hány hektár", "6 ha"),
    ("hu", "sum-area", "250 méter hosszú, 120 méter széles tábla", "3 ha"),
    ("en", "sum-area", "three hundred by two hundred metres", "6 ha"),
    ("en", "sum-area", "1000 by 500 feet", None),
    ("hu", "sum-gain", "6 méteres géppel, 10 kilométer per óránál", "6 ha/h"),
    ("hu", "sum-gain", "tíz kilométerrel hat méteres gép", "6 ha/h"),
    ("hu", "sum-time", "20 hektár, 8 kilométer per óránál, 6 méterrel", "4,17 h"),
    ("hu", "sum-passes", "200 méter széles föld, 6 méteres gép", "34"),
    ("hu", "sum-speed", "100 méter 36 másodperc alatt", "10 km/h"),
    ("hu", "sum-seed", "350 szem négyzetméterenként, 45 gramm, 90 százalék", "175 kg/ha"),
    ("hu", "sum-plants", "70 000 tő, 75 centis sornál", "19 cm"),
    ("hu", "sum-spray", "1,2 liter percenként, 8 km/h, 50 centi", "180 l/ha"),
    ("hu", "sum-spray", "egy egész két liter, nyolc kilométer per óra, ötven centi", "180 l/ha"),
    ("hu", "sum-nozzle", "200 l/ha 8 km/h-nál 50 centis fúvókák", "1,33 l/min"),
    ("hu", "sum-tank", "3000 liter, hektáronként 200 liter, 40 hektár", "15 ha"),
    ("hu", "sum-tank", "kétszáz litert szórok hektáronként, háromezer literes a tartály, negyven hektár", "15 ha"),
    ("hu", "sum-spread", "3 kilót fogtam fel 50 méteren, 6 méter széles gép", "100 kg/ha"),
    ("hu", "sum-feed", "80 kiló nitrogén, 27 százalékos", "296 kg/ha"),
    ("hu", "sum-all", "180 kiló hektáronként, 12 hektárra", "2160 kg"),
    ("hu", "sum-crop", "84 tonna 12 hektárról", "7 t/ha"),
    ("hu", "sum-dry", "20 tonna 22 százalékról 14 százalékra", "18,1 t"),
    ("hu", "sum-slip", "50 méter üresen, 44 méter ekével", "12%"),
    ("hu", "sum-slope", "15 méter emelkedés 100 méteren", "15%"),
    ("hu", "sum-fuel", "120 liter 15 hektárra", "8 l/ha"),
    ("hu", "sum-round", "2 méter átmérő és 3 méter hosszú", "9,42 m³"),
    ("hu", "sum-rain", "25 milliméter 8 hektáron", "2000 m³"),
    ("en", "sum-tank", "3000 litres, 200 litres per hectare, 40 hectares", "15 ha"),
    ("en", "sum-crop", "eighty four tonnes from twelve hectares", "7 t/ha"),
    ("en", "sum-dry", "20 tonnes at 22 percent down to 14 percent", "18.1 t"),
    ("hu", "sum-crop", "840 mázsa 12 hektárról", "7 t/ha"),
    ("hu", "sum-crop", "84 tonna 21 hold", "6,95 t/ha")]


class Numbers(unittest.TestCase):
    UNITS = Units({"m": ["méter", "metr", "meter", "метр"], "ha": ["hektár", "hectare", "hektar", "гектар"], "km/h": ["kilométer per óra", "kilomet", "kilometre"], "l": ["liter", "litr"], "kg": ["kiló"]},
                  ["m", "cm", "ha", "km/h", "l", "kg", "l/ha", "kg/ha", "%"])

    def test_numbers_and_their_units_are_found(self):
        for lang, text, want in SAID:
            with self.subTest(text=text):
                self.assertEqual(self.UNITS.found(text, lang), [(float(n), unit) for n, unit in want])


class OnOneHectare(unittest.TestCase):
    def test_the_one_in_a_unit_is_no_number(self):
        for lang, said, want in (("de", "zweihundert Liter auf einen Hektar bei 8 km/h", [(200, "l/ha"), (8, "km/h")]), ("hu", "kétszáz liter egy hektárra", [(200, "l/ha")]),
                                 ("en", "two hundred litres to one hectare", [(200, "l/ha")]), ("de", "ein Hektar", [(1, "ha")])):
            words = {"l": ["liter", "litre"], "ha": ["hektar", "hektár", "hectare"], "km/h": [], "l/ha": ["Liter auf einen Hektar", "liter egy hektárra", "litres to one hectare"]}
            self.assertEqual(want, Units(words, list(words), lang).found(said, lang), said)


class Reckoned(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.all = {lang: Sums(texts.read(KNOW / "sums" / f"{lang}.json"), lang) for lang in LANGS if (KNOW / "sums" / f"{lang}.json").exists()}

    def test_a_sum_is_worked_out_from_what_was_said(self):
        for lang, id_, text, want in SUM:
            with self.subTest(text=text):
                card = self.all[lang].card(id_, self.all[lang].heard(id_, text))
                self.assertIn(want or " ha", bare(card["out"]))

    def test_what_was_said_wrong_before(self):
        """(language, sum, what was said, what has to come out), each once worked out wrong without a word."""
        for lang, id_, text, want in (
                # A rate belongs to the area that was named with it.
                ("tr", "sum-all", "dekara 20 kilo, 40 dekar", "800 kg"), ("no", "sum-all", "50 kilo per dekar, 40 dekar", "2000 kg"), ("zh-Hans", "sum-all", "每亩20公斤, 40亩", "800 kg"), ("en", "sum-all", "50 kilos per acre, 40 acres", "2000 kg"),
                ("hu", "sum-all", "holdanként 100 kiló, 10 hold", "1000 kg"), ("bg", "sum-all", "20 кг на декар, 40 декара", "800 kg"), ("de", "sum-all", "180 Kilo pro Hektar auf 12 Hektar", "2160 kg"), ("en", "sum-plants", "32000 seeds per acre, 30 inch rows", "16.6 cm"),
                ("hu", "sum-seed", "hektáronként 3,5 millió szem, 45 gramm, 90 százalék", "175 kg/ha"), ("tr", "sum-tank", "3000 litre depo, dekara 20 litre, 40 dekar", "15 ha"),
                # Which is which is seen from the numbers, or from the word at one of them.
                ("en", "sum-slope", "on 100 metres it rises 15 metres, how steep is that", "15%"), ("en", "sum-passes", "6 metre machine, field 90 metres wide", "15"), ("en", "sum-round", "3 metres long, 2 metres in diameter", "9.42 m³"),
                ("hu", "sum-round", "3 méter hosszú, az átmérője 2 méter", "9,42 m³"), ("hu", "sum-slip", "44 méter ekével, 50 méter üresen", "12%"), ("hu", "sum-dry", "20 tonna 14 százalékra 22 százalékról", "18,1 t"),
                ("en", "sum-tank", "15 litre knapsack, 200 l/ha, 0.05 ha", "0.075 ha"),
                # Parts of one, and decimals.
                ("hu", "sum-fuel", "120 liter negyed hektárra", "480 l/ha"), ("hu", "sum-fuel", "4 liter fél hektárra", "8 l/ha"), ("hu", "sum-fuel", "6 liter háromnegyed hektárra", "8 l/ha"), ("en", "sum-fuel", "4 litres on half a hectare", "8 l/ha"), ("de", "sum-fuel", "4 Liter auf einen halben Hektar", "8 l/ha"),
                ("pl", "sum-fuel", "4 litry na pół hektara", "8 l/ha"), ("uk", "sum-fuel", "4 літри на пів гектара", "8 l/ha"),
                ("en", "sum-spray", "one point two five litres per minute, 8 km/h, 50 cm", "188 l/ha"), ("de", "sum-spray", "eins Komma zwei fünf Liter pro Minute, 8 km/h, 50 cm", "188 l/ha"), ("en", "sum-area", "300 by one point five kilometres", "45 ha"),
                ("fr", "sum-fuel", "120 litres pour 2 hectares et demi", "48 l/ha"), ("es", "sum-fuel", "120 litros en 2 hectáreas y media", "48 l/ha"), ("it", "sum-fuel", "120 litri per 2 ettari e mezzo", "48 l/ha"), ("ru", "sum-fuel", "120 литров на 2 с половиной гектара", "48 l/ha"),
                ("tr", "sum-fuel", "120 litre 2 buçuk hektar", "48 l/ha"), ("zh-Hans", "sum-fuel", "120升2公顷半", "48 l/ha"), ("hu", "sum-fuel", "120 liter 2 és fél hektárra", "48 l/ha"),
                # Big numbers.
                ("en", "sum-plants", "1,000,000 seeds per hectare, 12 cm rows", "8.33 cm"), ("de", "sum-plants", "1.000.000 Körner je Hektar, 12 cm Reihen", "8,33 cm"), ("hu", "sum-plants", "70 ezer tő, 75 centis sornál", "19 cm"), ("hu", "sum-area", "0.125 km hosszú és 80 m széles", "1 ha"),
                ("en", "sum-tank", "fifteen hundred litres, 200 litres per hectare, 10 hectares", "7.5 ha"), ("hu", "sum-tank", "tizenötszáz literes tartály, 200 liter hektáronként, 10 hektár", "7,5 ha"), ("de", "sum-tank", "fünfzehnhundert Liter, 200 Liter pro Hektar, 10 Hektar", "7,5 ha"),
                # Two units that are one measure, and one that only a few countries have.
                ("en", "sum-speed", "100 metres in 1 minute 12 seconds", "5 km/h"), ("hu", "sum-speed", "100 méter 1 perc és 12 másodperc alatt", "5 km/h"), ("en", "sum-area", "200 yards by 300 yards", "5.02 ha"), ("hu", "sum-round", "2 m 50 cm átmérő, 3 m hosszú", "14,7 m³"),
                # Where nothing stands between a word and a number.
                ("zh-Hans", "sum-area", "长300米宽200米", "6 ha"), ("ja", "sum-area", "長さ300メートル幅200メートル", "6 ha"), ("hu", "sum-crop", "ezer kg kétszáz ha-ról", "0,005 t/ha"),
                ("sr", "sum-area", "300 metara sa 200 metara", "6 ha")):
            with self.subTest(lang=lang, text=text):
                card = self.all[lang].card(id_, self.all[lang].heard(id_, text))
                got = bare(card.get("out", str(card["fields"])))
                self.assertRegex(got, rf"(?<![\d.,]){re.escape(want)}(?![\d.,]*\d)")

    def test_a_country_has_its_own_measures(self):
        for lang, text, want in (("sr", "10 lanaca", "7,19 ha"), ("sr", "10 jutara", "5,76 ha"), ("hr", "10 lanaca", "7,19 ha"), ("en", "100 yards", "91.4 m"), ("en", "-5 °C", "23 °F"), ("en", "minus five degrees celsius", "23 °F"), ("hu", "mínusz öt fok", "23 °F"), ("en", "5-10 °C", "50 °F"), ("en", "20 degrees in fahrenheit", "68 °F"),
                                 ("en", "68 degrees in celsius", "20 °C")):
            self.assertIn(want, [bare(b) for _, b in self.all[lang].same(text)], (lang, text))

    def test_a_country_reckons_with_its_own_area(self):
        for lang, unit in (("tr", "kg/dönüm"), ("no", "kg/dekar"), ("zh-Hans", "kg/亩"), ("hu", "kg/hold")):
            s = self.all[lang]
            card = s.card("sum-all", {"each": [20, unit], "area": [40, unit.split("/")[1]]})
            self.assertIn(unit, card["fields"][0]["units"], lang)
            self.assertIn("800 kg", bare(card["out"]), lang)

    def test_another_number_goes_where_none_is_yet(self):
        s = self.all["en"]
        have = {"length": [300, "m"]}
        self.assertEqual(s.heard("sum-area", "200 metres", have), {"width": [200, "m"]})
        self.assertEqual(s.heard("sum-area", "200 metres", have | {"width": [100, "m"]}), {"length": [200, "m"]})
        self.assertEqual(s.heard("sum-seed", "What is pin 18 for?", {}), {})
        self.assertEqual(s.heard("sum-seed", "350 seeds", {}), {"seeds": [350, None]})
        self.assertEqual(s.heard("sum-seed", "350", {}), {"seeds": [350, None]})

    def test_a_half_in_every_language(self):
        """"Two and a half hectares", as each language says it, before or after the word for the measure."""
        from aoa.said import HALF  # noqa: PLC0415
        said = {"hu": "és fél", "en": "and a half", "pl": "i pół", "uk": "з половиною", "de": "und einen halben", "bg": "и половина", "cs": "a půl", "da": "og en halv", "es": "y media", "et": "ja pool", "fi": "ja puoli", "fr": "et demi", "hr": "i pol", "it": "e mezzo", "ja": "半", "lt": "su puse", "lv": "ar pusi", "nl": "en een half",
                "no": "og en halv", "pt": "e meio", "pt-BR": "e meio", "ro": "și jumătate", "ru": "с половиной", "sk": "a pol", "sl": "in pol", "sr": "i po", "sv": "och en halv", "tr": "buçuk", "vi": "rưỡi", "zh-Hans": "半"}
        self.assertEqual(sorted(set(LANGS) - set(said)), ["gu", "ta", "ur"])          # these put it before the number, or into its word
        self.assertEqual(set(said), set(HALF))
        for lang, half in said.items():
            name = lambda u: next(iter(x if isinstance(x := self.all[lang].texts["units"][u], list) else [x]))
            gap = "" if lang in ("ja", "zh-Hans") else " "
            for text in (f"30 {name('l')} 2 {half} {name('ha')}", f"30 {name('l')} 2 {name('ha')} {half}"):
                self.assertEqual(self.all[lang].heard("sum-fuel", text.replace(" ", gap)), {"tank": [30, "l"], "area": [2.5, "ha"]}, (lang, text))

    def test_the_name_of_a_field_tells_which_it_is(self):
        for lang, s in self.all.items():
            dense, m = lang in ("ja", "zh-Hans"), next(iter(x if isinstance(x := s.texts["units"]["m"], list) else [x]))
            for id_, say in (("sum-area", (3, 8)), ("sum-round", (3, 8)), ("sum-passes", (9, 7))):
                fields = [f for f, *_ in SUMS[id_][0]]
                for order in (0, 1), (1, 0):
                    text = ("、" if dense else ", ").join(f"{s.texts['sums'][id_]['names'][fields[i]]} {say[i]} {m}" for i in order)
                    self.assertEqual(s.heard(id_, text.replace(" ", "") if dense else text), {f: [n, "m"] for f, n in zip(fields, say)}, (lang, text))

    def test_percent_goes_before_the_number_where_it_is_said_so(self):
        for lang, say in (("tr", "yüzde 10"), ("zh-Hans", "百分之10"), ("hu", "10 százalék")):
            card = Sums(texts.read(KNOW / f"sums/{lang}.json"), lang).card("sum-slip", {"free": (100, "m"), "pull": (90, "m")})
            self.assertIn(say, bare(card["say"]), lang)

    def test_what_can_not_be_is_not_worked_out(self):
        s = self.all["en"]
        for id_, values in (("sum-area", {"length": [0, "m"], "width": [5, "m"]}), ("sum-slip", {"free": [40, "m"], "pull": [50, "m"]}), ("sum-dry", {"mass": [5, "t"], "wet": [14, "%"], "dry": [20, "%"]}), ("sum-speed", {"way": [100, "m"], "time": [0, "s"]})):
            card = s.card(id_, values)
            self.assertNotIn("out", card, id_)
            self.assertTrue(card.get("wrong") or any(f.get("wrong") for f in card["fields"]), id_)

    def test_every_field_can_be_filled_and_every_unit_is_one(self):
        """The least and the most of every field is taken, and what comes out is a number, in metres and in feet."""
        for lang, s in self.all.items():
            for id_, (fields, reckon) in SUMS.items():
                if not fields:
                    continue
                for end in (2, 3):
                    for inches in (False, True):
                        card = s.card(id_, {f[0]: [f[end], None] for f in fields} | ({"dry": [1, "%"]} if id_ == "sum-dry" else {}), False)
                        self.assertIn("out", card, (lang, id_, end))
                        self.assertNotRegex(card["out"] + card["say"], "[{}]|nan|inf", (lang, id_))

    def test_every_language_has_every_word(self):
        want = self.all["en"].texts
        for lang, s in self.all.items():
            t = s.texts
            self.assertLessEqual({"how", "odd", "anew", "units", "sums"}, set(t), lang)
            self.assertEqual(set(t["units"]), set(want["units"]), lang)
            self.assertEqual({i: (set(x["names"]), sorted(re.findall("{.}", x["out"]))) for i, x in t["sums"].items()}, {i: (set(x["names"]), sorted(re.findall("{.}", x["out"]))) for i, x in want["sums"].items()}, lang)

    def test_a_measure_is_said_in_another(self):
        for lang, text, want in (("hu", "12 hold", "6,91 ha"), ("hu", "40 psi", "2,76 bar"), ("en", "12 acres", "4.86 ha"), ("en", "five miles", "8.05 km"), ("en", "20 degrees celsius", "68 °F"), ("hu", "egy font", "0,45 kg")):
            self.assertIn([want], [[bare(b)] for _, b in self.all[lang].same(text)], text)


class Fitted(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = texts.read(KNOW / "fit.json")
        cls.all = {p.stem: fit.Fit(cls.data, texts.read(p)) for p in sorted((KNOW / "fit").glob("*.json"))}

    def test_what_is_on_the_tractor_is_understood(self):
        for lang, text, want in (("hu", "Csuklós traktorom van, Keya motorral és egy antennával.", {"frame": "joint", "drive": "keya", "roof": "one"}), ("en", "An articulated tractor with a hydraulic valve and two antennas", {"frame": "joint", "drive": "valve", "roof": "two"}),
                                 ("en", "How do I make an AB line?", {}), ("hu", "Miért nem kormányoz?", {})):
            self.assertEqual(self.all[lang].told(text), want, text)
        self.assertEqual(self.all["en"].told("Motor or valve?", True), {})         # neither is there yet

    def test_the_number_of_a_pin_is_a_whole_word_in_every_writing(self):
        for lang, text, n in (("no", "hva er åttende pinne", 8), ("no", "hva er attende pinne", 18), ("no", "pinne åtte", 8), ("gu", "પિન છ શું છે", 6), ("gu", "પિન શું છે", None), ("gu", "નવું પિન ક્યાં છે", None),
                              ("gu", "પિન નવ શું છે", 9), ("zh-Hans", "十二号针脚是什么", 12), ("en", "what is pin twenty-one", 21), ("hu", "mi van a tizenkettes lábon", 12)):
            self.assertEqual(fit.Fit(texts.read(KNOW / "fit.json"), texts.read(KNOW / f"fit/{lang}.json")).pin(text), n, (lang, text))
        for lang, text in (("zh-Hans", "我有keya电机"), ("zh-Hans", "电机是keya的"), ("ja", "モーターはkeyaです")):
            self.assertEqual(fit.Fit(texts.read(KNOW / "fit.json"), texts.read(KNOW / f"fit/{lang}.json")).told(text).get("drive"), "keya", text)

    def test_only_a_pin_is_a_pin(self):
        for lang, text, want in (("hu", "Melyik lábra megy a 12 volt?", None), ("hu", "Hova kell kötni egy motort?", None), ("hu", "Mire való a 18-as láb?", 18), ("hu", "És a 18-as?", 18), ("hu", "tizennyolcas láb", 18), ("hu", "Mit csinál az első láb?", 1),
                                 ("en", "How do I connect the two cables to the box?", None), ("en", "What is pin 18 for?", 18), ("en", "What is pin eighteen for?", 18), ("en", "And 18?", 18), ("en", "What goes on pin one?", 1), ("en", "Is there 12 volts on pin 22?", 22), ("en", "Is there 12 V on pin 22?", 22), ("cs", "Co je na pinu 18 v konektoru?", 18), ("hu", "Hány volt van a 18 a dugón?", 18), ("en", "Which pin do the two cables go to?", None), ("en", "What goes on 18 of the big plug?", 18), ("en", "How do I wire a motor?", None),
                                 ("fr", "Où brancher un moteur ?", None), ("fr", "À quoi sert la broche 18 ?", 18), ("sv", "Var kopplar jag en motor?", None), ("sv", "Vad är stift 18 till?", 18), ("no", "Hvor kobler jeg en motor?", None), ("nl", "Waar sluit ik een motor aan?", None), ("nl", "Waar is pin 18 voor?", 18),
                                 ("tr", "Bir motoru nereye bağlarım?", None), ("pt", "Onde ligo um motor?", None), ("vi", "Nối một động cơ vào đâu?", None), ("vi", "Chân 18 để làm gì?", 18), ("de", "Wofür ist Pin 18?", 18), ("de", "Wo schließe ich einen Motor an?", None), ("zh-Hans", "18号脚是干什么的？", 18), ("ja", "18番ピンは何ですか？", 18)):
            self.assertEqual(self.all[lang].pin(text), want, (lang, text))
        for lang, f in self.all.items():
            for n in (3, 18):
                self.assertEqual(f.pin(f.texts["plug"]["pin"].replace("{n}", str(n))), n, lang)

    def test_what_is_not_there_is_not_noted(self):
        for lang, text, want in (("en", "I have no Keya motor, I have a hydraulic valve", {"drive": "valve"}), ("en", "Not two antennas, only one antenna", {"roof": "one"}), ("en", "I have no Keya motor but a hydraulic valve", {"drive": "valve"}), ("hu", "Nincs Keya motorom, hidraulikus szelep van", {"drive": "valve"}),
                                 ("hu", "Nem két antennám van, hanem egy antennám", {"roof": "one"}), ("de", "Kein Keya-Motor, ein Ventil", {"drive": "valve"}), ("tr", "Keya motorum yok, hidrolik valf var", {"drive": "valve"}), ("ja", "Keyaのモーターはありません。油圧バルブです", {"drive": "valve"}), ("en", "I have a Keya motor", {"drive": "keya"})):
            self.assertEqual(self.all[lang].told(text), want, (lang, text))

    def test_driven_is_not_steered(self):
        """A tractor that is driven on four wheels does not steer with four."""
        for lang, text in (("en", "four wheel drive, all wheels driven"), ("hu", "összkerékhajtású"), ("hu", "hátsókerék-hajtású"), ("fr", "quatre roues motrices"), ("pl", "napęd na cztery koła"), ("pt", "tração às quatro rodas"), ("pt-BR", "tração em todas as rodas"), ("sr", "pogon na sva četiri točka"), ("hr", "pogon na sva četiri kotača"), ("bg", "задвижване на четирите колела"),
                           ("ru", "привод на все колёса"), ("ru", "четыре ведущих колеса"), ("uk", "привід на всі колеса"), ("et", "neljarattavedu"), ("lv", "piedziņa uz visiem riteņiem"), ("lt", "visų ratų pavara"), ("es", "tracción a todas las ruedas"), ("it", "trazione su tutte le ruote"), ("de", "Antrieb auf alle Räder"), ("cs", "pohon všech kol"), ("sk", "pohon všetkých kolies"),
                           ("sl", "pogon na vsa kolesa"), ("ro", "tracțiune pe toate roțile"), ("nl", "aandrijving op alle wielen"), ("da", "træk på alle hjul"), ("no", "trekk på alle hjul"), ("sv", "drivning på alla hjul"), ("fi", "kaikki pyörät vetävät"), ("tr", "dört tekerden çekiş"), ("vi", "dẫn động bốn bánh"), ("ja", "四輪駆動、全輪駆動"), ("zh-Hans", "全轮驱动")):
            self.assertNotIn("frame", self.all[lang].told(text), (lang, text))
        for lang, text in (("en", "four wheel steering"), ("hu", "összkerék-kormányzású"), ("hu", "a hátsó kerék kormányoz"), ("fr", "quatre roues directrices"), ("de", "Allradlenkung"), ("et", "neljarattajuhtimine"), ("pl", "skręca wszystkimi kołami")):
            self.assertEqual(self.all[lang].told(text), {"frame": "other"}, (lang, text))

    def test_the_last_figure_of_a_version_is_not_the_version(self):
        """"The 2.4 board" was taken for board 4, and pin 18 for its power: on that board it is CAN."""
        for lang, f in self.all.items():
            for word in f.texts["words"]["board"]:
                for n, want in (("2.4", "v2"), ("2.5", "v2"), ("4.1", "v4"), ("4.5", "v4"), ("1.4", "else"), ("3.2", "else")):
                    for text in (f"{n} {word}", f"{n}-es {word}", f"{word} {n}", f"{n}-{word}"):
                        self.assertEqual(f._board(fit.fold(text))[0], {want}, (lang, text))
        for text, want in (("2.4-es a panelem", {"v2"}), ("a 18-as láb a 2.4-es panelen", {"v2"}), ("3.3 volt a panelen", set())):
            self.assertEqual(self.all["hu"]._board(fit.fold(text))[0], want, text)

    def test_the_number_of_a_board_and_no_other(self):
        """"Teensy 4.1" is in every box, and 4.5 volts is no board. What is told of the board decides where the power of the motor goes."""
        for lang, text, board, pin in (("en", "What is on pin 18 of my Teensy 4.1 box?", None, 18), ("en", "The sensor gives 4.5 volts", None, None), ("en", "2.5 volts with the wheels straight", None, None), ("en", "I have the version 5 board", "else", None),
                                       ("en", "What is on pin 5 of version 4.5?", "v4", 5), ("en", "board 2.4, pin 18", "v2", 18), ("en", "It is a v4.5", "v4", None), ("en", "4.5", "v4", None), ("en", "AiO 4.1", "v4", None), ("en", "version four", "v4", None), ("en", "What is on pin 5 version 4", "v4", 5),
                                       ("en", "The implement is 4.5 m wide", None, None), ("en", "Teensy 4.1 on a version 2 board", "v2", None), ("en", "Is there a difference between version 2 and version 4?", None, None),
                                       ("hu", "Mi van a 18-as lábon a Teensy 4.1-es dobozomban?", None, 18), ("hu", "Négyes panelem van.", "v4", None), ("hu", "4.5-ös panel van benne", "v4", None), ("hu", "2.5-ös verzió, 18-as láb", "v2", 18), ("hu", "5-ös verzióm van", "else", None),
                                       ("hu", "4,5 volt van rajta", None, None), ("de", "Platine 4.5, was liegt an Pin 18?", "v4", 18), ("de", "Es sind 4,5 Volt", None, None), ("ja", "バージョン4の18番ピン", "v4", 18), ("ja", "Teensy 4.1の18番ピン", None, 18), ("zh-Hans", "4.5版的18号针脚", "v4", 18), ("zh-Hans", "4.5伏", None, None),
                                       ("ru", "плата 4.5", "v4", None), ("ru", "4,5 вольта", None, None)):
            f = self.all[lang]
            self.assertEqual((f.told(text, True).get("board"), f.pin(text)), (board, pin), text)

    def test_the_power_of_the_motor_goes_where_the_board_has_it(self):
        """On version 2 pin 18 is CAN: 24 volts there burn it. Without the board no pin is named as if it were sure."""
        for lang, f in self.all.items():
            p = f.texts["points"]
            for all_ in (lambda have: [t for _, t in f.lines("fit-power", have)], lambda have: [t for _, t in f.plan(have, dict.fromkeys(("fit-box", "fit-antenna", "fit-power"), ""))]):
                for board, want in (("v4", "power-motor"), ("v2", "power-motor-2"), ("else", "power-motor-else")):
                    said = all_({"drive": "motor", "board": board})
                    self.assertEqual([c for c in ("power-motor", "power-motor-2", "power-motor-else") if p[c] in said], [want], (lang, board))
            self.assertNotIn(p["power-motor"], [t for _, t in f.plan({"drive": "valve"}, dict.fromkeys(("fit-box", "fit-antenna", "fit-power"), ""))], lang)
            self.assertTrue(all("18" in p[c] and other in p[c] for c, other in (("power-motor", f.texts["talk"]["v4"]), ("power-motor-2", f.texts["talk"]["v2"]))), lang)
            self.assertFalse(re.search("18", p["power-motor-else"]), lang)

    def test_a_pin_is_named_only_for_the_board_that_it_is_on(self):
        """A wrong pin burns the electronics."""
        for lang, f in self.all.items():
            boards = {b: f.plug({"board": b}, 18)["said"] for b in ("v4", "v2")}
            self.assertNotEqual(*boards.values(), lang)
            both = f.plug({}, 18)["said"]
            self.assertTrue(all(f.texts["talk"][b] in both for b in boards), lang)
            other = f.plug({"board": "else"}, 18)["said"]
            self.assertIn(f.texts["plug"]["unknown"], other, lang)
            self.assertFalse(any(said.split(":", 1)[1].strip() in other for said in boards.values()), lang)
        self.assertEqual([self.all["hu"].pin(t) for t in ("Mi van a tizennyolcas lábon?", "18-as láb", "a 24. láb", "mi az a dugó")], [18, 18, None, None])

    def test_every_language_says_everything(self):
        shape = lambda t: {k: shape(v) if isinstance(v, dict) else sorted(re.findall("{[^}]*}", v)) if isinstance(v, str) else None for k, v in t.items()}
        want = shape(self.all["en"].texts)
        for lang, f in self.all.items():
            self.assertEqual(shape(f.texts), want, lang)
            self.assertLessEqual({code.lstrip("!") for all_ in self.data["points"].values() for code, *_ in all_}, set(f.texts["points"]), lang)

    def test_the_box_tells_only_what_the_page_has(self):
        t, f = self.all["en"].texts["box"], self.all["en"]
        self.assertEqual(f.box({}), [])
        self.assertEqual(f.box({"modules": {"steer": False}, "box": {"angle": 3}}), [["bad", t["silent"]]])
        said = [bare(line) for _, line in f.box({"modules": {"steer": True}, "box": {"angle": 80.0, "pwm": -51, "load": "x", "roll": float("nan")}})]
        self.assertIn(t["angle-far"].replace("{n}", "80.0° ►"), said)
        self.assertIn(t["pwm"].replace("{n}", "20 %"), said)
        self.assertFalse(any("nan" in line for line in said))


if __name__ == "__main__":
    unittest.main()
