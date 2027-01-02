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
      "turn-by-hand": {"turn-left", "turn-right"}, "contour": {"contour-on"}, "headland": {"headland-on"}, "one-section": {"sections-off", "section-on", "section-off"}, "skip-rows": {"skip", "skip-off"}, "auto-track": {"pick-on", "pick-off"}, "tramlines": {"tram-on", "tram-off"}, "steer": {"steer-on"}, "sections": {"sections-on"}, "brightness": {"night", "day"}, "map-3d": {"deep", "flat"}, "zoom": {"zoom-in", "zoom-out"}, "simulator": {"sim-on", "sim-off"}}
SIM = {"sim": True, "view": True}         # the simulator is on, and the page can say what to it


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
                    got = DEEDS[lang].heard(way.replace("{n}", "5 " + know["cm"][0] if deed not in deeds.COUNTED else "5." if deed != "skip" and (lang in deeds.ONE_FORM or lang in deeds.DENSE) else "5"), **SIM)          # "5 szakaszt" may be five of them, "5. szakaszt" is one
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


    def test_switch_on_is_a_yes_only_to_that(self):
        for lang, text in (("ru", "включай"), ("uk", "вмикай"), ("bg", "включвай"), ("lv", "ieslēdz"), ("lt", "įjunk")):
            self.assertEqual([DEEDS[lang].answer(text, a) for a in ("steer-on", "sections-on", "steer-off", "turn-left")], [True, True, False, None], lang)
        self.assertIsNone(DEEDS["en"].answer("right", "turn-left"))

    def test_on_that_may_have_been_off(self):
        """A short "switch it on" is a yes that starts something: of which word it was not sure, that is asked once more when "off" sounds nearly the same."""
        for lang, text, doubt, asked, want in (("hu", "Kapcsold be.", ["be"], "steer-on", True), ("hu", "Kapcsold be.", [], "steer-on", False), ("hu", "Kapcsold be.", ["kapcsold"], "steer-on", False), ("hu", "Kapcsold be.", ["be"], "steer-off", False), ("hu", "Igen.", ["igen"], "steer-on", False),
                                               ("de", "Einschalten.", ["Einschalten"], "steer-on", False), ("en", "Switch it on.", ["on"], "sections-on", True), ("fr", "Active.", ["Active"], "steer-on", True), ("en", "Switch it on.", ["it"], "sections-on", False), ("hu", "Kapcsold be.", ["be"], None, False)):
            self.assertIs(DEEDS[lang].nearly_off(text, asked, doubt), want, (lang, text, doubt, asked))

    def test_stop_lets_go(self):
        """ "Shall I switch the steering off?" - "Stop!" It was taken for a "no", and the steering stayed on."""
        for row in ("bg стоп|cs stop|da stop|de Stopp!|en Stop!|es ¡Para!|et stopp|fi seis|fr Stop !|hr stop|hu Állj!|it Stop!|lt stop|lv stop|nl Stop!|no stopp|pl stop|pt Pára!|pt-BR Para!|ro stop|ru стоп|sk stop|sl stop|sr stop|sv stopp|uk стоп|tr dur|ja 止めて|zh-Hans 停|"
                    "vi dừng lại|en No, stop it!|hu Nem, állj!|en Stop it.|en Yes, stop.|hu Igen, állj!|de Ja, stopp.").split("|"):
            lang, text = row.split(" ", 1)
            self.assertEqual([DEEDS[lang].answer(text, a) for a in ("steer-off", "sections-off")], [True, True], row)
            self.assertIsNot(DEEDS[lang].answer(text, "steer-on"), True, row)
        self.assertIs(DEEDS["en"].answer("No! Stop steering!", "steer-off"), True)
        for lang, text in (("en", "No."), ("en", "Don't."), ("en", "Don't stop."), ("en", "Leave it."), ("hu", "Ne!"), ("hu", "Nem."), ("de", "Nicht ausschalten"), ("es", "No."), ("pt", "Não.")):
            self.assertIsNot(DEEDS[lang].answer(text, "steer-off"), True, text)

    def test_dont_switch_it_off_is_no_yes(self):
        """"Shall I switch the steering off?" - "Please don't switch it off." It was cut into "don't" and "switch it off", and off it went, in 21 languages."""
        for row in ("en Please don't switch it off|en No, don't turn it off|en Don't switch it off.|de Bitte nicht ausschalten.|de Nein, nicht ausschalten.|de Nein nicht ausschalten|nl Alsjeblieft niet uitzetten|nl Nee, niet uitschakelen|no Nei, ikke slå av|da Nej, ikke slukke|"
                    "sv Nej, stäng inte av|ru Нет, не выключай|ru Пожалуйста, не выключай|uk Ні не вимикай|uk Ні, не вимикай|hu Most ne kapcsold ki|hu Nem, ne kapcsold ki!|hu Kérlek, ne kapcsold ki|cs Ne, nevypínej|cs Nevypínej to|sk Nie, nevypínaj|lv Nē, neizslēdz|lt Ne, neišjunk|tr Hayır, kapatma|tr Lütfen kapatma").split("|"):
            lang, text = row.split(" ", 1)
            for asked in ("steer-off", "sections-off", "section-off", "turns-off"):
                self.assertIs(DEEDS[lang].answer(text, asked, 3), False, (row, asked))
        # Where "no" and "not" are one word nobody knows whether it was "no, switch it off": that is asked once more, and is no yes.
        for row in "es Por favor no apagar|es No, no lo apagues|pt Por favor não desliga|pt-BR Não, não desliga|it No, non spegnere|fr Non, ne coupe pas|sl Prosim ne izklopi|sl Ne, ne izklopi|gu ના, બંધ ન કરો|ur نہیں، بند مت کرو|pl Proszę nie wyłączaj|bg Не, не изключвай|ro Nu, nu opri|hr Ne, nemoj isključiti".split("|"):
            lang, text = row.split(" ", 1)
            for asked in ("steer-off", "sections-off", "turns-off"):
                self.assertIsNot(DEEDS[lang].answer(text, asked), True, (row, asked))
        self.assertEqual([DEEDS["en"].answer("Don't switch it on", a) for a in ("steer-on", "steer-off")], [False, None])
        self.assertEqual([DEEDS["de"].answer(t, "steer-off") for t in ("Nein, mach aus!", "Ja, ausschalten")], [True, True])

    def test_an_urgent_order(self):
        """"Steering off! Steering off!" and "switch the steering off immediately" were no order at all: who says it so needs it most."""
        for row in ("en Steering off right now|en Switch the steering off immediately|en Steering off! Steering off!|en steering off steering off|en Autosteer disengage|en Disengage|en Let go!|de Lenkung sofort aus|de Lenkung aus! Lenkung aus!|de Lass los|hu Kormányzás ki, kormányzás ki!|hu Azonnal kapcsold ki a kormányzást!|"
                    "hu Kapcsold ki azonnal a kormányzást|pl Natychmiast wyłącz autopilota|pl Wyłącz autopilota! Wyłącz autopilota!|pl Rozłącz autopilota|uk Негайно вимкни кермування|ro Oprește pilotul automat! Oprește pilotul automat!|tr Otopilotu kapat! Otopilotu kapat!|nl Zet de automatische piloot uit").split("|"):
            lang, text = row.split(" ", 1)
            self.assertEqual(DEEDS[lang].heard(text), {"id": "steer-off", "cm": None, "sure": True}, row)
        for lang, know in ORDERS.items():
            first = deeds.ways(know["deeds"]["steer-off"]["say"][0])[0]
            for text in (f"{first}! {first}!", f"{first}, {know['short']['also'][0]}!", f"{know['short']['also'][0]} {first}"):
                self.assertEqual(DEEDS[lang].heard(text), {"id": "steer-off", "cm": None, "sure": True}, (lang, text))
        # What starts something, or may be meant twice, is asked back.
        self.assertEqual(DEEDS["en"].heard("Steering on! Steering on!"), {"id": "steer-on", "cm": None, "sure": False})
        self.assertEqual(DEEDS["en"].heard("5 cm left, 5 cm left"), {"id": "line-left", "cm": 5, "sure": False})
        self.assertEqual(DEEDS["en"].heard("Turn right now"), {"id": "turn-right", "cm": None, "sure": True})

    def test_a_length_in_words(self):
        for lang, text, id_, cm in (("ro", "Cinci centimetri la stânga", "line-left", 5), ("tr", "beş santim sola", "line-left", 5), ("es", "cinco centímetros a la izquierda", "line-left", 5), ("ru", "двадцать сантиметров влево", "line-left", 20), ("nl", "tien centimeter naar links", "line-left", 10),
                                    ("en", "two and a half centimetres left", "line-left", 2.5), ("hu", "két és fél centivel balra", "line-left", 2.5), ("de", "zweieinhalb Zentimeter nach links", "line-left", 2.5)):
            got = DEEDS[lang].heard(text)
            self.assertEqual(got, {"id": id_, "cm": cm, "sure": True}, (lang, text))
        self.assertIsNone(DEEDS["ru"].heard("двадцать пять сантиметров влево"))            # twenty-five: not five

    def test_leave_it_is_no_yes(self):
        """"Shall I switch the steering off?" - "No, leave it." It was switched off: what was left of it sounded like one of the ways to say so."""
        off = ("hu Kormányozz tovább!|hu Nem, kormányozz tovább!|hu Nem, hagyd azt|hu Tovább!|hu Majd!|en Do steer!|en Let me see|en No, let me see|en No, leave it on.|en Keep steering|pl Nie, zostaw go|pl Zostaw|ru Нет, оставь его|ru Брось!|ru Дальше!|ru Не выключай|uk Ні, залиш його|uk Далі!|bg Не, остави го|hr Ne, pusti ga|sr Ne, pusti ga|lt Ne, palik jį|lt Toliau!|"
               "lv Nē, liec mierā|lv Tālāk!|et Ei, jäta see|es No, deja|de Nein, lassen|de Nicht ausschalten|tr Hayır, bırak|ur نہیں، چھوڑ دو|gu છોડી દો|no La meg se|vi Đừng!|vi Không, đừng!|vi Để đó|cs Nevypínej|ja いいえ|ja やめて|ja いいえ、やめて|zh-Hans 别关").split("|")
        for row in off:
            lang, text = row.split(" ", 1)
            for asked in ("steer-off", "sections-off", "turns-off", "sim-stop"):
                self.assertIsNot(DEEDS[lang].answer(text, asked), True, (row, asked))
        for lang, text, asked in (("hu", "Fordulj meg automatikusan!", "turns-off"), ("en", "Do turn automatically", "turns-off"), ("vi", "Để đó", "sections-on"), ("en", "Let me see", "sim-go"), ("en", "Yes, later", "steer-on"), ("en", "No, switch it on", "steer-on")):
            self.assertIsNot(DEEDS[lang].answer(text, asked), True, (lang, text))
        for lang, text in (("en", "No, leave it."), ("hu", "Nem, hagyd azt"), ("pl", "Nie, zostaw go"), ("ru", "Нет, оставь его"), ("vi", "Không, đừng!"), ("vi", "Đừng!"), ("hu", "Nem, kormányozz tovább!"), ("de", "Nein, weiter so!")):
            self.assertIs(DEEDS[lang].answer(text, "steer-off"), False, (lang, text))
        for lang, text in (("en", "Please do."), ("en", "Do that"), ("vi", "Đúng"), ("vi", "Đúng rồi")):           # a plain yes, and no no
            self.assertIs(DEEDS[lang].answer(text, "steer-on"), True, (lang, text))
        for lang in LANGS:                   # an order with its "not" left out is no answer
            for deed in ("steer-off", "sections-off", "turns-off"):
                for way in [w for d, w in DEEDS[lang].ways.values() if d == deed][::7]:
                    if (nots := set(DEEDS[lang].nots) & set(way)) and len(rest := [w for w in way if w not in nots]) > 1:
                        self.assertIsNot(DEEDS[lang].answer(" ".join(rest), deed), True, (lang, rest))

    def test_metres_in_other_writings_are_no_centimetres(self):
        for lang, text in (("ru", "5 м влево"), ("uk", "5 м вліво"), ("bg", "5 м наляво"), ("zh-Hans", "向左移5米"), ("zh-Hans", "向左5毫米"), ("ja", "左に5メートル")):
            self.assertIsNone(DEEDS[lang].heard(text), (lang, text))

    def test_every_short_answer(self):
        for lang, know in ORDERS.items():
            for name in ("on", "off", "stop"):
                for text in [w for t in know["short"][name] for w in deeds.ways(t)]:
                    for more in ("", "!", ". " + text):
                        got = [DEEDS[lang].answer(text + more, asked) for asked in ("steer-on", "steer-off", "contour-off", "line-left")]
                        self.assertEqual(got, {"on": [True, False, False, None], "off": [False, True, True, None], "stop": [False, True, False, False]}[name], (lang, name, text + more))
                        self.assertNotIn(DEEDS[lang].answer(text + more), (True,), (lang, text))

    def test_the_same_again_in_short(self):
        """Who is asked whether to switch off says "off", "switch off": the thing itself need not be said again. The opposite is a no."""
        for lang, on, off in (("en", ("On.", "Switch it on."), ("Off", "Switch off.", "Switch it off", "Yes, switch it off.", "Turn off")), ("hu", ("Be.", "Kapcsold be!", "Igen, kapcsold be."), ("Ki!", "Le", "Kapcsold ki!", "Kapcsold le.", "Igen, kapcsold ki.", "Hagyd abba!")),
                              ("de", ("Ein", "Schalt ein", "Ja, einschalten"), ("Aus.", "Schalt aus", "Ausschalten!", "Ja, aus.")), ("fr", ("Active",), ("Coupe", "Arrête")), ("ja", ("オン", "オンにして"), ("オフ", "オフにして", "切って")), ("zh-Hans", ("打开", "开"), ("关掉", "关"))):
            for text in off:
                self.assertEqual([DEEDS[lang].answer(text, "steer-off"), DEEDS[lang].answer(text, "steer-on")], [True, None if text.lower().startswith(("yes", "igen", "ja,")) else False], (lang, text))
            for text in on:
                self.assertEqual([DEEDS[lang].answer(text, "steer-on"), DEEDS[lang].answer(text, "steer-off")], [True, None if text.lower().startswith(("yes", "igen", "ja,")) else False], (lang, text))
        self.assertIsNone(DEEDS["en"].answer("Start", "steer-on"))           # it is what is heard for "stop"
        for lang in LANGS:                   # the whole of it is no short answer that could start something else
            for asked in ("steer-on", "steer-off", "turn-left", "line-here"):
                self.assertIsNone(DEEDS[lang].answer("x y z", asked), lang)


class AsItIs(unittest.TestCase):
    def test_fine_as_it_is_is_no_yes(self):
        """"Shall I switch the steering on?" "Bra så.": it is fine as it is."""
        for lang, text in (("ja", "いいです"), ("sv", "bra så"), ("ru", "да ладно"), ("ro", "bine așa"), ("pl", "tak jest dobrze"), ("pl", "dobrze tak"), ("cs", "dobře tak"), ("sk", "dobre tak"), ("lt", "taip gerai"), ("lt", "ir taip gerai"), ("hr", "tako je dobro"), ("uk", "і так добре"), ("hu", "jó így"), ("de", "passt so")):
            self.assertIsNot(DEEDS[lang].answer(text, "steer-on"), True, (lang, text))
        for lang, text in (("uk", "Так, добре."), ("lt", "Taip, gerai."), ("pl", "Tak, dobrze."), ("sv", "Bra."), ("ja", "はい、いいです"), ("hr", "Dobro.")):
            self.assertIs(DEEDS[lang].answer(text, "steer-on"), True, (lang, text))
            self.assertFalse(DEEDS[lang].nearly_no(text), (lang, text))
        for lang, d in DEEDS.items():
            for text in texts.read(KNOW / f"deeds/{lang}.json")["as-is"]:
                self.assertIs(d.answer(text, "steer-on"), False, (lang, text))

    def test_a_no_with_something_nice_behind_it_is_a_no(self):
        """"Shall I switch the steering off?" - "Nein, passt." "No, va bene." It was switched off: what stood behind the "no" was heard as a yes."""
        rows = ("de nein, passt|de nein passt|nl nee, is goed|nl niet goed|da nej, det er fint|no nei, det er fint|sv nej, det är bra|sv nej, bra|it no, va bene|es no, claro|fr non, d'accord|pt-BR não pode|"
               "pt-BR não, tá bom|pt não, está bem|ro nu se poate|ro nu, e bine|hr ne može|hr ne, dobro|sr ne može|sr ne, dobro|bg не може|bg не, добре|hu nem, jó|hu nem, rendben|hu nem, jó így|pl nie, dobrze|"
               "cs ne, dobře|sk nie, dobre|sl ne, v redu|ru нет, хорошо|ru нет, ладно|uk ні, добре|uk не можна|lt ne, gerai|lv nē, labi|et ei, hästi|fi ei, ok|tr hayır, tamam|vi không được|vi thôi, được rồi|"
               "ur نہیں، ٹھیک ہے|gu ના, ઠીક છે|ta வேண்டாம், சரி|ja いや、いいよ|zh-Hans 不用，没问题|zh-Hans 不，可以|zh-Hans 别动|en no, sure|en no, alright|en no, fine|en no, that's fine|en no, all good")
        for row in rows.split("|"):
            lang, text = row.split(" ", 1)
            for asked in ("steer-off", "sections-off", "turns-off", "sim-stop"):
                self.assertIs(DEEDS[lang].answer(text, asked), False, (row, asked))
        for lang, text, asked in (("en", "no, stop", "steer-off"), ("de", "nein, aus", "steer-off"), ("hu", "nem, állj", "steer-off")):           # and that is what it was asked
            self.assertIs(DEEDS[lang].answer(text, asked), True, (lang, text))

    def test_in_a_moment_is_no_yes(self):
        for lang, text in (("de", "ja, gleich"), ("de", "gleich"), ("ru", "да ну"), ("ru", "да ну его")):
            for asked in ("steer-on", "turn-left", "sections-on"):
                self.assertIsNot(DEEDS[lang].answer(text, asked), True, (lang, text, asked))
        for text in ("schalte gleich dritte Sektion an", "Gleich, mache Wende nach rechts!"):
            self.assertTrue(DEEDS["de"].heard(text)["sure"], text)
        for lang, text, want in (("vi", "máy lái", None), ("ja", "自動操舵に戻して", "steer-on"), ("pl", "utrzymaj prowadzenie", "steer-on"), ("ru", "продолжи руление", "steer-on"), ("es", "mete el autoguiado", "steer-on"), ("zh-Hans", "别动", None)):
            self.assertEqual((DEEDS[lang].heard(text) or {}).get("id"), want, (lang, text))

    def test_other_words_for_letting_go(self):
        """"Koble fra autostyringen" was asked back as switching it on, and "kill the autosteer" got a list of questions."""
        for lang, all_ in {"en": "kill the autosteer|disconnect the autopilot|disengage the steering|cancel the autosteer", "de": "trenne die Lenkung|kuppel die Lenkung aus|Lenkung trennen", "hu": "iktasd ki a kormányzást|szakítsd meg a kormányzást|oldd le a robotkormányt", "no": "koble fra autostyringen|koble ut styringen|avbryt autostyringen",
                           "da": "frakobl autostyringen|kobl fra autostyringen|afbryd styringen", "sv": "koppla från autostyrningen|koppla ur styrningen|koppla bort autopiloten", "fr": "désengage l'autoguidage|débraye l'autoguidage|déconnecte le guidage", "es": "desengancha el piloto automático|corta el autoguiado|suelta el piloto automático", "it": "stacca l'autopilota|sgancia la guida automatica|disinnesta la guida",
                           "pt": "desengata o piloto automático|corta o piloto automático", "pt-BR": "desengata o piloto automático|solta o piloto", "ro": "decuplează pilotul automat|întrerupe ghidarea automată", "nl": "ontkoppel de autopilot|koppel de besturing los", "pl": "rozłącz autopilota|odłącz prowadzenie|przerwij prowadzenie", "cs": "zruš autopilota|odpoj autopilota|přeruš řízení", "sk": "zruš autopilota|odpoj autopilota",
                           "sl": "prekini avtopilota|odklopi krmiljenje", "hr": "prekini autopilota|odspoji autopilota", "sr": "prekini autopilota|iskopčaj autopilota", "bg": "прекъсни автопилота|откачи автопилота", "ru": "отсоедини автопилот|прерви автопилот|отмени руление", "uk": "від'єднай автопілот|припини кермування", "lt": "atjunk autopilotą|nutrauk vairavimą", "lv": "atvieno autopilotu|pārtrauc stūrēšanu",
                           "et": "katkesta autopiloot|ühenda autopiloot lahti", "fi": "irrota automaattiohjaus|kytke irti automaattiohjaus|katkaise ohjaus", "tr": "otopilotu kes|otopilotu devreden çıkart", "vi": "ngắt kết nối lái tự động|hủy lái tự động", "ja": "自動操舵を切断して|自動操舵をキャンセル", "zh-Hans": "解除自动驾驶|脱离自动驾驶", "gu": "ઓટોસ્ટીયરિંગ રદ કરો", "ta": "ஆட்டோஸ்டீயரை துண்டி", "ur": "آٹو پائلٹ منقطع کرو"}.items():
            for text in all_.split("|"):
                with self.subTest(lang=lang, text=text):
                    got = DEEDS[lang].heard(text)
                    self.assertEqual((got or {}).get("id"), "steer-off"); self.assertTrue(got["sure"])
        for lang, on, off in (("it", "attiva l'autopilota", "disattiva l'autopilota"), ("fr", "active l'autopilote", "désactive l'autopilote"), ("es", "activa el autopiloto", "apaga el autopiloto"), ("pt", "liga o autopiloto", "desliga o autopiloto"), ("ro", "pornește autopilotul", "oprește autopilotul"), ("hu", "kapcsold be az autopilótát", "kapcsold ki az autopilotot")):
            self.assertEqual([DEEDS[lang].heard(x) for x in (on, off)], [{"id": "steer-on", "cm": None, "sure": True}, {"id": "steer-off", "cm": None, "sure": True}], lang)

    def test_a_not_without_a_comma_switches_nothing(self):
        """"Nicht die Lenkung einschalten!" is no "no" with an order behind it, whatever was asked, and "dont turn it off" no yes."""
        for row in ("de Nicht die Lenkung einschalten!|de Auf keinen Fall die Lenkung einschalten!|de Bitte nicht die Lenkung einschalten|en Dont switch the steering on|en Don't just switch the steering on|en Do not switch the steering on|hu Ne a kormányzást kapcsold be!|"
                    "de Nicht jetzt nach links wenden|en Dont turn left").split("|"):
            lang, text = row.split(" ", 1)
            for asked in ("sections-on", "sections-off", "turn-right", "steer-off", "turns-on", None):
                self.assertNotIsInstance(DEEDS[lang].answer(text, asked), str, (row, asked))
                self.assertIsNot(DEEDS[lang].answer(text, asked), True, (row, asked))
            self.assertFalse((DEEDS[lang].heard(text) or {}).get("sure"), row)
        for row in ("en dont turn the steering off|en dont switch it off|en Please dont switch it off|de Bitte nicht die Lenkung ausschalten|de Auf keinen Fall ausschalten!|hu Nem kell kikapcsolni.|pt-BR Não precisa desligar.|lt Nereikia išjungti.|lv Nevajag izslēgt.").split("|"):
            lang, text = row.split(" ", 1)
            self.assertIs(DEEDS[lang].answer(text, "steer-off"), False, row)
        for row in ("ru Не надо отключать автопилот.|pl Nie trzeba wyłączać prowadzenia.|cs Nechci vypnout řízení.|pt Não precisa de desligar.|sv Låt bli stänga av|sv Nej låt bli stänga av").split("|"):
            lang, text = row.split(" ", 1)
            self.assertIsNot(DEEDS[lang].answer(text, "steer-off"), True, row)
        # A real "no" before an order stays one, and so does a polite one.
        for row in ("de Nein mach aus|de Nein danke ausschalten|sv Nej stäng av").split("|"):
            lang, text = row.split(" ", 1)
            self.assertIs(DEEDS[lang].answer(text, "steer-off"), True, row)
        self.assertEqual(DEEDS["en"].answer("No section four off", "section-off", 3), "section four off")

    def test_no_not_of_any_language_is_an_order(self):
        """Every way to say no that is more than the word itself, before every order that starts something or ends it."""
        wrong = []
        for lang, d in DEEDS.items():
            if d.dense:
                continue
            bare = search.words(ORDERS[lang]["no"][0])
            heads = [n for n in ORDERS[lang]["no"] if d.nots & set(search.words(n)) and search.words(n) != bare] + [n for n in deeds.NOT[lang].split() if [n] != bare and search.words(n)]
            for deed in ("steer-on", "steer-off", "sections-on", "turn-left"):
                for way in [w for text in ORDERS[lang]["deeds"][deed]["say"][:12] for w in deeds.ways(text)][:12]:
                    for head in heads:
                        for asked in ("steer-off", "sections-on", "turn-right"):
                            got = d.answer(f"{head} {way}", asked)
                            if isinstance(got, str) or got is True:
                                wrong.append((lang, f"{head} {way}", asked, got))
        self.assertEqual(wrong[:12], [], len(wrong))

    def test_in_a_moment_is_no_yes_in_other_languages(self):
        for row in ("pl Tak, zaraz|ru Да, сейчас|uk Так, зараз|no Ja, straks|da Ja, straks|hu Igen, rögtön|cs Ano, hned|sk Áno, hneď|lv Jā, tūlīt|es Sí, enseguida|zh-Hans 好，马上|gu હા, હમણાં|ur ہاں، ابھی").split("|"):
            lang, text = row.split(" ", 1)
            self.assertIsNone(DEEDS[lang].answer(text, "steer-on"), row)
        for row in ("en Yes, right now|de Ja, sofort|hu Igen, azonnal|hu Igen, rögtön kapcsold be|ru Да, включи сейчас|cs Ano, zapni hned").split("|"):
            lang, text = row.split(" ", 1)
            self.assertIs(DEEDS[lang].answer(text, "steer-on"), True, row)

    def test_a_question_in_a_hurry_is_a_question(self):
        for row in ("en Sections off right now?|en Turn left right now?|de Teilbreiten sofort aus?|hu Szakaszok ki azonnal?|en Turn left! Turn left!|hu Fordulj balra! Fordulj balra!").split("|"):
            lang, text = row.split(" ", 1)
            self.assertIs(DEEDS[lang].heard(text, sim=True)["sure"], False, row)
        for row in ("en Steering off right now?|en Sections off right now|en Turn left right now").split("|"):
            lang, text = row.split(" ", 1)
            self.assertIs(DEEDS[lang].heard(text, sim=True)["sure"], True, row)

    def test_what_was_done_is_no_order(self):
        for lang, text in (("es", "giró a la izquierda"), ("es", "ya giré a la izquierda"), ("es", "ya activé el autoguiado"), ("es", "activé la sección 3"), ("es", "pasé a la siguiente línea")):
            got = DEEDS[lang].heard(text, sim=True)
            self.assertFalse(got and got["sure"], (lang, text))
        for lang, text, id_ in (("es", "gira a la izquierda", "turn-left"), ("es", "activa la sección 3", "section-on"), ("es", "apagué el autoguiado", "steer-off")):
            self.assertEqual((DEEDS[lang].heard(text, sim=True) or {}).get("id"), id_, (lang, text))


class Heard(unittest.TestCase):
    def questions(self, langs):
        for lang in langs:
            d = DEEDS[lang]
            for ask in [ask for e in texts.read(KNOW / "lang" / f"{lang}.json").values() for ask in e["ask"]]:          # the same in the simulator, where a word can also start and stop its tractor
                self.assertTrue(((got := d.heard(ask, **SIM)) or {}).get("id") in (None, "sim-go", "sim-stop") or got == d.heard(ask, sim=False, view=True), (lang, ask, got))
                self.assertFalse(got and got["id"] in ("sim-go", "sim-stop") and got["sure"], (lang, ask, got))
            for entry, e in texts.read(KNOW / "lang" / f"{lang}.json").items():
                for ask in e["ask"]:
                    if (got := d.heard(ask, view=True)) and got["sure"]:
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
        for lang, text in (("hu", "kapcsold ki x szakaszt"), ("en", "turn off section x"), ("de", "schalte Teilbreite x aus")):          # which one was lost: not all of them
            self.assertFalse((DEEDS[lang].heard(text) or {}).get("sure"), text)
        self.assertEqual(DEEDS["hu"].heard("kapcsold ki az öszes szakaszt"), {"id": "sections-off", "cm": None, "sure": True})
        for lang in {"hu", "en", "de", "pl", "uk"} & set(ORDERS):
            for deed, d in ORDERS[lang]["deeds"].items():
                for way in [w for s in d["say"] for w in deeds.ways(s)][::25]:
                    text = way.replace("{n}", "5" if deed in deeds.COUNTED else "5 cm")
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

    def test_which_one_and_how_many(self):
        """A section by its number, and the rows that are skipped: said, written, or as the third one."""
        for lang, text, deed, many in (("hu", "Kapcsold ki a harmadik szakaszt.", "section-off", 3), ("hu", "Kapcsold ki a hármas szakaszt!", "section-off", 3), ("hu", "Kapcsold be a 3-as szakaszt", "section-on", 3), ("hu", "Zárd el a 12. szakaszt", "section-off", 12),
                                       ("hu", "Hagyj ki két sort", "skip", 2), ("hu", "hagyj ki 3 nyomot", "skip", 3), ("hu", "Hagyj ki egy sort.", "skip", 1), ("hu", "Ne hagyj ki sort", "skip-off", None), ("en", "Turn off section three.", "section-off", 3),
                                       ("en", "Turn the 3rd section off", "section-off", 3), ("en", "Section number 11 on", "section-on", 11), ("en", "Skip two rows.", "skip", 2), ("en", "Don't skip any rows", "skip-off", None),
                                       ("hu", "Kapcsold ki a szakaszokat", "sections-off", None), ("hu", "Kapcsold ki az összes szakaszt", "sections-off", None), ("en", "Turn off the sections", "sections-off", None)):
            for inches in (False, True):
                self.assertEqual(DEEDS[lang].heard(text, inches), {"id": deed, "cm": many, "sure": True}, text)
        for lang, text in (("hu", "xapcsold ki 5 cm szakaszt"), ("bg", "включи секция 5 см"), ("en", "Turn off section 0"), ("en", "Turn off section 65"), ("en", "Skip 10 rows"), ("en", "Skip 2 or 3 rows"), ("en", "Skip five cm rows"), ("hu", "Hagyj ki száz sort"), ("en", "Do not turn off section three"), ("hu", "Ne kapcsold ki a harmadik szakaszt")):
            got = DEEDS[lang].heard(text)
            self.assertFalse(got and (got["sure"] or got["cm"]), (text, got))
        for text, doubt in (("Na kapcsold be a kormányzást", ["na"]), ("Kapcsold be a kormányzást", ["be"])):          # "ne", don't, sounds nearly the same
            self.assertFalse(DEEDS["hu"].heard(text, doubt=doubt)["sure"], text)
        self.assertFalse(DEEDS["en"].heard("Now switch the steering on", doubt=["now"])["sure"])
        self.assertTrue(DEEDS["en"].heard("Switch the steering on")["sure"])
        self.assertFalse(DEEDS["en"].heard("right10 cm", doubt=["right10"])["sure"])
        for lang, text in (("zh-Hans", "别关闭自动转向"), ("zh-Hans", "不要关闭自动转向"), ("gu", "ઓટોસ્ટીયરિંગ બંધ ન કરો"), ("ja", "自動操舵を切らないで"), ("en", "Don't switch the steering off"), ("hu", "Ne kapcsold ki a kormányzást")):
            self.assertFalse((DEEDS[lang].heard(text) or {}).get("sure"), text)
        self.assertEqual((DEEDS["gu"].heard("2 હાર છોડો") or {}).get("id"), "skip")
        for text in ("打开第三段", "请打开第三段一下", "打开第3段一下"):
            self.assertEqual(DEEDS["zh-Hans"].heard(text), {"id": "section-on", "cm": 3, "sure": True}, text)
        self.assertEqual(DEEDS["hu"].heard("Kapcsol ki a harmadik szakaszt"), {"id": "section-off", "cm": 3, "sure": False})          # heard a little wrong: asked back, with the number
        self.assertFalse(DEEDS["hu"].heard("Kapcsold ki a harmadik szakaszt.", doubt=["harmadik"])["sure"])
        self.assertFalse(DEEDS["hu"].heard("Kapcsold be a harmadik szakaszt.", doubt=["be"])["sure"])
        self.assertFalse(DEEDS["en"].heard("Start section three.")["sure"])
        # "One section", or section one? The same word in many languages, so it is asked back.
        for lang, text, sure in (("de", "Schalte eine Teilbreite aus", False), ("de", "Teilbreite eins aus", True), ("hu", "Kapcsold ki egy szakaszt", False), ("hu", "Kapcsold ki az egyes szakaszt", True), ("tr", "Bir bölümü kapat", False), ("en", "Section one off", True)):
            self.assertEqual(DEEDS[lang].heard(text), {"id": "section-off", "cm": 1, "sure": sure}, text)

    def test_two_sections_are_not_the_second_one(self):
        """"Switch off two sections" switched off section 2 at once. It is asked back; "the second section", "section two" and "2." are done."""
        for lang, text, sure in (("hu", "Kapcsold ki két szakaszt", False), ("hu", "Kapcsold ki a két szakaszt", False), ("hu", "Kapcsold ki 2 szakaszt", False), ("hu", "Kapcsold ki a 2. szakaszt", True), ("hu", "Kapcsold ki a kettes szakaszt", True), ("hu", "Kapcsold ki a 2-es szakaszt", True),
                                 ("tr", "İki bölümü kapat", False), ("tr", "İkinci bölümü kapat", True), ("tr", "2 numaralı bölümü kapat", True), ("pl", "Wyłącz dwie sekcje", False), ("pl", "Wyłącz drugą sekcję", True), ("en", "Section two off", True), ("en", "Turn off the 2nd section", True), ("en", "Turn off two section", False),
                                 ("de", "Zweite Teilbreite aus", True), ("de", "Schalte die 2. Teilbreite aus", True), ("zh-Hans", "关闭两个分段", False), ("zh-Hans", "关闭两段", False), ("zh-Hans", "关闭第二段", True), ("zh-Hans", "关闭2号段", True), ("ja", "2つ目のセクションオフ", True), ("ja", "2番セクションオフ", True), ("ru", "выключи 2 секцию", True), ("ru", "выключи две секции", False)):
            got = DEEDS[lang].heard(text)
            self.assertTrue(got is None and not sure or got and (got["id"], got["cm"], got["sure"]) == ("section-off", 2, sure), (lang, text, got))
        n = {}
        for lang, d in DEEDS.items():               # in every language, with its own words for 2 to 9
            count, cards = texts.read(KNOW / "deeds" / f"{lang}.json")["count"], 0
            for i, all_ in enumerate(count[1:9], 2):
                many, _, which = all_.partition("||")
                self.assertTrue(which or d.dense, (lang, all_))
                for w in many.split("|"):
                    for noun in d.nouns:
                        for deed, way in d.ways.values():
                            if deed == "section-off" and (at := way.index(deeds.LONG)) + 1 < len(way) and way[at + 1] == noun:
                                got = d.heard(" ".join([*way[:at], w, *way[at + 1:]]))
                                self.assertFalse(got and got["sure"], (lang, w, way, got))
                                cards += 1
            n[lang] = cards
        self.assertGreater(sum(c > 0 for c in n.values()), 25, n)

    def test_said_in_another_way(self):
        for lang, text, deed, cm in (("en", "Skip a row", "skip", 1), ("en", "Skip one", "skip", 1), ("en", "Skip 3", "skip", 3), ("en", "Turn off section no. 3", "section-off", 3), ("en", "Turn off section #3", "section-off", 3), ("hu", "Hagyj ki egyet", "skip", 1), ("hu", "Hagyj ki kettőt", "skip", 2),
                                     ("de", "Mach Teilbreite 3 zu", "section-off", 3), ("de", "Mach Teilbreite 3 auf", "section-on", 3), ("de", "Teilbreite Nr. 3 aus", "section-off", 3), ("es", "Salta dos filas", "skip", 2), ("es", "Cambia a la línea siguiente", "line-next", None), ("es", "Apaga la sección n.º 3", "section-off", 3),
                                     ("ro", "Oprește secția 3", "section-off", 3), ("en", "Turn off 3D", "flat", None), ("en", "Switch 3D on", "deep", None), ("hu", "Kapcsold ki a 3D-t", "flat", None), ("hu", "Kapcsold be a 3D nézetet", "deep", None), ("pl", "Wyłącz 3D", "flat", None), ("ja", "3Dをオフ", "flat", None)):
            self.assertEqual(DEEDS[lang].heard(text, view=True), {"id": deed, "cm": cm, "sure": True}, (lang, text))
        self.assertFalse((DEEDS["en"].heard("Turn a section off") or {}).get("sure"))
        # "The last one", "the twenty-first": which one is not known, and all of them were not meant.
        for lang, text in (("hu", "Kapcsold ki a huszonegyes szakaszt"), ("hu", "Kapcsold ki az utolsó szakaszt"), ("en", "Turn off the last section"), ("de", "Schalte die letzte Teilbreite aus")):
            self.assertNotIn((DEEDS[lang].heard(text) or {}).get("id"), ("sections-off", "sections-on"), (lang, text, DEEDS[lang].heard(text)))
        self.assertEqual(DEEDS["hu"].heard("Kapcsold ki az öszes szakaszt")["id"], "sections-off")

    def test_the_third_row_is_not_three_rows(self):
        for lang, text in (("en", "Skip the third pass"), ("en", "Skip the 3rd row"), ("hu", "Hagyd ki a harmadik sort"), ("hu", "Hagyj ki 3. sort"), ("de", "Überspringe die dritte Spur"), ("ru", "Пропусти вторую полосу")):
            self.assertFalse((DEEDS[lang].heard(text) or {}).get("sure"), (lang, text))

    def test_six_sections_are_not_the_sixth(self):
        for lang, text, cm, sure in (("cs", "zapni 6 sekcí", 6, False), ("cs", "vypni 5. sekci", 5, True), ("lv", "izslēdz 11 sekciju", 11, False), ("lv", "izslēdz 11. sekciju", 11, True)):
            got = DEEDS[lang].heard(text)
            self.assertEqual((got["cm"], got["sure"]), (cm, sure), (lang, text))
        for lang, text in (("hu", "hagyd ki a harmadik sort"), ("sv", "hoppa över tredje raden"), ("no", "hopp over tredje rad"), ("tr", "üçüncü sırayı atla"), ("ja", "3列目を飛ばして"), ("zh-Hans", "跳过第三行")):
            self.assertIsNone(DEEDS[lang].heard(text), (lang, text))

    def test_not_in_one_word(self):
        """"Nevypni řízení" is "do not switch the steering off": it was switched off, since the two are only two signs apart."""
        for lang, text in (("cs", "Nevypni řízení"), ("cs", "Nevypínej řízení"), ("sk", "nezapínaj riadenie"), ("cs", "nezapínej řízení"), ("lv", "neieslēdz stūrēšanu"), ("sk", "Nevypni riadenie"), ("sk", "Nevypínaj riadenie"), ("lv", "Neizslēdz stūrēšanu"), ("lv", "Neatslēdz stūrēšanu"), ("lt", "Neišjunk vairavimo"), ("tr", "Direksiyonu kapatma"), ("tr", "Otomatik direksiyonu kapatma"),
                           ("tr", "Otomatik direksiyonu bırakma"), ("tr", "Otomatik direksiyonu kapatmayın"), ("ja", "自動操舵を切るな"), ("vi", "Đừng tắt lái tự động"), ("vi", "Chớ tắt lái tự động"), ("hr", "Nemojte isključiti upravljanje"), ("bg", "Недей да изключваш управлението")):
            self.assertFalse((DEEDS[lang].heard(text) or {}).get("sure"), (lang, text, DEEDS[lang].heard(text)))
        for lang, d in DEEDS.items():               # each way to let go of the steering, with the "not" of its language in it
            if deeds.NOT_WITH.get(lang):
                for deed, way in d.ways.values():
                    for i, w in enumerate(way):
                        no = w + ("ma" if set(w) & set("aıou") else "me") if lang == "tr" else "ne" + w
                        if deed == "steer-off" and not d._denied(way) and len(w) > 3:
                            got = d.heard(" ".join([*way[:i], no, *way[i + 1:]]))
                            self.assertFalse(got and got["id"] == "steer-off" and got["sure"], (lang, way, no, got))

    def test_what_is_told_is_no_order(self):
        """"Moved 5 cm to the left" shifted the line."""
        for lang, text in (("en", "Moved the line 5 cm to the left"), ("en", "Moves the line 5 cm to the left"), ("en", "Jumps to the next line"), ("de", "Springt zur nächsten Linie"), ("de", "Verschiebt die Linie 5 cm nach links"), ("nl", "Verplaatst de lijn 5 cm naar links"), ("sv", "Flyttar linjen 5 cm åt vänster")):
            self.assertFalse((DEEDS[lang].heard(text) or {}).get("sure"), (lang, text, DEEDS[lang].heard(text)))

    def test_the_map(self):
        """Nearer and tilted only where the page can do it."""
        for lang, text, deed in (("hu", "Nagyíts!", "zoom-in"), ("hu", "Hozd közelebb a térképet", "zoom-in"), ("hu", "Kicsinyítsd a térképet.", "zoom-out"), ("hu", "Mutasd az egész táblát", "zoom-out"), ("hu", "Felülnézet", "flat"), ("hu", "Kérek térnézetet", "deep"),
                                 ("en", "Zoom in", "zoom-in"), ("en", "Zoom out a bit.", "zoom-out"), ("en", "2D view", "flat"), ("en", "Switch to three D view", "deep")):
            self.assertEqual(DEEDS[lang].heard(text, view=True), {"id": deed, "cm": None, "sure": True}, text)
            self.assertNotIn((DEEDS[lang].heard(text) or {}).get("id"), deeds.VIEW, text)
        for lang, text, deed in (("hu", "Mutasd a művelőutakat", "tram-on"), ("hu", "Tedd vissza a vonalat a helyére", "line-zero"), ("hu", "Kapcsold be az automata vonalválasztást", "pick-on"), ("en", "Hide the tram lines", "tram-off"), ("en", "Move the line back to zero", "line-zero"),
                                 ("en", "Auto track off", "pick-off")):
            self.assertEqual(DEEDS[lang].heard(text), {"id": deed, "cm": None, "sure": True}, text)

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

    def test_a_no_before_a_number(self):
        """"No 3 cm left" is no order, and "section no. 3" is one."""
        for lang, text in (("en", "no 3 cm left"), ("en", "no 5 cm to the right"), ("en", "no 3 centimetres left"), ("en", "left no 3 cm"), ("es", "no 5 cm a la izquierda"), ("es", "a la izquierda no 5 cm"), ("it", "no 5 cm a sinistra"), ("it", "a sinistra no 5 cm"), ("pt", "não 5 cm para a esquerda")):
            self.assertIsNone(DEEDS[lang].heard(text), (lang, text))
        for lang, text in (("en", "section no. 3 off"), ("en", "section no 3 off"), ("en", "switch off section #3"), ("ru", "выключи секцию №3"), ("uk", "вимкни секцію №3"), ("bg", "изключи секция №3"), ("fr", "coupe le tronçon n°3"), ("es", "apaga la sección nº3"), ("pt", "desliga a secção nº3"), ("pl", "wyłącz sekcję nr3"), ("de", "schalte Teilbreite Nr.3 aus"), ("cs", "vypni sekci č.3")):
            self.assertEqual(DEEDS[lang].heard(text), {"id": "section-off", "cm": 3, "sure": True}, (lang, text))

    def test_too_far_is_no_order(self):
        """Where it is, and not where to go."""
        for lang, text in (("fr", "5 cm trop à gauche"), ("it", "5 cm troppo a sinistra"), ("cs", "5 cm příliš vlevo"), ("nl", "5 cm te ver naar links"), ("en", "5 cm too far left"), ("de", "5 cm zu weit links"), ("hu", "5 centivel túl balra"), ("sv", "5 cm för långt till vänster"), ("zh-Hans", "偏左5厘米"), ("ja", "5センチ左すぎ")):
            self.assertIsNone(DEEDS[lang].heard(text), (lang, text))
        for lang, text in (("fr", "5 cm à gauche"), ("it", "5 cm a sinistra"), ("nl", "5 cm naar links"), ("de", "5 cm nach links"), ("sv", "5 cm till vänster"), ("zh-Hans", "向左5厘米")):
            self.assertEqual(DEEDS[lang].heard(text), {"id": "line-left", "cm": 5.0, "sure": True}, (lang, text))

    def test_where_the_line_is_moves_nothing(self):
        """ "The line's 5 cm to the left" tells where it is: one small word more, and it must not be shifted further that way unasked."""
        for lang, text in (("en", "The line's 5 cm to the left"), ("en", "the track's 5 cm to the right"), ("en", "The AB line's 5 cm left"), ("it", "La linea è 5 cm a sinistra"), ("it", "È 5 cm a destra"), ("ro", "Linia e 5 cm la stânga"), ("pt", "A linha é 5 cm à esquerda"), ("bg", "Линията е с 5 см вляво"),
                           ("no", "Den er 5 cm til venstre"), ("vi", "đường quá trái 5 cm"), ("zh-Hans", "线左偏5厘米")):
            got = DEEDS[lang].heard(text)
            self.assertFalse(got and got["sure"], (lang, text, got))
        for lang, text in (("vi", "đường qua trái 5 cm"), ("en", "the line 5 cm to the left"), ("it", "la linea 5 cm a sinistra")):
            self.assertEqual((DEEDS[lang].heard(text) or {}).get("sure"), True, text)

    def test_too_far_in_two_words(self):
        for lang, text in (("de", "5 cm zu weit nach links"), ("da", "5 cm for langt til venstre"), ("no", "5 cm for langt til venstre"), ("lt", "5 cm per toli į kairę"), ("vi", "5 cm quá xa bên trái"), ("es", "demasiado a la izquierda"), ("hr", "previše lijevo"), ("sr", "previše levo")):
            self.assertIsNone(DEEDS[lang].heard(text), (lang, text))

    def test_a_metre_is_no_centimetre(self):
        for lang in LANGS:
            left = ORDERS[lang]["deeds"]["line-left"]["say"]
            for way in (w for s in left for w in deeds.ways(s) if "{n}" in w):
                for n in ("1 m", "1 mm", "1 km"):
                    self.assertIsNone(DEEDS[lang].heard(way.replace("{n}", n)), (lang, way, n))

    def test_on_is_on(self):
        """ "Slå på styrningen" is two signs from "slå av styrningen", and did the opposite."""
        for lang, text in (("sv", "Slå på styrningen"), ("sv", "Sätt på styrningen"), ("no", "Slå på styringen"), ("no", "Skru på styringen"), ("da", "Slå styringen til"), ("da", "Tænd styringen"), ("pt", "Ligue a direção"), ("pt-BR", "Ligue a direção"), ("nl", "Zet de besturing aan"), ("fr", "Active la direction"), ("fr", "Mets le guidage"), ("es", "Activa la dirección"),
                           ("it", "Accendi la guida"), ("it", "Attiva lo sterzo"), ("ro", "Pornește direcția"), ("tr", "Dümenlemeyi aç")):
            self.assertEqual(DEEDS[lang].heard(text), {"id": "steer-on", "cm": None, "sure": True}, text)
        for lang, text in (("sv", "Slå av styrningen"), ("no", "Slå av styringen"), ("da", "Slå styringen fra"), ("da", "Sluk styringen"), ("pt", "Desligue a direção"), ("pt-BR", "Desligue a direção")):
            self.assertEqual(DEEDS[lang].heard(text), {"id": "steer-off", "cm": None, "sure": True}, text)
        for lang, text in (("da", "Slå på styringen"), ("sv", "Slå på styrninga"), ("no", "Skru på styringa")):
            self.assertNotEqual((DEEDS[lang].heard(text) or {}).get("id"), "steer-off", text)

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

    def test_what_is_to_be_switched_was_hardly_heard_so_it_asks(self):
        """From afar "fordulót" came out as "forgót": the thing itself was the word that was heard worst. Another word may be faint; and the steering is let go at once all the same.
        "Move line to me" came out as "to left": what moves the line or turns the tractor has to be heard well, not only better than a guess."""
        for lang, text, faint, sure in (("hu", "Kapcsold le a kontúrt.", ["kontúrt"], False), ("hu", "Kapcsold le a kontúrt.", ["Kapcsold", "a"], True), ("hu", "Kapcsold le a kontúrt.", [], True), ("hu", "Vedd ki a fordulót.", ["fordulót."], False),
                ("hu", "Kapcsold ki a kormányzást!", ["kormányzást"], True), ("hu", "Kapcsold be a kormányzást!", ["kormányzást"], False), ("en", "Move the line to the right.", ["right"], False), ("en", "Switch the sections on.", ["Switch"], True),
                ("en", "Switch the sections on.", ["sections"], False), ("de", "Schalte die Kontur aus.", ["Kontur"], False), ("pl", "Wyłącz sekcje.", ["sekcje"], False), ("uk", "Вимкни секції.", ["секції"], False)):
            got = DEEDS[lang].heard(text, doubt=faint, faint=faint)
            self.assertIsNotNone(got, text); self.assertIs(got["sure"], sure, (text, faint, got))
        for lang, text, doubt, sure in (("en", "Move the line to the left.", ["left"], False), ("en", "Move the line to the left.", ["Move"], True), ("hu", "Fordulj balra.", ["balra"], False), ("hu", "Következő vonal.", ["Következő"], False),
                ("en", "Switch the sections on.", ["sections"], True), ("hu", "Kapcsold le a kontúrt.", ["kontúrt"], True)):
            got = DEEDS[lang].heard(text, doubt=doubt)
            self.assertIsNotNone(got, text); self.assertIs(got["sure"], sure, (text, doubt, got))
        for lang, d in DEEDS.items():          # in every language each deed but the plainest few has a word that says what it is about
            about = {deed for deed, way in d.ways.values() if d.things.intersection(way)}
            self.assertGreaterEqual(len(about), len({deed for deed, _ in d.ways.values()}) - 2, (lang, {deed for deed, _ in d.ways.values()} - about))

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

    def test_a_ready_question_is_no_order(self):
        """ "Make tramlines" is two signs from "hide tramlines", and "Auto track" is only a name: both stand among the questions."""
        for text in ("Make tramlines", "Auto track", "Set up AutoSteer for the first time"):
            self.assertNotIn("deed", self.ask(text), text)
        self.assertEqual(self.ask("Stop the steering")["deed"]["id"], "steer-off")          # word for word an order, too

    def test_the_map_moves_only_where_the_page_can_do_it(self):
        self.assertEqual(self.ask("Zoom in", state={"view": True})["deed"], {"id": "zoom-in", "cm": None, "sure": True})
        self.assertNotIn("deed", self.ask("Zoom in"))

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

    def test_serbian_in_its_other_letters(self):
        for text, deed, cm in (("Искључи аутоматско навођење", "steer-off", None), ("Искључи секцију 3", "section-off", 3), ("Помери линију 5 цм лево", "line-left", 5)):
            got = self.ask(text, "sr")
            self.assertEqual((got.get("deed") or {}).get("id"), deed, (text, got if "deed" in got else None)); self.assertEqual(got["deed"]["cm"], cm, text)

    def test_a_question(self):
        self.assertNotIn("deed", self.ask("How do I switch the steering on?"))
        self.assertIn("deed", self.ask("Switch the steering on", sure=[["no-steer", 0.99]]))        # the words count, not what the network makes of them

    def test_another_number_behind_the_yes_or_no(self):
        """"Shall I switch section 3 off?" - "No, section four off." Number three went off: the number in the answer was not looked at."""
        ask = lambda lang, text, id_, cm=None: self.helper.ask({"do": "find", "act": True, "lang": lang, "text": text, "asked": {"id": id_, "cm": cm}, "state": {}})
        for lang, text, asked, cm, want in (("en", "No, section four off.", "section-off", 3, ("section-off", 4)), ("hu", "Nem, a negyedik szakaszt kapcsold ki.", "section-off", 3, ("section-off", 4)), ("de", "Nein, Teilbreite vier aus.", "section-off", 3, ("section-off", 4)),
                                            ("en", "Yes, 15 cm to the left.", "line-left", 5, ("line-left", 15)), ("hu", "Igen, 15 centit balra.", "line-left", 5, ("line-left", 15)), ("en", "No, section four off", "section-off", 4, None), ("en", "No, 15 cm to the left", "line-left", 5, ("line-left", 15)),
                                            ("en", "No, turn right.", "turn-left", None, ("turn-right", None)), ("hu", "Nem, fordulj jobbra!", "turn-left", None, ("turn-right", None)), ("pl", "Nie, skręć w prawo.", "turn-left", None, ("turn-right", None)),
                                            ("en", "No section four off", "section-off", 3, ("section-off", 4)), ("en", "No, switch the steering off", "steer-on", None, ("steer-off", None)), ("en", "Yes, section three off.", "section-off", 3, ("section-off", 3)),
                                            ("en", "Yes, 5 cm to the left.", "line-left", 5, ("line-left", 5)), ("en", "Yes, move the line left", "line-left", 5, ("line-left", 5))):
            got = ask(lang, text, asked, cm)
            if want:
                self.assertEqual((got["deed"]["id"], got["deed"]["cm"], got["deed"]["sure"]), (*want, True), (lang, text))
            else:
                self.assertTrue(got.get("yes"), (lang, text, got))
        self.assertTrue(ask("en", "No, switch the steering on", "steer-off").get("no"))            # "leave it on"

    def test_the_card_of_a_sum_is_not_emptied(self):
        """"Say that again", or "and with 250", and the card came back with nothing on it."""
        stood = {"id": "sum-area", "values": {"length": [300, "m"], "width": [200, "m"]}}
        find = lambda text, *sure, **more: [f["value"] for f in self.helper.ask({"do": "find", "lang": "en", "text": text, "sure": [list(s) for s in sure], "state": {}} | more)["answer"]["sum"]["fields"]]
        self.assertEqual(find("Say that again", ("same", 0.9), after="sum-area", stood=stood), [300, 200])
        self.assertEqual(find("and with 250", ("sum-area", 0.9), stood=stood), [300, 200])
        self.assertEqual(find("How many hectares is a field of 400 by 250 metres?", ("sum-area", 0.9), stood=stood), [400, 250])        # anew
        self.assertEqual(find("How many hectares is my field?", ("sum-area", 0.9)), [None, None])
        for broken in ([], {"id": "sum-area"}, {"id": "sum-area", "values": {"length": ["x", 5]}}, {"id": "sum-tank", "values": {}}):
            self.assertEqual(find("Say that again", ("same", 0.9), after="sum-area", stood=broken), [None, None])
        self.assertEqual([f["value"] for f in self.helper.ask({"do": "answer", "lang": "en", "id": "sum-area", "stood": stood, "state": {}})["answer"]["sum"]["fields"]], [None, None])       # "Begin again"

    def test_shall_i(self):
        asked = {"id": "line-left", "cm": 5}
        self.assertEqual(self.ask("Yes, please.", asked=asked), {"deed": {"id": "line-left", "cm": 5, "sure": True}, "yes": True})         # and that it was only an answer: to a question that is closed by now it does nothing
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
