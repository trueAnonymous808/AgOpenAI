"""Fast checks: python tests/parts.py

With the other two programs beside this folder, the names in the answers are checked against their texts too."""
import array
import base64
import http.server
import io
import json
import math
import os
import pathlib
import re
import shutil
import socket
import struct
import subprocess
import sys
import tempfile
import threading
import time
import tracemalloc
import unittest

TOP = pathlib.Path(__file__).resolve().parent.parent
sys.path[:0] = [str(TOP / "service"), str(TOP / "trial")]
import score  # noqa: E402
from aoa import cloud, findings, helper, joints, local, name, rules, search, serve, steer, texts  # noqa: E402
try:
    import noise  # the trial needs numpy, the product does not
except ImportError:
    noise = None

KNOW = TOP / "knowledge"
ENTRIES = texts.read(KNOW / "entries.json")
IDS = [e["id"] for e in ENTRIES]
LANGS = "bg cs da de en es et fi fr gu hr hu it ja lt lv nl no pl pt pt-BR ro ru sk sl sr sv ta tr uk ur vi zh-Hans".split()
PAGES = {"program", "ready", "wifi", "mobile", "wired", "screen", "region", "fields", "worklog", "usb", "together", "update", "service", "test", "power"}
OS_UI = TOP.parent / "AgOpenOS/rootfs/usr/share/aow/ui"
APP_UI = TOP.parent / "AgOpenWeb/Shared/AgOpenWeb.RemoteServer/wwwroot/i18n"


def index(lang):
    return search.Index({i: e["ask"] for i, e in texts.load(KNOW, lang).items()}, [e["id"] for e in ENTRIES if e["topic"] in helper.PROGRAM])


class Knowledge(unittest.TestCase):
    def test_entries(self):
        self.assertEqual(len(IDS), len(set(IDS)))
        self.assertLessEqual({e["page"] for e in ENTRIES}, PAGES)

    def test_every_language_has_every_entry(self):
        for folder in ("lang", "why", "panel"):
            self.assertEqual(sorted(p.stem for p in (KNOW / folder).glob("*.json")), sorted(LANGS), folder)
        for lang in LANGS:
            know = texts.load(KNOW, lang)
            self.assertEqual(list(know), IDS, lang)
            for folder in ("why", "panel"):
                self.assertEqual(list(texts.read(KNOW / folder / f"{lang}.json")), list(texts.read(KNOW / folder / "en.json")), (lang, folder))
            panel = texts.read(KNOW / "panel" / f"{lang}.json")
            self.assertTrue(all(t.strip() == t and t for t in panel.values()), lang)
            self.assertLess(len(panel["say"]), 32, lang)        # it stands on a button
            self.assertIn("Cloudflare", panel["consent"], lang)
            self.assertLess(len(panel["name"]), 48, lang)       # these, too
            self.assertLess(len(panel["name-off"]), 48, lang)
            if lang in ("de", "en", "hu", "pl", "uk", "ro", "tr"):      # it is called by the name that the machine finds again
                self.assertEqual([name.called(re.split("[:：]", panel["name"])[-1]), "“" in panel["name-why"] or "„" in panel["name-why"] or "«" in panel["name-why"]], ["", True], lang)
            # Serbian is written in Latin letters here, as in both programs.
            self.assertEqual(bool(re.search("[\u0400-\u04ff]", " ".join(panel.values()))), lang in ("bg", "ru", "uk"), lang)
            for i, e in know.items():
                self.assertGreaterEqual(len(e["ask"]), 3, (lang, i))
                self.assertTrue(all(a.strip() == a and (1 if lang in ("ja", "zh-Hans") else 2) < len(a) < 130 for a in e["ask"]), (lang, i))

    def test_no_step_is_missing_where_a_life_hangs_on_it(self):
        """The breathing is looked at for 10 seconds; 30 minutes before and 30 after the pump; 80, 70, 65 and 50 degrees in the hay."""
        steps = {"unconscious": ["10"], "cpr": ["5", "6"], "slurry-gas": ["30", "30"], "hay-heating": ["50", "65", "70", "80"]}
        for lang in LANGS:
            know = texts.load(KNOW, lang)
            self.assertEqual({i: sorted(re.findall(r"\d+", know[i]["answer"])) for i in steps}, steps, lang)

    def test_answers_are_short_and_name_the_same_things(self):
        en = texts.load(KNOW, "en")
        for lang in LANGS:
            for i, e in texts.load(KNOW, lang).items():
                if "answer" in e:
                    size = lambda t: len(texts.MARK.sub("x" * 12, t))
                    self.assertLess(size(e["answer"]), (540 if i in ("unconscious", "choking", "choking-baby", "slurry-gas") else 390) if lang == "en" else max(330, 1.5 * size(en[i]["answer"])), (lang, i))
                    self.assertLessEqual(set(texts.marks(en[i]["answer"])), set(texts.marks(e["answer"])), (lang, i))
                    self.assertNotRegex(texts.MARK.sub("", e["answer"]).replace("{clock}", "" if i == "chat-time" else "{clock}"), r"[{}<>]", (lang, i))
    @unittest.skipUnless(OS_UI.exists() and APP_UI.exists(), "AgOpenOS and AgOpenWeb are not beside this folder")
    def test_names_stand_in_both_programs(self):
        for lang in LANGS:
            app = texts.app_names(str(APP_UI), lang)
            own = texts.os_names(str(OS_UI), lang)
            for i, e in texts.load(KNOW, lang).items():
                if "answer" in e:
                    self.assertIsNotNone(texts.fill(e["answer"], own, app), (lang, i, texts.marks(e["answer"])))
            for code, text in (texts.read(KNOW / f"why/{lang}.json") if (KNOW / f"why/{lang}.json").exists() else {}).items():
                self.assertIsNotNone(texts.fill(text, own, app), (lang, code))


class Questions(unittest.TestCase):
    def test_all_are_there(self):
        spoken, typed, third = (texts.read(TOP / f"trial/{name}.json") for name in ("questions", "questions-all", "questions-third"))
        self.assertEqual({tuple(sorted(asked)) for asked in spoken.values()}, {tuple(sorted(spoken["en"]))})
        first = [i for i in IDS if i in typed["en"]]        # the subjects of the first release; the later ones are asked in mind/exam/wide.json
        self.assertLessEqual(set(spoken["en"]), set(first))
        self.assertEqual({lang: sorted(asked) for lang, asked in typed.items()}, {lang: sorted(first) for lang in ("en", "hu")})
        self.assertEqual({lang: sorted(asked) for lang, asked in third.items()}, {lang: sorted(first[1::3]) for lang in LANGS if lang not in typed})
        wide = texts.read(TOP / "mind/exam/wide.json")
        self.assertEqual({lang: len(set(w["asked"]) & set(IDS) - set(first)) for lang, w in wide.items()}, {lang: 60 for lang in LANGS})
        plain = lambda q: "".join(c for c in q.casefold() if c.isalnum())
        for lang, asked in [*spoken.items(), *typed.items(), *third.items()]:
            know = {plain(a) for e in texts.load(KNOW, lang).values() for a in e["ask"]}
            same = know & {plain(q) for q in asked.values()}
            # Two who do not know of each other write a short question the same way now and then; more would prove nothing.
            self.assertLessEqual(len(same), 2 if asked is third.get(lang) else 0, (lang, same))

    def test_every_language_of_the_trial_has_a_voice(self):
        self.assertEqual(set(texts.read(TOP / "trial/questions.json")), set(texts.read(TOP / "trial/downloads.json")["voices"]))


class Meant(unittest.TestCase):
    """What the page's network understood, and what the helper makes of it."""
    @classmethod
    def setUpClass(cls):
        cls.h = helper.Helper(str(KNOW), str(TOP / "none"), str(TOP / "none"))

    def setUp(self):
        self.k = {"shown": {i: {"id": i, "ask": [i], "page": "program", "topic": e["topic"], "en": False, "parts": [["x", False]]} for i, e in zip(IDS, ENTRIES)}, "why": {}, "app": {}, "also": {}}

    def meant(self, sure, **more):
        return self.h._meant(self.k, {"sure": sure} | more, {})

    def test_clear(self):
        a = self.meant([["weaves", 0.8], ["slow-steer", 0.1], ["unknown", 0.05], ["wifi", 0.01]])
        self.assertEqual((a["answer"]["id"], [t["id"] for t in a["hits"]]), ("weaves", ["slow-steer"]))

    def test_not_clear(self):
        a = self.meant([["weaves", 0.4], ["slow-steer", 0.3], ["more", 0.2], ["beside-line", 0.05]])
        self.assertNotIn("answer", a)
        self.assertEqual([t["id"] for t in a["hits"]], ["weaves", "slow-steer", "beside-line"])

    def test_does_not_know(self):
        a = self.meant([["unknown", 0.6], ["battery", 0.2], ["wifi", 0.01]])
        self.assertNotIn("answer", a)
        self.assertEqual((a["hits"], [t["id"] for t in a["near"]]), ([], ["battery"]))
        # "It did not help" with nothing before it means nothing.
        self.assertNotIn("answer", self.meant([["more", 0.9]]))
        self.assertNotIn("answer", self.meant([["same", 0.9]], after="no such entry"))

    def test_a_mere_guess_is_told_as_one(self):
        """It is asked about wine: what comes nearest has a small share, and nothing to do with it."""
        a = self.meant([["weaves", 0.2], ["unknown", 0.15], ["battery", 0.1], ["wifi", 0.01]])
        self.assertEqual((a["hits"], [t["id"] for t in a["near"]]), ([], ["weaves", "battery", "wifi"]))

    def test_nobody_is_asked_whether_he_wants_to_live(self):
        a = self.meant([["unknown", 0.6], ["chat-dark", 0.2], ["chat-sad", 0.1]])
        self.assertEqual([t["id"] for t in a["near"]], ["chat-sad"])
        self.assertEqual([t["id"] for t in self.meant([["chat-better", 0.45], ["chat-dark", 0.2]])["hits"]], ["chat-better", "chat-sad"])
        # But where it is likely, the answer comes at once.
        self.assertEqual(self.meant([["chat-dark", 0.35], ["chat-sad", 0.3]])["answer"]["id"], "chat-dark")

    def test_same_again(self):
        a = self.meant([["same", 0.9], ["wifi", 0.05]], after="weaves")
        self.assertEqual((a["answer"]["id"], a["again"]), ("weaves", True))

    def test_what_else(self):
        """Each time something else, until there is nothing left; then it says so."""
        shown, now = ["no-gps"], "no-gps"
        for _ in range(40):
            a = self.meant([["more", 0.9]], after=now, shown=shown)
            if "answer" not in a:
                break
            now = a["answer"]["id"]
            self.assertNotIn(now, shown)
            shown.append(now)
        self.assertNotIn("answer", a)
        self.assertEqual(shown[1], "satellites")
        self.assertIn("remote", shown)

    def test_old_search_without_it(self):
        for bad in (None, [], "x", [["weaves"]], [["weaves", "much"]], {"a": 1}):
            self.assertIsNone(self.meant(bad), bad)

    def test_next(self):
        for i, all_ in texts.read(KNOW / "next.json").items():
            self.assertLessEqual({i, *all_}, set(IDS))
            self.assertNotIn(i, all_)


class Texts(unittest.TestCase):
    def test_fill(self):
        self.assertEqual(texts.fill("Open {os:a}, then {app:Go on…}.", {"a": "Fields"}, {"Go on…": "Weiter…"}), "Open Fields, then Weiter.")
        self.assertIsNone(texts.fill("Open {os:gone}.", {}, {}))
        self.assertEqual(texts.load(KNOW, "xx"), {})


@unittest.skipUnless(OS_UI.exists() and APP_UI.exists(), "AgOpenOS and AgOpenWeb are not beside this folder")
class Service(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.h = helper.Helper(str(KNOW), str(OS_UI), str(APP_UI))

    def ask(self, **req):
        return serve.answer(self.h, json.dumps(req).encode())

    def test_every_answer_can_be_given(self):
        for lang in LANGS:
            all_ = [q["id"] for t in self.ask(do="open", lang=lang)["topics"] for q in t["all"]]
            self.assertEqual(sorted(all_), sorted(e["id"] for e in ENTRIES if e["topic"] != "talk"), lang)      # small talk is answered, not offered
            for i in IDS:
                a = self.ask(do="answer", lang=lang, id=i, state={"app": True})["answer"]
                self.assertNotRegex("".join(p for p, _ in a["parts"]), r"[{}<>]|undefined", (lang, i))

    def test_two_screens_in_two_languages(self):
        """Neither throws the other's language out, and a third takes the place of the one that was there first."""
        for lang in ("hu", "de", "hu", "de"):
            self.ask(do="find", text="GPS", lang=lang)
        first = [id(k) for k in self.h.kept.values()]
        self.ask(do="find", text="GPS", lang="hu"); self.ask(do="find", text="GPS", lang="de")
        self.assertEqual(([*self.h.kept], [id(k) for k in self.h.kept.values()]), (["hu", "de"], first))
        self.ask(do="find", text="GPS", lang="fr")
        self.assertEqual([*self.h.kept], ["de", "fr"])

    def test_the_page_opens_before_what_only_a_question_needs_is_ready(self):
        h, goes, made = helper.Helper(str(KNOW), str(OS_UI), str(APP_UI)), threading.Event(), search.Index
        search.Index, got = lambda *a: goes.wait(30) and made(*a), {}
        ask = lambda **req: threading.Thread(target=lambda: got.update({req["do"]: h.ask(req | {"lang": "hu"})}), daemon=True)
        try:
            (opens := ask(do="open")).start(); opens.join(15)
            self.assertIn("topics", got.get("open", {}))
            (asks := ask(do="find", text="GPS")).start(); asks.join(1)
            self.assertNotIn("find", got)                       # a question that comes sooner waits for it
            goes.set(); asks.join(30)
            self.assertTrue(got["find"]["hits"] or got["find"]["answer"])
            # And it is made ready without any question.
            h.ask({"do": "open", "lang": "de"}); end = time.monotonic() + 30
            while len(h.kept["de"].later) and time.monotonic() < end:
                time.sleep(0.05)
            self.assertFalse(h.kept["de"].later)
        finally:
            goes.set(); search.Index = made

    def test_a_very_long_text_is_cut(self):
        import time
        start = time.perf_counter()
        for do in ("find", "fit", "sum"):
            self.ask(do=do, text="5 cm left and 300 m by 200 m " * 40000, lang="en", id="sum-area", talk=True)
        self.assertLess(time.perf_counter() - start, 5)

    def test_other_languages_still_get_an_answer(self):
        for lang in ("ja", "ur", "xx", "../../x", "", None, 5, ["hu"]):
            self.assertIn("parts", self.ask(do="answer", lang=lang, id="wifi")["answer"], lang)

    def test_a_region_uses_the_words_of_its_language(self):
        self.assertIn(texts.app_names(APP_UI, "pt")["Field Tools"], json.dumps(self.ask(do="answer", lang="pt-BR", id="boundary"), ensure_ascii=False))

    def test_what_fits_now_comes_first(self):
        first = lambda **state: self.ask(do="open", lang="en", state=state)["now"][0]["id"]
        self.assertEqual(first(lost=True), "no-gps")
        self.assertEqual(first(ntrip=True, data=False), "no-ntrip")
        self.assertEqual(first(modules={"steer": False}), "modules")
        self.assertEqual(first(sim=True, lost=True), "simulator")
        self.assertEqual(first(operator=False), "grey-buttons")
        self.assertEqual(first(), "no-steer")

    def test_a_name_that_is_gone_hides_the_answer(self):
        h = helper.Helper(str(KNOW), str(OS_UI), str(APP_UI))
        names, texts.app_names = texts.app_names, lambda *a: {k: v for k, v in names(*a).items() if k != "Contour"}
        try:
            self.assertNotIn("contour", [q["id"] for t in h.ask({"do": "open", "lang": "hu"})["topics"] for q in t["all"]])
        finally:
            texts.app_names = names

    def test_a_text_that_fell_back_to_english_says_so(self):
        for lang, fell in (("ur", False), ("xx", True)):
            h = helper.Helper(str(KNOW), str(OS_UI), str(APP_UI))
            opened = h.ask({"do": "open", "lang": lang})
            for q in [*opened["now"], *(q for t in opened["topics"] for q in t["all"]), h.ask({"do": "answer", "lang": lang, "id": "line"})["answer"]]:
                self.assertEqual(q.get("en", False), fell, q)

    def test_names_changed_in_place_are_read_again(self):
        with tempfile.TemporaryDirectory() as t:
            for name, folder in (("os", OS_UI), ("app", APP_UI)):
                shutil.copytree(folder, f"{t}/{name}", ignore=lambda d, names: [n for n in names if not n.endswith((".json", "i18n.js"))])
            h = helper.Helper(str(KNOW), f"{t}/os", f"{t}/app")
            for path, key, i in ((f"{t}/app/hu.json", "Field Tools", "boundary"), (f"{t}/os/lang-hu.json", "m-wired", "modules")):
                self.assertNotIn("NEW NAME", str(h.ask({"do": "answer", "lang": "hu", "id": i})))
                pathlib.Path(path).write_text(json.dumps(texts.read(path) | {key: "NEW NAME"}), encoding="utf-8")
                self.assertIn("NEW NAME", str(h.ask({"do": "answer", "lang": "hu", "id": i})), path)

    def test_nobody_can_hold_the_line(self):
        def sent(*parts, wait=0.0):
            a, b = socket.socketpair()
            def send():
                try:
                    for p in parts:
                        a.sendall(p)
                        time.sleep(wait)
                except OSError:
                    pass
            t = threading.Thread(target=send)
            t.start()
            start = time.monotonic()
            try:
                return serve.receive(b, 0.5), time.monotonic() - start
            finally:
                b.close(); t.join(); a.close()
        self.assertEqual(sent(b'{"do":', b'"open"}\n')[0], b'{"do":"open"}\n')
        line, took = sent(*[b"x"] * 12, wait=0.1)
        self.assertIsNone(line)
        self.assertLess(took, 0.9)
        self.assertIsNone(sent(b"x" * (serve.MOST + 10) + b"\n")[0])

    @unittest.skipUnless(hasattr(socket, "AF_UNIX") and os.name == "posix", "needs unix sockets")
    def test_the_service_itself(self):
        def ask(path, tries=100):
            for _ in range(tries):
                try:
                    with socket.socket(socket.AF_UNIX) as s:
                        s.settimeout(20)
                        s.connect(path)
                        s.sendall(b'{"do":"answer","lang":"hu","id":"wifi"}\n')
                        with s.makefile("rb") as f:
                            return json.loads(f.readline())
                except (FileNotFoundError, ConnectionRefusedError):
                    time.sleep(0.1)
        run = [sys.executable, "-m", "aoa.serve"]
        for given in (False, True):
            with tempfile.TemporaryDirectory() as t, socket.socket(socket.AF_UNIX) as held:
                path, rest = f"{t}/ask.sock", [str(KNOW), str(OS_UI), str(APP_UI)]
                if given:
                    # As systemd does it: the socket is number 3, and LISTEN_PID names the process.
                    held.bind(path)
                    held.listen()
                    os.chmod(path, 0o600)
                    run = ["sh", "-c", f'exec 3<&{held.fileno()}; LISTEN_FDS=1 LISTEN_PID=$$ exec "$@"', "sh", *run]
                p = subprocess.Popen([*run, path, *rest], cwd=TOP / "service", pass_fds=[held.fileno()])
                try:
                    for _ in range(2):
                        self.assertEqual(ask(path)["answer"]["id"], "wifi", given)
                    self.assertEqual(os.stat(path).st_mode & 0o777, 0o600 if given else 0o660)
                finally:
                    p.terminate()
                    p.wait(10)
                self.assertTrue(os.path.exists(path))

    def test_broken_requests(self):
        for line, error in ((b"", "bad-request"), (b"[]", "bad-request"), (b"{", "bad-request"), (b"\xff", "bad-request"), (b"[" * 60000, "bad-request"), (b"{}", "unknown"),
                            (b'{"do":"find"}', "empty"), (b'{"do":"find","text":5}', "empty"), (b'{"do":"answer","id":["a"]}', "unknown"), (b'{"do":"answer","id":"none"}', "unknown")):
            self.assertEqual(serve.answer(self.h, line), {"error": error}, line[:20])
        self.assertEqual(self.ask(do="answer", id="no-steer", state={"app": True, "line": "yes", "modules": 5, "fix": "x"})["answer"]["code"], "unknown")
        for state in (5, [], {"modules": 5}, {"modules": []}, {"said": 5, "ago": "x", "app": 1}, {"said": "x", "ago": float("inf"), "app": 1}):
            self.assertIn("answer", self.ask(do="answer", id="no-steer", state=state), state)
            self.assertIn("now", self.ask(do="open", state=state), state)

    def test_nothing_that_was_asked_is_written_down(self):
        old, sys.stderr = sys.stderr, io.StringIO()
        try:
            broken = helper.Helper(str(KNOW), str(OS_UI / "none"), str(APP_UI))
            self.assertEqual(serve.answer(broken, b'{"do":"find","text":"secret field"}'), {"error": "internal"})
            self.assertTrue(sys.stderr.getvalue())
            self.assertNotIn("secret", sys.stderr.getvalue())
        finally:
            sys.stderr = old


@unittest.skipUnless(OS_UI.exists() and APP_UI.exists(), "AgOpenOS and AgOpenWeb are not beside this folder")
class Spoken(unittest.TestCase):
    SOUND = cloud.WEBM + b"sound" * 100

    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.where, self.got, self.gives = pathlib.Path(self.folder.name) / "address.json", [], (200, b'{"text": " Mi\xc3\xa9rt nem korm\xc3\xa1nyoz a traktor? "}')
        self.wait = threading.Event()
        self.wait.set()
        test = self

        class Far(http.server.BaseHTTPRequestHandler):
            def log_message(self, *_):
                pass

            def do_POST(self):
                test.got.append((self.path, dict(self.headers), self.rfile.read(int(self.headers["Content-Length"]))))
                test.wait.wait(10)
                status, body = test.gives
                self.send_response(status)
                self.send_header("Content-Length", str(len(body)))
                if status == 302:
                    self.send_header("Location", "/elsewhere")
                self.end_headers()
                self.wfile.write(body)
            do_GET = do_POST
        self.far = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Far)
        self.far.handle_error = lambda *_: None       # who hung up in time
        threading.Thread(target=self.far.serve_forever, daemon=True).start()
        self.addCleanup(self.far.server_close)
        self.addCleanup(self.far.shutdown)
        self.address(f"http://127.0.0.1:{self.far.server_port}/")
        self.h = helper.Helper(str(KNOW), str(OS_UI), str(APP_UI), str(self.where))

    def address(self, to):
        self.where.write_text(json.dumps({"address": to}))

    def ask(self, **req):
        return serve.answer(self.h, json.dumps({"lang": "hu", "do": "hear", "sound": base64.b64encode(self.SOUND).decode()} | req).encode())

    def test_what_was_said_gets_its_answer(self):
        a = self.ask(state={"app": True, "line": False})
        self.assertEqual((a["heard"], a["answer"]["id"], a["answer"]["code"]), ("Miért nem kormányoz a traktor?", "no-steer", "no-line"))

    def test_only_the_sound_the_language_and_a_number_go_out(self):
        secret = {"app": True, "said": "AutoSteer off: Kovacs field 47.1234 19.5678", "ago": 1, "modules": {"steer": True, "Kovacs": True}, "password": "Kovacs"}
        for _ in range(2):
            self.ask(state=secret, name="Kovacs", text="Kovacs")
        (path, head, body), (_, again, _) = self.got
        self.assertEqual((path, body), ("/v1/hear", self.SOUND))
        self.assertEqual({k.lower() for k in head}, {"accept-encoding", "connection", "content-length", "content-type", "host", "user-agent", "x-day", "x-lang"})
        self.assertRegex(head["X-Day"], "^[0-9a-f]{16}$")
        self.assertEqual((head["X-Lang"], head["User-Agent"], head["X-Day"]), ("hu", "AgOpenAI", again["X-Day"]))
        self.assertNotIn("Kovacs", str(self.got))
        self.h.day = ("2026-01-01", self.h.day[1])      # the next day it is another number
        self.ask()
        self.assertNotEqual(self.got[2][1]["X-Day"], head["X-Day"])

    def test_without_an_address_nothing_goes_out(self):
        self.assertEqual(self.ask(do="open")["speak"], "far")
        for to in ("", None, 5, ["https://x"], "ftp://x", "http://example.com", "https://", "x", "http://localhost.example.com", "http://[::1"):
            self.address(to)
            self.assertIsNone(self.ask(do="open")["speak"], to)
            self.assertEqual(self.ask(), {"error": "unknown"}, to)
        for text in ("{", "[]", "5", ""):
            self.where.write_text(text)
            self.assertEqual(self.ask(), {"error": "unknown"}, text)
        self.where.unlink()
        self.assertFalse(self.ask(do="open")["speak"])
        self.assertFalse(helper.Helper(str(KNOW), str(OS_UI), str(APP_UI)).ask({"do": "open", "lang": "hu"})["speak"])
        self.assertEqual(self.got, [])

    def test_languages(self):
        self.assertEqual(set(self.h.spoken), {"here", "far"})
        for langs in self.h.spoken.values():
            self.assertLessEqual(set(langs), set(LANGS))
        for lang in ("ta", "xx", None, 5, ["hu"], "../hu"):
            self.assertFalse(self.ask(do="open", lang=lang)["speak"], lang)
            self.assertEqual(self.ask(lang=lang), {"error": "unknown"}, lang)
        self.assertEqual(self.got, [])

    def test_what_is_not_a_recording(self):
        for sound in (None, 5, "", "%%%", "\u00e9", base64.b64encode(b"RIFF1234").decode(), base64.b64encode(cloud.WEBM + bytes(cloud.MOST)).decode()):
            self.assertEqual(self.ask(sound=sound), {"error": "bad-request"}, str(sound)[:20])
        self.assertEqual(self.got, [])
        most = base64.b64encode(cloud.WEBM + bytes(cloud.MOST - 4)).decode()
        self.assertIn("heard", self.ask(sound=most))
        self.assertLess(len(json.dumps({"do": "hear", "lang": "zh-Hans", "sound": most, "state": {"said": "x" * 900}})), serve.MOST)

    def test_why_there_is_no_text(self):
        for gives, why in (((429, b'{"error":"used-up"}'), "used-up"), ((503, b""), "failed"), ((400, b"{}"), "failed"), ((302, b""), "failed"), ((200, b"<html>Sign in</html>"), "failed"),
                           ((200, b"[]"), "failed"), ((200, b"{}"), "failed"), ((200, b"\xff\xfe"), "failed"), ((200, b'{"text": 5}'), "nothing"), ((200, b'{"text": "  "}'), "nothing"),
                           ((200, b'{"text": "' + b"x" * 9000 + b'"}'), "failed")):
            self.gives = gives
            self.assertEqual(self.ask(), {"sorry": why}, gives)
        self.assertNotIn("/elsewhere", [p for p, _, _ in self.got])
        self.gives = (200, b'{"text": "zzzz qqqq"}')
        self.assertEqual(self.ask(), {"heard": "zzzz qqqq", "hits": []})
        self.address("http://127.0.0.1:9")
        self.assertEqual(self.ask(), {"sorry": "offline"})

    def test_a_slow_connection_keeps_nobody_waiting(self):
        self.ask(do="open")          # the language is read once, which takes longer
        self.wait.clear()
        out = []
        slow = threading.Thread(target=lambda: out.append(self.ask()))
        slow.start()
        while not self.got:
            time.sleep(0.01)
        start = time.perf_counter()
        self.assertIn("answer", self.ask(do="answer", id="wifi"))
        self.assertEqual(self.ask(), {"sorry": "failed"})           # one recording at a time
        self.assertLess(time.perf_counter() - start, 1)
        self.wait.set()
        slow.join()
        self.assertIn("heard", out[0])
        self.wait.clear()
        with self.assertRaisesRegex(cloud.Away, "offline"):
            cloud.hear(f"http://127.0.0.1:{self.far.server_port}", self.SOUND, "hu", "0" * 16, wait=0.3)
        self.wait.set()


@unittest.skipUnless(OS_UI.exists() and APP_UI.exists(), "AgOpenOS and AgOpenWeb are not beside this folder")
class SpokenHere(unittest.TestCase):
    """The machine hears by itself: a stand-in for the program writes down how it was called."""
    SOUND = b"RIFF" + bytes(4000)

    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.folder = pathlib.Path(t.name)
        self.model, self.where = self.folder / "model.bin", self.folder / "speech.json"
        self.model.write_bytes(b"x")
        self.does("print('  Miért nem kormányoz\\n a traktor? ')")
        strong, local.strong = local.strong, lambda spare=1: self.enough or not spare
        self.enough = True
        self.addCleanup(setattr, local, "strong", strong)
        self.addCleanup(setattr, helper, "BACK", helper.BACK)
        helper.BACK = 0.3
        self.settings()
        self.h = helper.Helper(str(KNOW), str(OS_UI), str(APP_UI), str(self.where))

    def does(self, code):
        script = self.folder / "does.py"
        script.write_text("import json, os, sys, time\n"
                          f"json.dump([sys.argv[1:], os.path.getsize(sys.argv[-1])], open({str(self.folder / 'called.json')!r}, 'w'))\n" + code, encoding="utf-8")
        self.program = self.folder / ("hear.cmd" if os.name == "nt" else "hear")
        self.program.write_text(f'@"{sys.executable}" -X utf8 "{script}" %*\n' if os.name == "nt" else f'#!/bin/sh\nexec "{sys.executable}" -X utf8 "{script}" "$@"\n')
        self.program.chmod(0o755)

    def settings(self, **other):
        self.where.write_text(json.dumps({"program": str(self.program), "model": str(self.model), "address": "http://127.0.0.1:9"} | other))

    def ask(self, **req):
        return serve.answer(self.h, json.dumps({"lang": "hu", "do": "hear", "sound": base64.b64encode(self.SOUND).decode()} | req).encode())

    def test_a_voice_that_can_not_start_takes_no_order_with_it(self):
        """There was no memory left for the voice, and "switch the steering off" ended in "internal"."""
        def full(_):
            raise OSError(12, "Cannot allocate memory")
        self.h._voice, self.h.reader.wake = lambda lang: {"voice": "x"}, full
        self.does("print('Kapcsold ki a kormányzást.')")
        self.settings()
        self.assertEqual(self.ask(act=True).get("deed"), {"id": "steer-off", "cm": None, "sure": True})

    def test_the_memory_of_the_one_that_runs_counts_as_free_for_the_next(self):
        """With 700 to 1180 MB free the second recording was refused while the first was still being written down, and a panel opened just then could not listen at all."""
        free = [900, 0]                         # MB, and how many run
        local.strong = lambda cpu=None, memory=None, spare=local.SPARE: free[0] * 1024 - local.TAKES * free[1] >= spare
        hear, begun = local.hear, threading.Event()

        def slowly(*_, **__):
            free[1] += 1
            begun.set()
            time.sleep(0.7)
            free[1] -= 1
            return "Kapcsold ki a kormányzást.", []
        local.hear = slowly
        self.addCleanup(setattr, local, "hear", hear)
        for most, want in ((900, "Kapcsold ki a kormányzást."), (600, None)):
            free[0] = most
            begun.clear()
            out = []
            first = threading.Thread(target=lambda: out.append(self.ask(act=True)))
            first.start()
            if want:
                self.assertTrue(begun.wait(5))
                self.assertEqual(self.ask(do="open")["speak"], "here")
            self.assertEqual(self.ask(act=True).get("heard"), want, most)
            first.join()
            self.assertEqual(out[0].get("heard"), want, most)
        self.assertEqual(self.h.runs, 0)

    def test_a_number_stands_by_itself(self):
        self.does("print(' Rakd jobb felé15 centit, F9P, UM982, line right10 cm')")
        self.assertEqual(self.ask()["heard"], "Rakd jobb felé 15 centit, F9P, UM982, line right 10 cm")

    def test_it_hears_without_the_internet_and_keeps_nothing(self):
        opened, urlopen = [], cloud.OPEN.open
        cloud.OPEN.open = lambda *a, **k: opened.append(a)
        try:
            self.assertEqual(self.ask(do="open")["speak"], "here")
            a = self.ask(state={"app": True, "line": False})
        finally:
            cloud.OPEN.open = urlopen
        self.assertEqual((a["heard"], a["answer"]["code"], opened), ("Miért nem kormányoz a traktor?", "no-line", []))
        args, size = json.loads((self.folder / "called.json").read_text())
        self.assertEqual((args[:4], args[5:7], size), (["-np", "-ps", "-ng", "-t"], ["-m", str(self.model)], len(self.SOUND)))
        self.assertIn(args[4], ("1", "2"))
        self.assertFalse(os.path.exists(args[-1]))

    def test_a_word_that_was_hardly_heard_is_asked_back(self):
        # The recogniser says how sure it is of each piece of a word. "be" or "le", on or off: one sound.
        said = lambda *pieces: self.does("print('Kapcsold be a kontúrkövetést.')\nprint('Segments (1):', file=sys.stderr)\n" + "".join(
            f"sys.stderr.buffer.write({f'  [ {i}] id=  555 frame= 13 dur_idx= 1 dur_val= 1 p={p:.4f} plog=-0.5 t0= 104 t1= 112 word_start={w} {chr(34)}{t}{chr(34)}{chr(10)}'.encode()!r})\n" for i, (t, p, w) in enumerate(pieces)))
        whole = lambda be, long=0.99: (("▁K", 0.99, "true"), ("apcsold", 0.99, "false"), ("▁be", be, "true"), ("▁a", 0.4, "true"), ("▁kont", 0.99, "true"), ("úrkövetést", long, "false"), (".", 0.2, "false"))
        for pieces, sure in ((whole(0.98), True), (whole(0.57), False), (whole(0.98, 0.5), True), (whole(0.98, 0.49), False), ((), True)):          # and what it is about must not be a guess
            said(*pieces)
            a = self.ask(act=True)
            self.assertEqual((a["deed"], a.get("dim")), ({"id": "contour-on", "cm": None, "sure": sure}, None), pieces)
        # All of it was heard badly: that is told.
        said(("▁K", 0.7, "true"), ("apcsold", 0.99, "false"), ("▁be", 0.6, "true"), ("▁a", 0.7, "true"), ("▁kontúr", 0.99, "true"), ("ezt", 0.4, "false"))
        self.assertIs(self.ask(act=True)["dim"], True)

    def test_the_order_waits_while_a_call_is_looked_at(self):
        """The radio seemed to call it, and the driver spoke just then: "the helper does not answer" was the answer to a clear order."""
        self.does("time.sleep(1)\nprint('Kapcsold be a kormányzást.')")
        out = []
        radio = threading.Thread(target=lambda: out.append(self.ask(called=True)))
        radio.start()
        while not self.h.hearing.locked():
            time.sleep(0.01)
        self.assertEqual(self.ask(act=True)["deed"]["id"], "steer-on")
        radio.join()
        self.assertEqual(out, [{"called": False}])

    def test_a_yes_that_was_hardly_heard_is_no_yes(self):
        told = lambda word, p: self.does(f"print({word!r}); sys.stderr.buffer.write({f' p={p} plog=-0.5 word_start=true {chr(34)}{word}{chr(34)}{chr(10)}'.encode()!r})")
        asked = {"id": "steer-on", "cm": None}
        for word, p, got in (("Csináld.", 0.9, {"heard": "Csináld.", "deed": asked | {"sure": True}, "yes": True}), ("Csináld.", 0.6, {"sorry": "nothing"}), ("Nem.", 0.6, {"heard": "Nem.", "no": True}),
                             ("Igen.", 0.6, {"heard": "Igen.", "deed": asked | {"sure": True}, "yes": True})):
            told(word, p)
            a = self.ask(act=True, asked=asked)
            self.assertEqual({n: x for n, x in a.items() if n != "dim"}, got, (word, p))
        told("Csináld.", 0.6)
        self.assertNotEqual(self.ask(act=True).get("sorry"), "nothing")           # nothing had been asked

    def test_called_by_its_name(self):
        self.does("print('Hej, Agronica, miért nem kormányoz a traktor?')")
        a = self.ask(called=True, state={"app": True, "line": False})
        self.assertEqual((a["called"], a["heard"], a["answer"]["code"]), (True, "Miért nem kormányoz a traktor?", "no-line"))
        a = self.ask()              # the button was touched, and it is called by its name all the same
        self.assertEqual(("called" in a, a["heard"]), (False, "Miért nem kormányoz a traktor?"))
        self.does("print('Agronika!')")
        self.assertEqual(self.ask(called=True), {"called": True})
        self.assertEqual(self.ask()["heard"], "Agronika!")
        for other in ("A gróf mondta, hogy holnap esni fog.", ""):       # nothing of it is given back
            self.does(f"print({other!r})")
            self.assertEqual(self.ask(called=True), {"called": False})
        # With how sure the listener in the page was: it is told how clearly the rest has to be a question that the helper knows.
        self.does("print('Hé a kamika, miért nem kormányoz a traktor?')")
        a = self.ask(called=True, sure=0.5)
        self.assertTrue(a["called"] and 0 < a["need"] < 1 and "miért nem kormányoz" in a["heard"].lower(), a)
        self.assertEqual(self.ask(called=True), {"called": False})
        self.does("print('A gróf mondta, hogy holnap esni fog.')")          # a little like the name: the page looks whether it is a question, and lets it be
        self.assertGreaterEqual(self.ask(called=True, sure=0)["need"], 0.5)
        self.does("print('Ich will alles sichern.')")               # nothing in it is like the name
        self.assertEqual(self.ask(called=True, sure=0), {"called": False})
        self.does("sys.exit(3)")
        self.assertEqual(self.ask(called=True), {"sorry": "failed"})
        # Where the machine does not hear by itself, a call is not even looked at, whatever it was recorded as.
        self.enough = False
        for sound in (self.SOUND, cloud.WEBM + b"x"):
            self.assertEqual(self.ask(called=True, sound=base64.b64encode(sound).decode()), {"error": "unknown"})
        self.assertEqual(self.ask(called=True, lang="tr", sound=base64.b64encode(cloud.WEBM + b"x").decode()), {"error": "unknown"})

    def file(self, name=b"joint.joint_net.2.bias"):
        """A model file as small as can be, laid out like the real one: 3 words, the empty one and 2 lengths."""
        numbers = [3, 9, 9, 9, 9, 2, 1, 512, 8, 9, 9, 9, 2, 2, 10]
        tensor = lambda name, *all_: struct.pack("<4i", 1, len(name), 0, len(all_)) + name + struct.pack(f"<{len(all_)}f", *all_)
        self.model.write_bytes(struct.pack("<16i", 0x67676d6c, *numbers) + struct.pack("<2i6f", 2, 3, *range(6)) + struct.pack("<i4f", 4, *range(4)) + struct.pack("<2I", 0, 1) + struct.pack("<i", 3)
                               + b"".join(struct.pack("<i", len(w)) + w for w in (b"<unk>", "ő".encode(), b"the")) + tensor(b"a", 7, 8) + tensor(name, 1, 2, 3, 4, 5, 6) + tensor(b"z", 9))

    def test_it_is_tied_to_the_language_that_is_set(self):
        # The recogniser guesses the language, and in a cab often wrongly: what this language does not write is held back in its file on the way to the program.
        (self.folder / "tie").mkdir()
        (self.folder / "tie/hu.bin").write_bytes(bytes([0, 0, 250, 0, 0, 0]))
        self.h.ties = str(self.folder / "tie")
        self.does(f"data = open(sys.argv[sys.argv.index('-m') + 1], 'rb').read(); open({str(self.folder / 'got')!r}, 'wb').write(data); print('jó')")
        for name, lang, held in ((b"joint.joint_net.2.bias", "hu", 1), (b"joint.joint_net.2.bias", "de", 0), (b"other", "hu", 0)):
            self.file(name)
            was = self.model.read_bytes()
            self.assertEqual(self.ask(lang=lang)["heard"], "jó")
            got = (self.folder / "got").read_bytes()
            self.assertEqual((got == was, len(got), self.model.read_bytes()), (not held, len(was), was), (name, lang))
            if held:
                at = was.index(struct.pack("<6f", 1, 2, 3, 4, 5, 6))
                self.assertEqual((struct.unpack("<6f", got[at:at + 24]), got[:at], got[at + 24:]), ((1, 2, -7, 4, 5, 6), was[:at], was[at + 24:]))
        self.assertEqual(list(self.folder.glob("**/*.tied")), [])

    def test_a_program_that_does_not_take_it_so_hears_as_before(self):
        self.file()
        (self.folder / "tie").mkdir()
        (self.folder / "tie/hu.bin").write_bytes(bytes([0, 0, 250, 0, 0, 0]))
        self.h.ties = str(self.folder / "tie")
        self.does(f"sys.exit(3) if sys.argv[sys.argv.index('-m') + 1] != {str(self.model)!r} else print('jó')")
        self.assertEqual(self.ask()["heard"], "jó")
        self.does("time.sleep(5)")
        start = time.monotonic()
        with self.assertRaisesRegex(cloud.Away, "failed"):
            local.hear(str(self.program), str(self.model), self.SOUND, wait=0.5, tie=str(self.folder / "tie/hu.bin"))
        if os.name != "nt":         # there a stand-in started by a .cmd outlives it
            self.assertLess(time.monotonic() - start, 3)

    def test_every_language_heard_here_has_its_tie(self):
        for lang in texts.read(KNOW / "speech.json")["here"]:
            tie = (KNOW / "tie" / f"{lang}.bin").read_bytes()
            self.assertEqual((len(tie), set(tie[8192:])), (8192 + 1 + 5, {0}), lang)       # never the empty one nor the lengths
            self.assertTrue(1000 < tie.count(250) < 7500, lang)

    def test_too_little_memory_is_told(self):
        self.settings(address="")
        self.assertNotIn("deaf", self.ask(do="open"))
        self.enough = False
        a = self.ask(do="open")
        self.assertEqual((a["speak"], a["deaf"]), (None, "memory"))
        self.assertNotIn("deaf", self.ask(do="open", lang="ta"))        # it would not hear it with more, either
        self.settings()             # the internet hears it: nothing to tell
        a = self.ask(do="open")
        self.assertEqual((a["speak"], "deaf" in a), ("far", False))

    def test_memory_that_got_short_since_the_page_was_opened(self):
        # The voice has just been stopped, and what it held comes back a moment later.
        looked, strong = [], local.strong
        local.strong = lambda spare=1: not spare or looked.append(spare) or len(looked) > 6
        try:
            for address in ("", "http://127.0.0.1:9"):
                looked.clear()
                self.settings(address=address)
                self.assertEqual(self.ask()["heard"], "Miért nem kormányoz a traktor?")
        finally:
            local.strong = strong
        # It does not come back: said as it is, with a text that the page has in every language.
        self.enough = False
        self.settings(address="")
        self.assertEqual(self.ask(), {"sorry": "deaf-memory"})
        for lang in self.h.spoken["here"]:
            self.assertIn("deaf-memory", self.ask(do="open", lang=lang)["panel"])
        self.assertEqual(self.ask(lang="ta"), {"error": "unknown"})         # it would not hear it with more, either

    def test_a_recording_for_the_machine_never_goes_out(self):
        self.enough = False         # memory got short after the page had been told "here"
        self.assertEqual(self.ask(do="open")["speak"], "far")
        self.assertEqual(self.ask(), {"sorry": "deaf-memory"})
        self.enough = True
        self.assertEqual(self.ask(sound=base64.b64encode(cloud.WEBM + b"x").decode()), {"error": "bad-request"})

    def test_who_hears_which_language(self):
        for lang, way in (("hu", "here"), ("ro", "far"), ("tr", "far"), ("ta", None), ("xx", None)):
            self.assertEqual(self.ask(do="open", lang=lang)["speak"], way, lang)
        self.settings(model=str(self.folder / "gone"))
        self.assertEqual(self.ask(do="open")["speak"], "far")
        self.settings(address="")
        self.assertEqual([self.ask(do="open", lang=lang)["speak"] for lang in ("hu", "ro")], ["here", None])
        self.settings(program=5, model=None, address=None)
        self.assertIsNone(self.ask(do="open")["speak"])

    def test_when_the_program_fails(self):
        self.does("sys.exit(3)")
        self.assertEqual(self.ask(), {"sorry": "failed"})
        self.does("pass")
        self.assertEqual(self.ask(), {"sorry": "nothing"})
        self.does("time.sleep(5)")
        with self.assertRaisesRegex(cloud.Away, "failed"):
            local.hear(str(self.program), str(self.model), self.SOUND, wait=0.5)
        with self.assertRaisesRegex(cloud.Away, "failed"):
            local.hear(str(self.folder / "none"), str(self.model), self.SOUND)
        long = base64.b64encode(b"RIFF" + bytes(local.MOST)).decode()
        self.assertEqual(self.ask(sound=long), {"error": "bad-request"})
        self.assertLess(len(json.dumps({"do": "hear", "lang": "zh-Hans", "sound": long, "state": {"said": "x" * 900}})), serve.MOST)


class Strong(unittest.TestCase):
    def test_a_weak_machine_does_not_hear_by_itself(self):
        with tempfile.TemporaryDirectory() as t:
            cpu, memory = pathlib.Path(t) / "cpu", pathlib.Path(t) / "memory"
            for flags, free, enough in (("flags : sse4_2 avx avx2 bmi", 2000000, True), ("flags : sse4_2", 2000000, False), ("flags : avx avx2", 600000, False), ("flags : avx avx2", 716800, True)):
                cpu.write_text(flags)
                memory.write_text(f"MemTotal: 4000000 kB\nMemFree: 100 kB\nMemAvailable:   {free} kB\n")
                self.assertEqual(local.strong(str(cpu), str(memory)), enough, (flags, free))
                self.assertEqual(local.strong(str(cpu), str(memory), 0), " avx2" in flags, (flags, free))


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
                # What is wrong now goes before what was said, and AutoSteer that is on proves nothing without a position.
                (on | {"lost": True}, "gps-lost"), (off | {"line": False, "lost": True}, "gps-lost"),
                (off | {"said": "AutoSteer disengaged - RTK fix lost", "ago": 599, "modules": {"steer": False}}, "module-silent"),
                (off | {"said": "AutoSteer disengaged - RTK fix lost", "ago": 5, "lost": True}, "gps-lost"),
                # Contour is on, and nothing worked lies beside the tractor: "choose a line" would be of no use. Over when contour is off again.
                (off | {"said": "AutoSteer disengaged - no contour strip to follow", "ago": 1, "contour": True}, "no-strip"), (off | {"line": False, "said": "AutoSteer disengaged - no contour strip to follow", "ago": 1, "contour": True}, "no-strip"),
                (off | {"said": "AutoSteer disengaged - no contour strip to follow", "ago": 1}, "no-strip"), (off | {"said": "AutoSteer disengaged - no contour strip to follow", "ago": 50, "contour": False}, "press"),
                (off | {"line": False, "said": "AutoSteer disengaged - no contour strip to follow", "ago": 50, "contour": False}, "no-line"),
                # The curve stays chosen at its end.
                (off | {"said": "AutoSteer disengaged - past end of curve", "ago": 1}, "line-end"),
                # The wheels did not obey: never "switch it on", however long ago.
                (off | {"said": "AutoSteer off: steering runaway: the wheels turned away from the steer angle (at 12.1°, asked for -3.0°).", "ago": 5}, "wheels"),
                (off | {"said": "AutoSteer disengaged - the wheels do not follow: check the steering motor", "ago": 3000}, "wheels"),
                (off | {"said": "AutoSteer disengaged - the tractor turns otherwise than the wheel angle sensor says: check the sensor", "ago": 5}, "wheels"),
                (off | {"said": "AutoSteer off: pressure sensor 85% reached the trip point (70%)", "ago": 5}, "module-off"),
                (off | {"said": "AutoSteer disengaged for the steer wizard", "ago": 5}, "wizard"),
                # A reason that is not known here: no guess. A message that is not about AutoSteer going off is no reason.
                (off | {"said": "AutoSteer disengaged - too far from the route", "ago": 5}, "unknown"), (off | {"said": "AutoSteer off: the tool width changed", "ago": 5}, "unknown"),
                (off | {"said": "RTK fix lost: the RTK bridge carries the position on", "ago": 5, "fix": 5}, "press"),
                (off | {"said": "Guidance stopped: track changed", "ago": 5}, "press"),
                (off | {"said": "Steer module stopped steering (kickout, switch or button)", "ago": 5}, "module-off"),
                # A message made of a template and its values.
                (off | {"said": "AutoSteer disengaged - above maximum steering speed ({speed})\x1fspeed:kmh=25", "ago": 5}, "too-fast"),
                # The simulator needs neither a receiver nor a module.
                (off | {"sim": True, "lost": True, "modules": {"steer": False}}, "press"), (on | {"sim": True, "lost": True}, "simulator"),
                # There it steers the tractor on the map. That one may stand, and the driver wonders why nothing happens.
                (on | {"sim": True, "simSpeed": 0}, "sim-stands"), (on | {"sim": True, "simSpeed": 8.5}, "simulator"), (on | {"sim": True, "simSpeed": -3}, "simulator"), (on | {"simSpeed": 0}, "steers"),
                (off | {"said": "AutoSteer off: simulator turned off", "ago": 5}, "sim-switched"), (off | {"sim": True, "said": "AutoSteer off: simulator turned on", "ago": 5}, "sim-switched"),
                (off | {"line": False, "said": "AutoSteer off: simulator turned off", "ago": 5}, "no-line"),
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

    @unittest.skipUnless(OS_UI.exists() and APP_UI.exists(), "AgOpenOS and AgOpenWeb are not beside this folder")
    def test_a_reason_that_is_not_in_the_list_is_told_in_the_program_s_own_words(self):
        h, off = helper.Helper(str(KNOW), str(OS_UI), str(APP_UI)), self.OFF | {"ago": 5}
        told = lambda lang, **s: "".join(t for t, _ in serve.answer(h, json.dumps({"do": "answer", "id": "no-steer", "lang": lang, "state": off | s}).encode())["answer"]["parts"])
        for text in ("AutoSteer off: the tractor ran too far beside the U-turn.", "AutoSteer disengaged - reversing on the route"):
            self.assertEqual(told("en", said=text), text)
            self.assertEqual(told("hu", said=text), texts.read(APP_UI / "hu.json")[text])
        self.assertNotIn("U-turn", told("en", said="AutoSteer off: the tractor ran too far beside the U-turn.", ago=rules.RECENT + 1))
        for said, line, code in (("AutoSteer off: the receiver sees no satellites", True, "gps-lost"), ("AutoSteer not available - no position from the receiver", True, "gps-lost"), ("Guidance stopped: 'North' is hidden", None, "no-line"), ("Guidance stopped: 'North' was deleted", True, "press"),
                                 ("Guidance stopped: another line was chosen", True, "press")):
            self.assertEqual(rules.steering(off | {"said": said, "line": line}), code, said)

    @unittest.skipUnless(APP_UI.exists(), "AgOpenWeb is not beside this folder")
    def test_the_program_still_says_so(self):
        shared = TOP.parent / "AgOpenWeb/Shared"
        source = "".join(p.read_text(encoding="utf-8-sig") for d in ("AgOpenWeb.ViewModels", "AgOpenWeb.Services", "AgOpenWeb.Models/Configuration")
                         for p in (shared / d).rglob("*.cs") if "obj" not in p.parts).casefold()
        for code, parts in rules.SAID:
            for part in parts:
                self.assertIn(part, source, code)


@unittest.skipUnless(OS_UI.exists() and APP_UI.exists(), "AgOpenOS and AgOpenWeb are not beside this folder")
class Findings(unittest.TestCase):
    V, S = findings.VALUE, findings.SENTENCE
    GOOD = f"1\tTurning speed\tleft {{left}}, right {{right}}{V}left=21°/s{V}right=22°/s\t"
    WAITS = "0\tRange of the sensor\tLearning...\t"
    PLAY = f"2\tPlay\t{{value}}{V}value=2.4°\tMuch play: check the steering joints and the steer angle sensor's mounting"
    SIDE = (f"2\tAntenna to the side\t{{off}} left of where it is set, give or take {{within}}{V}off:cm=12{V}within:cm=3\t"
            f"The antenna seems to stand elsewhere than set. Measure it, or set the antenna offset to {{offset}}{V}offset:cm=-7")
    MOTOR = f"3\tMotor did not follow\t{{value}}{V}value=9 ×\tThe motor does not turn the wheels: check its coupling, its power and the steering oil"
    HELD = f"Roll zero{S}Starting value {{start}}, suggested {{new}}{V}start=0.10°{V}new=1.90°"
    LOG = (f"14:05\tRoll zero{S}({{old}} → {{new}}){V}old=0.10°{V}new=0.35°{S}Passes both ways disagree: the zero is off\n"
           f"13:40\tImplement: {{name}}, with its own steering values{V}name=Kovacs plough\n13:20\tNew starting values")

    @classmethod
    def setUpClass(cls):
        cls.h = helper.Helper(str(KNOW), str(OS_UI), str(APP_UI))

    def ask(self, i, lang="en", marks=False, **state):
        a = serve.answer(self.h, json.dumps({"do": "answer", "id": i, "lang": lang, "state": {"app": True} | state}).encode())["answer"]
        self.assertTrue(a["parts"])                 # where it stands in the program is always told
        return a.get("code"), a.get("list") if marks or "list" not in a else [[m, re.sub("[\u2066\u2069]", "", t)] for m, t in a["list"]]

    def test_the_tractor_check(self):
        code, rows = self.ask("tractor-check", checks="\n".join((self.GOOD, self.WAITS, self.PLAY, self.MOTOR)))
        self.assertEqual((code, [mark for mark, _ in rows]), ("find-bad", ["bad", "look", "good", "wait"]))
        self.assertEqual(rows[0][1], "The motor does not turn the wheels: check its coupling, its power and the steering oil (Motor did not follow: 9 ×)")
        self.assertIn("(Play in the steering: 2.4°)", rows[1][1])
        self.assertEqual([r[1] for r in rows[2:]], ["Good: Turning speed", "Still being measured: Range of the sensor"])
        self.assertEqual(self.ask("tractor-check", checks=self.GOOD)[0], "find-good")
        self.assertEqual(self.ask("tractor-check", checks=self.WAITS)[0], "find-learns")

    def test_in_the_simulator(self):
        """What was found on the real tractor is told there, too, and that it is from before. Nothing of it: the simulator measures nothing."""
        code, rows = self.ask("tractor-check", checks="\n".join((self.GOOD, self.PLAY)), sim=True)
        self.assertEqual((code, [mark for mark, _ in rows]), ("find-sim-was", ["look", "good"]))
        self.assertEqual(self.ask("what-to-set", held=self.HELD, tune=True, sim=True)[0], "find-sim-was")
        self.assertEqual(self.ask("what-learnt", tuned=self.LOG, tune=True, sim=True)[0], "find-sim-was")
        for i, state in (("tractor-check", {}), ("tractor-check", {"checks": self.WAITS}), ("what-to-set", {"held": "", "tune": True, "checks": self.GOOD}), ("what-learnt", {"tune": True, "tuned": ""}), ("what-learnt", {})):
            self.assertEqual(self.ask(i, sim=True, **state), ("find-sim", []), (i, state))

    def test_advice_is_for_the_real_tractor(self):
        for i, code in (("weaves", "sim-drives"), ("slow-steer", "sim-drives"), ("beside-line", "sim-drives"), ("no-gps", "sim-needs-none"), ("no-ntrip", "sim-needs-none"), ("modules", "sim-needs-none")):
            self.assertEqual(self.ask(i, sim=True), (code, []), i)
            self.assertEqual(self.ask(i, sim=False), (None, None), i)
        self.assertEqual(self.ask("wifi", sim=True), (None, None))

    def test_a_new_installation(self):
        # What AgOpenOS sent in its trial in a virtual machine. Nothing was measured, and that is said: not that all is well.
        new = {"tune": False, "checks": "", "tuned": "", "held": "", "inches": False}
        for state in (new, new | {"tune": True}, new | {"checks": self.WAITS}):
            self.assertEqual(self.ask("tractor-check", **state)[0], "find-learns")
            self.assertEqual(self.ask("what-to-set", **state)[0], "find-learns")
        self.assertEqual(self.ask("what-learnt", **new)[0], "tune-off")
        self.assertEqual(self.ask("what-to-set", **new | {"checks": self.GOOD})[0], "set-none")
        self.assertEqual(self.ask("what-to-set", **new | {"held": self.HELD})[0], "set-some")
        self.assertEqual([q["id"] for q in serve.answer(self.h, json.dumps({"do": "open", "lang": "en", "state": new}).encode())["now"] if q["id"] in ("tractor-check", "what-to-set")], [])

    def test_what_it_changed_by_itself(self):
        self.assertEqual(self.ask("what-learnt", tune=True, tuned=self.LOG), ("tune-did", [
            ["", "14:05  Roll zero (0.10° → 0.35°) Passes both ways disagree: the zero is off"], ["", "13:20  New starting values"]]))      # no name of an implement
        self.assertEqual(self.ask("what-learnt", tune=True, tuned="")[0], "tune-none")
        self.assertEqual(self.ask("what-learnt", tune=False)[0], "tune-off")
        self.assertEqual(len(self.ask("what-learnt", tune=True, tuned="\n".join(["14:05\tNew starting values"] * 30))[1]), findings.MOST)

    def test_what_is_left_to_the_driver(self):
        tried = f"Look-ahead{self.S}Undone recently, tried again later"
        code, rows = self.ask("what-to-set", tune=True, checks="\n".join((self.PLAY, self.SIDE)), held=self.HELD + "\n" + tried)
        self.assertEqual((code, rows[1:]), ("set-some", [["look", "Roll zero Starting value 0.10°, suggested 1.90°"]]))
        self.assertTrue(rows[0][1].endswith("set the antenna offset to -7 cm"))
        self.assertTrue(self.ask("what-to-set", checks=self.SIDE, inches=True)[1][0][1].endswith("set the antenna offset to -3 in"))
        self.assertEqual(self.ask("what-to-set", tune=True, held=tried), ("set-none", []))

    def test_measures_run_from_left_to_right(self):
        side, learnt = self.ask("what-to-set", "ur", True, checks=self.SIDE)[1][0][1], self.ask("what-learnt", "ur", True, tune=True, tuned=self.LOG)[1][0][1]
        self.assertIn("\u2066-7 cm\u2069", side)
        self.assertRegex(learnt, "\u2066\\([^)]*→[^)]*\\)\u2069")
        for text in (side, learnt):
            self.assertEqual(text.count("\u2066"), text.count("\u2069"))

    def test_the_name_of_play(self):
        # Changed in AgOpenWeb after 26.12.27.1; both are told in the driver's language.
        for name in ("Play", "Play in the steering"):
            text = self.ask("tractor-check", "hu", checks=self.PLAY.replace("\tPlay\t", f"\t{name}\t"))[1][0][1]
            self.assertNotIn("Lejátszás", text)
            self.assertNotIn("Play", text)

    def test_a_program_that_does_not_tell(self):
        for i in ("tractor-check", "what-learnt", "what-to-set"):
            for state in ({}, {"tuned": ""}, {"checks": 5, "tune": "x", "held": None}, {"checks": "x\ty\n9\t\t\t\n\t\t\t"}, {"checks": self.PLAY + "x" * findings.LONGEST}):
                self.assertEqual(self.ask(i, **state), (None, None), (i, state))

    def test_every_language_has_the_words(self):
        for lang in LANGS:
            code, rows = self.ask("tractor-check", lang, checks="\n".join((self.GOOD, self.WAITS, self.PLAY, self.SIDE, self.MOTOR)))
            text = " ".join(line for _, line in rows + self.ask("what-learnt", lang, tune=True, tuned=self.LOG)[1] + self.ask("what-to-set", lang, held=self.HELD)[1])
            self.assertNotRegex(text, "[{}\x1e\x1f]", lang)
            for part in ("2.4°", "12 cm", "0.35°", "1.90°", "14:05"):
                self.assertIn(part, text, lang)
            if lang != "en":
                self.assertNotRegex(text, "Much play|The motor does|Passes both|suggested|Still being", lang)

    def test_what_was_found_comes_first(self):
        first = lambda **state: [q["id"] for q in serve.answer(self.h, json.dumps({"do": "open", "lang": "en", "state": state}).encode())["now"]]
        self.assertEqual(first(checks=self.PLAY, held=self.HELD), ["tractor-check", "what-to-set", "no-steer"])
        self.assertNotIn("tractor-check", first(checks=self.GOOD))
        self.assertNotIn("tractor-check", first(checks=self.PLAY, sim=True))

    def test_the_program_still_says_so(self):
        shared = TOP.parent / "AgOpenWeb/Shared"
        read = lambda *names: "".join((shared / name).read_text(encoding="utf-8-sig") for name in names)
        self.assertIn(r'$"{c.State}\t{c.Name}\t{c.Detail}\t{c.Advice}"', read("AgOpenWeb.RemoteServer/SceneProjector.cs"))
        watch, tuner = read("AgOpenWeb.Services/SmartSteering/WorkWatchService.cs"), read("AgOpenWeb.Services/SmartSteering/AutoTune/SteerAutoTuner.cs")
        for text in findings.SETTINGS:
            self.assertIn(f'Say("{text}")', watch)
        self.assertRegex(watch, r'Say\("Play( in the steering)?"\)')
        self.assertIn('"Starting value {start}, suggested {new}"', tuner)
        self.assertIn('Say("Implement: {name}', tuner)
        self.assertIn(r'ToString("HH:mm", CultureInfo.InvariantCulture) + "\t"', tuner)


@unittest.skipUnless(OS_UI.exists() and APP_UI.exists(), "AgOpenOS and AgOpenWeb are not beside this folder")
class Drove(unittest.TestCase):
    """What is wrong with the steering, and what would serve it better, from how it drove."""
    @classmethod
    def setUpClass(cls):
        cls.h = helper.Helper(str(KNOW), str(OS_UI), str(APP_UI))
        cls.judge, cls.adviser = steer.Judge(KNOW / "steer.json"), steer.Adviser(KNOW / "advise.json")
        # The sums of tests/drive.json, a tractor whose gain is far too high, as ui/drive.js makes them (tests/drive.test.mjs).
        cls.sums = json.loads((TOP / "tests/sums.json").read_text(encoding="utf-8"))

    def ask(self, i="weaves", lang="en", drive=None, **state):
        return serve.answer(self.h, json.dumps({"do": "answer", "id": i, "lang": lang, "state": {"app": True} | state, "drive": {"sums": self.sums} if drive is None else drive}).encode())["answer"]

    def test_the_cause(self):
        causes = self.judge.causes(self.sums)
        self.assertEqual(causes[0][0], "gain-high")
        self.assertAlmostEqual(sum(p for _, p in causes), 1)
        self.assertEqual({c for c, _ in causes}, set(steer.CAUSES))

    def test_better_settings_stay_within_their_limits(self):
        new, stays = self.adviser.propose(self.sums, "gain-high")
        self.assertLess(stays, 1 - steer.WORTH)
        self.assertLessEqual(new["gain"][1], new["gain"][0])
        for sums in (self.sums, self.sums | {"gain": 20}, self.sums | {"gain": 0.1, "minPwm": 0.1}, self.sums | {"hold": 10}, self.sums | {"hold": 1}):
            for cause in (None, *steer.CAUSES):
                for n, (was, is_) in self.adviser.propose(sums, cause)[0].items():
                    _, _, low, high, places = steer.SETS[n]
                    self.assertTrue(low <= is_ <= high and is_ == round(is_, places) and is_ != was, (n, was, is_))
        self.assertEqual(self.adviser.propose({}), ({}, 1.0))              # what is set is not known: nothing is proposed

    def test_the_smallest_power_stays_well_below_the_greatest(self):
        wants = steer.Adviser(KNOW / "advise.json")         # networks that want the smallest power as high as can be: the first layer is 20 - log2(new / now), the end of it that less 20
        net = ([[0.0] * len(wants.names) + [0.0, -1.0, 0.0, 0.0, 0.0]], [20.0]), ([[1.0]], [0.0]), ([[1.0]], [-20.0])
        wants.nets = [net, net]
        for was, most, is_ in ((67, 100, None), (30, 100, 60), (30, 255, 75), (90, 80, None)):          # 67 of 100 became 107 of 100 once, and the tractor weaved
            new = wants.propose(self.sums | {"minPwm": was / 10, "maxPwm": most / 100})[0]
            self.assertEqual(new.get("minPwm"), is_ and (was, is_), (was, most))

    def test_the_answer(self):
        a = self.ask()
        self.assertEqual((a["code"], a["cause"], a["list"][0][0]), ("drove", "gain-high", "bad"))
        self.assertIn("swing back and forth", a["list"][0][1])
        self.assertEqual(sorted(a["set"]), ["all", "off", "say"])
        self.assertIn("proportionalGain", [n for n, *_ in a["set"]["all"]])
        self.assertRegex(a["set"]["say"], r"\d+ cm")
        self.assertRegex(self.ask(inches=True)["set"]["say"], r"\d+ in")
        self.assertTrue(a["parts"])
        for i in ("slow-steer", "beside-line", "tractor-check", "what-to-set"):
            self.assertEqual(self.ask(i)["cause"], "gain-high", i)
        for i in ("no-gps", "open-field"):
            self.assertNotIn("cause", self.ask(i))

    def test_together_with_the_tractor_check(self):
        a = self.ask("tractor-check", checks=Findings.PLAY)
        self.assertEqual(a["code"], "drove" if "cause" in a and len(a["list"]) > 1 else None)
        self.assertIn("2.4°", a["list"][-1][1])

    def test_the_wheels_did_not_obey(self):
        a = self.ask("no-steer", steer=False, line=True, operator=True, modules={"steer": True}, fix=4, ago=5, said="AutoSteer off: steering runaway: the wheels turned away from the steer angle (at 12.1°, asked for -3.0°).")
        self.assertEqual((a["code"], a["parts"]), ("wheels", []))
        self.assertTrue(a["lead"] and a["list"])
        self.assertNotIn("set", a)                  # first it must be right again

    def test_too_little_seen_or_nothing(self):
        for drive in ({"sums": None}, {"sums": {}}, {"sums": {"seconds": "x"}}, {"sums": {"seconds": 1e999}}, {"sums": {str(n): 1 for n in range(500)} | {"seconds": 5}}, {"sums": [1]}):
            self.assertEqual(self.ask(drive=drive)["code"], "drove-little", drive)
        for drive in ({}, [], "x", 5):
            self.assertNotIn("code", self.ask(drive=drive), drive)
        self.assertNotIn("cause", self.ask(sim=True))

    def test_did_it_help(self):
        off = self.ask()["set"]["off"]
        for before, mark, back in ((off * 2, "good", False), (off / 2, "look", True)):
            a = self.ask(drive={"sums": self.sums, "before": before})
            self.assertEqual((a["list"][0][0], a["back"]), (mark, back))
            self.assertRegex(a["list"][0][1], r"\d+ cm.*\d+ cm")
            self.assertEqual("set" in a, not back)      # first what made it worse is put back
        self.assertNotIn("back", self.ask(drive={"sums": self.sums, "before": "x"}))

    HAND = {"beginMany": 6, "beginFrom": 41.2, "beginWheels": 9, "beginWay": 24.6, "beginOff": 22, "ownMany": 0, "ownFrom": 0, "ownWay": 0, "ownOff": 0}
    OWN = HAND | {"beginMany": 1, "ownMany": 4, "ownFrom": 30, "ownWay": 21, "ownOff": 15}

    def begins(self, more, i="slow-steer", **state):
        return [line for mark, line in self.ask(i, drive={"sums": self.sums | more}, **state)["list"] if "\u2066" in line and mark == "look"]

    def test_the_beginnings_of_the_passes(self):
        line, = self.begins(self.HAND)
        self.assertRegex(line, r"41 cm.*25 m\b.*Straighten the wheels.*leave")
        self.assertRegex(self.begins(self.HAND, inches=True)[0], r"16 in.*81 ft")
        line, = self.begins(self.HAND | {"beginWheels": 2})             # the wheels stood straight, but it was far beside the line
        self.assertIn("closer to the line", line)
        self.assertNotIn("Straighten", line)
        line, = self.begins(self.OWN)                                   # the program turned: the driver has nothing to switch on there
        self.assertRegex(line, r"30 cm.*21 m\b.*slower")
        self.assertEqual(len(self.begins(self.HAND | {"ownMany": 3, "ownFrom": 30, "ownWay": 21, "ownOff": 15})), 2)
        for good in ({"beginMany": 2}, {"beginOff": 5}, {"beginWheels": 1, "beginFrom": 8}, dict.fromkeys(self.HAND, 0)):
            self.assertEqual(self.begins(self.HAND | good), [], good)
        a = self.ask("no-steer", drive={"sums": self.sums | self.HAND}, steer=False, line=True, operator=True, modules={"steer": True}, fix=4, ago=5, said="AutoSteer off: steering runaway: the wheels turned away from the steer angle (at 12.1°, asked for -3.0°).")
        self.assertNotIn("41 cm", str(a))                               # there something is broken: that alone is told

    def test_a_sensor_zero_that_is_a_little_out_is_no_fault(self):
        # The program learns it, and the tractor holds the line. Networks of its own are not needed for that: the angle that keeps the tractor straight is the zero.
        judge = steer.Judge(KNOW / "steer.json")
        judge.nets = [([[0.0] * len(judge.names)], [0.0]), ([[0.0]], [0.0]), ([[0.0]] * len(judge.told["causes"]), [9.0 if c == "sensor-zero" else 5.0 if c == "fine" else 0.0 for c in judge.told["causes"]])],
        for angle, cause in ((8, "sensor-zero"), (-8, "sensor-zero"), (2.1, "sensor-zero"), (1.8, "fine"), (-1.1, "fine"), (0, "fine")):
            causes = judge.causes(self.sums | {"askedBoth": angle})
            self.assertEqual(causes[0][0], cause, angle)
            self.assertAlmostEqual(sum(p for _, p in causes), 1)

    def test_a_setting_that_the_method_does_not_use(self):
        for method in ("methodStanley", "methodPlans"):
            for sums in (self.sums, self.sums | {"hold": 10}, self.sums | {"hold": 1}):
                sums = sums | {"methodPure": 0, method: 1}
                causes = dict(self.judge.causes(sums))
                self.assertEqual((causes["look-short"], causes["look-long"]), (0, 0))
                self.assertAlmostEqual(sum(causes.values()), 1)
                for cause in (None, *steer.CAUSES):
                    self.assertNotIn("hold", self.adviser.propose(sums, cause)[0])

    def test_every_language_has_the_words(self):
        for lang in LANGS:
            a = self.ask(lang=lang)
            for sums in (self.HAND, self.HAND | {"beginWheels": 0}, self.OWN):
                line = "".join(self.begins(sums, lang=lang))
                self.assertTrue(line, lang)
                self.assertNotRegex(line, "[{}]", lang)
                if lang != "en":
                    self.assertNotRegex(line, "AutoSteer went on|Straighten|closer to|leave that|own U-turns", lang)
            text = " ".join([a["set"]["say"], *(line for _, line in a["list"]), *(name for _, name, *_ in a["set"]["all"]), "".join(t for t, _ in a["lead"])])
            self.assertNotRegex(text, "[{}]", lang)
            if lang != "en":
                self.assertNotRegex(text, "swing back|I would try|I looked at", lang)
            panel = json.loads((KNOW / "panel" / (lang + ".json")).read_text(encoding="utf-8"))
            for n in ("set-better", "set-worse"):
                self.assertEqual(sorted(re.findall("{.*?}", panel[n])), ["{from}", "{to}"], lang)

    def test_the_program_still_has_the_settings(self):
        shared = TOP.parent / "AgOpenWeb/Shared"
        names = (shared / "AgOpenWeb.RemoteServer/wwwroot/js/setting-names.js").read_text(encoding="utf-8-sig")
        english = json.loads((APP_UI / "en.json").read_text(encoding="utf-8-sig"))
        for name, label, *_ in steer.SETS.values():
            self.assertIn(f"  {name}: ", names)
            self.assertIn(label, english)

    def test_it_is_quick(self):
        start = time.perf_counter()
        for _ in range(5):
            self.judge.causes(self.sums)
            self.adviser.propose(self.sums)
        self.assertLess((time.perf_counter() - start) / 5, 0.5)


class Taped(unittest.TestCase):
    """What the driver measured outside with a tape."""
    TOOL = {"offset": 0.1, "overlap": 0, "turns": False}

    @classmethod
    def setUpClass(cls):
        cls.h = helper.Helper(str(KNOW), str(OS_UI), str(APP_UI))

    def ask(self, lang="en", state=None, **more):
        return serve.answer(self.h, json.dumps({"do": "tape", "lang": lang, "state": {"app": True} | (state or {})} | more).encode())

    def told(self, *places, tool=TOOL, **more):
        return self.ask(places=[list(p) for p in places], tool=tool, **more)["answer"]

    def test_the_two_numbers_tell_two_things_apart(self):
        # The implement e to the right in passes that are driven to and fro: the joint on the left gets 2 e wider, the other one 2 e narrower. Both wider: the passes lie too far apart.
        for beside, wide in ((5, 0), (-7, 0), (0, 6), (0, -5), (4, -8), (-12, 9)):
            found = joints.reckon([(wide + 2 * beside, wide - 2 * beside)] * 3)
            self.assertEqual((found["beside"], found["wide"], found["apart"]), (beside, wide, False))

    def test_so_little_is_not_told_as_sure(self):
        for n, beside, wide in ((1, 3, 4), (2, 2, 3), (3, 1, 2)):
            self.assertEqual([joints.reckon([(wide + 2 * beside, wide - 2 * beside)] * n)[k] for k in ("beside", "wide")], [0, 0])
            self.assertEqual([joints.reckon([(wide + 1 + 2 * beside + 2, wide + 1 - 2 * beside - 2)] * n)[k] for k in ("beside", "wide")], [beside + 1, wide + 1])

    def test_what_the_screen_shows_is_the_steering(self):
        drove = {"bothWays": 3, "two": 1, "seconds": 200}
        # What is set makes the joints more even now, and leaves them more even when the program has learnt the screen's part away: never more than there is with it or without it.
        for left, by, beside in ((12, 3, 3), (12, -3, 6), (-12, -4, -2), (0, 4, 0), (4, 4, 0), (-4, 5, -2), (24, 2, 10)):
            found = joints.reckon([(left, -left)] * 3, drove | {"bothWays": by})
            self.assertEqual((found["beside"], found["screen"]), (beside, by), (left, by))
        a = self.told((0, 0), (0, 0), (0, 0), drive={"sums": drove | {"bothWays": 4}})
        self.assertNotIn("set", a)
        self.assertEqual([m for m, _ in a["list"]], ["look"])
        for sums in (None, {}, drove | {"two": 0}, drove | {"seconds": 20}, drove | {"bothWays": 0.4}):
            self.assertEqual(joints.reckon([(12, -12)] * 3, sums)["screen"], 0)

    def test_the_offset_is_proposed_and_nothing_else(self):
        a = self.told((12, -12), (10, -10), (14, -14))
        self.assertEqual([m for m, _ in a["list"]], ["bad"])
        self.assertIn("6 cm", a["list"][0][1])
        self.assertIn("right", a["list"][0][1])
        self.assertEqual(a["set"]["all"], [["tool.offset", "Tool offset", 0.1, 0.16, "10 cm ►", "16 cm ►"]])
        self.assertEqual(a["set"]["tape"], 6)
        b = self.told((-24, 24), (-22, 22), (-26, 26))
        self.assertEqual(b["set"]["all"][0][3:], [-0.02, "10 cm ►", "◄ 2 cm"])
        self.assertNotIn("set", self.told((8, 8), (9, 9), (8, 8)))         # the width: in a field already begun the passes to come would move, so it is only told
        self.assertIn("in", self.told((12, -12), (10, -10), (14, -14), state={"inches": True})["set"]["all"][0][4])

    def test_when_no_offset_is_proposed(self):
        right = (12, -12), (10, -10), (14, -14)
        for tool in (None, {}, {"offset": "x", "overlap": 0}, {"offset": 24.98, "overlap": 0, "turns": False}, self.TOOL | {"turns": True}):
            self.assertNotIn("set", self.told(*right, tool=tool), tool)
        antenna = "3\tAntenna to the side\t{value}\x1fvalue:cm=9\tThe antenna seems to stand elsewhere than set. Measure it, or set the antenna offset to {offset}\x1foffset:cm=9"
        self.assertNotIn("set", self.told(*right, state={"checks": antenna}))
        a = self.told(*right, before=2)
        self.assertTrue(a["back"])
        self.assertNotIn("set", a)
        self.assertIn("set", self.told(*right, before=9))
        self.assertEqual([m for m, _ in self.told((20, -20), (1, 1), (-9, 9))["list"]], ["look"])
        self.assertEqual([m for m, _ in self.told((1, 0), (0, 1), (0, 0))["list"]], ["good"])
        for places in (((20, 20), (0, 0), (-20, -20)), ((30, 30), (0, 0), (0, 0))):                 # even on both sides, but not the same at every place
            self.assertEqual([m for m, _ in self.told(*places)["list"]], ["look"])

    def test_the_overlap_to_set(self):
        for was, joint, said in ((0, 8, "Overlap .?8 cm"), (0, -8, "Gap .?8 cm"), (-0.05, 8, "Overlap .?3 cm"), (0.08, -8, ": .?0 cm")):
            line = self.told(*[(joint, joint)] * 3, tool=self.TOOL | {"overlap": was})["list"][1][1]
            self.assertRegex(line, said)

    def test_which_way_the_roll_is_counted(self):
        for roll, low, code in ((5, "right", "lean-right"), (-5, "left", "lean-right"), (5, "left", "lean-wrong"), (-5, "right", "lean-wrong")):
            a = self.ask(roll=roll, low=low)["answer"]
            self.assertEqual(a["code"], code)
            self.assertEqual("Invert roll" in "".join(t for t, _ in a["parts"]), code == "lean-wrong")
            self.assertIn("check once more", "".join(t for t, _ in a["parts"]))       # one look may deceive when the zero is far out
            self.assertNotIn("set", a)

    def test_what_is_no_measurement(self):
        for places in (None, [], "x", [[1]], [[1, 2]] * 4, [[1, "2"]], [[1, 101]], [[True, 1]], [[1, None]], {"0": [1, 2]}):
            self.assertIn("error", self.ask(places=places), places)
        for roll, low in ((2, "left"), ("5", "left"), (5, "up"), (5, None), (None, "left"), (120, "left"), (True, "left")):
            self.assertIn("error", self.ask(roll=roll, low=low), (roll, low))
        self.assertIn("error", self.ask())
        self.assertEqual(self.ask(said=7), {"joints": None})

    def test_every_language_has_the_words(self):
        english = json.loads((KNOW / "why/en.json").read_text(encoding="utf-8"))
        for lang in LANGS:
            texts = [self.told(*places, lang=lang, **more) for places, more in ((((12, -4),), {}), (((-30, -12), (-28, -14)), {"before": 2}), (((20, -20), (1, 1)), {}), (((0, 0),), {}))] + [
                self.told((8, -8), lang=lang, drive={"sums": {"bothWays": 3, "two": 1, "seconds": 200}}), self.ask(lang, roll=5, low="left")["answer"], self.ask(lang, roll=5, low="right")["answer"]]
            for a in texts:
                text = " ".join([*(t for t, _ in a["lead"]), *(line for _, line in a["list"]), *(t for t, _ in a["parts"]), a.get("set", {}).get("say", "")])
                self.assertNotRegex(text, "[{}]", lang)
                self.assertTrue(text.strip())
            why, panel = (json.loads((KNOW / d / (lang + ".json")).read_text(encoding="utf-8")) for d in ("why", "panel"))
            for n in [n for n in english if n.startswith(("tape", "lean"))]:
                self.assertEqual(sorted(re.findall("{.*?}", why[n])), sorted(re.findall("{.*?}", english[n])), (lang, n))
                if lang != "en":
                    self.assertNotEqual(why[n], english[n], (lang, n))
            self.assertEqual(re.findall("{.*?}", panel["tape-place"]), ["{n}"], lang)

    def test_the_program_still_has_the_setting(self):
        wiring = (TOP.parent / "AgOpenWeb/Shared/AgOpenWeb.RemoteWiring/RemoteServerWiring.Helpers.cs").read_text(encoding="utf-8-sig")
        self.assertIn('case "tool.offset"', wiring)
        english = json.loads((APP_UI / "en.json").read_text(encoding="utf-8-sig"))
        for name in ("Tool offset", "Overlap", "Gap"):
            self.assertIn(name, english)

    def test_said_aloud(self):
        """tests/said.json: [language, what was said, what it is on the card or null, the place that was named]. Nothing may stand on the wrong side or the wrong way; what is not plain is left open."""
        for lang, text, joints_, place in json.loads((TOP / "tests/said.json").read_text(encoding="utf-8")):
            got = self.ask(lang, said=text)
            self.assertEqual((got["joints"], got.get("place")), (joints_, place), text)

    def test_said_in_the_unit_of_the_screen(self):
        for lang, text, cm, inches in (("en", "left ten centimetres wider", 10, 3.9), ("en", "left ten inches wider", 25.4, 10), ("en", "left ten wider", 10, 10), ("hu", "Balra tíz centivel szélesebb", 10, 3.9), ("en", "left sixty inches wider", None, None)):
            for state, far in (({}, cm), ({"inches": True}, inches)):
                self.assertEqual(self.ask(lang, state=state, said=text)["joints"], far and {"left": [far, 1]}, (text, state))


class Readme(unittest.TestCase):
    """README.md stands beside README.hu.md and README.ru.md. What is changed in one is changed in all three."""

    def test_the_three_say_the_same(self):
        def facts(name):
            text = (TOP / name).read_text(encoding="utf-8").split("<img", 1)[1]
            links = re.findall(r"\]\(([^)]+)\)", text)
            plain = re.sub(r"\]\([^)]+\)|`[^`]*`|https?://\S+", "", text)
            numbers = sorted(re.sub(r"\D", "", n) for n in re.findall(r"\d+(?:[ \u00a0.,]\d+)*", plain))
            return sorted(links), numbers, text.count("\n| "), text.count("\n## ")
        english = facts("README.md")
        for name in ("README.hu.md", "README.ru.md"):
            self.assertEqual(facts(name), english, name)


class Search(unittest.TestCase):
    def test_finds_its_own_ways_first(self):
        for lang in LANGS:
            # What is asked word for word gets its entry, so it is enough that no question stands with two of them; every fifteenth is looked for, too.
            ix, whose, n = index(lang), {}, 0
            for i, e in texts.load(KNOW, lang).items():
                for a in e["ask"]:
                    self.assertEqual(whose.setdefault(tuple(sorted(search.pieces(a).items())), i), i, (lang, a))
                    n += 1
                    if n % 15 == 0:
                        self.assertEqual(ix.find(a)[0][0], i, (lang, a))

    def test_it_takes_little_memory(self):
        """It is kept for two languages, on small machines. Some 300,000 pieces, as an object each, took 37 MB."""
        tracemalloc.start()
        try:
            ix = index("hu")
            self.assertLess(tracemalloc.get_traced_memory()[0], 15e6)
        finally:
            tracemalloc.stop()
        self.assertTrue(ix.find("GPS"))

    def test_endings_accents_and_typing_mistakes(self):
        hu, en = index("hu"), index("en")
        for ix, text, i in ((hu, "miert nem kormanyoz a traktor", "no-steer"), (hu, "WIFIRE csatlakoznek", "wifi"), (hu, "kitöröltem a táblámat", "deleted"),
                            (en, "stearing dose not work why does it not steer", "no-steer"), (en, "brigthness", "brightness"), (en, "updates", "update")):
            self.assertIn(i, [x for x, _ in ix.find(text)], text)

    def test_nothing_fits(self):
        ix = index("en")
        for text in ("", "   ", "?!", "🙂", "zzzz qqqq", "\x00\x01"):
            self.assertEqual(ix.find(text), [], repr(text))
        self.assertLess(ix.find("What is the capital of Peru?", least=0)[0][1], 0.2)
        self.assertLessEqual(len(ix.find("the " * 100000 + "field")), 3)

    def test_most_questions_find_their_entry(self):
        # trial/questions-all.json was written by somebody who had not seen the entries' own questions. Nothing is tuned to it.
        for lang, asked in texts.read(TOP / "trial/questions-all.json").items():
            ix = index(lang)
            missed = [i for i, q in asked.items() if i not in [a for a, _ in ix.find(q)]]
            self.assertLessEqual(len(missed), len(asked) / 8, (lang, missed))      # one in ten while there were 126 subjects, not 500; this search only steps in for the network

    def test_the_other_languages_find_most_of_theirs(self):
        found = {}
        for lang, asked in texts.read(TOP / "trial/questions-third.json").items():
            ix = index(lang)
            found[lang] = sum(i in [a for a, _ in ix.find(q)] for i, q in asked.items()) / len(asked)
        self.assertGreaterEqual(min(found.values()), 0.7, found)
        self.assertGreaterEqual(sum(found.values()) / len(found), 0.85, found)

    def test_a_short_word_counts_once(self):
        self.assertEqual(dict(search.pieces("a")), {"^a$": 1.5})
        self.assertEqual(dict(search.pieces("ab")), {"^ab": 1.5, "ab$": 1, "^ab$": 1.5})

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
class Name(unittest.TestCase):
    def test_as_the_recogniser_writes_it(self):
        for text, behind in {"Hey Agronika, how do I save?": "how do I save?", "Hey Gronika how": "how", "Hey Veronica, this": "this", "Héjakronika! Nem látok": "Nem látok",
                             "Hé, Agronika! Le akarok": "Le akarok", "Гей, Ароніка! Знову вимкнулося": "Знову вимкнулося", "Hej Adronika, chcę": "chcę", "Păia gronica, vreau": "vreau",
                             "Hi Akwonika, wie": "wie", "Agronika": "", "Hey, Agronika...": ""}.items():
            self.assertEqual(name.called(text), behind, text)

    def test_not_called(self):
        for text in ("", "?", "12", "Miért nem kormányoz a traktor?", "Hey Siri, how are you?", "Hey Google", "Ich will alles sichern", "Не рулит трактор", "日本語", "இது",
                     "So how do I save it all, Agronika?"):      # the name comes first
            self.assertIsNone(name.called(text), text)

    def test_three_things_count_together(self):
        q = "miért nem kormányoz a traktor?"
        self.assertEqual(name.look("Hé, Agronika! " + q, 0), (q, 0))                     # plainly the name: nothing else is needed
        self.assertEqual(name.look("Agronika.", 0), ("", 0))
        rest, need = name.look("Hey a kamika, " + q, 0.5)                                # badly written down: it has to be a question that the helper knows
        self.assertTrue(q in rest and 0 < need < 1, (rest, need))
        self.assertGreater(need, name.look("Hey a kamika, " + q, 3)[1])                  # the surer the listener was, the less
        for text, sure in ((q, 0), ("", 9), ("...", 9), ("Holnap esni fog, azt mondta a szomszéd.", 0)):
            self.assertIsNone(name.look(text, sure)[0], text)
        self.assertEqual(name.look("Hé a kamika", 1e9), name.look("Hé a kamika", 99))    # whatever the page says, it stays a number
        self.assertGreater(name.look("Ich will alles sichern.", 99)[1], 0)                # however sure it was
        for far in range(9):
            self.assertLessEqual(name.needs(far, 1), name.needs(far + 1, 1))

    def test_hardly_ever_in_the_ready_questions(self):
        asks = [a for f in (KNOW / "lang").glob("*.json") for e in json.loads(f.read_text(encoding="utf-8")).values() for a in e["ask"]]
        self.assertLess(sum(name.called(a) is not None for a in asks), len(asks) / 300)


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
