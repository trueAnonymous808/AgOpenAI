"""What is done and what is left of the field: the program's own numbers, in its own words."""
import json
import pathlib
import sys
import unittest

TOP = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TOP / "service"))
from aoa import aloud, area, helper, rules, serve

OS_UI = TOP.parent / "AgOpenOS/rootfs/usr/share/aow/ui"
APP_UI = TOP.parent / "AgOpenWeb/Shared/AgOpenWeb.RemoteServer/wwwroot/i18n"
FIELD = {"total": 200000, "worked": 155000, "covered": 154900, "rate": 4.5}
plain = lambda s: s.replace("\u2066", "").replace("\u2069", "")


def told(field, app={}, **more):
    got = area.tell(rules.clean({"field": field, **more}), app)
    return got and [plain(got["lead"][0][0]), *(plain(t) for _, t in got["list"])]


class Area(unittest.TestCase):
    def test_done_left_and_how_long(self):
        self.assertEqual(told(FIELD), ["Worked: 15.50 ha (78 %)", "Remaining: 4.50 ha (22 %)", "Time left: 1 h"])
        self.assertEqual(told(FIELD | {"rate": 2.7})[2], "Time left: 1 h 40 min")
        self.assertEqual(told(FIELD | {"rate": 9})[2], "Time left: 30 min")

    def test_in_acres(self):
        self.assertEqual(told(FIELD, inches=True)[:2], ["Worked: 38.30 ac (78 %)", "Remaining: 11.12 ac (22 %)"])

    def test_what_was_driven_twice_is_not_done_twice(self):
        """The program counts every pass, so with much overlap it says that nothing is left while there is: then what is really left is told, too."""
        self.assertEqual(told(FIELD | {"worked": 200000, "covered": 180000}), ["Worked: 20.00 ha (100 %)", "Remaining: 0.00 ha (0 %)", "Actual remaining: 2.00 ha (10 %)"])
        self.assertEqual(told(FIELD | {"worked": 230000, "covered": 200000})[:2], ["Worked: 23.00 ha", "Remaining: 0.00 ha (0 %)"])
        self.assertEqual(len(told(FIELD | {"worked": 230000, "covered": 200000})), 2)

    def test_standing_it_says_no_time(self):
        for rate in (0, None, -3, 0.0001, "4"):
            self.assertEqual(len(told(FIELD | {"rate": rate})), 2, rate)

    def test_no_boundary_and_no_field(self):
        self.assertEqual(told({"total": 0, "worked": 5000, "covered": 5000, "rate": 4}), ["Worked: 0.50 ha", "The field has no boundary"])
        self.assertEqual(told(False), ["No field open"])

    def test_what_is_not_known_is_not_told(self):
        for field in (None, True, 5, "x", [], {}, {"worked": None}, {"worked": "5"}, {"worked": -1}, {"worked": float("nan")}, {"worked": float("inf")}, {"worked": True}, {"worked": 1e15}):
            self.assertIsNone(told(field), field)
        self.assertEqual(told({"worked": 10000}), ["Worked: 1.00 ha"])          # a page that says nothing of the boundary


@unittest.skipUnless(APP_UI.is_dir(), "without AgOpenWeb beside it")
class Asked(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.h = helper.Helper(str(TOP / "knowledge"), str(OS_UI), str(APP_UI))

    def ask(self, **req):
        return serve.answer(self.h, json.dumps(req).encode())

    def test_in_every_language(self):
        """In the words that stand on the program's own card, and nothing else beside them."""
        for f in sorted(APP_UI.glob("*.json")):
            lang, app = f.stem, json.loads(f.read_text(encoding="utf-8"))
            a = self.ask(do="answer", id="area-done", lang=lang, state={"app": True, "field": FIELD})["answer"]
            self.assertEqual((a["code"], a["parts"], len(a["list"])), ("area-done", [], 2), lang)
            self.assertIn("15.50 ha", a["lead"][0][0], lang)
            if "Remaining" in app:
                self.assertTrue(a["list"][0][1].startswith(app["Remaining"] + ": ") and a["list"][1][1].startswith(app["Time left"] + ": "), (lang, a))

    def test_without_the_numbers_it_says_where_they_stand(self):
        was = self.ask(do="answer", id="area-done", lang="hu", state={"app": True})["answer"]
        self.assertTrue(was["parts"]); self.assertNotIn("lead", was)
        none = self.ask(do="answer", id="area-done", lang="hu", state={"app": True, "field": False})["answer"]
        self.assertEqual((none["lead"][0][0], none["parts"]), ("Nincs nyitott tábla", was["parts"]))

    def test_when_will_i_be_done(self):
        """A sum to fill in, until the field is being worked: then it is the time that is left there. With numbers in the question it stays the sum."""
        sure, worked = [["sum-time", 0.42], ["area-done", 0.3], ["food-leftovers", 0.1]], {"app": True, "field": FIELD}
        ask = lambda text, state: self.ask(do="find", text=text, lang="hu", state=state, sure=sure)
        a = ask("Mikor leszek kész ezzel a táblával?", worked)
        self.assertEqual((a["answer"]["id"], [q["id"] for q in a["hits"]]), ("area-done", ["sum-time", "food-leftovers"]))
        for text, state in (("Mikor leszek kész?", {"app": True}), ("Mikor leszek kész?", {"app": True, "field": FIELD | {"rate": 0}}), ("Mikor leszek kész?", {"app": True, "field": False}), ("Meddig tart 20 hektár 6 méterrel?", worked)):
            self.assertEqual([q["id"] for q in ask(text, state)["hits"]][:2], ["sum-time", "area-done"], text)

    def test_read_aloud(self):
        """The voice says the units in words, and a bracket at the end of a line leaves no comma there."""
        units = self.h._read("sums", "hu", english=False).get("units")
        said = aloud.sentences("Megművelt: \u206615,5 ha (78 %)\u2069\nHátralévő: \u20664,5 ha (22 %)\u2069", self.h.spelling.get("hu"), aloud.PIECE, units)
        self.assertEqual(" ".join(said), "Megművelt: 15,5 hektár, 78 százalék. Hátralévő: 4,5 hektár, 22 százalék.")


if __name__ == "__main__":
    unittest.main()
