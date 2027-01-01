"""The numbers in what a driver says, the sums worked out from them, and what goes where on the tractor: python -m unittest discover -s tests"""
import pathlib
import re
import sys
import time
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
        cls.all = {lang: Sums(texts.read(KNOW / "sums" / f"{lang}.json"), lang, texts.read(KNOW / "deeds" / f"{lang}.json")["count"]) for lang in LANGS if (KNOW / "sums" / f"{lang}.json").exists()}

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
        for lang, text, want in (("hu", "12 hold", "6,91 ha"), ("hu", "40 psi", "2,76 bar"), ("en", "12 acres", "4.86 ha"), ("en", "five miles", "8.05 km"), ("en", "20 degrees celsius", "68 °F"), ("hu", "egy font", "0,4536 kg")):
            self.assertIn([want], [[bare(b)] for _, b in self.all[lang].same(text)], text)


class Taken(unittest.TestCase):
    """What a farmer says in many ways, and what stood on the card for it: each of these was wrong once."""
    @classmethod
    def setUpClass(cls):
        cls.all = {lang: Sums(texts.read(KNOW / "sums" / f"{lang}.json"), lang, texts.read(KNOW / "deeds" / f"{lang}.json")["count"]) for lang in LANGS}

    def card(self, lang, id_, text, have=None):
        """{field: size in the first unit of its kind}"""
        s = self.all[lang]
        kinds = {f: k for f, k, *_ in SUMS[id_][0]}
        return {f: round(n * (s._in(kinds[f], u) or (None, 1))[1], 3) for f, (n, u) in s.heard(id_, text, have).items()}

    def check(self, *cases):
        for lang, id_, text, want in cases:
            self.assertEqual(self.card(lang, id_, text), want, (lang, id_, text))

    def test_a_slash_before_an_area(self):
        """"50 kg/acre" was 50 of nothing, and the tank and the litres for a hectare changed places."""
        for lang in LANGS:
            self.assertEqual(self.card(lang, "sum-tank", "3000 l, 200 l/ha, 40 ha"), {"tank": 3000, "spray": 200, "area": 40}, lang)
            acre = self.all[lang].texts["units"]["ac"]; acre = acre if isinstance(acre, str) else acre[0]
            self.assertEqual(self.card(lang, "sum-all", f"50 kg/{acre}, 10 ha"), {"each": 123.553, "area": 10}, lang)
            self.assertEqual(self.card(lang, "sum-gain", "8 km/h, 6 m"), {"speed": 8, "width": 6}, lang)
        self.check(("de", "sum-crop", "25 dt auf 1 ha", {"mass": 2.5, "area": 1}), ("en", "sum-tank", "3000 litres, 200 l/hectare, 40 hectares", {"tank": 3000, "spray": 200, "area": 40}), ("en", "sum-fuel", "20 l/h on 5 ha", {"area": 5}))

    def test_what_is_no_tonne(self):
        for lang, text, mass in (("de", "50 Zentner von 10 Hektar", 2.5), ("es", "50 quintales en 10 hectáreas", 5), ("pl", "50 kwintali z 10 hektarów", 5), ("ro", "50 chintale de pe 10 hectare", 5), ("hr", "50 metričkih centi s 10 hektara", 5), ("bg", "50 центнера от 10 хектара", 5), ("pt-BR", "50 sacas em 10 hectares", 3),
                                 ("gu", "50 ક્વિન્ટલ 10 હેક્ટર", 5), ("ur", "50 کوئنٹل 10 ہیکٹر", 5), ("ja", "50俵 10ヘクタール", 3), ("it", "50 quintali da 10 ettari", 5), ("fr", "50 quintaux sur 10 hectares", 5), ("hu", "50 mázsa 10 hektárról", 5), ("lt", "50 centnerių iš 10 hektarų", 5)):
            self.assertEqual(self.card(lang, "sum-crop", text), {"mass": mass, "area": 10}, (lang, text))
        for lang, text in (("en", "50 bushels from 10 hectares"), ("en", "50 bags from 10 hectares"), ("de", "50 Säcke von 10 Hektar"), ("hu", "50 zsák 10 hektárról"), ("ru", "50 мешков с 10 гектаров"), ("fr", "50 sacs sur 10 hectares"), ("pl", "50 worków z 10 hektarów"), ("zh-Hans", "50袋 10公顷")):
            self.assertEqual(self.card(lang, "sum-crop", text), {"area": 10}, (lang, text))          # nobody knows how much is in one

    def test_parts_of_one(self):
        for lang, text, want in (("en", "1/2 ha", 0.5), ("en", "2 1/2 ha", 2.5), ("en", "2 3/4 hectares", 2.75), ("en", "two and a quarter hectares", 2.25), ("en", "two and three quarters hectares", 2.75), ("en", "one and a half hectares", 1.5), ("hu", "két és negyed hektár", 2.25), ("hu", "másfél hektár", 1.5), ("hu", "2 1/2 hektár", 2.5),
                                 ("sv", "en och en halv hektar", 1.5), ("hr", "jedan i pol hektar", 1.5), ("lv", "pusotru hektāru", 1.5), ("ru", "полтора гектара", 1.5), ("fi", "puolitoista hehtaaria", 1.5), ("et", "poolteist hektarit", 1.5), ("lt", "pusantro hektaro", 1.5), ("nl", "anderhalve hectare", 1.5), ("da", "halvanden hektar", 1.5),
                                 ("fr", "un hectare et demi", 1.5), ("es", "una hectárea y media", 1.5), ("gu", "દોઢ હેક્ટર", 1.5), ("gu", "અઢી હેક્ટર", 2.5), ("gu", "સાડા 3 હેક્ટર", 3.5), ("gu", "સાડા ત્રણ હેક્ટર", 3.5), ("ur", "ساڑھے 3 ہیکٹر", 3.5), ("ur", "ڈیڑھ ہیکٹر", 1.5), ("pl", "półtora hektara", 1.5), ("uk", "півтора гектара", 1.5),
                                 ("fr", "deux hectares", 2), ("it", "dieci ettari", 10), ("cs", "pět hektarů", 5), ("tr", "on hektar", 10), ("fr", "deux hectares et demi", 2.5), ("zh-Hans", "十公顷", 10)):
            self.assertEqual(self.card(lang, "sum-all", text), {"area": want}, (lang, text))
        self.assertEqual(self.card("zh-Hans", "sum-all", "二十公顷"), {"area": 20})

    def test_a_smaller_measure_that_is_not_named(self):
        self.check(("en", "sum-gain", "2 m 50 wide, 8 km/h", {"width": 2.5, "speed": 8}), ("en", "sum-gain", "8 mph, 6 foot 6", {"speed": 12.875, "width": 1.981}), ("fr", "sum-gain", "2 m 50, 8 km/h", {"width": 2.5, "speed": 8}), ("en", "sum-speed", "100 m in 1 min 12", {"way": 100, "time": 72}),
                   ("en", "sum-passes", "1 km 200, 6 m", {"field": 1200, "width": 6}), ("en", "sum-passes", "2 km 300 m, 6 m", {"field": 2300, "width": 6}), ("en", "sum-fuel", "3 thousand 500 litres, 10 hectares", {"tank": 3500, "area": 10}), ("en", "sum-area", "200 m 50", {"length": 200, "width": 50}))

    def test_so_much_on_a_piece(self):
        self.check(("ja", "sum-all", "10アールあたり50キロ、3ヘクタール", {"each": 500, "area": 3}), ("en", "sum-all", "5 kg per 100 m2, 3 hectares", {"each": 500, "area": 3}), ("pl", "sum-all", "5 kg na 100 m2, 3 hektary", {"each": 500, "area": 3}), ("en", "sum-tank", "3000 litres, 2 litres per 100 square metres, 10 ha", {"tank": 3000, "spray": 200, "area": 10}))

    def test_named_without_a_unit(self):
        self.check(("en", "sum-tank", "area 40, litres 200, tank 3000", {"area": 40, "spray": 200, "tank": 3000}), ("en", "sum-gain", "width 6, speed 8", {"width": 6, "speed": 8}), ("hu", "sum-gain", "szélesség 6, sebesség 8", {"width": 6, "speed": 8}), ("de", "sum-gain", "Breite 6, Tempo 8", {"width": 6, "speed": 8}))
        for lang in LANGS:          # by its own name of each field, the last one first
            s = self.all[lang]
            names = s.texts["sums"]["sum-passes"]["names"]
            if all(s.names["sum-passes"].values()):
                self.assertEqual(self.card(lang, "sum-passes", f"{names['width']} 6, {names['field']} 300"), {"width": 6, "field": 300}, (lang, names))

    def test_put_right_while_the_card_stands(self):
        have = {"length": [300, "m"], "width": [120, "m"]}
        for lang, text, want in (("en", "not 300 but 400", {"length": [400, "m"]}), ("en", "change 300 to 400", {"length": [400, "m"]}), ("en", "400 instead of 300", {"length": [400, "m"]}), ("hu", "nem 300, hanem 400", {"length": [400, "m"]}), ("de", "nicht 120 Meter, sondern 150 Meter", {"width": [150, "m"]}),
                                 ("en", "No, the width is 250", {"width": [250, None]}), ("hu", "A szélesség 250", {"width": [250, None]}), ("en", "And what do I do with 250 then", {})):
            self.assertEqual(self.all[lang].heard("sum-area", text, have), want, (lang, text))

    def test_neither_of_the_two(self):
        for lang, unit in (("en", "hectares"), ("hu", "hektár"), ("de", "Hektar"), ("ja", "ヘクタール")):
            self.assertEqual(self.card(lang, "sum-all", f"100 kg/ha, 5-6 {unit}"), {"each": 100}, lang)

    def test_numbers_in_their_cases(self):
        self.check(("pl", "sum-all", "stu dwudziestu hektarów", {"area": 120}), ("uk", "sum-all", "ста двадцяти гектарів", {"area": 120}), ("uk", "sum-fuel", "півтори тисячі літрів", {"tank": 1500}))

    def test_the_radius_is_half_of_it(self):
        self.check(("en", "sum-round", "radius 2 m, length 5 m", {"across": 4, "length": 5}), ("hu", "sum-round", "sugara 2 m, hossza 5 m", {"across": 4, "length": 5}), ("de", "sum-round", "Radius 2 m, Länge 5 m", {"across": 4, "length": 5}), ("en", "sum-round", "diameter 2 m, length 5 m", {"across": 2, "length": 5}))


class Third(unittest.TestCase):
    """What was worked out wrong, and is not any more."""
    sums = {lang: Sums(texts.read(KNOW / "sums" / f"{lang}.json"), lang, texts.read(KNOW / "deeds" / f"{lang}.json").get("count", [])) for lang in LANGS}

    def numbers(self, lang, id_, text, have=None):
        s = self.sums[lang]
        got = s.card(id_, (have or {}) | s.heard(id_, text, have))
        return [f["value"] for f in got["fields"]]

    def test_one_number_in_the_place_of_another(self):
        on = {"length": [300, "m"], "width": [200, "m"]}
        for lang, text, want in (("en", "400 long and 200 wide", [400, 200]), ("en", "200 wide and 400 long", [400, 200]), ("en", "300 by 250", [300, 250]), ("en", "not 300 but 400", [400, 200]), ("en", "change 200 to 250", [300, 250]), ("en", "400 instead of 300", [400, 200]), ("hu", "400 hosszú és 200 széles", [400, 200]), ("hu", "nem 300, hanem 400", [400, 200]), ("hu", "300 helyett 400", [400, 200]),
                                 ("de", "Länge 400, Breite 200", [400, 200]), ("de", "nicht 300, sondern 400", [400, 200]), ("en", "make it 250 wide", [300, 250])):
            self.assertEqual(self.numbers(lang, "sum-area", text, on), want, (lang, text))
        self.assertEqual(self.numbers("en", "sum-tank", "4000 litre tank and 200 litres per hectare", {"tank": [3000, "l"], "spray": [200, "l/ha"], "area": [30, "ha"]}), [4000, 200, 30])
        self.assertEqual(self.numbers("en", "sum-dry", "25 to 15 percent", {"mass": [20, "t"], "wet": [25, "%"], "dry": [14, "%"]}), [20, 25, 15])

    def test_a_number_in_the_name_of_a_field(self):
        for lang, text in (("en", "350 seeds per m2, thousand grain weight 45 g, 90 percent"), ("pl", "masa tysiąca nasion 45 g 350 nasion na metr 90 procent"), ("bg", "350 семена, маса на 1000 семена 45 грама, 90 процента"), ("hu", "350 szem, ezerszemtömeg 45 gramm, 90 százalék")):
            self.assertEqual(self.numbers(lang, "sum-seed", text), [350, 45, 90], (lang, text))
        for lang, text in (("en", "from one nozzle 0.8 litres a minute, 8 km/h, 50 cm"), ("hu", "egy fúvóka 0,8 liter percenként 8 km per óra 50 centi"), ("de", "eine Düse gibt 0,8 Liter pro Minute, 8 km/h, 50 cm")):
            self.assertEqual(self.numbers(lang, "sum-spray", text), [0.8, 8, 50], (lang, text))

    def test_a_radius_and_a_height(self):
        for lang, text in (("en", "radius 2 m height 3 m"), ("hu", "3 méter magas 2 méter a sugara"), ("de", "Radius 2 m Höhe 3 m"), ("pl", "promień 2 m wysokość 3 m"), ("uk", "радіус 2 м висота 3 м")):
            self.assertEqual(self.numbers(lang, "sum-round", text), [4, 3], (lang, text))

    def test_two_measures_or_one(self):
        for lang, id_, text, want in (("en", "sum-area", "a field 1 km 200 m", [1, 200]), ("en", "sum-area", "a field 1 km 200 m wide", [None, 1.2]), ("hu", "sum-area", "1 km 200 m széles", [None, 1.2]), ("en", "sum-gain", "8 km 6 m", [8, 6]), ("en", "sum-slip", "20 m 18", [20, 18]), ("en", "sum-gain", "6 metres 12", [12, 6]), ("en", "sum-area", "25 metres 80", [25, 80]),
                                      ("en", "sum-area", "a field 400 long 20 m 50 wide", [400, 20.5]), ("en", "sum-slip", "100 and 85", [100, 85]), ("en", "sum-passes", "300 and 6", [300, 6]), ("en", "sum-dry", "20 t 25 to 14", [20, 25, 14]), ("hu", "sum-dry", "20 tonna 25-ről 14-re", [20, 25, 14]), ("vi", "sum-area", "dài 300 rộng 200 là bao nhiêu", [300, 200])):
            self.assertEqual(self.numbers(lang, id_, text), want, (lang, text))

    def test_from_so_much_to_so_much(self):
        for lang, text, want in (("en", "300 to 400 m long and 200 wide", [None, 200]), ("hu", "kétszáz-háromszáz méter hosszú 100 széles", [None, 100]), ("de", "200 bis 300 Meter lang 100 breit", [None, 100])):
            self.assertEqual(self.numbers(lang, "sum-area", text), want, (lang, text))
        self.assertEqual([[bare(x) for x in pair] for pair in self.sums["en"].same("5-6 acres")], [["5 ac", "2.02 ha"], ["6 ac", "2.43 ha"]])
        self.assertEqual([[bare(x) for x in pair] for pair in self.sums["de"].same("10 bis 20 °C")], [["10 °C", "50 °F"], ["20 °C", "68 °F"]])

    def test_one_measure_in_two_units(self):
        """Beside the name of one field it is one measure, and the other field was never said: "Length 1 km 200 m" came out as 20 hectares."""
        for lang, s in self.sums.items():
            gap, word, called = "" if lang in ("ja", "zh-Hans") else " ", s.word, lambda id_, f: s.texts["sums"][id_]["names"][f]
            for id_, f, text, want in (("sum-round", "across", ("2", "m", "50", "cm"), 2.5), ("sum-round", "length", ("2", "m", "50", "cm"), 2.5), ("sum-slope", "rise", ("2", "m", "50", "cm"), 2.5), ("sum-area", "length", ("1", "km", "200", "m"), 1.2), ("sum-area", "width", ("1", "km", "200", "m"), 1.2)):
                said, name = gap.join(x if x.isdigit() else word(x) for x in text), called(id_, f)
                for sentence in (f"{name}{gap}{said}", f"{said}{gap}{name.lower()}"):
                    got = s.heard(id_, sentence)
                    self.assertEqual({k: v[0] for k, v in got.items()}, {f: want}, (lang, sentence))

    def test_with_the_names_of_the_card(self):
        for lang, s in self.sums.items():
            if lang in ("ja", "zh-Hans"):
                continue                # "200,40" would be one number there
            n, w = s.texts["sums"]["sum-tank"]["names"], s.word
            self.assertEqual(self.numbers(lang, "sum-tank", f"{n['tank']} 3000 {w('l')}, {n['spray']} 200, 40 {w('ha')}"), [3000, 200, 40], lang)
            n = s.texts["sums"]["sum-dry"]["names"]
            self.assertEqual(self.numbers(lang, "sum-dry", f"{n['wet']} 20, {n['dry']} 14, {n['mass']} 40"), [40, 20, 14], lang)
            self.assertEqual(self.numbers(lang, "sum-dry", f"20 {n['wet'].lower()}, 40 {n['mass'].lower()}, 14 {n['dry'].lower()}"), [40, 20, 14], lang)
        self.assertEqual(self.numbers("en", "sum-tank", "tank of 3 cubic metres 200 litres 15 hectares"), [3, 200, 15])
        self.assertEqual(self.numbers("ja", "sum-seed", "1m²の粒数350, 千粒重45, 出芽率90"), [350, 45, 90])
        for lang, text in (("hu", "40 terület, 200 liter egy hektárra, 3000 tartály"), ("et", "3000 paak, 200 liitreid hektarile, 40 pindala")):
            self.assertEqual(self.numbers(lang, "sum-tank", text), [3000, 200, 40], (lang, text))

    def test_which_of_the_two_is_wrong(self):
        """300 by 200 m stands there, and both numbers that were said do, too, or words are between them that no list had."""
        on = {"length": [300, "m"], "width": [200, "m"]}
        for lang, text in (("en", "not 200 but 300"), ("hu", "nem 200 hanem 300"), ("de", "nicht 200 sondern 300"), ("fr", "pas 200 mais 300"), ("es", "no 200 sino 300"), ("it", "non 200 ma 300"), ("pl", "nie 200 tylko 300"), ("ru", "не 200, а 300"), ("tr", "200 değil 300"), ("ja", "200ではなく300"), ("en", "300 instead of 200"), ("hu", "a 200 helyett legyen 300")):
            self.assertEqual(self.numbers(lang, "sum-area", text, on), [300, 300], (lang, text))
        for lang, text in (("vi", "đổi 300 thành 400"), ("ta", "300 இல்லை 400"), ("gu", "300 નહીં 400"), ("lv", "nevis 300, bet 400"), ("tr", "300'ü 400 yap"), ("en", "300 is wrong, 400"), ("en", "300 should be 400"), ("it", "cambia 300 in 400"), ("nl", "verander 300 in 400"), ("de", "ändere 300 in 400"), ("ro", "schimbă 300 în 400"), ("de", "statt 300 400")):
            self.assertEqual(self.numbers(lang, "sum-area", text, on), [400, 200], (lang, text))
        for lang, text in (("en", "50 metres more"), ("hu", "még 50 méter"), ("hu", "50 méterrel hosszabb"), ("de", "50 Meter länger"), ("fr", "50 mètres de plus"), ("es", "50 metros más"), ("pl", "50 metrów więcej"), ("ru", "на 50 метров больше"), ("en", "not 400 but 300"), ("tr", "400 değil 300")):
            self.assertEqual(self.numbers(lang, "sum-area", text, on), [300, 200], (lang, text))
        self.assertEqual(self.numbers("en", "sum-area", "no not 250, 400 long", on), [400, 200])
        for lang, text, want in (("hu", "nem 300 széles hanem 200", [300, 200]), ("en", "the width is 300 not 200", [300, 300]), ("en", "not 200 long but 250", [250, 200])):
            self.assertEqual(self.numbers(lang, "sum-area", text, on), want, (lang, text))

    def test_a_rate_on_a_small_piece(self):
        for lang, text in (("en", "180 kg per hectare on 1000 square metres"), ("hu", "180 kiló egy hektárra, 1000 négyzetméterre mennyi kell"), ("hu", "hektáronként 180 kiló 1000 négyzetméterre"), ("de", "180 kg pro Hektar auf 1000 Quadratmeter"), ("fr", "180 kg par hectare sur 1000 m²"), ("tr", "hektara 180 kilo, 1000 metrekare"), ("zh-Hans", "每公顷180公斤，1000平方米")):
            self.assertEqual(self.numbers(lang, "sum-all", text), [180, 1000], (lang, text))
        self.assertEqual(self.numbers("ja", "sum-all", "1ヘクタールあたり180キロ、10アール"), [180, 10])

    def test_either_or(self):
        for lang, text, want in (("en", "between 150 and 180 kg per hectare, 12 hectares", [None, 12]), ("hu", "hektáronként 150 és 180 kiló között, 12 hektár", [None, 12]), ("de", "zwischen 150 und 180 kg pro Hektar, 12 Hektar", [None, 12]), ("fr", "entre 150 et 180 kg par hectare, 12 hectares", [None, 12]), ("es", "entre 150 y 180 kilos por hectárea, 12 hectáreas", [None, 12]),
                                 ("it", "tra 150 e 180 kg per ettaro, 12 ettari", [None, 12]), ("en", "180 kg per hectare for 5 or 6 hectares", [180, None]), ("hu", "180 kg hektáronként, 5 vagy 6 hektár", [180, None]), ("de", "180 kg pro Hektar, 5 oder 6 Hektar", [180, None]), ("en", "180 kilos per hectare, 2 to 5 hectares", [180, None]), ("en", "180 kg per hectare and 12 hectares", [180, 12])):
            self.assertEqual(self.numbers(lang, "sum-all", text), want, (lang, text))

    def test_hundreds_behind_digits(self):
        for lang, text, want in (("en", "12 hundred by 300 metres", [1200, 300]), ("en", "4 hundred by 2 hundred metres", [400, 200]), ("hu", "4 száz méter hosszú 2 száz széles", [400, 200]), ("de", "4 hundert mal 2 hundert Meter", [400, 200]), ("fr", "4 cents mètres sur 2 cents", [400, 200]), ("fr", "quatre cents mètres sur deux cents", [400, 200]), ("nl", "twaalfhonderd bij driehonderd meter", [1200, 300])):
            self.assertEqual(self.numbers(lang, "sum-area", text), want, (lang, text))

    def test_so_many_with_so_much_on_each(self):
        self.assertEqual(self.numbers("en", "sum-crop", "4 trailers of 10 tonnes from 5 hectares"), [40, 5])
        self.assertEqual(self.numbers("de", "sum-crop", "4 Anhänger zu 10 Tonnen von 5 Hektar"), [40, 5])
        self.assertEqual(self.numbers("en", "sum-crop", "3 trailers, 30 tonnes from 5 hectares"), [30, 5])

        for lang, text in (("en", "4 trailers, 10 tonnes each"), ("en", "4 times 10 tonnes"), ("de", "4 Anhänger mit je 10 Tonnen"), ("hu", "4 pótkocsi 10 tonnával"), ("hu", "4 pótkocsi, egyenként 10 tonna"), ("hu", "4-szer 10 tonna"), ("fr", "4 remorques, 10 tonnes chacune"), ("es", "4 remolques, 10 toneladas cada uno"), ("pl", "4 przyczepy, każda po 10 ton"),
                           ("nl", "4 karren met elk 10 ton"), ("tr", "4 römork 10 ton"), ("ru", "4 прицепа, в каждом 10 тонн"), ("vi", "4 xe, mỗi xe 10 tấn"), ("gu", "4 ટ્રેલર, દરેકમાં 10 ટન"), ("ur", "4 ٹرالی، ہر ایک میں 10 ٹن"), ("zh-Hans", "4车，每车10吨")):
            self.assertEqual(self.numbers(lang, "sum-crop", text), [40, None], (lang, text))

    # Fifth round
    def card(self, lang, id_, text, have=None):
        """{field: size in the first unit of its kind}"""
        s = self.sums[lang]
        kinds = {f: k for f, k, *_ in SUMS[id_][0]}
        return {f: round(n * (s._in(kinds[f], u) or (None, 1))[1], 3) for f, (n, u) in s.heard(id_, text, have).items()}

    def test_numbers_in_words_everywhere(self):
        """"Vingt-cinq tonnes" was read as 5 tonnes, and "trois cent cinquante mètres" as 300."""
        for lang, text in (("bg", "двадесет и пет тона"), ("cs", "dvacet pět tun"), ("da", "femogtyve ton"), ("es", "veinticinco toneladas"), ("et", "kakskümmend viis tonni"), ("fi", "kaksikymmentäviisi tonnia"), ("fr", "vingt-cinq tonnes"), ("gu", "પચીસ ટન"), ("hr", "dvadeset pet tona"), ("it", "venticinque tonnellate"), ("ja", "二十五トン"), ("lt", "dvidešimt penkios tonos"), ("lv", "divdesmit piecas tonnas"),
                           ("nl", "vijfentwintig ton"), ("no", "tjuefem tonn"), ("pt", "vinte e cinco toneladas"), ("pt-BR", "vinte e cinco toneladas"), ("ro", "douăzeci și cinci de tone"), ("ru", "двадцать пять тонн"), ("sk", "dvadsaťpäť ton"), ("sl", "petindvajset ton"), ("sr", "dvadeset pet tona"), ("sv", "tjugofem ton"), ("ta", "இருபத்தைந்து டன்"), ("tr", "yirmi beş ton"), ("ur", "پچیس ٹن"), ("vi", "hai mươi lăm tấn"), ("zh-Hans", "二十五吨")):
            self.assertEqual(self.numbers(lang, "sum-crop", text), [25, None], (lang, text))
        for lang, text, n in (("fr", "trois cent cinquante mètres", 350), ("no", "tre hundre og tjue meter", 320), ("da", "tre hundrede og tyve meter", 320), ("sv", "två hundra femtio meter", 250), ("nl", "tweehonderdvijftig meter", 250), ("fr", "quinze cents mètres", 1500), ("es", "mil doscientos metros", 1200), ("tr", "kırk altı metre", 46), ("vi", "một trăm lẻ năm mét", 105), ("zh-Hans", "三百五十米", 350), ("ja", "百メートル", 100),
                              ("fr", "cent mètres", 100), ("hr", "sto metara", 100), ("ro", "o sută de metri", 100), ("fr", "quatre-vingt-dix-sept mètres", 97)):
            self.assertEqual(self.sums[lang].units.found(text, lang), [(n, "m")], (lang, text))
        for lang, text in (("hr", "Što je to?"), ("fr", "vingt pour cent"), ("zh-Hans", "千万不要"), ("ja", "千粒重"), ("es", "seis"), ("it", "cento")):          # no hundred
            self.assertNotIn(100, [n for n, _ in self.sums[lang].units.found(text, lang)], (lang, text))

    def test_one_number_of_a_full_card_by_its_name(self):
        """"Širina 250" was left out because "šir" stood for "wider", "minute" began with "minus", and "address" with "add"."""
        have = {"length": [300, "m"], "width": [200, "m"]}
        for lang, text in (("hr", "Širina 250"), ("sr", "Širina 250 metara"), ("pt", "Somente 250 de largura"), ("en", "The address is wrong, width 250"), ("en", "More or less 250 metres wide"), ("en", "At least 250 wide"), ("es", "Al menos 250 de ancho"), ("ru", "Ширина уже 250"), ("fr", "Plus ou moins 250 mètres de large"), ("ro", "Lățimea trebuie să fie 250"), ("zh-Hans", "至少250米宽"), ("en", "The width was wrong, 250"),
                           ("sv", "250 m brett"), ("fi", "250 metrin levyinen"), ("lt", "250 m pločio"), ("uk", "250 м завширшки"), ("en", "250 m across"), ("hu", "250 m a széle"), ("tr", "en 250 m"), ("ur", "عرض 250 میٹر"), ("vi", "bề ngang 250 m"), ("hr", "Nije široko 200 nego 250"), ("fi", "250 metriä leveä eikä 200"), ("de", "250 in der Breite")):
            got = self.sums[lang].heard("sum-area", text, have)
            self.assertEqual((list(got), got.get("width", [0])[0]), (["width"], 250), (lang, text))
        for lang, text in (("en", "50 metres more"), ("en", "10 metres longer"), ("en", "add 50 metres"), ("en", "another 50 metres"), ("hu", "még 50 méter"), ("hu", "50 méterrel több"), ("hr", "50 metara više"), ("hr", "50 metara duže"), ("fr", "50 mètres de plus"), ("fr", "plus long de 50 mètres"), ("de", "50 Meter mehr"), ("ru", "на 50 метров больше"), ("ja", "もっと長く50メートル"), ("tr", "50 metre daha"), ("vi", "thêm 50 mét")):
            self.assertEqual(self.sums[lang].heard("sum-area", text, have), {}, (lang, text))

    def test_both_are_said_again(self):
        """"No, 300 by 250 metres": 300 stood there for the length, and so 250 was put in its place."""
        have = {"length": [300, "m"], "width": [200, "m"]}
        for lang, text in (("en", "No, 300 by 250 metres"), ("en", "No 300 by 250"), ("de", "Nein, 300 mal 250 Meter"), ("hu", "Nem, 300-szor 250 méter"), ("hu", "Nem, 300 x 250"), ("fr", "Non, 300 sur 250 mètres"), ("es", "No, 300 por 250 metros"), ("pl", "Nie, 300 na 250 metrów"), ("ru", "Нет, 300 на 250 метров"), ("zh-Hans", "不，300乘250米"), ("en", "No, 250 m across and 300 m long")):
            got = have | self.sums[lang].heard("sum-area", text, have)
            self.assertEqual((got["length"][0], got["width"][0]), (300, 250), (lang, text))
        self.assertEqual(self.sums["pl"].heard("sum-area", "zmień 300 na 400", have), {"length": [400, "m"]})
        have = {"mass": [40, "t"], "wet": [18, "%"], "dry": [14, "%"]}
        got = have | self.sums["en"].heard("sum-dry", "No, 20 to 15 percent", have)
        self.assertEqual((got["wet"][0], got["dry"][0]), (20, 15))

    def test_in_is_no_inch(self):
        for lang, text in (("en", "400 in length and 200 in width"), ("de", "400 in der Länge und 200 in der Breite"), ("it", "400 in lunghezza e 200 in larghezza"), ("nl", "400 in de lengte en 200 in de breedte"), ("ro", "400 în lungime și 200 în lățime")):
            self.assertEqual(self.card(lang, "sum-area", text), {"length": 400, "width": 200}, (lang, text))
        self.assertEqual(self.numbers("de", "sum-plants", "80000 in 75 cm"), [80000, 75])
        self.assertEqual(self.card("en", "sum-nozzle", "20 in apart, 5 mph")["gap"], 50.8)
        self.assertEqual(self.card("en", "sum-area", "3 m and length 8 m"), {"length": 8, "width": 3})
        self.assertEqual(self.card("hr", "sum-all", "12 hektara i po hektaru 180 kila"), {"area": 12, "each": 180})

    def test_a_bale_is_no_tonne(self):
        for lang, text in (("en", "3 trailers from 8 ha"), ("en", "60 rolls from 8 ha"), ("hu", "60 bála 8 hektárról"), ("hu", "3 pótkocsi 8 hektárról"), ("de", "60 Rundballen von 8 Hektar"), ("fr", "60 bottes sur 8 hectares"), ("es", "60 pacas de 8 hectáreas"), ("it", "3 rimorchi da 8 ettari"), ("pl", "60 bel z 8 hektarów"), ("cs", "3 vleky z 8 hektarů"), ("ru", "60 тюков с 8 гектаров"),
                           ("uk", "3 причепи з 8 гектарів"), ("nl", "3 wagens van 8 hectare"), ("ro", "3 remorci de pe 8 hectare"), ("tr", "60 balya 8 hektar")):
            self.assertEqual(self.numbers(lang, "sum-crop", text), [None, 8], (lang, text))


class HowMany(unittest.TestCase):
    """"How many square metres is an acre": a measure in another one, without a number."""
    def test_in_many_languages(self):
        bare = lambda s: s.replace("\u2068", "").replace("\u2069", "")
        for lang, text, want in (("en", "How many hectares is an acre?", ["1 ac", "0.4047 ha"]), ("en", "how many square yards are in an acre", ["1 ac", "4840 yd²"]), ("en", "how many feet in a mile", ["1 mi", "5280 ft"]),
                                 ("hu", "Hány négyzetméter egy kataszteri hold?", ["1 hold", "5755 m²"]), ("hu", "Hány deka egy kiló?", ["1 kg", "100 dkg"]), ("hu", "hány mázsa egy tonna", ["1 t", "10 q"]),
                                 ("de", "Wie viele Ar sind ein Hektar?", ["1 ha", "100 Ar"]), ("fr", "combien d'ares dans un hectare", ["1 ha", "100 are"]), ("pl", "ile arów ma hektar", ["1 ha", "100 ar"]),
                                 ("ru", "сколько соток в гектаре", ["1 ha", "100 соток"]), ("uk", "скільки соток у гектарі", ["1 ha", "100 соток"]), ("zh-Hans", "一公顷等于多少亩", ["1 ha", "15 亩"]),
                                 ("ja", "1ヘクタールは何反", ["1 ha", "10.08 反"]), ("tr", "bir hektar kaç dönüm", ["1 ha", "10 dönüm"])):
            with self.subTest(lang=lang, text=text):
                self.assertIn(want[1], [bare(b) for a, b in Third.sums[lang].same(text) if bare(a) == want[0]])

    def test_what_measures_something_else_is_no_answer(self):
        self.assertEqual([Third.sums["en"].same(t) for t in ("how many litres in an acre", "how many hectares did I do")], [[], []])

    def test_from_five_to_ten_is_no_measure(self):
        self.assertNotIn("are", [unit for _, unit in Third.sums["fr"].units.found("de 5 à 10 hectares", "fr")])

    def test_is_and_year_are_no_ares(self):
        self.assertFalse([x for x in Third.sums["sv"].same("Hur många hektar är en acre?") if "ar\u2069" in "".join(x)])
        for lang, text in (("sv", "300 är längden"), ("da", "3 år"), ("no", "3 år")):
            self.assertNotIn("ar", [unit for _, unit in Third.sums[lang].units.found(text, lang)], text)

    def test_what_is_seldom_used_is_understood_but_not_offered(self):
        units = lambda text: Third.sums["hu"].card("sum-area", Third.sums["hu"].heard("sum-area", text))["fields"][0]["units"]
        self.assertNotIn("négyszögöl", units("100 méter hosszú"))


class Seventh(unittest.TestCase):
    """Numbers that were ten or a hundred times off, and nothing on the card told so."""
    sums, card = Third.sums, Third.card

    def each(self, id_, rows):
        for lang, text, want in rows:
            with self.subTest(lang=lang, text=text):
                self.assertEqual(self.card(lang, id_, text), want)

    def test_one_of_a_measure_and_a_part_of_it(self):
        """"One minute twelve seconds" was 12 seconds, and "one metre eighty" 80 metres."""
        self.each("sum-speed", [(lang, text, {"way": 100, "time": 72}) for lang, text in (
            ("en", "100 metres in a minute twelve"), ("de", "100 Meter in einer Minute zwölf Sekunden"), ("es", "100 metros en un minuto y doce segundos"), ("fr", "100 mètres en une minute 12"), ("it", "100 metri in un minuto e dodici secondi"), ("nl", "100 meter in een minuut en 12 seconden"),
            ("da", "100 meter på et minut og tolv sekunder"), ("sv", "100 meter på en minut och tolv sekunder"), ("pl", "100 metrów w minutę i dwanaście sekund"), ("cs", "100 metrů za minutu a dvanáct sekund"), ("ru", "100 метров за минуту двенадцать секунд"), ("hr", "100 metara za minutu i dvanaest sekundi"),
            ("zh-Hans", "100米用了1分12秒"), ("ja", "100メートルを1分12秒"))])
        self.each("sum-round", [(lang, text, {"across": 1.8, "length": 9}) for lang, text in (
            ("en", "one metre eighty across and nine metres high"), ("fr", "un mètre quatre-vingts de diamètre et neuf mètres de haut"), ("es", "un metro ochenta de diámetro y nueve metros de alto"), ("it", "un metro e ottanta di diametro e nove metri di altezza"), ("sv", "en meter åttio i diameter och nio meter hög"),
            ("nl", "één meter tachtig doorsnee en negen meter hoog"), ("pl", "metr osiemdziesiąt średnicy i dziewięć metrów wysokości"), ("cs", "metr osmdesát průměr a devět metrů výška"), ("ru", "метр восемьдесят диаметр и девять метров высота"), ("hu", "egy méter nyolcvan az átmérője és kilenc méter magas"))])
        self.each("sum-crop", [(lang, text, {"mass": 1.2, "area": 2}) for lang, text in (("en", "a tonne and 200 kilos off 2 hectares"), ("fr", "une tonne 200 kilos sur 2 hectares"), ("es", "una tonelada y 200 kilos de 2 hectáreas"), ("ru", "одна тонна 200 кило с 2 гектаров"), ("de", "eine Tonne zweihundert Kilo von zwei Hektar"))])
        self.each("sum-area", [("en", "width in metres 80, length in metres 300", {"width": 80, "length": 300})])

    def test_small_areas_and_those_whose_size_nobody_knows(self):
        """"85 ares" were 85 hectares, and so was every measure that is not known."""
        self.each("sum-crop", [(lang, text, {"mass": 6, "area": 0.85}) for lang, text in (
            ("en", "6 tonnes off 85 ares"), ("de", "6 Tonnen von 85 Ar"), ("fr", "6 tonnes sur 85 ares"), ("es", "6 toneladas de 85 áreas"), ("it", "6 tonnellate da 85 are"), ("nl", "6 ton van 85 are"), ("da", "6 tons på 85 ar"), ("sv", "6 ton på 85 ar"), ("fi", "6 tonnia 85 aarilta"), ("hu", "6 tonna 85 árról"),
            ("pl", "6 ton z 85 arów"), ("cs", "6 tun z 85 arů"), ("sk", "6 ton z 85 árov"), ("bg", "6 тона от 85 ара"), ("lt", "6 tonos iš 85 arų"), ("lv", "6 tonnas no 85 āriem"), ("et", "6 tonni 85 aarilt"), ("tr", "6 ton 85 ardan"), ("ro", "6 tone de pe 85 de ari"))])
        self.each("sum-crop", [(lang, text, {"mass": 60}) for lang, text in (
            ("pl", "60 ton z 20 mórg"), ("ro", "60 de tone de pe 20 de pogoane"), ("pt-BR", "60 toneladas em 10 alqueires"), ("it", "60 tonnellate da 20 pertiche"), ("fr", "60 tonnes sur 20 journaux"), ("nl", "60 ton van 20 gemeten"), ("vi", "60 tấn trên 5 sào"), ("ru", "60 тонн с 20 десятин"), ("lv", "60 tonnas no 20 pūrvietām"))])
        self.each("sum-all", [("gu", "વીઘે 50 કિલો, 10 વીઘા", {})])
        self.each("sum-crop", [("ja", "2町5反で200俵", {"mass": 12, "area": 2.479}), ("zh-Hans", "3亩5分收了3000斤", {"mass": 1.5, "area": 0.233}), ("ur", "2 ایکڑ 4 کنال سے 100 من", {"mass": 4, "area": 1.012}), ("da", "200 tons på 12 hektar og 50 ar", {"mass": 200, "area": 12.5}), ("de", "85 Dezitonnen von 1 Hektar", {"mass": 8.5, "area": 1})])

    def test_put_right_in_the_middle(self):
        """"500, no, 600 metres by 200" was 500."""
        said = {"en": "500, no, 600 metres by 200", "de": "500, nein, 600 Meter mal 200", "hu": "500, nem, 600 méter szer 200", "fr": "500, non, 600 mètres sur 200", "es": "500, no, 600 metros por 200", "it": "500, no, 600 metri per 200", "pl": "500, nie, 600 metrów na 200", "ru": "500, нет, 600 метров на 200", "nl": "500, nee, 600 meter bij 200"}
        self.each("sum-area", [(lang, text, {"length": 600, "width": 200}) for lang, text in said.items()])
        self.each("sum-area", [("ja", "五百、いや、六百メートルかける二百", {"length": 600, "width": 200}), ("zh-Hans", "五百，不对，六百米乘二百米", {"length": 600, "width": 200})])
        self.each("sum-crop", [("en", "12 tonnes, sorry, 14 off 2 hectares", {"mass": 14, "area": 2}), ("hu", "12 tonna, bocsánat, 14 tonna 2 hektárról", {"mass": 14, "area": 2})])

    def test_fifteen_hundred(self):
        for lang, text in (("cs", "patnáct set litrů"), ("sk", "pätnásťsto litrov"), ("et", "viisteist sada liitrit"), ("ur", "پندرہ سو لیٹر"), ("gu", "પંદરસો લિટર"), ("hr", "petnaest stotina litara"), ("da", "femten hundrede liter"), ("en", "fifteen hundred litres")):
            self.assertEqual(self.card(lang, "sum-tank", text), {"tank": 1500}, (lang, text))
        for lang, text in (("nl", "vijfentwintighonderd liter"), ("cs", "pětadvacet set litrů"), ("sv", "tjugofemhundra liter"), ("da", "femogtyvehundrede liter")):
            self.assertEqual(self.card(lang, "sum-tank", text), {"tank": 2500}, (lang, text))
        for lang, text in (("nl", "anderhalf duizend liter"), ("hr", "tisuću i pol litara"), ("sr", "hiljadu i po litara"), ("cs", "půl druhého tisíce litrů")):
            self.assertEqual(self.card(lang, "sum-tank", text), {"tank": 1500}, (lang, text))
        self.each("sum-crop", [("ja", "九・五ヘクタールで八十五トン", {"mass": 85, "area": 9.5})])
        s = self.sums["zh-Hans"]
        self.assertTrue(s.card("sum-crop", s.heard("sum-crop", "十亩收了一万二")).get("wrong"))           # 18,000 tonnes a hectare
        self.assertEqual(self.card("nl", "sum-crop", "85 ton van twaalfenhalve hectare"), {"mass": 85, "area": 12.5})

    def test_plants_on_a_small_area(self):
        """"10アールあたり7000本" were 7000 on a hectare."""
        self.each("sum-plants", [("ja", "10アールあたり7000本、条間75センチ", {"plants": 70000, "row": 75}), ("ja", "1反に1万8千株、条間30センチ", {"plants": 181507, "row": 30}), ("en", "7000 plants on 1000 square metres, 75 cm rows", {"plants": 70000, "row": 75}), ("en", "80000 plants per hectare, 75 cm rows", {"plants": 80000, "row": 75}),
                                 ("fr", "90 000 pieds, 75 centimètres", {"plants": 90000, "row": 75}), ("vi", "một công 6000 cây, hàng cách 70 phân", {"row": 70})])
        self.each("sum-seed", [("ja", "10アールあたり15万粒、千粒重47グラム、95パーセント", {"seeds": 150, "grain": 47, "comes": 95})])

    def test_the_weight_of_a_thousand(self):
        """"Масса тысячи сорок семь грамм" was 1047 grams."""
        self.each("sum-seed", [(lang, text, {"seeds": 320, "grain": 47, "comes": 95}) for lang, text in (
            ("ru", "320 зёрен, масса тысячи сорок семь грамм, 95 процентов"), ("pl", "320 ziaren, masa tysiąca czterdzieści siedem gramów, 95 procent"), ("cs", "320 zrn, hmotnost tisíce čtyřicet sedm gramů, 95 procent"), ("fr", "320 grains, poids de mille quarante-sept grammes, 95 pour cent"), ("es", "320 semillas, peso de mil cuarenta y siete gramos, 95 por ciento"))])


class Otherwise(unittest.TestCase):
    """Numbers as they are really said: halves of a thousand, commas in words, long words torn apart."""
    sums, card = Third.sums, Third.card

    def check(self, rows):
        for lang, id_, text, want in rows:
            with self.subTest(lang=lang, text=text):
                self.assertEqual(self.card(lang, id_, text), want)

    def test_half_a_thousand_and_half_a_hundred(self):
        tank = lambda n, area=40: {"tank": n, "spray": 200, "area": area}
        self.check((("ru", "sum-tank", "бак две с половиной тысячи литров, двести литров на гектар, сорок гектаров", tank(2500)), ("ru", "sum-area", "полторы тысячи метров на двести метров", {"length": 1500, "width": 200}),
                    ("ur", "sum-tank", "ڈھائی ہزار لیٹر ٹینک، 200 لیٹر فی ہیکٹر، 40 ہیکٹر", tank(2500)), ("et", "sum-tank", "poolteist tuhat liitrit, kakssada liitrit hektarile, kakskümmend hektarit", tank(1500, 20)),
                    ("fi", "sum-tank", "puolitoista tuhatta litraa, kaksisataa litraa hehtaarille, kaksikymmentä hehtaaria", tank(1500, 20)), ("cs", "sum-tank", "dva a půl tisíce litrů, dvě stě litrů na hektar, dvacet hektarů", tank(2500, 20)),
                    ("da", "sum-tank", "halvanden tusind liter, to hundrede liter pr. hektar, tyve hektar", tank(1500, 20)), ("bg", "sum-tank", "две хиляди и половина литра, двеста литра на хектар, двайсет хектара", tank(2500, 20)),
                    ("ur", "sum-area", "ساڑھے تین سو میٹر لمبا، 200 میٹر چوڑا", {"length": 350, "width": 200}), ("gu", "sum-all", "દોઢ સો કિલો હેક્ટરે, 12 હેક્ટર", {"each": 150, "area": 12}),
                    ("vi", "sum-area", "dài ba trăm rưỡi mét, rộng hai trăm mét", {"length": 350, "width": 200}), ("vi", "sum-all", "một trăm hai ký một héc ta, mười héc ta", {"each": 120, "area": 10}),
                    ("ru", "sum-tank", "бак полтораста литров, двести литров на гектар, три гектара", tank(150, 3))))

    def test_a_comma_in_words(self):
        for lang, text in (("fr", "quarante tonnes sur deux virgule cinq hectares"), ("es", "cuarenta toneladas en dos coma cinco hectáreas"), ("it", "quaranta tonnellate su due virgola cinque ettari"), ("nl", "veertig ton van twee komma vijf hectare"),
                           ("pt-BR", "quarenta toneladas em dois vírgula cinco hectares"), ("sv", "fyrtio ton på två komma fem hektar"), ("cs", "čtyřicet tun z dva celé pět hektarů"), ("tr", "iki virgül beş hektardan kırk ton"),
                           ("zh-Hans", "四十吨，二点五公顷"), ("ja", "40トン、二点五ヘクタール"), ("da", "fyrre ton på to en halv hektar"), ("lt", "keturiasdešimt tonų iš du su puse hektaro")):
            self.check([(lang, "sum-crop", text, {"mass": 40, "area": 2.5})])
        self.check((("pt", "sum-crop", "meia tonelada em 2 hectares", {"mass": 0.5, "area": 2}), ("pt-BR", "sum-crop", "5 toneladas em meio hectare", {"mass": 5, "area": 0.5})))

    def test_words_apart_and_other_forms(self):
        self.check((("hu", "sum-crop", "negyven két tonna harminc öt hektárról", {"mass": 42, "area": 35}), ("fi", "sum-crop", "neljäkymmentä tonnia kakskyt viisi hehtaaria", {"mass": 40, "area": 25}), ("et", "sum-crop", "nelikümmend tonni kakskend viis hektarit", {"mass": 40, "area": 25}),
                    ("uk", "sum-crop", "сорок тонн з двадцяти пʼяти гектарів", {"mass": 40, "area": 25}), ("de", "sum-tank", "fünfzehnhundert Liter, zweihundert Liter pro Hektar, zwölfeinhalb Hektar", {"tank": 1500, "spray": 200, "area": 12.5}),
                    ("sv", "sum-tank", "ettusen tvåhundra liter tank, tvåhundra liter per hektar, sex hektar", {"tank": 1200, "spray": 200, "area": 6}), ("lv", "sum-tank", "tūkstoš divsimt litru tvertne, divsimt litru uz hektāru, seši hektāri", {"tank": 1200, "spray": 200, "area": 6})))
        for text, want in (("one eighty pounds per acre, eighty acres", (180, 80)), ("two hundred pounds per acre, eighty acres", (200, 80))):
            self.assertEqual([n for n, _ in self.sums["en"].units.found(text, "en")], list(want), text)
        self.assertEqual([n for n, _ in self.sums["en"].units.found("twenty-five hundred gallons", "en")], [2500])

    def test_the_thousand_of_the_weight_of_the_grains(self):
        for lang, text in (("ru", "350 семян на метр, масса 1000 семян 45 г, 90 %"), ("pl", "350 ziaren na metr kwadratowy, masa tysiąca ziaren 45 gramów, 90 procent wschodów"), ("hr", "350 sjemenki po kvadratu, masa 1000 zrna 45 g, 90 %"), ("lv", "350 graudi uz kvadrātmetru, 1000 graudu masa 45 g, 90 %"),
                           ("ro", "350 de boabe pe metru pătrat, masa a o mie de boabe 45 de grame, 90 la sută"), ("fr", "350 grains au mètre carré, PMG 45 g, 90 %"), ("es", "350 granos/m2, PMG 45 g, 90 %"), ("en", "350 grains per square metre, thousand grain weight 45 grams, 90 percent"),
                           ("en", "TGW 45 g, 350 seeds, 90 percent"), ("de", "350 Körner, Tausendkorngewicht 45, Feldaufgang 90"), ("hu", "350 mag, 1000 mag súlya 45 gramm, 90 százalék"), ("tr", "metrekareye 350 tohum, 1000 tane ağırlığı 45 g, 90 %"), ("zh-Hans", "1000粒重45克，每平方米350粒，出苗率90%"),
                           ("ja", "1000粒重45g、350粒、90%"), ("ta", "சதுர மீட்டருக்கு 350 விதை, 1000 மணி எடை 45 கிராம், 90 சதவீதம்"), ("vi", "350 hạt mỗi mét vuông, 1000 hạt nặng 45 gam, 90 phần trăm"), ("sr", "350 зрна по м², маса хиљаду зрна 45 г, 90 %")):
            self.check([(lang, "sum-seed", text, {"seeds": 350, "grain": 45, "comes": 90})])
        self.check([("en", "sum-seed", "1000 seeds per m2, 45 g, 90 %", {"seeds": 1000, "grain": 45, "comes": 90})])

    def test_so_much_on_ten_ares_stands_where_the_language_puts_it(self):
        for lang, text, want in (("ja", "タンク500リットル、10アールに100リットル、面積3ヘクタール", (500, 1000, 3)), ("ja", "タンク500リットル、10aあたり100リットル、3ヘクタール", (500, 1000, 3)), ("tr", "depo 3000 litre, 1000 metrekareye 20 litre, 45 hektar", (3000, 200, 45)),
                                 ("fr", "cuve 600 litres, pour 1000 m2 30 litres, 2 hectares", (600, 300, 2)), ("ru", "бак 600 литров, на 1000 м2 30 литров, 2 гектара", (600, 300, 2)), ("hu", "600 literes tartály, 1000 négyzetméterre 30 liter, 2 hektár", (600, 300, 2)),
                                 ("en", "600 litre tank, 30 litres on 1000 m2, 2 hectares", (600, 300, 2))):
            self.check([(lang, "sum-tank", text, dict(zip(("tank", "spray", "area"), want)))])

    def test_the_hour_of_a_speed_in_short(self):
        for lang, text in (("hu", "6 méteres gép, 10 km/óra"), ("nl", "6 meter breed, 10 km/u"), ("fi", "6 metriä, 10 km/t"), ("es", "6 metros, 10 km/hora"), ("fr", "6 mètres, 10 km/heure"), ("pl", "6 metrów, 10 km/godz"), ("sr", "6 metara, 10 km/č"), ("sv", "6 meter, 10 km/tim"), ("tr", "6 metre, 10 km/saat"),
                           ("ja", "時速10キロ、幅6メートル"), ("de", "10 km/Std, 6 Meter"), ("vi", "10 km/giờ, 6 mét"), ("ur", "10 کلومیٹر/گھنٹہ، 6 میٹر"), ("lv", "10 km/st, 6 metri")):
            self.check([(lang, "sum-gain", text, {"speed": 10, "width": 6})])
        self.check([("tr", "sum-all", "20 kg/da, 120 dekar", {"each": 200, "area": 12})])

    def test_a_sign_of_a_unit_right_before_japanese_and_chinese(self):
        for lang, text, want in (("ja", "12haから84t", [(12, "ha"), (84, "t")]), ("ja", "250mと120mの畑の広さは？", [(250, "m"), (120, "m")]), ("zh-Hans", "20吨水分22%降到14%", [(20, "t"), (22, "%"), (14, "%")]), ("ja", "12haに1haあたり180kg", [(12, "ha"), (1, "ha"), (180, "kg")])):
            self.assertEqual(self.sums[lang].units.found(text, lang), want, text)
        self.assertEqual(self.sums["ru"].units.found("из 7 частей по 3 метра", "ru"), [(7, None), (3, "m")])

    def test_below_zero(self):
        for lang, text in (("en", "ten below zero celsius"), ("de", "zehn Grad unter Null"), ("hu", "tíz fok nulla alatt"), ("ru", "десять градусов ниже нуля"), ("fr", "dix degrés en dessous de zéro"), ("ja", "氷点下10度"), ("sv", "tio grader under noll"), ("tr", "sıfırın altında 10 derece")):
            self.assertIn("14", self.sums[lang].same(text)[0][1], (lang, text))
        self.assertIn("32", self.sums["en"].same("0 celsius")[0][1])


class Eighth(unittest.TestCase):
    """Numbers that went to the wrong field, and a field that was written over."""
    sums, card = Third.sums, Third.card

    def each(self, *rows):
        for lang, id_, text, have, want in rows:
            with self.subTest(lang=lang, text=text):
                self.assertEqual(self.card(lang, id_, text, have), want)

    def test_a_half_inside_the_word_of_the_number(self):
        """"மூன்றரை ஏக்கர்" (3.5 acres) was not read at all, "மூன்றரை ஆயிரம் கிலோ" as one thousand, and "poldrugi hektar" had no area."""
        self.each(*(("ta", "sum-crop", f"{word} ஹெக்டேர் 12 டன்", None, {"area": n, "mass": 12.0}) for word, n in (("ஒன்றரை", 1.5), ("மூன்றரை", 3.5), ("நாலரை", 4.5), ("ஐந்தரை", 5.5), ("எட்டரை", 8.5), ("பத்தரை", 10.5))),
                  ("ta", "sum-crop", "மூன்றரை ஆயிரம் கிலோ 2 ஹெக்டேர்", None, {"mass": 3.5, "area": 2.0}),
                  ("sl", "sum-crop", "na poldrugem hektarju 12 ton", None, {"area": 1.5, "mass": 12.0}), ("sl", "sum-crop", "poldrug tisoč kilogramov na 2 hektarih", None, {"mass": 1.5, "area": 2.0}))

    def test_each_number_behind_its_name(self):
        """"350 Körner TKG 45 Feldaufgang 90" was 90 grams and 45 percent, for a name stood behind the first number."""
        seed = {"seeds": 350, "grain": 45, "comes": 90}
        self.each(*((lang, "sum-seed", text, None, seed) for lang, text in (("de", "350 Körner TKG 45 Feldaufgang 90"), ("fr", "350 grains PMG 45 levée 90"), ("pl", "350 ziaren MTZ 45 wschody 90"), ("en", "350 seeds thousand grain weight 45 emergence 90"), ("hu", "350 szem ezermag 45 kelés 90"))),
                  ("en", "sum-area", "200 width 300 length", None, {"width": 200, "length": 300}), ("de", "sum-area", "300 Länge 200 Breite", None, {"width": 200, "length": 300}))

    def test_a_rate_without_its_measure(self):
        """"2000 litres, 150 per hectare": the tank held 150, and 2000 went on a hectare."""
        want = {"tank": 2000, "spray": 150, "area": 30}
        self.each(*((lang, "sum-tank", text, None, want) for lang, text in (("en", "2000 litres, 150 per hectare, 30 hectares"), ("de", "2000 Liter, 150 pro Hektar, 30 Hektar"), ("pl", "2000 litrów, 150 na hektar, 30 hektarów"), ("hu", "2000 liter, hektáronként 150, 30 hektár"), ("fr", "2000 litres, 150 par hectare, 30 hectares"),
                                                                             ("ru", "2000 литров, 150 на гектар, 30 гектаров"), ("ro", "2000 de litri, 150 la hectar, 30 de hectare"), ("pt-BR", "2000 litros, 150 por hectare, 30 hectares"), ("gu", "2000 લિટર, હેક્ટરે 150, 30 હેક્ટર"))),
                  ("en", "sum-tank", "600 gallons, 20 per acre", None, {"tank": 2271.247, "spray": 187.079}), ("bg", "sum-tank", "бъчвата е 3000 литра, пръскам с 20 на декар", None, {"tank": 3000, "spray": 200}),
                  ("lt", "sum-all", "po 250 kilų į hektarą, o hektarų 64", None, {"each": 250, "area": 64}), ("hu", "sum-nozzle", "Fúvóka egy adott hektáronkénti mennyiséghez", None, {"gap": 1}))

    def test_a_rate_between_two_amounts(self):
        """The word for the area stood between the tank and the rate, and it was taken for a hectare."""
        self.each(("tr", "sum-tank", "3000 litre depo dekara 20 litre 100 dekar", None, {"tank": 3000, "spray": 200, "area": 10}), ("hu", "sum-tank", "tartály 3000 liter holdanként 100 liter 30 hold", None, {"tank": 3000, "spray": 173.762, "area": 17.265}),
                  ("hu", "sum-tank", "100 liter holdanként 3000 liter 30 hold", None, {"tank": 3000, "spray": 173.762, "area": 17.265}), ("no", "sum-tank", "tank 3000 liter 20 liter på målet 100 mål", None, {"tank": 3000, "spray": 200, "area": 10}),
                  ("no", "sum-all", "20 kilo på målet 100 mål", None, {"each": 200, "area": 10}), ("da", "sum-all", "100 kilo på tønden 20 tønder land", None, {"each": 181.291, "area": 11.032}), ("en", "sum-tank", "15 litres 300 litres per acre", None, {"tank": 15, "spray": 741.316}),
                  ("gu", "sum-tank", "500 લિટર એકર દીઠ 100 લિટર 5 એકર", None, {"tank": 500, "spray": 247.105, "area": 2.023}))

    def test_replace_one_by_the_other(self):
        """"Replace 200 by 250" made a field of 200 by 250 of one of 300 by 200."""
        have = {"length": [300, "m"], "width": [200, "m"]}
        self.each(*((lang, "sum-area", text, have, {"width": 250}) for lang, text in (("en", "Replace 200 by 250"), ("en", "swap 200 for 250"), ("de", "ersetze 200 durch 250"), ("ru", "замени 200 на 250"), ("uk", "заміни 200 на 250"), ("pl", "zamień 200 na 250"), ("it", "sostituisci 200 con 250"), ("es", "reemplaza 200 por 250"), ("ro", "înlocuiește 200 cu 250"),
                                                                                       ("nl", "vervang 200 door 250"), ("da", "erstat 200 med 250"), ("no", "erstatt 200 med 250"), ("sv", "ersätt 200 med 250"), ("cs", "nahraď 200 za 250"), ("sk", "nahraď 200 za 250"), ("sl", "zamenjaj 200 z 250"), ("hr", "zamijeni 200 s 250"), ("sr", "zameni 200 sa 250"), ("bg", "замени 200 с 250"), ("pt", "substitui 200 por 250"),
                                                                                       ("lt", "pakeisk 200 į 250"), ("lv", "aizstāj 200 ar 250"), ("et", "asenda 200 250-ga"), ("fi", "korvaa 200 250:llä"), ("tr", "200'ü 250 ile değiştir"), ("zh-Hans", "把200换成250"), ("ja", "200を250に替えて"))))

    def test_what_if_it_is_dried_further(self):
        """The moisture that there is was written over, and dried to less than what was wanted."""
        have = {"mass": [20, "t"], "wet": [22, "%"], "dry": [14, "%"]}
        self.each(*((lang, "sum-dry", text, have, {"dry": 15}) for lang, text in (("en", "and if I dry it to 15 percent"), ("de", "und wenn ich auf 15 Prozent trockne"), ("hu", "és ha 15 százalékra szárítom"), ("pl", "a jeśli wysuszę do 15 procent"), ("uk", "а якщо висушу до 15 відсотків"), ("ro", "și dacă îl usuc la 15 la sută"), ("fr", "et si je sèche à 15 pour cent"), ("tr", "peki yüzde 15'e kurutursam"))),
                  ("en", "sum-dry", "and if it is 24 percent", have, {"wet": 24}), ("tr", "sum-dry", "ya yüzde 24 ise", have, {"wet": 24}), ("zh-Hans", "sum-dry", "如果是百分之24呢", have, {"wet": 24}), ("en", "sum-dry", "and if I dry 30 tonnes", have, {"mass": 30}))

    def test_what_it_was_before_it_was_dried(self):
        """"And if it was 22 percent before drying" was taken for what is wanted."""
        have = {"mass": [20, "t"], "wet": [25, "%"], "dry": [14, "%"]}
        self.each(*((lang, "sum-dry", text, have, {"wet": 22}) for lang, text in (
            ("en", "and if it was 22 percent before drying"), ("en", "and if I dry it from 22 percent"), ("de", "und wenn es vor dem Trocknen 22 Prozent waren"), ("de", "und wenn ich von 22 Prozent trockne"), ("hu", "és ha szárítás előtt 22 százalék volt"), ("hu", "és ha 22 százalékról szárítom"),
            ("fr", "et si c'était 22 pour cent avant séchage"), ("fr", "et si je sèche depuis 22 pour cent"), ("es", "y si antes de secar era 22 por ciento"), ("it", "e se prima di essiccare era 22 per cento"), ("pt", "e se antes de secar era 22 por cento"), ("pt-BR", "e se era 22 por cento antes de secar"), ("ro", "și dacă înainte de uscare era 22 la sută"),
            ("nl", "en als het voor het drogen 22 procent was"), ("da", "og hvis det var 22 procent før tørring"), ("no", "og hvis det var 22 prosent før tørking"), ("sv", "och om det var 22 procent före torkning"), ("pl", "a jeśli przed suszeniem było 22 procent"), ("cs", "a když to před sušením mělo 22 procent"), ("sk", "a ak to pred sušením malo 22 percent"),
            ("sl", "in če je bilo pred sušenjem 22 odstotkov"), ("hr", "a ako je prije sušenja bilo 22 posto"), ("sr", "a ako je pre sušenja bilo 22 posto"), ("bg", "а ако преди сушене беше 22 процента"), ("ru", "а если до сушки было 22 процента"), ("ru", "а если сушить с 22 процентов"), ("uk", "а якщо до сушіння було 22 відсотки"),
            ("lt", "o jei prieš džiovinimą buvo 22 procentai"), ("lv", "un ja pirms žāvēšanas bija 22 procenti"), ("et", "ja kui enne kuivatamist oli 22 protsenti"), ("fi", "ja jos ennen kuivausta oli 22 prosenttia"), ("tr", "ya kurutmadan önce yüzde 22 ise"), ("vi", "nếu trước khi sấy là 22 phần trăm"), ("ja", "乾燥前が22%なら"), ("zh-Hans", "如果烘干前是22%"),
            ("gu", "અને સૂકવતા પહેલાં 22 ટકા હોય તો"), ("ta", "உலர்த்தும் முன் 22 சதவீதம் என்றால்"), ("ur", "اور اگر خشک کرنے سے پہلے 22 فیصد تھی"))))
        self.each(*((lang, "sum-dry", text, have, {"dry": 15}) for lang, text in (
            ("cs", "a když to usuším na 15 procent"), ("sk", "a ak to usuším na 15 percent"), ("pl", "a jeśli osuszę do 15 procent"), ("pl", "a jak ususzę do 15 procent"), ("ru", "а если просушить до 15 процентов"), ("uk", "а якщо просушити до 15 відсотків"), ("hr", "a ako isušim na 15 posto"), ("bg", "а ако го подсуша до 15 процента"), ("en", "and down to 15 percent"), ("hu", "és 15 százalékra"))))

    def test_measures_that_nobody_knew(self):
        """"3 tons an acre" was three kilos, and "500 ml per hectare" five hundred."""
        self.each(("en", "sum-all", "3 tons an acre on 60 acres", None, {"each": 7413.161, "area": 24.281}), ("en", "sum-all", "20 tons of manure per hectare on 60 hectares", None, {"each": 20000, "area": 60}), ("en", "sum-all", "180 kilograms per hectare on 12 hectares", None, {"each": 180, "area": 12}))
        for lang, text in (("en", "500 ml per hectare on 40 hectares"), ("en", "2 pints an acre on 40 hectares"), ("en", "12 ounces an acre on 40 hectares"), ("en", "500 millilitres per hectare on 40 hectares"), ("de", "500 ml pro Hektar auf 40 Hektar"), ("de", "500 Milliliter pro Hektar auf 40 Hektar"), ("hu", "500 ml hektáronként 40 hektárra"), ("hu", "5 deci hektáronként 40 hektárra"),
                           ("hu", "500 milliliter hektáronként 40 hektárra"), ("fr", "500 ml par hectare sur 40 hectares"), ("es", "500 mililitros por hectárea en 40 hectáreas"), ("pl", "500 ml na hektar na 40 hektarów"), ("ru", "500 мл на гектар на 40 гектаров"), ("ru", "500 миллилитров на гектар на 40 гектаров"), ("uk", "500 мілілітрів на гектар на 40 гектарів"), ("fi", "500 millilitraa hehtaarille, 40 hehtaaria"),
                           ("tr", "hektara 500 mililitre, 40 hektar"), ("zh-Hans", "每公顷500毫升，40公顷"), ("ja", "1ヘクタールあたり500ミリリットル、40ヘクタール"), ("ta", "ஹெக்டேருக்கு 500 மில்லி லிட்டர், 40 ஹெக்டேர்")):
            with self.subTest(lang=lang, text=text):
                self.assertNotIn("each", self.card(lang, "sum-all", text, None))

    def test_what_is_no_replacing(self):
        """Norwegian "skiftet" is the field, and "换算" to reckon in something else."""
        have = {"length": [300, "m"], "width": [200, "m"]}
        self.each(("no", "sum-area", "skiftet er 200 ganger 250 meter", have, {"length": 200, "width": 250}), ("zh-Hans", "sum-area", "200米乘250米换算成亩是多少", have, {"length": 200, "width": 250}), ("no", "sum-area", "skift ut 200 med 250", have, {"width": 250}),
                  ("no", "sum-passes", "Skiftet er 300 meter og 24 meter bredde", {"field": [300, "m"], "width": [12, "m"]}, {"field": 300, "width": 24}), ("en", "sum-area", "change 200 by 250 metres to acres", have, {"length": 200, "width": 250}))

    def test_one_more_number_goes_where_it_can_be(self):
        """Another machine was put in the place of the field, and how much comes up in that of the seeds."""
        on = {"field": [300, "m"], "width": [12, "m"]}
        self.each(*((lang, "sum-passes", text, on, {"width": 24}) for lang, text in (("en", "and with a 24 metre sprayer"), ("de", "und mit einer 24 Meter Spritze"), ("hu", "és 24 méteres permetezővel"), ("fr", "et avec un pulvérisateur de 24 mètres"), ("es", "y con una barra de 24 metros"), ("pl", "a z opryskiwaczem 24 metry"), ("ru", "а с опрыскивателем 24 метра"))),
                  ("en", "sum-passes", "and with 400 metres", on, {"field": 400}), ("en", "sum-plants", "and with row spacing 50", {"plants": [90000, None], "row": [75, "cm"]}, {"row": 50}), ("de", "sum-plants", "und mit 50", {"plants": [90000, None], "row": [75, "cm"]}, {"row": 50}), ("en", "sum-plants", "and with 80000", {"plants": [90000, None], "row": [75, "cm"]}, {"plants": 80000}))
        seed = {"seeds": [350, None], "grain": [45, "g"], "comes": [90, "%"]}
        self.each(*((lang, "sum-seed", text, seed, {"comes": 85}) for lang, text in (
            ("en", "and with germination 85"), ("de", "und mit Keimfähigkeit 85"), ("fr", "et avec une germination de 85"), ("hu", "és csíraképesség 85"), ("es", "y con germinación 85"), ("it", "e con germinabilità 85"), ("pt", "e com germinação 85"), ("pt-BR", "e com germinação 85"), ("ro", "și cu germinația 85"), ("nl", "en met kiemkracht 85"), ("da", "og med spireevne 85"), ("no", "og med spireevne 85"),
            ("sv", "och med grobarhet 85"), ("pl", "a przy zdolności kiełkowania 85"), ("cs", "a s klíčivostí 85"), ("sk", "a s klíčivosťou 85"), ("sl", "in s kalivostjo 85"), ("hr", "a s klijavošću 85"), ("sr", "a sa klijavošću 85"), ("bg", "а с кълняемост 85"), ("ru", "а при всхожести 85"), ("uk", "а зі схожістю 85"), ("lt", "o su daigumu 85"), ("lv", "un ar dīdzību 85"), ("et", "ja idanevusega 85"),
            ("fi", "ja itävyys 85"), ("tr", "ya çimlenme 85 ise"), ("vi", "với tỷ lệ nảy mầm 85"), ("ja", "発芽率85なら"), ("zh-Hans", "发芽率85呢"), ("gu", "અંકુરણ 85 હોય તો"), ("ta", "முளைப்புத்திறன் 85 என்றால்"), ("ur", "اور اگاؤ 85 ہو تو"))),
                  ("en", "sum-seed", "germination 90, weight of a thousand grains 45, 350 grains per square metre", None, {"seeds": 350, "grain": 45, "comes": 90}))

    def test_measures_that_were_cut(self):
        self.each(("en", "sum-tank", "one twenty litres for fifteen hectares", None, {"tank": 120, "area": 15}), ("en", "sum-area", "two fifty metres by one fifty metres", None, {"length": 250, "width": 150}), ("pl", "sum-round", "rura 2 cale średnicy", None, {"across": 0.051}), ("en", "sum-area", "10 km 6 m wide", None, {"length": 10000, "width": 6}),
                  ("de", "sum-area", "10 Kilometer 6 Meter breit", None, {"length": 10000, "width": 6}), ("en", "sum-area", "1 km 200 m long", None, {"length": 1200}))
        self.assertEqual(self.sums["en"].units.found("two fifty pound bags", "en"), [(2, None), (50, "lb")])


class Fitted(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = texts.read(KNOW / "fit.json")
        cls.all = {p.stem: fit.Fit(cls.data, texts.read(p), p.stem) for p in sorted((KNOW / "fit").glob("*.json"))}

    def test_every_language_is_read_in_no_time(self):
        # The first question waits for it, on a small computer in a cab.
        for lang in self.all:
            words, began = texts.read(KNOW / f"fit/{lang}.json"), time.process_time()
            fit.Fit(self.data, words, lang)
            self.assertLess(time.process_time() - began, 2, lang)

    def test_what_is_not_there(self):
        """"મોટર નથી" was noted as a motor, and "my board is not 4.5" as the 4.5: the pins of the other board burn the electronics."""
        for row in ("gu મારી પાસે મોટર નથી|ta என்கிட்ட மோட்டார் இல்லை|en it doesn't have a motor|it niente motore|es motor no tengo|pt motor não tenho|ro motor nu am|et mootorit ei ole|de Motor ist keiner dran|lv nevis motors|ja モーターはついていません|zh-Hans 电机没有|tr motorsuz|vi mô tơ không có|sl motorja ni|ur موٹر کے بغیر|fi moottori puuttuu").split("|"):
            lang, text = row.split(" ", 1)
            self.assertNotIn("drive", self.all[lang].told(text), row)
        for row in "gu બોર્ડ 4.5 નથી|ta போர்டு 4.5 இல்லை|zh-Hans 我的板子不是4.5|zh-Hans 不是4.5的板子|en it wasn't version 4".split("|"):
            lang, text = row.split(" ", 1)
            self.assertNotIn("board", self.all[lang].told(text), row)
        for row in "gu મારી પાસે મોટર છે|ta என்கிட்ட மோட்டார் இருக்கு|es tengo motor no válvula|zh-Hans 我有电机没有阀|de ein Elektromotor|hu elektromotor van rajta|nl een elektromotor|zh-Hans 有电机".split("|"):
            lang, text = row.split(" ", 1)
            self.assertEqual(self.all[lang].told(text).get("drive"), "motor", row)
        self.assertEqual(self.all["zh-Hans"].told("我的板子是4.5").get("board"), "v4")

    def test_a_pin_that_is_put_right_at_once(self):
        """"Pin five, no, six" told what goes on the fifth."""
        for row in ("en what goes on pin five, no, six|de was kommt auf Pin fünf, ach nein, auf die sechs|hu mi megy az ötös lábra, nem, a hatosra|fr qu'est-ce qui va sur la broche cinq, non, six|es qué va en el pin cinco, no, seis|pl co idzie na pin pięć, nie, sześć|ru что идёт на контакт пять, нет, шесть|nl wat komt er op pin vijf, nee, zes|"
                    "pt o que vai no pino cinco, não, seis|tr beşinci pin, hayır, altıncı|ro ce vine pe pinul cinci, nu, șase|ja 5番ピン、いや、6番ピン|zh-Hans 5号针脚，不对，6号").split("|"):
            lang, text = row.split(" ", 1)
            self.assertEqual(self.all[lang].pin(text), 6, row)

    def test_a_pin_counted_from_a_side_is_none(self):
        for row in "en fifth pin from the right|de der fünfte Pin von rechts|hu jobbról az ötödik láb|fr cinquième broche en partant de la droite|es quinto pin desde la derecha|it quinto pin da destra|pl piąty pin od prawej|ru пятый контакт справа|tr sağdan beşinci pin|ja 右から5番目のピン|zh-Hans 从右数第五个针脚|nl vijfde pin van rechts|sv femte stiftet från höger".split("|"):
            lang, text = row.split(" ", 1)
            self.assertIsNone(self.all[lang].pin(text), row)

    def test_a_pin_with_the_ends_of_its_case(self):
        for lang, text, n in (("pl", "co jest na jedenastym pinie", 11), ("cs", "co je na dvanáctém pinu", 12), ("ru", "что на тринадцатом контакте", 13), ("uk", "що на чотирнадцятому контакті", 14)):
            self.assertEqual(self.all[lang].pin(text), n, (lang, text))

    def test_a_board_that_is_denied_and_the_version_of_a_program(self):
        """"Not the 4.5" was noted as the 4.5, and so was "AgOpenGPS version 4.3". The pins of the other board burn the electronics."""
        for row in "en not the 4.5|en not 2.4|hu nem 4.5-ös|hu nem a 2.4|de nicht die 4.5|fr pas la 2.4|es no es 4.5|et ei ole 4.5|hr to nije 2.4|ru это не 4.5|vi không phải 4.5|en AgOpenGPS version 4.3|en I use AgIO version 2|hu AgOpenGPS 4.3-as verzió|de Version 4.5 von AgOpenGPS|en The receiver is version 2.4|ru AgOpenGPS версия 4.3|en My firmware is version 2".split("|"):
            lang, text = row.split(" ", 1)
            self.assertNotIn("board", self.all[lang].told(text), row)
        for lang, text in (("en", "Version 4.5"), ("en", "4.5"), ("hu", "a 4.5"), ("en", "The board for AgOpenGPS is version 4.5"), ("en", "AiO version 4.5"), ("en", "I have AgOpenGPS with the v4 board")):
            self.assertEqual(self.all[lang].told(text).get("board"), "v4", (lang, text))

    def test_more_than_one_pin_and_other_numbers_beside_it(self):
        for lang, text, pin in (("en", "pins five to eight", None), ("en", "where does the plus 12 go", None), ("en", "pin 0", None), ("en", "what is on pin 18 of the 23 pin ampseal", 18), ("en", "I have 2 antennas, what is pin 7", 7), ("hu", "az ötös és a hatos láb", None), ("cs", "dvaadvacátý pin", 22), ("en", "what goes to pin five", 5), ("hu", "mi van az ötös lábon", 5), ("en", "the 23 pin plug", None),
                                ("en", "pins 5 and 12", None)):
            self.assertEqual(self.all[lang].pin(text), pin, (lang, text))

    def test_a_board_whose_point_is_a_word(self):
        """"2 point 4" was noted as the 4, and then pin 18 gets power: on that board it is the CAN."""
        for lang, text in (("hu", "kettő egész négyes panelem van"), ("hu", "2 egész 4-es panel"), ("en", "the 2 point 4 version"), ("de", "die 2 Punkt 4 Version"), ("lt", "2 kablelis 4 versija"), ("lv", "2 komats 4 versija"), ("tr", "2 nokta 4 sürüm"), ("zh-Hans", "2点4版的板子"), ("ja", "2点4バージョン")):
            self.assertEqual(self.all[lang].told(text).get("board"), "v2", (lang, text))
        for lang, text in (("hu", "kettő négyes panel"), ("hu", "2 4-es panel"), ("en", "the 2 4 version"), ("ru", "2 и 4 версия"), ("cs", "deska dva čtyřka"), ("zh-Hans", "二点四代")):
            self.assertNotEqual(self.all[lang].told(text).get("board"), "v4", (lang, text))
        for lang, text in (("hu", "egy négyes panelem van"), ("hu", "van egy 4-es panelem"), ("en", "one v4 board"), ("de", "Ich habe die v4 Platine")):
            self.assertEqual(self.all[lang].told(text).get("board"), "v4", (lang, text))

    def test_one_part_in_the_place_of_another(self):
        for lang, text in (("en", "I swapped the Keya for a valve"), ("de", "Keya hab ich rausgeschmissen, jetzt ist ein Ventil drin"), ("ro", "în loc de motor am supapă"), ("vi", "thay motor bằng van"), ("hu", "kicseréltem a Keyát szelepre")):
            self.assertNotIn("drive", self.all[lang].told(text), (lang, text))
        for lang, text, drive in (("fr", "roues avant, moteur Keya, une antenne", "keya"), ("ro", "am supapă", "valve"), ("hu", "szelep van, nem motor", "valve")):
            self.assertEqual(self.all[lang].told(text).get("drive"), drive, (lang, text))

    def test_numbers_of_pins_torn_apart_and_numbers_that_are_none(self):
        for lang, text, pin in (("hu", "mi megy a tizen nyolcas lábra", 18), ("fi", "pinni kakskyt kolme", 23), ("et", "viik kakskend kolm", 23), ("hr", "pin dvajset tri", 23), ("no", "pinne tre og tyve", 23), ("ta", "இருபத்தி மூன்றாவது பின்", 23), ("vi", "chân hăm ba", 23),
                                ("en", "which pin for 12 v", None), ("en", "which pin do I put the 5 v on", None), ("hu", "hova kötöm a 12 v-ot", None), ("hu", "melyik láb a plusz 12", None), ("es", "en qué pin va el más 12", None), ("hu", "a CAN 2 melyik lábon van", None),
                                ("ru", "на какой контакт идёт 12 в", None), ("en", "which pin for the 2 wire sensor", None), ("cs", "co je na pinu 12 v konektoru", 12), ("ru", "что на контакте 12 в разъёме", 12), ("et", "Mais 25 pealt 14 protsendile, mis järele jääb?", None)):
            self.assertEqual(self.all[lang].pin(text), pin, (lang, text))

    def test_which_board_is_not_certain(self):
        """Two boards named, or "I don't know": then none is known, and it is asked. The pins of the other board burn the electronics."""
        OR = dict(bg="или", cs="nebo", da="eller", de="oder", en="or", es="o", et="või", fi="tai", fr="ou", gu="કે", hr="ili", hu="vagy", it="o", ja="か", lt="ar", lv="vai", nl="of", no="eller", pl="albo", pt="ou", **{"pt-BR": "ou", "zh-Hans": "或"}, ro="sau", ru="или", sk="alebo", sl="ali", sr="ili", sv="eller", ta="அல்லது",
                  tr="veya", uk="або", ur="یا", vi="hoặc")
        for lang, f in self.all.items():
            board, gap = f.texts["words"]["board"][0], "" if lang in ("ja", "zh-Hans") else " "
            for a, b in (("2.4", "4.5"), ("4.5", "2.4")):
                for text in (gap.join((a, OR[lang], b, board)), gap.join((board, a, OR[lang], b))):
                    self.assertNotIn("board", f.told(text), (lang, text))
        for lang, text in (("en", "I don't know if it's the 2.4 board"), ("en", "the 2.4 board is broken, now I have a 4.5"), ("hu", "a 2.4-es panelt lecseréltem 4.5-ösre"), ("hu", "Azt hiszem, 2.4-es panel"), ("de", "Ich weiß nicht, ob es die 2.4 Platine ist")):
            self.assertNotIn("board", self.all[lang].told(text), text)
        for lang, text, board in (("en", "I have the 2.4 board", "v2"), ("en", "the 4.5 board, not the 2.4", "v4"), ("de", "die 2.4 Platine, nicht die 4.5", "v2"), ("en", "Teensy 4.1 on the 2.4 board", "v2"), ("en", "the 2.4 board with a 4.5 m boom", "v2"), ("hu", "4.5-ös panelem van", "v4"), ("fr", "pas la carte 2.4 mais la 4.5", "v4")):
            self.assertEqual(self.all[lang].told(text).get("board"), board, text)

    def test_neither_in_one_word_twice(self):
        for lang, text in (("tr", "ne motor ne valf"), ("tr", "Ne motor, ne valf var."), ("ur", "نہ موٹر نہ والو")):
            self.assertEqual(self.all[lang].told(text), {}, text)
        self.assertEqual(self.all["tr"].told("motor var")["drive"], "motor")

    def test_a_row_only_in_its_own_language(self):
        """"Red" is a row in Croatian, and "ряд" the beginning of "beside"."""
        for lang, text, pin in (("en", "What is on pin 5, the red wire?", 5), ("en", "pin 14 radar", 14), ("de", "Pin 2 Radwinkelsensor", 2), ("hr", "pin 9 radni prekidač", 9), ("ru", "контакт 5 рядом с массой", 5), ("nl", "pin 14 rijsnelheid", 14), ("zh-Hans", "第5针行吗？", 5), ("zh-Hans", "针脚5行不行", 5),
                                ("sk", "pin 14 radar", 14), ("fr", "broche 14 radar", 14), ("bg", "пин 14 радар", 14), ("es", "pin 16 red CAN", 16), ("hu", "a 8-as láb soros kapcsoló", 8),
                                ("en", "the third pin in row 2", None), ("de", "Pin 3 in Reihe 2", None), ("hu", "a 2. sor 3. lába", None), ("ru", "контакт 3 в ряду 2", None), ("zh-Hans", "第2排第3针", None), ("ja", "2列目の3番ピン", None), ("sv", "stift 3 i rad 2", None), ("hr", "pin 3 u redu 2", None)):
            self.assertEqual(self.all[lang].pin(text), pin, (lang, text))

    def test_what_is_on_the_tractor_is_understood(self):
        for lang, text, want in (("hu", "Csuklós traktorom van, Keya motorral és egy antennával.", {"frame": "joint", "drive": "keya", "roof": "one"}), ("en", "An articulated tractor with a hydraulic valve and two antennas", {"frame": "joint", "drive": "valve", "roof": "two"}),
                                 ("en", "How do I make an AB line?", {}), ("hu", "Miért nem kormányoz?", {})):
            self.assertEqual(self.all[lang].told(text), want, text)
        self.assertEqual(self.all["en"].told("Motor or valve?", True), {})         # neither is there yet

    def test_the_number_of_a_pin_is_a_whole_word_in_every_writing(self):
        for lang, text, n in (("no", "hva er åttende pinne", 8), ("no", "hva er attende pinne", 18), ("no", "pinne åtte", 8), ("gu", "પિન છ શું છે", 6), ("gu", "પિન શું છે", None), ("gu", "નવું પિન ક્યાં છે", None),
                              ("gu", "પિન નવ શું છે", 9), ("zh-Hans", "十二号针脚是什么", 12), ("en", "what is pin twenty-one", 21), ("hu", "mi van a tizenkettes lábon", 12)):
            self.assertEqual(fit.Fit(texts.read(KNOW / "fit.json"), texts.read(KNOW / f"fit/{lang}.json"), lang).pin(text), n, (lang, text))
        for lang, text in (("zh-Hans", "我有keya电机"), ("zh-Hans", "电机是keya的"), ("ja", "モーターはkeyaです")):
            self.assertEqual(fit.Fit(texts.read(KNOW / "fit.json"), texts.read(KNOW / f"fit/{lang}.json"), lang).told(text).get("drive"), "keya", text)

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

    def test_neither_nor(self):
        for lang, text, want in (("en", "neither a motor nor a valve", {}), ("de", "weder Motor noch Ventil", {}), ("pl", "ani silnika ani zaworu", {}), ("cs", "ani motor ani ventil", {}), ("hr", "ni motor ni ventil", {}), ("ro", "nici motor nici supapă", {}), ("nl", "noch een motor noch een klep", {}), ("hu", "sem motor sem szelep", {}),
                                 ("hu", "szelep nincs motor van", {"drive": "motor"}), ("hu", "motorom nincs szelepem van", {"drive": "valve"}), ("hu", "motor van szelep nincs", {"drive": "motor"}), ("tr", "valf yok motor var", {"drive": "motor"}), ("fi", "moottori ja venttiili ei ole", {}), ("nl", "een motor van hier heb ik niet", {}), ("tr", "motor var valf yok", {"drive": "motor"}), ("zh-Hans", "没有电机有阀", {"drive": "valve"}), ("zh-Hans", "有阀没有电机", {"drive": "valve"})):
            self.assertEqual(self.all[lang].told(text), want, (lang, text))

    def test_which_board_by_its_version(self):
        for lang, text, want in (("en", "AiO v4.5", "v4"), ("en", "All in one v4.5", "v4"), ("en", "AiO v2.4", "v2"), ("hu", "AiO v4.5-ös panelem van", "v4"), ("de", "AiO v4.5", "v4")):
            self.assertEqual(self.all[lang].told(text), {"board": want}, (lang, text))

    def test_which_number_is_the_pin(self):
        for lang, text, want in (("en", "show me the 23 pin plug", None), ("hu", "mutasd a 23 lábú csatlakozót", None), ("de", "der 23-polige Stecker", None), ("fr", "la prise à 23 broches", None), ("ru", "разъем на 23 контакта", None), ("ja", "23ピンのコネクタ", None), ("en", "what is on pin 23 of the plug", 23), ("hu", "mi van a csatlakozó 23-as lábán", 23),
                                 ("en", "third pin in row 2", None), ("en", "second row pin 5", None), ("hu", "a 2. sor harmadik lába", None), ("de", "dritter Pin in Reihe 2", None), ("fr", "troisième broche rangée 2", None), ("en", "the third pin on the 2 wire sensor", 3), ("en", "what is on the fifth pin of my 2 boards", 5),
                                 ("en", "pin 23 of the teensy 4.1", None), ("en", "which teensy 4.1 pin 23", None), ("hu", "a teensy 4.1 23-as lába", None), ("hu", "a teensy 4.1 huszonhármas lába", None)):
            self.assertEqual(self.all[lang].pin(text), want, (lang, text))

    def test_driven_is_not_steered(self):
        """A tractor that is driven on four wheels does not steer with four."""
        for lang, text in (("en", "four wheel drive, all wheels driven"), ("hu", "összkerékhajtású"), ("hu", "hátsókerék-hajtású"), ("fr", "quatre roues motrices"), ("pl", "napęd na cztery koła"), ("pt", "tração às quatro rodas"), ("pt-BR", "tração em todas as rodas"), ("sr", "pogon na sva četiri točka"), ("hr", "pogon na sva četiri kotača"), ("bg", "задвижване на четирите колела"),
                           ("ru", "привод на все колёса"), ("ru", "четыре ведущих колеса"), ("uk", "привід на всі колеса"), ("et", "neljarattavedu"), ("lv", "piedziņa uz visiem riteņiem"), ("lt", "visų ratų pavara"), ("es", "tracción a todas las ruedas"), ("it", "trazione su tutte le ruote"), ("de", "Antrieb auf alle Räder"), ("cs", "pohon všech kol"), ("sk", "pohon všetkých kolies"),
                           ("sl", "pogon na vsa kolesa"), ("ro", "tracțiune pe toate roțile"), ("nl", "aandrijving op alle wielen"), ("da", "træk på alle hjul"), ("no", "trekk på alle hjul"), ("sv", "drivning på alla hjul"), ("fi", "kaikki pyörät vetävät"), ("tr", "dört tekerden çekiş"), ("vi", "dẫn động bốn bánh"), ("ja", "四輪駆動、全輪駆動"), ("zh-Hans", "全轮驱动")):
            self.assertNotIn("frame", self.all[lang].told(text), (lang, text))
        for lang, text in (("en", "four wheel steering"), ("hu", "összkerék-kormányzású"), ("hu", "a hátsó kerék kormányoz"), ("fr", "quatre roues directrices"), ("de", "Allradlenkung"), ("et", "neljarattajuhtimine"), ("pl", "skręca wszystkimi kołami")):
            self.assertEqual(self.all[lang].told(text), {"frame": "other"}, (lang, text))

    def test_what_is_denied_is_not_noted_wherever_the_no_stands(self):
        """"It is not version 4" was noted as version 4, and pin 18 then as the power of the motor: on version 2 that is CAN."""
        for lang, text, want in (("en", "It is not version 4, it is version 2", {"board": "v2"}), ("en", "It is not version 4", {}), ("en", "It is version 2, not version 4", {"board": "v2"}), ("en", "version 2 version 4", {}),
                                 ("de", "Nicht Version 4, sondern Version 2", {"board": "v2"}), ("hu", "Nem 4-es verzió, hanem 2-es verzió", {"board": "v2"}), ("hu", "nem 4.5-ös panel", {}), ("pl", "To nie jest wersja 4", {}), ("ru", "это не версия 4", {}),
                                 ("en", "I don't have a hydraulic valve, I have a motor", {"drive": "motor"}), ("en", "I don't have a hydraulic valve I have a motor", {"drive": "motor"}), ("en", "it is not prepared at the factory, I have a motor", {"drive": "motor"}),
                                 ("it", "Non ho una valvola idraulica, ho un motore", {"drive": "motor"}), ("es", "No tengo una válvula hidráulica, tengo un motor", {"drive": "motor"}), ("de", "Ein Hydraulikventil habe ich nicht, ich habe einen Motor", {"drive": "motor"}),
                                 ("de", "Keya habe ich nicht, nur ein Hydraulikventil", {"drive": "valve"}), ("cs", "Hydraulický ventil nemám, mám motor", {"drive": "motor"}), ("pl", "Zaworu hydraulicznego nie mam, mam silnik", {"drive": "motor"}), ("nl", "Een hydraulische klep heb ik niet, ik heb een motor", {"drive": "motor"}),
                                 ("en", "I don't have a motor or a hydraulic valve", {}), ("en", "I have no motor but a hydraulic valve", {"drive": "valve"}), ("en", "I have a hydraulic valve", {"drive": "valve"}), ("de", "Ich habe ein Hydraulikventil", {"drive": "valve"}), ("en", "There is no problem, I have a hydraulic valve", {"drive": "valve"})):
            self.assertEqual(self.all[lang].told(text), want, (lang, text))

    def test_volts_are_no_pin_in_any_way_of_writing_them(self):
        """"Which pin gets the 12 volts?" was told what pin 12 is for: that one takes no more than 3.3."""
        for lang, text in (("de", "Auf welchen Pin kommen die 12 Volt"), ("de", "Welcher Pin hat 5 Volt"), ("en", "which pin for the 12-volt supply"), ("en", "Which pin gets 12 or 24 volts"), ("en", "Which pin takes 12 Volts?"), ("en", "Which pin takes 12V?"),
                           ("ja", "12Vはどのピン"), ("bg", "На кой пин отиват 12 волта"), ("ro", "La ce pin vin 12 volți"), ("vi", "Chân nào nhận 12 vôn"), ("et", "Millisele viigule läheb 12 voldi"), ("pl", "Na który pin idzie 12 woltów"), ("hu", "Melyik lábra megy a 12 vagy 24 volt?")):
            self.assertIsNone(self.all[lang].pin(text), (lang, text))
        for lang, text, n in (("en", "Does pin 18 get 12 volts?", 18), ("en", "Is there 5 V on pin 7?", 7), ("de", "Kommen an Pin 22 12 Volt?", 22), ("hu", "A 18-as lábra 12 volt megy?", 18)):
            self.assertEqual(self.all[lang].pin(text), n, (lang, text))

    def test_twenty_and_something_is_not_twenty(self):
        """"The twenty-second pin" is the battery, the twentieth is an output of 1 ampere; and in many languages the word changes its end."""
        for lang, text, n in (("ru", "Что подключать к двадцать второму контакту", 22), ("ru", "к двадцать первому контакту", 21), ("ru", "к двадцать третьему контакту", 23), ("uk", "до двадцять другого контакту", 22), ("hr", "Što ide na dvadeset drugom pinu", 22),
                              ("sr", "dvadeset i drugi pin", 22), ("lt", "dvidešimt antrame kontakte", 22), ("lv", "divdesmit otrajā kontaktā", 22), ("es", "pin veinte y dos", 22), ("da", "pin to og tyvende", 22), ("bg", "двадесет и втория пин", 22), ("de", "Pin zwei und zwanzig", 22),
                              ("nl", "pin twee en twintig", 22), ("en", "pin twenty-two", 22), ("en", "the twentieth pin", 20), ("en", "What is pin twenty for", 20), ("de", "Was liegt an Pin zwanzig an", 20), ("ru", "двадцатый контакт", 20), ("en", "pin two", 2), ("hu", "a huszadik láb", 20)):
            self.assertEqual(self.all[lang].pin(text), n, (lang, text))

    def test_the_small_computer_has_pins_of_its_own(self):
        """Pin 23 of the Teensy is not one of the plug: "Teensy pin 23" was told what pin 3 is for."""
        for lang, text in (("en", "What is Teensy pin 23"), ("en", "Where is Teensy pin 18"), ("de", "Was ist Teensy-Pin 23"), ("hu", "Mire való a Teensy 23-as lába"), ("fr", "À quoi sert la broche 23 du Teensy"), ("es", "Para qué es el pin 23 del Teensy")):
            self.assertIsNone(self.all[lang].pin(text), (lang, text))
        for lang, text in (("en", "What is on pin 18 of my Teensy 4.1 box?"), ("hu", "Mi van a 18-as lábon a Teensy 4.1-es dobozomban?"), ("de", "Teensy 4.1, Pin 18")):
            self.assertEqual(self.all[lang].pin(text), 18, (lang, text))

    def test_the_last_figure_of_a_version_is_not_the_version(self):
        """"The 2.4 board" was taken for board 4, and pin 18 for its power: on that board it is CAN."""
        for lang, f in self.all.items():
            for word in f.texts["words"]["board"]:
                for n, want in (("2.4", "v2"), ("2.5", "v2"), ("4.1", "v4"), ("4.5", "v4"), ("1.4", "else"), ("3.2", "else")):
                    for text in (f"{n} {word}", f"{n}-es {word}", f"{word} {n}", f"{n}-{word}"):
                        self.assertEqual({b for b, *_ in f._board(fit.fold(text))[0]}, {want}, (lang, text))
        for text, want in (("2.4-es a panelem", {"v2"}), ("a 18-as láb a 2.4-es panelen", {"v2"}), ("3.3 volt a panelen", set())):
            self.assertEqual({b for b, *_ in self.all["hu"]._board(fit.fold(text))[0]}, want, text)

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
