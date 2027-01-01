"""Reading aloud: what is said of a text, the process that says it, and the libraries that are called.

The last part needs ONNX Runtime and eSpeak NG, as Debian has them (libonnxruntime1.21, libespeak-ng1), or elsewhere:
AOA_RUNTIME, AOA_ESPEAK and AOA_DATA name the two libraries and the folder with eSpeak NG's data. Without them it is left out."""
import array
import base64
import ctypes
import json
import os
import pathlib
import re
import struct
import sys
import tempfile
import threading
import time
import unittest

TOP = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(TOP / "service"))
from aoa import aloud, cloud, helper, local, serve, texts, voice  # noqa: E402

KNOW = TOP / "knowledge"
OS_UI = TOP.parent / "AgOpenOS/rootfs/usr/share/aow/ui"
APP_UI = TOP.parent / "AgOpenWeb/Shared/AgOpenWeb.RemoteServer/wwwroot/i18n"
LIBS = {k: os.environ[n] for k, n in (("runtime", "AOA_RUNTIME"), ("espeak", "AOA_ESPEAK"), ("data", "AOA_DATA")) if n in os.environ}


def loads(name):
    try:
        ctypes.CDLL(name)
        return True
    except OSError:
        return False


class Pieces(unittest.TestCase):
    def test_sentences(self):
        for text, said in (("Look at it. Then touch NTRIP!", ["Look at it.", "Then touch NTRIP!"]),
                           ("Gain: 14 → 36", ["Gain: 14, 36."]),
                           ("Open „Network IO” – at the left / right.", ["Open Network IO, at the left, right."]),
                           ("the driver's Network E/S", ["the driver's Network E S."]),
                           ("first line\nsecond line", ["first line.", "second line."]),
                           ("先看作业前检查。再点NTRIP。", ["先看作业前检查。", "再点NTRIP。"]),
                           ("2.4 bar", ["2.4 bar."]), (" … \n ! ", []), ("", []),
                           ("One moment…", ["One moment."]), ("Touch ▶ and wait...", ["Touch and wait."]), ("Gain (left) is 80%.", ["Gain, left, is 80%."]), ("It works (since May).", ["It works, since May."])):
            self.assertEqual(aloud.sentences(text), said)

    def test_foreign_names_as_they_are_said(self):
        words = {"AB": "ábé", "RTK": "ertéká", "WiFi": "vifi", "ISO": "izo", "ISO-XML": "izo iksz em el", "pendrive": "pendrájv"}
        for text, said in (("az AB gomb", "az ábé gomb."), ("RTK-val, WiFin, WiFihez", "ertékával, vifin, vifihez."), ("RTK-áthidalás", "ertéká-áthidalás."), ("ISO-XML-ből", "izo iksz em elből."),
                           ("ABC, xAB, AB2, ISOBUS", "ABC, xAB, AB2, ISOBUS."), ("Pendrive: pendrive-ot, pendrive-ról", "pendrájv: pendrájvot, pendrájvról."), ("„AB”", "ábé."), ("をABで", "をábéで."), ("ab rtk wifi", "ab rtk wifi.")):
            self.assertEqual(aloud.sentences(text, words), [said])

    def test_units_as_they_are_said(self):
        hu = {"km/h": ["kilométer per óra", "kmh"], "cm": ["centiméter"], "m": ["méter"], "m²": ["négyzetméter"], "%": ["százalék"], "°": ["fok"], "°C": ["celsius fok"], "kg/ha": ["kilogramm per hektár"], "in": ["hüvelyk"], "ha": ["hektár"]}
        for text, said in (("8–12 km/h-val menj.", "8–12 kilométer per órával menj."), ("5 cm-rel, 40%-kal, 40 %", "5 centiméterrel, 40 százalékkal, 40 százalék."), ("10 g 1 m²-en", "10 g 1 négyzetméteren."),
                           ("15 °C alatt, 90°-ban", "15 celsius fok alatt, 90 fokban."), ("a kg/ha szám", "a kilogramm per hektár szám."), ("12 V-os", "12 voltos."), ("V aljzat", "V aljzat."),
                           ("4 in 5 mm x2", "4 in 5 mm x2."), ("3 m 2 cm/s, ha 10 mért", "3 méter 2 cm s, ha 10 mért.")):
            self.assertEqual(aloud.sentences(text, {"#V": "volt"}, units=hu), [said])
        for text, said in (("Patinaj %12, en çok 10-15 %.", "Patinaj yüzde 12, en çok yüzde 10-15."), ("5 % kadar", "yüzde 5 kadar."), ("%0,5", "yüzde 0,5.")):
            self.assertEqual(aloud.sentences(text, None, units={"%": ["yüzde"]}), [said])
        self.assertEqual(aloud.sentences("约10%。", None, units={"%": ["%", "百分之"]}), ["约百分之10。"])
        self.assertEqual(aloud.sentences("About 8 km/h, or 10°C.", None, units={"km/h": "kilometres per hour", "°C": ["degrees Celsius"]}), ["About 8 kilometres per hour, or 10 degrees Celsius."])

    def test_no_sign_of_a_unit_is_left_in_any_answer(self):
        """"5 км/ч" was said as "5 km ch", "5 km/t" as "5 km t", and the % of Chinese and Japanese, where no space follows, not at all."""
        left = re.compile(r"(?<=\d)\s?(?:(?:[cmk]?m|k?g|ha|см|мм|км|м|кг|г|т|л)[²³]?(?:[ /](?:h|t|u|ha|m²|ч|год|га|м²))?|%|°\w?|℃)(?![^\W\u0900-\u0dff\u2e80-\u9fff]|['’])")
        spelling = texts.read(KNOW / "spoken.json")
        for file in sorted((KNOW / "lang").glob("*.json")):
            units = texts.read(KNOW / "sums" / file.name)["units"]
            for i, e in texts.read(file).items():
                said = " ".join(aloud.sentences(e["answer"], spelling.get(file.stem), units=units))
                self.assertIsNone(m := left.search(said), (file.stem, i, m and said[max(0, m.start() - 20):m.end() + 9]))

    def test_a_quick_voice_says_the_first_sentence_whole(self):
        text = "Look whether the antenna sees the sky, and whether its cable is plugged in, and whether the light is on."
        self.assertEqual((len(aloud.sentences(text)), aloud.sentences(text, first=aloud.PIECE)), (2, [text]))

    def test_long_ones_are_cut_and_nothing_is_lost(self):
        for text in ("one two three, " * 30, "word " * 200, "x" * 700, "左边，" * 200, "左边" * 200, "word " * 40 + "左边、" * 40):
            pieces = aloud.sentences(text)
            self.assertLessEqual(max(map(aloud.size, pieces)), aloud.PIECE + 1)
            self.assertEqual("".join("".join(pieces).split()).rstrip("."), "".join(text.split()))

    def test_the_first_words_come_soon(self):
        pieces = aloud.sentences("Look whether the antenna sees the sky, and whether its cable is plugged in, and whether the light is on. Then look whether the antenna sees the sky, and whether its cable is plugged in.")
        self.assertEqual([len(p) for p in pieces], [38, 65, 80])

    def test_every_answer_is_short_enough_for_the_way_to_the_page(self):
        for file in sorted((KNOW / "lang").glob("*.json")):
            for i, e in texts.read(file).items():
                pieces = aloud.sentences(e["answer"])
                self.assertTrue(pieces, (file.stem, i))
                self.assertLessEqual(max(map(aloud.size, pieces)), aloud.PIECE + 1, (file.stem, i))


class Chinese(unittest.TestCase):
    def test_numbers(self):
        for digits, said in (("0", "零"), ("7", "七"), ("10", "十"), ("14", "十四"), ("20", "二十"), ("105", "一百零五"), ("110", "一百一十"), ("2004", "二千零四"), ("9999", "九千九百九十九"),
                             ("2.45", "二点四五"), ("12345", "一二三四五"), ("0.5", "零点五")):
            self.assertEqual(voice.number(digits), said)


class Voices(unittest.TestCase):
    """knowledge/voices.json, and the pronunciations beside it"""
    ALL = texts.read(KNOW / "voices.json")

    def test_every_language_has_its_voice(self):
        self.assertEqual(sorted(self.ALL["languages"]), sorted(p.stem for p in (KNOW / "lang").glob("*.json")))
        self.assertEqual({v["voice"] for v in self.ALL["languages"].values()}, set(self.ALL["voices"]))

    def test_the_patterns_for_the_letters_are_patterns(self):
        for lang, v in self.ALL["languages"].items():
            for old, new in v.get("letters", []):
                self.assertNotRegex(re.sub(old, new, "a"), r"\\", lang)

    def test_every_language_says_the_names_its_own_way(self):
        words = texts.read(KNOW / "spoken.json")
        self.assertEqual(sorted(words), sorted(self.ALL["languages"]))
        for lang, all_ in words.items():
            for word, said in all_.items():
                self.assertEqual((word, said), (word.strip(), said.strip()), lang)
                self.assertTrue(word and said and word != said, (lang, word))
                self.assertIn(said, aloud.sentences("-12" if word == "#-" else f"12 {word[1:]}" if word[0] == "#" else word, all_)[0], (lang, word))

    def test_a_minus_is_said_and_a_range_has_none(self):
        """"-2 °C" was read as "2 degrees": of the frost nothing was heard."""
        words, units = texts.read(KNOW / "spoken.json"), {"°C": ["degrees"], "cm": ["centimetres"], "°": ["degrees"]}
        for lang, text, want in (("en", "Below -2 °C.", "Below minus 2 degrees."), ("en", "-1.2° now.", "minus 1.2 degrees now."), ("hu", "A dőlés \u22123 cm.", "A dőlés mínusz 3 centimetres."), ("en", "(-28, bare skin)", "minus 28, bare skin."),
                                 ("en", "5-6 cm deep, 10 -12 too.", "5-6 centimetres deep, 10 -12 too."), ("en", "Tyre 12.4-28.", "Tyre 12.4-28.")):
            self.assertEqual(" ".join(aloud.sentences(text, words[lang], units=units)).strip(" ,"), want, text)

    def test_a_dot_in_the_middle_is_no_end(self):
        """"Hver 21. dag" was cut behind the dot, and so was "pr. hektar"."""
        words = texts.read(KNOW / "spoken.json")
        for lang, text in (("no", "Hver 21. dag er passe."), ("de", "Am 21. Juni ist er am längsten."), ("fi", "Noin 21. kesäkuuta."), ("hu", "Ha a 33. napig nem jön."), ("da", "3 liter pr. hektar."), ("sk", "Okolo 21. júna.")):
            self.assertEqual(len(aloud.sentences(text, words[lang], first=160)), 1, text)
        self.assertEqual(aloud.sentences("3 liter pr. hektar.", words["da"]), ["3 liter per hektar."])
        for lang, text in (("de", "Alle 10 bis 14. Danach warten."), ("en", "It is 21. Turn it."), ("gu", "5 થી 35. માઉન્ટેડ છે."), ("da", "Det er nr. 5. Vend den.")):
            self.assertEqual(len(aloud.sentences(text, words[lang], first=160)), 2, text)

    def test_every_voice_can_be_fetched_and_checked(self):
        for name, v in self.ALL["voices"].items():
            self.assertTrue(v["licence"] and v["credit"], name)
            self.assertIs(type(v["quick"]), bool, name)
            for f in v["files"]:
                self.assertRegex(f["url"], "^https://", name)
                self.assertRegex(f["sha256"], "^[0-9a-f]{64}$", name)
                self.assertRegex(f["name"], r"^[\w.-]+$", name)
                self.assertGreater(f["size"], 0, name)


# Stands for voice.py: answers each line as the test wants it, and counts how often it was started.
STAND_IN = '''import json, os, struct, sys, time
about = json.loads(sys.argv[1])
with open(os.path.join(about["folder"], "starts"), "a") as f: f.write("x")
for line in sys.stdin.buffer:
    text = line.decode().strip()
    if "die" in text: sys.exit(1)
    if "wait" in text: time.sleep(30)
    sound = b"" if "mute" in text else b"RIFF" + text.encode()
    sys.stdout.buffer.write(struct.pack("<I", len(sound)) + sound); sys.stdout.buffer.flush()
'''


class StandIn(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(t.cleanup)
        self.folder = pathlib.Path(t.name)
        (self.folder / "say.py").write_text(STAND_IN)
        for name, value in (("START", [sys.executable, str(self.folder / "say.py")]), ("IDLE", aloud.IDLE), ("WAIT", aloud.WAIT)):
            self.addCleanup(setattr, aloud, name, getattr(aloud, name))
            setattr(aloud, name, value)
        self.reader = aloud.Reader()
        self.addCleanup(self.reader.stop)

    def starts(self):
        return len((self.folder / "starts").read_text())

    def about(self, **more):
        return {"folder": str(self.folder)} | more


class Process(StandIn):
    def test_one_process_for_one_answer(self):
        self.reader.wake(self.about())
        self.assertEqual([self.reader.say(self.about(), s) for s in ("egy", "kettő\nhárom")], [b"RIFFegy", "RIFFkettő három".encode()])
        self.assertEqual(self.starts(), 1)
        self.reader.say(self.about(who=1), "x")     # another voice
        self.assertEqual(self.starts(), 2)

    def test_it_leaves_the_memory(self):
        aloud.IDLE = 0.3
        self.reader.say(self.about(), "x")
        process = self.reader.process
        self.assertTrue(self.reader.has(self.about()) and self.reader.holds())
        end = time.monotonic() + 10
        while self.reader.process and time.monotonic() < end:
            time.sleep(0.05)
        self.assertEqual((self.reader.process, self.reader.holds()), (None, 0))
        self.assertIsNotNone(process.poll())

    def test_when_it_fails(self):
        for text in ("mute", "die"):
            with self.assertRaisesRegex(cloud.Away, "failed"):
                self.reader.say(self.about(), text)
        self.assertEqual(self.reader.say(self.about(), "again"), b"RIFFagain")
        aloud.WAIT = 0.5
        with self.assertRaisesRegex(cloud.Away, "failed"):
            self.reader.say(self.about(), "wait")
        self.assertIsNone(self.reader.process)

    def test_stopped_while_it_says_something(self):
        self.reader.say(self.about(), "x")
        threading.Timer(0.3, self.reader.stop).start()
        start = time.monotonic()
        with self.assertRaisesRegex(cloud.Away, "failed"):
            self.reader.say(self.about(), "wait")
        self.assertLess(time.monotonic() - start, 5)


@unittest.skipUnless(OS_UI.exists() and APP_UI.exists(), "AgOpenOS and AgOpenWeb are not beside this folder")
class Service(StandIn):
    """The same, asked as the page asks."""

    def setUp(self):
        super().setUp()
        self.where = self.folder / "speech.json"
        self.where.write_text(json.dumps({"voices": str(self.folder / "voices")}))
        self.h = helper.Helper(str(KNOW), str(OS_UI), str(APP_UI), str(self.where))
        self.addCleanup(self.h.reader.stop)
        self.h.voices = {"voices": {"v": {"files": [{"name": "a.bin", "size": 3}]}}, "languages": {"hu": {"voice": "v", "say": "hu", "who": 0}}}
        (self.folder / "voices/v").mkdir(parents=True)
        (self.folder / "voices/v/a.bin").write_bytes(b"abc")
        self.free = 10 ** 9
        self.addCleanup(setattr, local, "free", local.free)
        local.free = lambda spare, memory=None: self.free >= spare

    def ask(self, **req):
        return serve.answer(self.h, json.dumps({"lang": "hu", "do": "say", "text": "Egy. Kettő.", "at": 0} | req).encode())

    def test_sentence_by_sentence(self):
        a, b = self.ask(), self.ask(at=1)
        self.assertEqual([(base64.b64decode(x["sound"]), x["left"]) for x in (a, b)], [(b"RIFFEgy.", 1), ("RIFFKettő.".encode(), 0)])
        self.assertEqual((self.ask(at=2), self.ask(at=-1), self.ask(text="...")), ({"left": 0},) * 3)
        self.assertEqual(self.ask(text="mute"), {"sorry": "failed"})

    def test_the_voice_gets_what_the_lists_say(self):
        text = "Az AB vonal kell hozzá, és a határ is, és a kiválasztott vonal is, meg még valami."
        self.assertEqual(self.ask(text=text)["left"], 1)            # a slow voice: the first piece is cut to begin soon
        self.h.voices["voices"]["v"]["quick"] = True
        self.h.voices["languages"]["hu"]["letters"] = [["i", "iʲ"]]
        a = self.ask(text=text)
        self.assertEqual((base64.b64decode(a["sound"]).decode(), a["left"]), ("RIFF" + text.replace("AB", "ábé"), 0))
        self.assertEqual(json.loads(self.h.reader.process.args[-1])["letters"], [["i", "iʲ"]])

    def test_what_is_no_request(self):
        for bad in ({"text": None}, {"text": ["x"]}, {"at": None}, {"at": "0"}, {"at": True}, {"at": 0.5}, {"lang": "de"}, {"lang": None}, {"lang": ["hu"]}):
            self.assertEqual(self.ask(**bad), {"error": "unknown"}, bad)

    def test_only_with_a_voice_and_enough_memory(self):
        self.assertTrue(self.ask(do="open")["aloud"])
        self.assertFalse(self.ask(do="open", lang="de")["aloud"])
        self.free = aloud.SPARE - 1
        self.assertFalse(self.ask(do="open")["aloud"])
        self.free = aloud.SPARE
        self.ask()
        self.free = 0               # it holds the memory itself: it may go on
        self.assertEqual((self.ask(do="open")["aloud"], self.ask(at=1)["left"]), (True, 0))
        self.h.reader.stop()
        self.free = 10 ** 9
        (self.folder / "voices/v/a.bin").write_bytes(b"ab")       # not all of it was fetched
        self.assertEqual((self.ask(do="open")["aloud"], self.ask()), (False, {"error": "unknown"}))
        for text in ("{", "[]", "{}", '{"voices": 5}'):
            self.where.write_text(text)
            self.assertEqual((self.ask(do="open")["aloud"], self.ask()), (False, {"error": "unknown"}), text)

    def test_hearing_comes_first(self):
        self.ask()
        self.ask(do="hear", sound="")
        self.assertIsNone(self.h.reader.process)
        with self.h.hearing:
            self.assertEqual(self.ask(), {"sorry": "failed"})
            self.assertIsNone(self.h.reader.process)
        self.assertIn("sound", self.ask())


def proto(*fields):
    """ONNX files are protocol buffers: (number, whole number | bytes | text), one after the other."""
    def whole(n):
        out = b""
        while n > 127:
            out, n = out + bytes([n & 127 | 128]), n >> 7
        return out + bytes([n])
    out = b""
    for number, value in fields:
        if isinstance(value, int):
            out += whole(number << 3) + whole(value)
        else:
            value = value.encode() if isinstance(value, str) else value
            out += whole(number << 3 | 2) + whole(len(value)) + value
    return out


def net(path, inputs, nodes, output):
    """inputs: {name: 1 (float) or 7 (int64)}; nodes: (what, takes, gives, {name: whole number})"""
    named = lambda name, kind: proto((1, name), (2, proto((1, proto((1, kind))))))
    graph = [(1, proto(*((1, x) for x in takes), (2, gives), (4, what), *((5, proto((1, n), (3, v), (20, 2))) for n, v in more.items()))) for what, takes, gives, more in nodes]
    path.write_bytes(proto((1, 8), (7, proto(*graph, (2, "g"), *((11, named(n, k)) for n, k in inputs.items()), (12, named(output, 1)))), (8, proto((1, ""), (2, 13)))))


@unittest.skipUnless(loads(LIBS.get("runtime", voice.RUNTIME)) and loads(LIBS.get("espeak", voice.ESPEAK)), "no ONNX Runtime and eSpeak NG")
class Libraries(unittest.TestCase):
    """The real libraries, with networks so small that one knows what must come out."""

    def setUp(self):
        t = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(t.cleanup)
        self.folder = pathlib.Path(t.name)

    def piper(self, ids, **more):
        net(self.folder / "v.onnx", {"input": 7, "input_lengths": 7, "scales": 1}, [("Cast", ["input"], "output", {"to": 1})], "output")
        (self.folder / "v.onnx.json").write_text(json.dumps({"audio": {"sample_rate": 22050}, "espeak": {"voice": "en-us"}, "num_speakers": 1, "phoneme_id_map": ids,
                                                             "inference": {"noise_scale": 0.6, "length_scale": 1, "noise_w": 0.8}} | more, ensure_ascii=False), encoding="utf-8")

    def test_letters_go_through_the_network(self):
        self.piper({"^": [1], "$": [2], "_": [0], "h": [3], "ə": [4], "l": [5], "o": [6], "ʊ": [7], "!": [8], ",": [9], " ": [10]})
        v = voice.load(str(self.folder), **LIBS)
        self.assertEqual(v.sounds.write("Hello, hello!").replace("ˈ", "").replace("ˌ", ""), "həloʊ, həloʊ!")
        for _ in range(3):
            samples, rate = v.say("Hello!")
            self.assertEqual(([int(x) for x in samples], rate), ([1, 0, 3, 0, 4, 0, 5, 0, 6, 0, 7, 0, 8, 0, 2], 22050))
        self.assertEqual(len(v.say("")[0]), 0)

    def test_two_vowels_that_the_voice_learnt_as_one(self):
        self.piper({"^": [1], "$": [2], "_": [0], "h": [3], "ə": [4], "l": [5], "o": [6], "ʊ": [7], "!": [8], "oʊ": [9]}, vowel_clusters=[["a", "ɪ"], ["o", "ʊ"]])
        self.assertEqual([int(x) for x in voice.load(str(self.folder), **LIBS).say("Hello!")[0]], [1, 0, 3, 0, 4, 0, 5, 0, 9, 0, 8, 0, 2])

    def test_letters_as_a_newer_espeak_writes_them(self):
        self.piper({"^": [1], "$": [2], "_": [0], "h": [3], "ə": [4], "l": [5], "o": [6], "ʊ": [7], "!": [8], "ʲ": [9]})
        self.assertEqual([int(x) for x in voice.load(str(self.folder), letters=[["(l)(?=ˈ?o)", "\\1ʲ"], ["ʊ", ""]], **LIBS).say("Hello!")[0]], [1, 0, 3, 0, 4, 0, 5, 0, 9, 0, 6, 0, 8, 0, 2])

    def test_words_of_other_languages_and_signs(self):
        self.piper({"^": [1], "$": [2], "_": [0]})
        v = voice.load(str(self.folder), "hu", **LIBS)
        said = v.sounds.write("Nézd meg: be van-e kapcsolva az NTRIP? 2.4 fok.")
        self.assertNotIn("(", said)
        self.assertEqual([c for c in said if c in ".,:;?!"], [":", "?", "."])

    def test_chinese(self):
        self.piper({"^": [1], "$": [2], "_": [0], "ni": [3], "3": [4], "hao": [5], "。": [6], "shi": [7], "2": [8], "，": [9]})
        (self.folder / "lexicon.txt").write_text("你好 ni 3 _ hao 3 _\n你 ni 3 _\n十 shi 2 _\n", encoding="utf-8")
        v = voice.load(str(self.folder), "", **LIBS)
        self.assertEqual([int(x) for x in v.say("你好，你‧10。")[0]], [1, 3, 4, 0, 5, 4, 0, 9, 0, 3, 4, 0, 7, 8, 0, 6, 0, 2])

    def test_the_voice_that_takes_letters(self):
        """As many seconds as there are letters, and from each step to the next: the sound times the number of the step, and the number of steps added."""
        lengths = {"text_ids": 7, "style_dp": 1, "text_mask": 1}
        net(self.folder / "duration_predictor.int8.onnx", lengths, [("ReduceSum", ["text_mask"], "duration", {})], "duration")
        net(self.folder / "text_encoder.int8.onnx", {"text_ids": 7, "style_ttl": 1, "text_mask": 1}, [("Identity", ["style_ttl"], "text_emb", {})], "text_emb")
        net(self.folder / "vector_estimator.int8.onnx", {n: 1 for n in ("noisy_latent", "text_emb", "style_ttl", "latent_mask", "text_mask", "current_step", "total_step")},
            [("Mul", ["noisy_latent", "current_step"], "x", {}), ("Add", ["x", "total_step"], "denoised_latent", {})], "denoised_latent")
        net(self.folder / "vocoder.int8.onnx", {"latent": 1}, [("Flatten", ["latent"], "wav_tts", {})], "wav_tts")
        (self.folder / "tts.json").write_text('{"ae": {"sample_rate": 4, "base_chunk_size": 2}, "ttl": {"chunk_compress_factor": 3, "latent_dim": 2}}')
        ids = array.array("i", [-1]) * 65536
        for c in "<>/hu\u0301ABC":
            ids[ord(c)] = ord(c)
        (self.folder / "unicode_indexer.bin").write_bytes(ids.tobytes())
        (self.folder / "voice.bin").write_bytes(struct.pack("<6q", 2, 2, 3, 2, 1, 4) + array.array("f", range(2 * 6 + 2 * 4)).tobytes())
        v = voice.load(str(self.folder), "hu", 1, **LIBS)
        self.assertEqual([list(x.values) for x in (v.voice, v.pace)], [[6, 7, 8, 9, 10, 11], [16, 17, 18, 19]])        # those of the second speaker
        letters = len("<hu>AB") + len("</hu>")          # what it has no number for is left out
        samples, rate = v.say("A?B")
        self.assertEqual((set(samples), len(samples), rate), ({325.0}, 4 * letters, 4))
        v.steps = v.FEWER
        self.assertEqual(set(v.say("A")[0]), {15.0})

    def test_the_process_itself(self):
        self.piper({"^": [1], "$": [2], "_": [0], "h": [3]})
        reader, how = aloud.Reader(), {"folder": str(self.folder), "say": "en-us", "who": 0} | LIBS
        self.addCleanup(reader.stop)
        sound = reader.say(how, "Hello!")
        self.assertEqual((sound[:4], sound[8:16], struct.unpack("<HHIIHH", sound[20:36])), (b"RIFF", b"WAVEfmt ", (1, 1, 22050, 44100, 2, 16)))
        with self.assertRaisesRegex(cloud.Away, "failed"):
            reader.say(how | {"folder": str(self.folder / "none")}, "Hello!")

    def test_faults_are_told(self):
        with self.assertRaises(OSError):
            voice.Runtime(LIBS.get("runtime", voice.RUNTIME), 1).net(str(self.folder / "none.onnx"))
        self.piper({"^": [1], "$": [2], "_": [0]})
        with self.assertRaisesRegex(OSError, "xx-none"):
            voice.load(str(self.folder), "xx-none", **LIBS)


class Sound(unittest.TestCase):
    def test_as_loud_as_it_goes(self):
        w = voice.wav(array.array("f", [0, 0.1, -0.05]), 22050)
        self.assertEqual((struct.unpack("<3h", w[44:]), struct.unpack("<I", w[4:8])[0], struct.unpack("<I", w[40:44])[0]), ((0, 30000, -15000), len(w) - 8, 6))

    def test_44100_becomes_22050(self):
        w = voice.wav(array.array("f", [1, 1, -1, -1, 0.5, 0.5, 0]), 44100)
        self.assertEqual((struct.unpack("<3h", w[44:]), struct.unpack("<I", w[24:28])[0]), ((30000, -30000, 15000), 22050))


if __name__ == "__main__":
    unittest.main()
