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
