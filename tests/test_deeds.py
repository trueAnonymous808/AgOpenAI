"""What the driver wants done: python -m unittest tests.test_deeds"""
import pathlib
import re
import sys
import tempfile
import time
import unittest

TOP = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(TOP / "service"))
from aoa import deeds, helper, search, texts  # noqa: E402

KNOW = TOP / "knowledge"
LANGS = sorted(p.stem for p in (KNOW / "lang").glob("*.json"))
ORDERS = {lang: texts.read(KNOW / "deeds" / f"{lang}.json") for lang in LANGS if (KNOW / "deeds" / f"{lang}.json").exists()}
DEEDS = {lang: deeds.Deeds(know, lang) for lang, know in ORDERS.items()}
# Asked by a farmer in knowledge/lang, and an order for that very thing: whoever says it so wants it done. Read one by one, for each language.
OF = {"steer-off": {"steer-off"}, "u-turn": {"turns-on"}, "choose-line": {"line-next", "line-before"}, "nudge": {"line-left", "line-right", "line-here"}, "flag": {"flag"}, "night": {"night", "day"},
      "turn-by-hand": {"turn-left", "turn-right"}, "contour": {"contour-on"}, "headland": {"headland-on"}, "one-section": {"sections-off"}, "steer": {"steer-on"}, "sections": {"sections-on"}, "brightness": {"night", "day"}, "simulator": {"sim-on", "sim-off"}}
SIM = {"sim": True}         # the simulator is on, and the page can say what to it


class Ways(unittest.TestCase):
    def test_every_language_has_them(self):
        self.assertEqual(sorted(ORDERS), LANGS)
        shape = lambda know: (list(know), {i: list(d) for i, d in know["deeds"].items()}, list(know["tiles"]), list(know["text"]))
        for lang, know in ORDERS.items():
            self.assertEqual(shape(know), shape(ORDERS["en"]), lang)
            self.assertEqual(tuple(know["deeds"]), deeds.ALL, lang)
            for deed, d in know["deeds"].items():
                self.assertGreaterEqual(sum(len(deeds.ways(s)) for s in d["say"]), 3, (lang, deed))
                holes = lambda text: sorted(re.findall(r"\{\w+\}", text))
                self.assertEqual([holes(d[n]) for n in d if n != "say"], [holes(ORDERS["en"]["deeds"][deed][n]) for n in d if n != "say"], (lang, deed))
                self.assertTrue(all(d[n].strip() == d[n] and d[n] for n in d if n != "say"), (lang, deed))
            self.assertTrue(all(x.strip() == x and x for part in ("tiles", "text") for x in know[part].values()), lang)

    def test_each_way_is_sure_and_stands_for_one_thing(self):
        for lang, know in ORDERS.items():
            for deed, d in know["deeds"].items():
                for way in (w for s in d["say"] for w in deeds.ways(s)):
                    got = DEEDS[lang].heard(way.replace("{n}", "5 " + know["cm"][0]), **SIM)
                    twin = deed in deeds.MOVES and any(w.startswith(deeds.TWIN) for w in search.words(way))         # "start" is what is heard for "stop"
                    self.assertEqual(got, {"id": deed, "cm": 5.0 if "{n}" in way else None, "sure": not twin}, (lang, way))

    def test_no_way_twice(self):
        """One sentence for two things: the second would never be done."""
        for lang, know in ORDERS.items():
            kept = {}
            for deed, d in know["deeds"].items():
                for way in (w for s in d["say"] for w in deeds.ways(s)):
                    key = "".join(DEEDS[lang]._kept(search.words(way.replace("{n}", " 0n "))))
                    self.assertTrue(key, (lang, way))
                    self.assertEqual(kept.setdefault(key, deed), deed, (lang, way))

    def test_what_is_named_as_an_example_works(self):
        for lang, know in ORDERS.items():
            self.assertEqual(DEEDS[lang].heard(know["text"]["try-a"]), {"id": "steer-on", "cm": None, "sure": True}, lang)
            self.assertEqual(DEEDS[lang].heard(know["text"]["try-b"]), {"id": "line-right", "cm": 5, "sure": True}, lang)

    def test_yes_and_no(self):
        for lang, know in ORDERS.items():
            for name, yes in (("yes", True), ("no", False)):
                for word in know[name]:
                    self.assertIs(DEEDS[lang].answer(word), yes, (lang, word))
                    self.assertIs(DEEDS[lang].answer(word + "."), yes, (lang, word))
            for deed in know["deeds"].values():
                self.assertIsNone(DEEDS[lang].answer(deed["ask"]), (lang, deed["ask"]))
        # As the recogniser writes them: "стоп" and "ок" came back in Latin letters. A Pole's "no" is "well, yes", and much too near to "nie".
        for lang, said, yes in (("uk", "Stop!", False), ("uk", "Ok.", True), ("hu", "Állj!", False), ("hu", "Nem, köszönöm.", False), ("de", "Stop!", False), ("pl", "No.", None), ("pl", "No tak.", True)):
            self.assertIs(DEEDS[lang].answer(said), yes, (lang, said))
        for lang, said, like in (("en", "Do it.", True), ("en", "Yes.", False), ("en", "Don't.", False), ("hu", "Csináld!", True), ("hu", "Igen.", False), ("hu", "Mehet.", False), ("de", "Ja.", False)):
            self.assertIs(DEEDS[lang].nearly_no(said), like, (lang, said))


class Heard(unittest.TestCase):
    def questions(self, langs):
        for lang in langs:
            d = DEEDS[lang]
            for ask in [ask for e in texts.read(KNOW / "lang" / f"{lang}.json").values() for ask in e["ask"]]:          # the same in the simulator, where a word can also start and stop its tractor
                self.assertTrue(((got := d.heard(ask, **SIM)) or {}).get("id") in (None, "sim-go", "sim-stop") or got == d.heard(ask, sim=False), (lang, ask, got))
                self.assertFalse(got and got["id"] in ("sim-go", "sim-stop") and got["sure"], (lang, ask, got))
            for entry, e in texts.read(KNOW / "lang" / f"{lang}.json").items():
                for ask in e["ask"]:
                    if (got := d.heard(ask)) and got["sure"]:
                        self.assertIn(got["id"], OF.get(entry, ()), (lang, entry, ask))
                    if ask.rstrip().endswith(("?", "？", "؟")) and got:
                        self.assertIn(got["id"], deeds.OFF, (lang, ask))

    # Every question of a farmer, in every language: none starts anything but what it asks for. In four parts, to be run side by side.
    def test_questions_stay_questions_1(self): self.questions(list(DEEDS)[::4])
    def test_questions_stay_questions_2(self): self.questions(list(DEEDS)[1::4])
    def test_questions_stay_questions_3(self): self.questions(list(DEEDS)[2::4])
    def test_questions_stay_questions_4(self): self.questions(list(DEEDS)[3::4])

    def test_on_is_never_taken_for_off(self):
        """One sign wrong anywhere in a sentence: it may be asked back or not known, but never the opposite, nor something else that moves."""
        for lang in {"hu", "en", "de", "pl", "uk"} & set(ORDERS):
            for deed, d in ORDERS[lang]["deeds"].items():
                for way in [w for s in d["say"] for w in deeds.ways(s)][::25]:
                    text = way.replace("{n}", "5 cm")
                    for i in range(0, len(text), 2):
                        got = DEEDS[lang].heard(text[:i] + "x" + text[i + 1:], **SIM)
                        if got and got["sure"] and got["id"] != deed:
                            self.fail((lang, text[:i] + "x" + text[i + 1:], got))

    def test_the_simulator(self):
        """Its tractor starts and stops at a word only where it is there: on a real tractor nobody may think that "stop" stops it."""
        for lang, text, deed in (("hu", "Kapcsold ki a szimulátort.", "sim-off"), ("hu", "Kapcsold be a szimulátort!", "sim-on"), ("hu", "Szimulátor ki", "sim-off"), ("hu", "Indulj el", "sim-go"), ("hu", "Állj meg!", "sim-stop"),
                                 ("en", "Switch the simulator off.", "sim-off"), ("en", "Turn on the simulator", "sim-on"), ("en", "Drive off", "sim-go"), ("en", "Stop!", "sim-stop"), ("en", "Stop the tractor.", "sim-stop")):
            d = DEEDS[lang]
            self.assertEqual(d.heard(text, sim=True), {"id": deed, "cm": None, "sure": True}, text)
            self.assertEqual(d.heard(text, sim=False), {"id": deed, "cm": None, "sure": True} if deed in ("sim-on", "sim-off") else None, text)
            self.assertNotIn((d.heard(text) or {}).get("id"), ("sim-on", "sim-off", "sim-go", "sim-stop"), text)          # a page that does not know the simulator can not do it
        for lang, text, deed in (("hu", "Kapcsold ki a szimulátor.", "sim-off"), ("hu", "Kapcsold ki a szimulát", "sim-off")):          # as the recogniser wrote it down in noise
            self.assertEqual((DEEDS[lang].heard(text, sim=True) or {}).get("id"), deed, text)
        self.assertEqual(DEEDS["hu"].heard("Kapcsold ki a kormányzást", sim=True)["id"], "steer-off")

    def test_not(self):
        for lang, text in (("hu", "Nem kapcsol be a kormányzás"), ("hu", "Nem kormányoz"), ("hu", "Kikapcsol a kormányzás"), ("hu", "Kikapcsolt a kormányzás"), ("en", "The steering switches off"), ("en", "The steering goes off"), ("de", "Die Lenkung schaltet aus"), ("hu", "Nem kormányoz a traktor"), ("en", "It does not steer"), ("en", "Does not steer"), ("de", "Lenkt nicht"), ("hu", "Hogyan kapcsolom be a kormányzást?"), ("hu", "Nem fordulj balra"), ("hu", "Miért nem kormányoz?"), ("hu", "kormányzás"), ("en", "Do not switch the steering on"),
                           ("en", "How do I switch the steering on?"), ("en", "The steering is not on"), ("en", "Why does the steering turn left"), ("de", "Die Lenkung nicht einschalten"), ("de", "Schalte die Lenkung nicht ein"),
                           ("pl", "Nie włączaj prowadzenia"), ("uk", "Не вмикай кермування"), ("en", ""), ("en", " . "), ("en", "a" * 5000)):
            if lang in DEEDS:
                got = DEEDS[lang].heard(text)
                self.assertFalse(got and got["sure"], (lang, text, got))

    def test_how_far(self):
        for lang, text, deed, cm in (("hu", "Öt centit jobbra.", "line-right", 5), ("hu", "2,5 centivel balra", "line-left", 2.5), ("hu", "Told a vonalat húsz centivel jobbra!", "line-right", 20), ("hu", "Told a vonalat jobbra", "line-right", None),
                                     ("en", "Ten centimetres to the left", "line-left", 10), ("en", "2 inches to the right", "line-right", 5.08), ("en", "Move the line 7.5 cm left", "line-left", 7.5)):
            self.assertEqual(DEEDS[lang].heard(text), {"id": deed, "cm": cm, "sure": True}, text)
        self.assertEqual(DEEDS["en"].heard("two to the left", inches=True)["cm"], 5.08)
        self.assertEqual(DEEDS["en"].heard("two centimetres to the left", inches=True)["cm"], 2)
        for text in ("Five metres to the right", "500 cm to the right", "0 cm to the left", "5 cm 6 cm to the left", "5 to 6 cm to the left"):
            self.assertIsNone(DEEDS["en"].heard(text), text)

    def test_a_small_mistake_is_asked_back(self):
        self.assertEqual(DEEDS["hu"].heard("Kapcsol be a kormányzást"), {"id": "steer-on", "cm": None, "sure": False})
        self.assertEqual(DEEDS["hu"].heard("Kapcsol ki a kormányzást"), {"id": "steer-off", "cm": None, "sure": True})      # off: nearly is enough

    def test_a_word_that_was_hardly_heard(self):
        """It is asked back when another word that sounds nearly the same would make another thing of it, and only then. A number always is such a word."""
        for lang, text, doubt, sure in (("hu", "Kapcsold be a kontúrt.", ["be"], False), ("hu", "Kapcsold be a kontúrt.", ["kapcsold", "a", "kontúrt"], True), ("hu", "Kapcsold be a kontúrt.", [], True),
                                        ("hu", "Rakd a nyomot jobb felé hét centit.", ["hét"], False), ("hu", "Rakd a nyomot jobb felé 7 centit.", ["7"], False), ("hu", "Rakd a nyomot jobb felé hét centit.", ["nyomot"], True),
                                        ("en", "Switch the contour on.", ["on"], False), ("en", "Switch the contour on.", ["switch"], True), ("de", "Schalte die Lenkung ein.", ["schalte"], True)):
            got = DEEDS[lang].heard(text, doubt=doubt)
            self.assertEqual(got and got["sure"], sure, (text, doubt, got))
        # Letting go of the steering never takes a second try.
        self.assertTrue(DEEDS["hu"].heard("Kapcsold ki a kormányzást!", doubt=["ki"])["sure"])

    def test_start_is_asked_back(self):
        """A driver said "stop steering", and it was written down as "Start steering."."""
        for lang, text, deed, sure in (("en", "Start steering.", "steer-on", False), ("de", "Starte Lenkung", "steer-on", False), ("en", "Start auto turn", "turns-on", False),
                                       ("en", "Stop steering.", "steer-off", True), ("en", "Switch the steering on.", "steer-on", True)):
            got = DEEDS[lang].heard(text)
            self.assertEqual((got or {}).get("id"), deed, text)
            self.assertIs(got["sure"], sure, text)

    def test_heard_badly(self):
        """As a recogniser wrote it down: words run together, come apart, or sound alike. What starts the steering, a turn or the spraying is always asked back."""
        for lang, text, deed, cm, sure in (("hu", "Tűzle jelet.", "flag", None, False), ("hu", "Kapcsold kifordulóságot.", "headland-off", None, False), ("hu", "Csináj fordulót balra.", "turn-left", None, False), ("hu", "Következő abé vonal.", "line-next", None, True),
                                           ("hu", "Kapcsolja beutomat a kormányzást.", "steer-on", None, False), ("en", "Move line right10 cm.", "line-right", 10, True), ("en", "bring a beadline here.", "line-here", None, False),
                                           ("en", "Shift the line to the rigth", "line-right", None, False), ("de", "Schiebe CM rechts.", "line-right", None, False), ("pl", "Ślad dziesięć calem w prawo", "line-right", 25.4, False)):
            self.assertEqual(DEEDS[lang].heard(text), {"id": deed, "cm": cm, "sure": sure}, text)
        for lang, text in (("hu", "Nem kormányoz a traktor"), ("hu", "Ne kapcsold be a kormányzást"), ("hu", "Kikapcsolta a kormányzást"), ("en", "Do not switch the steering on"), ("de", "Schalte die Lenkung nicht ein")):
            self.assertIsNone(DEEDS[lang].heard(text), text)

    def test_it_is_quick(self):
        for lang, d in DEEDS.items():
            began = time.perf_counter()
            for text in ("Kapcsold bee a kormányzássat most", "x" * 290, "one two three four five six seven eight nine ten"):
                d.heard(text)
            self.assertLess(time.perf_counter() - began, 0.3, lang)


class Asked(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.none = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.none.cleanup)
        (pathlib.Path(cls.none.name) / "i18n.js").write_text("const STRINGS = {\nen: {\n},\n};\n")
        (pathlib.Path(cls.none.name) / "en.json").write_text("{}")
        cls.helper = helper.Helper(str(KNOW), cls.none.name, cls.none.name)

    def ask(self, text, lang="en", **more):
        return self.helper.ask({"do": "find", "text": text, "lang": lang, "state": {}, "act": True} | more)

    def test_a_deed(self):
        self.assertEqual(self.ask("Switch the steering on"), {"deed": {"id": "steer-on", "cm": None, "sure": True}})
        self.assertEqual(self.ask("two to the left", state={"inches": True})["deed"]["cm"], 5.08)

    def test_the_simulator_is_offered_where_the_page_knows_it(self):
        off = {"id": "sim-off", "cm": None, "sure": True}
        self.assertEqual(self.ask("Switch the simulator off", state={"sim": True, "simSpeed": 0})["deed"], off)
        self.assertEqual(self.ask("Stop", state={"sim": True, "simSpeed": 8.5})["deed"]["id"], "sim-stop")
        self.assertNotIn("deed", self.ask("Stop", state={"sim": False, "simSpeed": 0}))
        for state in ({"sim": True}, {"sim": True, "simSpeed": "8"}, {}):
            self.assertNotIn("deed", self.ask("Switch the simulator off", state=state), state)

    def test_a_page_that_can_do_nothing_gets_an_answer_as_before(self):
        for more in ({"act": False}, {"act": "yes"}, {"act": None}):
            self.assertNotIn("deed", self.ask("Switch the steering on", **more))
        self.assertNotIn("deeds", self.helper.ask({"do": "open", "lang": "en"}))

    def test_a_question(self):
        self.assertNotIn("deed", self.ask("How do I switch the steering on?"))
        self.assertIn("deed", self.ask("Switch the steering on", sure=[["no-steer", 0.99]]))        # the words count, not what the network makes of them

    def test_shall_i(self):
        asked = {"id": "line-left", "cm": 5}
        self.assertEqual(self.ask("Yes, please.", asked=asked), {"deed": {"id": "line-left", "cm": 5, "sure": True}})
        self.assertEqual(self.ask("No.", asked=asked), {"no": True})
        self.assertEqual(self.ask("Switch the steering off", asked=asked)["deed"]["id"], "steer-off")            # something else instead
        self.assertNotIn("deed", self.ask("Yes"))                       # nothing was asked
        for wrong in ({"id": "field-close"}, {"id": None}, "steer-on", {}, {"id": ["steer-on"]}):
            self.assertNotIn("deed", self.ask("Yes", asked=wrong), wrong)
        self.assertIsNone(self.ask("Yes", asked={"id": "line-left", "cm": 5000})["deed"]["cm"])

    def test_the_words_for_the_page(self):
        for lang in ORDERS:
            got = self.helper.ask({"do": "open", "lang": lang, "act": True})["deeds"]
            self.assertEqual(set(got), set(deeds.ALL) | {"tiles", "text"}, lang)
            self.assertNotIn("say", got["steer-on"])


if __name__ == "__main__":
    unittest.main()
