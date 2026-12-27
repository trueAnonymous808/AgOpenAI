"""Fast checks: python -m unittest discover -s tests

With the other two programs beside this folder, the names in the answers are checked against their texts too."""
import array
import json
import math
import pathlib
import re
import sys
import time
import unittest

TOP = pathlib.Path(__file__).resolve().parent.parent
sys.path[:0] = [str(TOP / "service"), str(TOP / "trial")]
import score  # noqa: E402
from aoa import rules, search, texts  # noqa: E402
try:
    import noise  # the trial needs numpy, the product does not
except ImportError:
    noise = None

KNOW = TOP / "knowledge"
ENTRIES = texts.read(KNOW / "entries.json")
IDS = [e["id"] for e in ENTRIES]
LANGS = sorted(p.stem for p in (KNOW / "lang").glob("*.json"))
PAGES = {"program", "ready", "wifi", "mobile", "wired", "screen", "region", "fields", "worklog", "usb", "together", "update", "service", "test", "power"}
OS_UI = TOP.parent / "AgOpenOS/rootfs/usr/share/aow/ui"
APP_UI = TOP.parent / "AgOpenWeb/Shared/AgOpenWeb.RemoteServer/wwwroot/i18n"


def index(lang):
    return search.Index({i: e["ask"] for i, e in texts.load(KNOW, lang).items()})


class Knowledge(unittest.TestCase):
    def test_entries(self):
        self.assertEqual(len(IDS), len(set(IDS)))
        self.assertLessEqual({e["page"] for e in ENTRIES}, PAGES)

    def test_every_language_has_every_entry(self):
        self.assertIn("en", LANGS)
        for lang in LANGS:
            know = texts.load(KNOW, lang)
            self.assertEqual(sorted(know), sorted(IDS), lang)
            for i, e in know.items():
                self.assertGreaterEqual(len(e["ask"]), 3, (lang, i))
                self.assertTrue(all(a.strip() == a and 2 < len(a) < 90 for a in e["ask"]), (lang, i))

    def test_answers_are_short_and_name_the_same_things(self):
        en = texts.load(KNOW, "en")
        for lang in LANGS:
            for i, e in texts.load(KNOW, lang).items():
                if "answer" in e:
                    self.assertLess(len(texts.MARK.sub("x" * 12, e["answer"])), 330, (lang, i))
                    self.assertLessEqual(set(texts.marks(en[i]["answer"])), set(texts.marks(e["answer"])), (lang, i))
                    self.assertNotRegex(texts.MARK.sub("", e["answer"]), r"[{}<>]", (lang, i))

    @unittest.skipUnless(OS_UI.exists() and APP_UI.exists(), "AgOpenOS and AgOpenWeb are not beside this folder")
    def test_names_stand_in_both_programs(self):
        source = (OS_UI / "i18n.js").read_text(encoding="utf-8")
        english = {k: k for k in re.findall(r"'([a-z0-9-]+)': ['\"]", source.split("\nen: {", 1)[1])}
        for lang in LANGS:
            app = texts.read(APP_UI / f"{lang}.json")
            own = english | (texts.read(OS_UI / f"lang-{lang.lower()}.json") if lang != "en" else {})
            for i, e in texts.load(KNOW, lang).items():
                if "answer" in e:
                    self.assertIsNotNone(texts.fill(e["answer"], own, app), (lang, i, texts.marks(e["answer"])))
            for code, text in (texts.read(KNOW / f"why/{lang}.json") if (KNOW / f"why/{lang}.json").exists() else {}).items():
                self.assertIsNotNone(texts.fill(text, own, app), (lang, code))


class Questions(unittest.TestCase):
    def test_all_are_there(self):
        for lang, asked in texts.read(TOP / "trial/questions.json").items():
            self.assertEqual(sorted(asked), sorted(IDS), lang)
            know = {a.casefold() for e in texts.load(KNOW, lang).values() for a in e["ask"]}
            self.assertFalse(know & {q.casefold() for q in asked.values()}, lang)     # else the trial proves nothing

    def test_every_language_of_the_trial_has_a_voice(self):
        self.assertEqual(set(texts.read(TOP / "trial/questions.json")), set(texts.read(TOP / "trial/downloads.json")["voices"]))


class Texts(unittest.TestCase):
    def test_fill(self):
        self.assertEqual(texts.fill("Open {os:a}, then {app:Go on…}.", {"a": "Fields"}, {"Go on…": "Weiter…"}), "Open Fields, then Weiter.")
        self.assertIsNone(texts.fill("Open {os:gone}.", {}, {}))
        self.assertEqual(texts.load(KNOW, "xx"), {})


class Rules(unittest.TestCase):
    ON = {"app": True, "operator": True, "steer": True, "line": True, "lost": False, "fix": 4, "modules": {"steer": True}}
    OFF = ON | {"steer": False}

    def test_each_reason(self):
        on, off = self.ON, self.OFF
        for state, code in (
                (None, "program"), ({}, "program"), (off | {"app": False}, "program"), (off | {"operator": False, "line": False}, "not-operator"),
                (on, "steers"), (on | {"sim": True}, "simulator"), (on | {"modules": {"steer": False}, "idle": True}, "module-silent"), (on | {"idle": True}, "module-idle"),
                (off | {"line": False, "said": "AutoSteer disengaged - RTK fix lost", "ago": 5}, "no-line"),
                (off | {"said": "AutoSteer disengaged - RTK fix lost", "ago": 5, "fix": 5}, "rtk-lost"),
                (off | {"said": "AutoSteer disengaged - RTK fix lost", "ago": 5}, "rtk-back"),
                (off | {"said": "AutoSteer disengaged - RTK fix lost", "ago": 601}, "press"),
                (off | {"said": "AutoSteer disengaged - no line to follow", "ago": 5}, "press"),
                (off | {"said": "AutoSteer off: no GPS/guidance update for over 1 s", "ago": 5}, "gps-lost"),
                (off | {"said": "AutoSteer is off while the steer wizard is open", "ago": 1}, "wizard"),
                (off | {"said": "AutoSteer off: steer module stopped steering (switch, button or kickout), pressure sensor 80% (trip point 70%)", "ago": 1}, "module-off"),
                (off | {"said": "AutoSteer disengaged - above maximum steering speed (25.0 km/h)", "ago": 1}, "too-fast"),
                (off | {"said": "something new", "ago": 1, "lost": True}, "gps-lost"), (off | {"modules": {"steer": False}}, "module-silent"), (off | {"modules": None}, "press"),
                ({"app": True}, "unknown")):
            self.assertEqual(rules.steering(state), code, state)

    def test_a_receiver_without_rtk_steers(self):
        self.assertEqual(rules.steering(self.ON | {"fix": 1}), "steers")
        self.assertEqual(rules.steering(self.OFF | {"fix": 1}), "press")

    def test_every_code_has_its_text(self):
        for path in (KNOW / "why").glob("*.json"):
            why = texts.read(path)
            self.assertEqual(set(why), rules.CODES, path.name)
            for code, text in why.items():
                self.assertLess(len(text), 330, code)

    @unittest.skipUnless(APP_UI.exists(), "AgOpenWeb is not beside this folder")
    def test_the_program_still_says_so(self):
        shared = TOP.parent / "AgOpenWeb/Shared"
        source = "".join(p.read_text(encoding="utf-8-sig") for d in ("AgOpenWeb.ViewModels", "AgOpenWeb.Services/Pipeline", "AgOpenWeb.Services/Navigation", "AgOpenWeb.Models/Configuration")
                         for p in (shared / d).rglob("*.cs") if "obj" not in p.parts).casefold()
        for code, parts in rules.SAID:
            for part in parts:
                self.assertIn(part, source, code)


class Search(unittest.TestCase):
    def test_finds_its_own_ways_first(self):
        for lang in LANGS:
            ix = index(lang)
            for i, e in texts.load(KNOW, lang).items():
                for a in e["ask"]:
                    self.assertEqual(ix.find(a)[0][0], i, (lang, a))

    def test_endings_accents_and_typing_mistakes(self):
        hu, en = index("hu"), index("en")
        for ix, text, i in ((hu, "miert nem kormanyoz a traktor", "no-steer"), (hu, "WIFIRE csatlakoznek", "wifi"), (hu, "kitöröltem a táblámat", "deleted"),
                            (en, "stearing dose not work why does it not steer", "no-steer"), (en, "brigthness", "brightness"), (en, "updates", "update")):
            self.assertIn(i, [x for x, _ in ix.find(text)], text)

    def test_nothing_fits(self):
        ix = index("en")
        for text in ("", "   ", "?!", "🙂", "zzzz qqqq", "\x00\x01"):
            self.assertEqual(ix.find(text), [], repr(text))
        self.assertLess(ix.find("What is the price of wheat in Chicago tomorrow?", least=0)[0][1], 0.2)
        self.assertLessEqual(len(ix.find("the " * 100000 + "field")), 3)

    def test_long_questions_are_quick(self):
        ix = index("en")
        start = time.perf_counter()
        ix.find("why does it not steer " * 5000)
        self.assertLess(time.perf_counter() - start, 0.5)

    def test_languages_without_capitals_or_with_their_own(self):
        ix = search.Index({"a": ["IŞIK ÇOK PARLAK"], "b": ["Ekran kapanıyor"], "u": ["یہ خود کیوں نہیں مڑتا"], "g": ["ટ્રેક્ટર સીધું ચાલતું નથી"], "j": ["自動操舵が入らない"]})
        for text, i in (("ışık çok parlak", "a"), ("isik cok parlak", "a"), ("یہ کیوں نہیں مڑتا", "u"), ("ટ્રેક્ટર ચાલતું નથી", "g"), ("操舵が入りません", "j")):
            self.assertEqual(ix.find(text)[0][0], i, text)

    def test_other_scripts(self):
        ix = search.Index({"steer": ["为什么不转向", "自动转向打不开"], "wifi": ["怎么连接无线网络"], "ta": ["ஏன் திருப்பவில்லை"], "ru": ["Почему не рулит трактор"]})
        for text, i in (("它为什么不自动转向", "steer"), ("连接网络", "wifi"), ("ஏன் திருப்பவில்லை", "ta"), ("не рулит", "ru")):
            self.assertEqual(ix.find(text)[0][0], i, text)


@unittest.skipUnless(noise, "numpy is not there")
class Noise(unittest.TestCase):
    def test_distance(self):
        n = noise.cab(1, seed=1)
        self.assertAlmostEqual(math.sqrt(sum(v * v for v in n) / len(n)), 1, places=3)
        speech = array.array("h", (int(6000 * math.sin(i / 8)) for i in range(noise.RATE)))
        for db in (15, 8, 0):
            x = noise.mix(speech, n, db)
            self.assertEqual(len(x), 2 * noise.RATE)
            before = noise.loudness([v / 32768 for v in x[:7000]])
            self.assertAlmostEqual(20 * math.log10(6000 / 32768 / math.sqrt(2) / before), db, delta=2.5)

    def test_silence_and_quiet(self):
        self.assertEqual(set(noise.mix(array.array("h", [0] * 100), [1.0], 8)), {0})
        self.assertEqual(noise.mix(array.array("h", [5, -5]), [1.0], None)[noise.RATE // 2], 5)
        self.assertEqual(noise.loudness([]), 0)

    def test_to_16_khz(self):
        for tone, kept in ((440, True), (7000, True), (10500, False)):
            x = noise.to_rate([int(9000 * math.sin(i * 2 * math.pi * tone / 22050)) for i in range(22050)], 22050)
            self.assertEqual(len(x), noise.RATE)
            self.assertEqual(abs(x[1000:-1000]).max() > 8500, kept, tone)
            self.assertTrue(kept or abs(x[1000:-1000]).max() < 50)
        self.assertEqual(len(noise.to_rate([], 22050)), 0)


class Score(unittest.TestCase):
    def test_share(self):
        self.assertEqual(score.share(0, 0), (0.0, 0.0, 1.0))
        p, low, high = score.share(17, 20)
        self.assertEqual((p, round(low, 2), round(high, 2)), (0.85, 0.64, 0.95))
        self.assertAlmostEqual(score.share(20, 20)[2], 1.0)

    def test_table(self):
        rows = [{"lang": "hu", "noise": 8, "id": "a", "found": f} for f in (["a", "b"], ["b", "a"], ["b", "c", "d", "a"], [])]
        t = score.table(rows)[("hu", 8)]
        self.assertEqual((t["of"], t["first"], t["three"], t["good"]), (4, 1, 2, False))
        self.assertGreater(t["high"] - t["low"], 0.7)       # one question said four times is still one question


if __name__ == "__main__":
    unittest.main()
