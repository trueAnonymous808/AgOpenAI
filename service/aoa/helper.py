"""Answers from the machine itself: no internet, no model. The page asks, this looks up. What is spoken becomes text on the
machine (local.py), or, where it can not and the driver agrees, on the internet (cloud.py). An answer is read aloud by the machine (aloud.py)."""
import base64
import math
import os
import secrets
import threading
import time

from . import aloud, area, cloud, deeds, findings, fit, joints, local, name, rules, said, search, steer, sums, texts

PAGES = {"program", "ready", "wifi", "mobile", "wired", "screen", "region", "fields", "worklog", "usb", "together", "update", "service", "test", "power"}
PROGRAM = ("steering", "gps", "work", "fields", "vehicle", "networks", "machine", "help")       # about this program itself
HANDS = (*PROGRAM, "fitting", "electronics", "isobus")     # where somebody who looks in from far away can help
TOPICS = ("steering", "gps", "work", "fields", "vehicle", "networks", "machine", "fitting", "electronics", "isobus", "fieldwork", "sums", "tractor", "safety", "soil", "crops", "weather", "animals", "garden", "home", "health", "workshop", "nature", "help")
# Measured in 33 languages with the 765 subjects (trial/questions-all.json and -third.json, mind/exam/wide.json): it answers 14 to 15 of 100 at once, 6 to 7 of 100 of these wrongly, as with 0.45 and 1.8 while there were 504.
SURE = 0.5          # one answer is shown at once only when it fits this well ...
AHEAD = 1.65        # ... and so much better than the next. Otherwise the driver chooses.
LONGEST = 300       # signs of a question
BACK = 1.0          # seconds until the memory of a voice that was just stopped is surely back
QUEUE = 12               # seconds that one waits for another that is being written down
# What the network in the page (mind/, ui/mind.js) understood: the share of the likeliest meaning from which it is answered at once,
# and from which another one is named beside it. Below GUESS it says that it does not know: of a hundred such questions the right one is among the three
# in 39, from there on in 69 (sentences that were never taught, mind/lessons.py, kept).
CLEAR, GUESS, ALSO = 0.5, 0.3, 0.05
# The questions that are answered from the way the tractor drove, when the page tells it.
DROVE = {"weaves", "slow-steer", "beside-line", "tractor-check", "what-to-set"}
# In the simulator the advice is for the real tractor. Its own tractor is a simple one, and needs neither receiver nor module.
IN_SIM = dict.fromkeys(("weaves", "slow-steer", "beside-line"), "sim-drives") | dict.fromkeys(("no-gps", "no-ntrip", "modules"), "sim-needs-none")
LEANS = 3           # degrees that the program must read before anybody can say which side is lower
OFFSET = 25         # m that the program takes as an implement's offset


class Refused(Exception):
    pass


class Kept(dict):
    """What is kept of a language. What only a question needs is made when it is asked for first: the page does not wait for it."""

    def __init__(self, later, now):
        super().__init__(now)
        self.later, self.lock = later, threading.Lock()

    def __missing__(self, key):
        with self.lock:
            if key not in self:
                self[key] = self.later[key]()
                del self.later[key]
            return self[key]


class Helper:
    """knowledge: this repository's folder; os_ui: AgOpenOS's pages; app_i18n: the guidance program's languages;
    speech: a file {"program": ..., "model": ..., "address": "https://..."} of what turns speech into text on the machine and on the
    internet. Either may be missing; without both nothing can be spoken. "voices" in it is the folder of what reads aloud, a folder for each voice
    of knowledge/voices.json; "runtime", "espeak" and "data" say where its libraries lie when that is not where Debian has them (voice.py)."""

    def __init__(self, knowledge, os_ui, app_i18n, speech=None):
        self.folder, self.os_ui, self.app_i18n = knowledge, os_ui, app_i18n
        self.entries = texts.read(os.path.join(knowledge, "entries.json"))
        self.next = texts.read(os.path.join(knowledge, "next.json"))           # what to look at when an answer did not help
        self.fit = texts.read(os.path.join(knowledge, "fit.json"))             # what belongs to which tractor, and the pins of the box
        self.kept, self.thinks, self.turns = {}, None, 0
        self.spoken = texts.read(os.path.join(knowledge, "speech.json"))       # heard well enough in the trial
        self.ties = os.path.join(knowledge, "tie")                             # what each language does not write, for the hearing on the machine
        self.speech, self.day = speech, (None, "")
        self.voices, self.spelling, self.reader = texts.read(os.path.join(knowledge, "voices.json")), texts.read(os.path.join(knowledge, "spoken.json")), aloud.Reader()
        self.lock, self.hearing = threading.Lock(), threading.Lock()
        self.runs = 0                   # KB that the recogniser has now: the next question waits for its end, and then that is free again

    def _way(self, lang):
        """How speech in this language becomes text now: ("here", program and model), ("far", address), or (None, None)."""
        try:
            with_ = texts.read(self.speech) if self.speech else {}
            here, address = (with_.get("program"), with_.get("model")), with_.get("address")
        except (OSError, ValueError, AttributeError):
            return None, None
        if not isinstance(lang, str):
            return None, None
        # The machine itself first: then nothing leaves it, and it needs no internet.
        # What the voice holds is given back before anything is heard.
        if lang in self.spoken["here"] and local.ready(*here, self.reader.holds() + self.runs):
            return "here", here
        if lang in self.spoken["far"] and cloud.usable(address):
            return "far", address
        return None, None

    def _short(self, lang):
        """The machine could hear this language, but has too little memory free for it now."""
        try:
            with_ = texts.read(self.speech) if self.speech else {}
            return lang in self.spoken["here"] and local.short(with_.get("program"), with_.get("model"), self.reader.holds() + self.runs)
        except (OSError, ValueError, AttributeError):
            return False

    def _voice(self, lang):
        """What reads this language aloud, for voice.py; None when the driver has not fetched it, or there is too little memory now."""
        try:
            with_ = texts.read(self.speech) if self.speech else {}
            voice = self.voices["languages"][lang]
            folder = os.path.join(with_["voices"], voice["voice"])
            if not aloud.there(folder, self.voices["voices"][voice["voice"]]["files"]):
                return None
        except (OSError, ValueError, TypeError, KeyError):
            return None
        how = {"folder": folder, "say": voice["say"], "who": voice["who"], "letters": voice.get("letters", [])} | {k: with_[k] for k in ("runtime", "espeak", "data") if k in with_}
        return how if self.reader.has(how) or local.free(aloud.SPARE) else None

    def _say(self, req):
        """One sentence of a text as a WAV, and how many come after it."""
        text, at, how = req.get("text"), req.get("at"), self._voice(req.get("lang"))
        if not how or not isinstance(text, str) or type(at) is not int:
            raise Refused("unknown")
        lang = req["lang"]
        quick = self.voices["voices"][self.voices["languages"][lang]["voice"]].get("quick")         # it need not be cut to begin soon, and sounds better whole
        pieces = aloud.sentences(text[:aloud.LONGEST], self.spelling.get(lang), aloud.PIECE if quick else aloud.FIRST, self._read("sums", lang, english=False).get("units"))
        if not 0 <= at < len(pieces):
            return {"left": 0}
        if self.hearing.locked():
            raise cloud.Away("failed")      # the page asks once more when it knows what was said
        return {"sound": base64.b64encode(self.reader.say(how, pieces[at])).decode(), "left": len(pieces) - at - 1}

    def _hear(self, req):
        lang, sound = req.get("lang"), req.get("sound")
        self.reader.stop()              # who asks wants to hear no more of the last answer, and there is not memory for both
        way, to = self._way(lang)
        until = time.monotonic() + BACK
        while way != "here" and (short := self._short(lang)) and time.monotonic() < until:
            time.sleep(0.05)
            way, to = self._way(lang)
        # What a listener that may be mistaken has picked up in the cab never goes out.
        if req.get("called") and way != "here":
            raise Refused("unknown")
        # Recorded for the machine itself, which can not now: the page has a text for that.
        if way != "here" and short and isinstance(sound, str) and sound.startswith(base64.b64encode(b"RIF").decode()):
            raise cloud.Away("deaf-memory")
        if not way:
            raise Refused("unknown")
        try:
            sound = base64.b64decode(sound, validate=True)
        except (ValueError, TypeError):
            raise Refused("bad-request") from None
        # The page was told which way, and records for it: so a recording made for the machine itself can never go out.
        begins, most = (b"RIFF", local.MOST) if way == "here" else (cloud.WEBM, cloud.MOST)
        if not sound.startswith(begins) or len(sound) > most:
            raise Refused("bad-request")
        # A number of chance, another one every day: it only counts the questions of a machine.
        today = time.strftime("%Y-%m-%d", time.gmtime())
        if self.day[0] != today:
            self.day = (today, secrets.token_hex(8))
        # One at a time: there is one driver, and neither a slow connection nor the processor should carry two. What was said while the machine looked whether it was called waits for that.
        if not self.hearing.acquire(timeout=QUEUE if way == "here" else 0):
            raise cloud.Away("failed")
        try:
            if way != "here":
                return cloud.hear(to, sound, lang, self.day[1]), []
            if not local.ready(*to, self.reader.holds()):        # what the last one gave back was not enough
                raise cloud.Away("deaf-memory")
            self.runs = local.TAKES
            return local.hear(*to, sound, tie=os.path.join(self.ties, lang + ".bin"))
        finally:
            self.runs = 0
            self.hearing.release()

    def _stamp(self, lang):
        # The guidance program can be updated while this runs: then its names are read again.
        out = []
        for path in (os.path.join(self.os_ui, "i18n.js"), os.path.join(self.os_ui, f"lang-{lang.lower()}.json"),
                     *(os.path.join(self.app_i18n, code + ".json") for code in ("en", lang.split("-")[0], lang))):
            try:
                file = os.stat(path)
                out.append((file.st_mtime_ns, file.st_size, file.st_ino))
            except OSError:
                out.append(None)
        return out

    def _language(self, lang):
        if not isinstance(lang, str) or not lang.replace("-", "").isalnum() or len(lang) > 8:
            lang = "en"
        stamp = self._stamp(lang)
        if (kept := self.kept.get(lang)) and kept["stamp"] == stamp:
            return kept
        know, english = texts.load(self.folder, lang), texts.load(self.folder, "en")
        own, app = texts.os_names(self.os_ui, lang), texts.app_names(self.app_i18n, lang)
        shown = {}
        for e in self.entries:
            text = know.get(e["id"]) or {}
            fell = "answer" not in text
            if fell:
                text = english[e["id"]] | {"ask": text.get("ask") or english[e["id"]]["ask"]}
            # An answer that names a button which is not there is not given.
            if filled := texts.parts(text["answer"], own, app):
                shown[e["id"]] = e | {"ask": text["ask"], "parts": filled, "en": fell and lang != "en"}
        why = self._read("why", lang)
        orders = self._read("deeds", lang)
        asked = [a for e in know.values() for a in e.get("ask", [])]
        later = {"deeds": lambda: deeds.Deeds(orders, lang), "asked": lambda: {"".join(search.words(a)) for a in asked},
                 "index": lambda: search.Index({i: e["ask"] for i, e in shown.items()}, [i for i, e in shown.items() if e["topic"] in PROGRAM]),
                 "fit": lambda: fit.Fit(self.fit, self._read("fit", lang), lang), "sums": lambda: sums.Sums(self._read("sums", lang), lang, orders.get("count", []))}
        kept = Kept(later, {"stamp": stamp, "orders": orders, "also": {i: x["also"] for i, x in know.items() if "also" in x}, "shown": shown, "why": {c: p for c, x in why.items() if (p := texts.parts(x, own, app))}, "app": app,
                "panel": self._read("panel", "en") | self._read("panel", lang)})
        # A machine speaks one, and a second screen maybe another: more than two are not kept in memory.
        self.kept = {l: k for l, k in [*self.kept.items()][-1:] if l != lang} | {lang: kept}
        return kept

    def _ready(self, kept):
        """Behind the answer to "open": somebody will ask something soon. Not for a language that is no longer kept."""
        for key in [*kept.later]:
            if any(k is kept for k in self.kept.values()):
                kept[key]

    def _read(self, folder, lang, english=True):
        for code in (lang, "en")[:2 if english else 1]:
            try:
                return texts.read(os.path.join(self.folder, folder, code + ".json"))
            except FileNotFoundError:
                pass
        return {}

    def ask(self, req):
        """One request of the page, one answer. {"do": "open" | "find" | "hear" | "answer" | "say" | "tape", "lang": ..., "state": {...}, "text" | "sound" | "id": ...}"""
        if req.get("do") == "say":
            try:
                return self._say(req)
            except cloud.Away as e:
                return {"sorry": str(e)}
        if req.get("do") != "hear":
            with self.lock:
                return self._answered(req)
        try:
            heard, words = self._hear(req)  # seconds, so the others are not kept waiting
        except cloud.Away as e:
            return {"sorry": str(e)}
        need, sure = 0, req.get("sure")
        if req.get("called") and isinstance(sure, (int, float)) and math.isfinite(sure):
            rest, need = name.look(heard, sure) if heard else (None, 1)
        else:
            rest = name.called(heard) if heard else None
        if req.get("called"):         # called by its name, or so it seemed: nothing of what else was said is given back
            if rest is None:
                return {"called": False}
            if not rest:
                return {"called": True}
        if not heard:
            return {"sorry": "nothing"}
        if rest and (req.get("called") or name.place(heard)[0] <= 1):
            heard = rest[0].upper() + rest[1:]
        if not need and (how := self._voice(req.get("lang"))):
            try:
                self.reader.wake(how)       # its voice is ready when the answer is
            except OSError:
                pass                        # no memory for a voice: what was ordered is done all the same
        doubt, faint = ([w for w, p in words if p < least] for least in (local.DOUBT, local.FAINT))
        with self.lock:
            # A yes that was hardly heard and sounds like a no is asked once more. A no is taken as it is.
            if doubt and isinstance(asked := req.get("asked"), dict) and ((d := self._language(req.get("lang"))["deeds"]).nearly_no(heard) or d.nearly_off(heard, asked.get("id") if isinstance(asked.get("id"), str) else None, doubt)):
                return {"called": True} if req.get("called") else {"sorry": "nothing"}
            answer = self._answered(req | {"do": "find", "text": heard, "doubt": doubt, "faint": faint})
        # Its name was hardly to be heard, but nobody says that to anybody else: so it asks back.
        if need and "deed" in answer:
            need, answer["deed"]["sure"] = 0, False
        return ({"called": True, "need": need} if req.get("called") else {}) | {"heard": heard[:LONGEST]} | ({"dim": True} if local.dim(words) else {}) | answer

    def _answered(self, req):
        do, k = req.get("do"), self._language(req.get("lang"))
        state = rules.clean(req.get("state"))
        if isinstance(req.get("text"), str):
            req = req | {"text": req["text"][:LONGEST]}
        if req.get("lang") == "sr" and isinstance(req.get("text"), str):
            req = req | {"text": req["text"].translate(said.LATIN)} | {how: [w.translate(said.LATIN) for w in req[how] if isinstance(w, str)] for how in ("doubt", "faint") if isinstance(req.get(how), list)}
        if do == "open":
            if k.later:
                threading.Thread(target=self._ready, args=(k,), daemon=True).start()
            topics = {t: [] for t in TOPICS}
            for e in k["shown"].values():
                if e["topic"] in topics:            # small talk is answered, not offered
                    topics[e["topic"]].append(self._title(e))
            speak = self._way(req.get("lang"))[0]
            return {"panel": k["panel"], "speak": speak, "aloud": bool(self._voice(req.get("lang")))} | ({} if speak or not self._short(req.get("lang")) else {"deaf": "memory"}) | {"now": [self._title(k["shown"][i]) for i in self.now(state) if i in k["shown"]][:3],
                    "topics": [{"topic": t, "all": all_} for t, all_ in topics.items() if all_]} | (
                    {"deeds": {i: {n: x for n, x in deed.items() if n != "say"} for i, deed in k["orders"]["deeds"].items()} | {n: k["orders"][n] for n in ("tiles", "text")}} if req.get("act") is True else {})
        if do == "answer":
            if not isinstance(req.get("id"), str) or req["id"] not in k["shown"]:
                raise Refused("unknown")
            return {"answer": self._answer(k, req["id"], state, req)}
        if do == "fit":
            return self._plan(k, req)
        if do == "sum":
            return self._sum(k, req, state)
        if do == "find":
            text = req.get("text")
            if not isinstance(text, str) or not text.strip():
                raise Refused("empty")
            if deed := self._deed(k, req, state):
                return deed
            if told := self._told(k, req):
                return told
            if meant := self._meant(k, req, state):
                return meant
            hits = k["index"].find(text)
            out = {"hits": [self._title(k["shown"][i]) for i, _ in hits]}
            if hits and hits[0][1] >= SURE and (len(hits) == 1 or hits[0][1] >= AHEAD * hits[1][1]):
                out |= {"answer": self._answer(k, hits[0][0], state, req), "hits": out["hits"][1:]}
            return out
        if do == "tape":
            return self._tape(k, req, state)
        raise Refused("unknown")

    @staticmethod
    def _deed(k, req, state):
        """What the driver wants done (deeds.py), or the answer to "Shall I ...?"; None when it is a question, or when the page can do nothing.
        asked: the deed that the page has asked back, {"id", "cm"}. Nothing is done here: the page does it, and says what came of it."""
        if req.get("act") is not True:
            return None
        asked, text = req.get("asked"), req["text"]
        if isinstance(asked, dict) and asked.get("id") in deeds.ALL:
            cm = asked.get("cm")
            cm = cm if type(cm) in (int, float) and 0 < cm <= deeds.MOST else None
            yes = k["deeds"].answer(text, asked["id"], cm)
            if isinstance(yes, str):
                text = yes                  # "no, section four off": the order behind it
            elif yes is not None:
                return {"deed": {"id": asked["id"], "cm": cm, "sure": True}, "yes": True} if yes else {"no": True}
        plain = "".join(search.words(text))
        doubt, faint = ([w for w in req[how] if isinstance(w, str)] if isinstance(req.get(how), list) else () for how in ("doubt", "faint"))
        found = k["deeds"].heard(text, bool(state.get("inches")), bool(state.get("sim")) if "simSpeed" in state else None, doubt, state.get("view") is True, faint)
        # What nearly sounds like an order, but is word for word one of the questions that are ready, is a question.
        return {"deed": found} if found and (found["sure"] or plain not in k["asked"]) else None

    def _tape(self, k, req, state):
        """What the driver measured outside, where no screen shows it. One of three:
        said    a sentence with the two joints in it: see said.py
        roll    what the program reads (degrees, + to the right), and low, the side that truly is lower: is it counted the right way round?
        places  [[left, right], ...] in cm, see joints.py; tool {offset, overlap (m), turns}, what is set for the implement; before: what came out before the last change"""
        if "said" in req:
            return said.joints(req["said"][:LONGEST], req.get("lang"), bool(state.get("inches"))) if isinstance(req["said"], str) else {"joints": None}
        why, about = lambda code: k["why"].get(code, []), "roll-zero" if "roll" in req else "pass-gap"
        if about not in k["shown"] or not why("tape"):
            raise Refused("unknown")
        out = self._title(k["shown"][about]) | {"page": "program"}
        if "roll" in req:
            roll, low = req["roll"], req.get("low")
            if type(roll) not in (int, float) or not LEANS <= abs(roll) <= 90 or low not in ("left", "right"):
                raise Refused("unknown")
            code = "lean-right" if (roll > 0) == (low == "right") else "lean-wrong"
            return {"answer": out | {"code": code, "lead": why(code), "list": [], "parts": why("lean-do" if code == "lean-wrong" else "lean-sure")}}
        if not (places := joints.clean(req.get("places"))):
            raise Refused("unknown")
        size = lambda cm: f"{abs(cm) / 2.54:.1f} in" if state.get("inches") else f"{abs(cm):.0f} cm"
        far = lambda cm: f"\u2066{size(cm)}\u2069"
        say = lambda code, **lengths: "".join(t for t, _ in why(code)).replace("{off}", lengths.get("off", "")).replace("{from}", lengths.get("from_", "")).replace("{to}", lengths.get("to", ""))
        drive, tool = req.get("drive"), req.get("tool")
        found = joints.reckon(places, steer.clean(drive) if isinstance(drive, dict) else None)
        beside, wide, lines = found["beside"], found["wide"], []
        out |= {"code": "tape", "lead": why("tape"), "list": lines, "parts": []}
        if found["apart"]:
            lines.append(["look", say("tape-differs")])
            return {"answer": out}
        before = req.get("before")
        if worse := type(before) in (int, float) and abs(beside) > abs(before) + 1:
            lines.append(["look", say("tape-worse")])
            out["back"] = True
        if beside:
            lines.append(["bad", say("tape-right" if beside > 0 else "tape-left", off=far(beside))])
        if found["screen"]:
            lines.append(["look", say("tape-screen", off=far(found["screen"]))])
        numbers = isinstance(tool, dict) and all(type(tool.get(n)) in (int, float) and abs(tool[n]) <= OFFSET for n in ("offset", "overlap"))
        # The program itself doubts the antenna's place: the implement's offset must not make up for that.
        antenna = [findings.say(r[3], k["app"], state.get("inches")) for r in findings.bad(state) if r[1] == "Antenna to the side" and r[3]] if beside else []
        if antenna:
            lines.append(["look", say("tape-first") + " " + antenna[0]])
        if wide:
            lines.append(["bad", say("tape-far" if wide > 0 else "tape-close", off=far(wide))])
            if numbers:
                new = 100 * tool["overlap"] + wide
                word = k["app"].get("Overlap" if new > 0 else "Gap", "Overlap" if new > 0 else "Gap") + " " if round(new) else ""
                lines.append(["look", say("tape-width", to=word + far(new))])
            out["parts"] = k["shown"]["overlap"]["parts"] if "overlap" in k["shown"] else []
        if not beside and not wide and not found["screen"]:
            lines.append(["good", say("tape-good")])
        if len(places) < joints.PLACES:
            lines.append(["", say("tape-few", from_=far(joints.BESIDE[len(places) - 1]), to=far(joints.BESIDE[-1]))])
        # A reversible plough's offset turns over with it: what is uneven there comes from the antenna. The program's own wizard finds the antenna's place.
        if beside and (antenna or numbers and tool.get("turns")):
            out["parts"] = k["shown"][about]["parts"]
        elif beside and numbers and not worse:
            was, is_ = tool["offset"], round(tool["offset"] + beside / 100, 3)
            if abs(is_) <= OFFSET:
                shown = lambda m: ("◄ " if m < -0.004 else "") + size(100 * m) + (" ►" if m > 0.004 else "")
                out |= {"set": {"say": say("tape-set"), "all": [["tool.offset", k["app"].get("Tool offset", "Tool offset"), was, is_, shown(was), shown(is_)]], "tape": beside}, "parts": why("tape-roll")}
        return {"answer": out}

    def _meant(self, k, req, state):
        """The answer to what the network understood; None without it. sure: [[meaning, share], ...], the likeliest first; after: the entry that was
        read before; shown: those that were already given for this trouble."""
        try:
            sure = [(str(i), float(p)) for i, p in req["sure"]][:6]
            if area.hours(state) and not k["sums"].heard("sum-time", req["text"][:LONGEST]):
                sure = area.meant(sure)
            likeliest, share = sure[0]
        except (KeyError, TypeError, ValueError, IndexError):
            return None
        after, given = req.get("after"), req.get("shown")
        after = after if isinstance(after, str) and after in k["shown"] else None
        given = {i for i in given if isinstance(i, str)} if isinstance(given, list) else set()
        entries = [(i, p) for i, p in sure if i in k["shown"]]
        # Nobody is asked "do you mean that you do not want to live any more?". Where that is likely it is answered, else the gentler one is named.
        kind = lambda i: "chat-sad" if i == "chat-dark" and "chat-sad" in k["shown"] else i
        title = lambda all_: [self._title(k["shown"][i]) for i in dict.fromkeys(map(kind, all_))][:3]
        if likeliest == "same" and after:
            return {"answer": self._answer(k, after, state, req), "hits": [], "again": True}
        if likeliest == "more" and after:
            left = [i for i in dict.fromkeys(self.next.get(after, []) + (["remote"] if k["shown"][after]["topic"] in HANDS else [])) if i in k["shown"] and i not in given and i != after]
            return {"answer": self._answer(k, left[0], state, req), "hits": title(left[1:]), "more": True} if left else {"hits": []}
        if likeliest in k["shown"]:
            if share >= (GUESS if likeliest == "chat-dark" else CLEAR):
                return {"answer": self._answer(k, likeliest, state, req), "hits": title([i for i, p in entries[1:] if p >= ALSO])}
            return {"hits": title([i for i, _ in entries])} if share >= GUESS else {"hits": [], "near": title([i for i, _ in entries])}
        # It is nothing that it knows: said plainly, and only what comes near is named.
        return {"hits": [], "near": title([i for i, p in entries if p >= ALSO])}

    @staticmethod
    def _title(e):
        # "en": it is in English although the page is not, so the page can not know which way it runs.
        return {"id": e["id"], "ask": e["ask"][0]} | ({"en": True} if e["en"] else {})

    def _told(self, k, req):
        """The card asks what is on the tractor ("talk"), and the driver says it: {"fit": {...}, "say": ...}. A question that is plainly meant is still answered."""
        if req.get("talk") is not True or not (told := k["fit"].told(req["text"])):
            return None
        if req["text"].rstrip().endswith(("?", "？", "؟")):
            try:                    # without the network it is not known yet what is asked: the page comes again with that
                if "sure" not in req or req["sure"][0][0] != "fit-plan" and req["sure"][0][1] >= CLEAR:
                    return None
            except (TypeError, IndexError, KeyError):
                return None
        t = k["fit"].texts["talk"]
        return {"fit": told, "say": t["noted"].replace("{what}", ", ".join(t[w] for w in told.values()))}

    def _plan(self, k, req):
        """What goes where on this driver's tractor."""
        have, ids = fit.clean(req.get("fit"), self.fit["asks"]), [i for i in k["shown"] if i.startswith("fit-") and i != "fit-plan"]
        if "fit-plan" not in k["shown"]:
            raise Refused("unknown")
        t, mine = k["fit"].texts["talk"], k["fit"].mine(have)
        lines = ([["", mine]] if mine else []) + k["fit"].plan(have, {i: "".join(p for p, _ in e["parts"]) for i, e in k["shown"].items()})
        return {"answer": Helper._title(k["shown"]["fit-plan"]) | {"code": "plan", "lead": [[t["plan"], None]], "list": lines, "parts": [], "page": "program"}, "hits": [self._title(k["shown"][i]) for i in ids]}

    @staticmethod
    def _values(have):
        """The numbers on the card of a sum, as the page sends them."""
        return {f: v for f, v in have.items() if isinstance(v, list) and len(v) == 2 and type(v[0]) in (int, float) and math.isfinite(v[0]) and isinstance(v[1], str | None)} if isinstance(have, dict) else {}

    def _sum(self, k, req, state):
        """The card of a sum with what stands in it, {"values": {field: [number, unit]}}, and what was said since then ("said"): {"sum": None} when no number of it was in that."""
        i, all_ = req.get("id"), k["sums"]
        if i not in sums.SUMS or i not in k["shown"]:
            raise Refused("unknown")
        said, have = req.get("said"), self._values(req.get("values"))
        new = all_.heard(i, said[:LONGEST], have) if isinstance(said, str) and not self._else(k, i, said, req, state) else {}
        if isinstance(said, str) and not new:
            return {"sum": None}
        return {"sum": all_.card(i, have | new, state.get("inches") is True)}

    def _else(self, k, i, said, req, state):
        """While the card of a sum stands there: is this no number for it, but an order, or a question of its own? sure: what the network of the page took it for, with the share."""
        if "".join(search.words(said)) in k["asked"] - {"".join(search.words(a)) for a in k["shown"][i]["ask"]} or self._deed(k, {**req, "text": said}, state):
            return True
        try:
            other, share = str(req["sure"][0][0]), float(req["sure"][0][1])
        except (KeyError, TypeError, ValueError, IndexError):
            return False
        if share < CLEAR or other in (i, "same", "more") or other not in k["shown"]:
            return False
        # What fills the card belongs to it, whatever else it may sound like. "A 6 metre machine at 8 km/h" on the card of an area is another sum, and one number in a longer sentence another question.
        many = lambda i: len(k["sums"].heard(i, said[:LONGEST]))
        if other in sums.SUMS:
            return many(other) > 1 and many(i) < len(sums.SUMS[i][0])
        return many(i) < 2 and not k["sums"].named(i, said) and len(search.words(said)) > sums.WORDS + 1

    def _answer(self, k, i, state, req):
        e, drive = k["shown"][i], req.get("drive")
        out = Helper._title(e)
        filled = e["parts"]
        if i in sums.SUMS:
            said, t = req["text"][:LONGEST] if isinstance(req.get("text"), str) else "", k["sums"]
            out |= {"code": "sum", "lead": filled, "list": [], "parts": [], "page": "program"}
            if i == "sum-units":
                return out | {"list": [["", " = ".join(p)] for p in t.same(said)]}
            new, stood = t.heard(i, said), req.get("stood")
            # "Say that again", "and with 250": the card that stands there is not emptied by what does not fill it anew.
            if isinstance(stood, dict) and stood.get("id") == i and len(new) < len(sums.SUMS[i][0]) and req.get("do") != "answer":
                new = self._values(stood.get("values"))
            return out | {"sum": t.card(i, new, state.get("inches") is True) | {n: t.texts[n] for n in ("how", "odd", "anew")}}
        if also := k["also"].get(i):         # small talk: not the same words every time
            self.turns += 1
            if self.turns % (len(also) + 1):
                filled = [[also[self.turns % (len(also) + 1) - 1], None]]
        if e["topic"] == "talk":
            return out | {"code": i, "lead": filled, "list": [], "parts": [], "page": "program"}
        if i in self.fit["points"]:
            have = fit.clean(req.get("fit"), self.fit["asks"]) | (k["fit"].told(req["text"], True) if isinstance(req.get("text"), str) else {})
            out |= {"code": i, "lead": filled, "list": k["fit"].lines(i, have), "parts": [], "page": "program"}
            if i == "fit-plan":
                out["talk"] = self.fit["asks"], k["fit"].texts["talk"], have
            elif i == "fit-plug":
                out["plug"] = plug = ({"board": have["board"]} if "board" in have else {}) | k["fit"].plug(have, k["fit"].pin(req["text"]) if isinstance(req.get("text"), str) else None)
                out |= {"lead": [[plug["said"], None]] if "said" in plug else filled, "list": [["look", plug["text"]["sure"]]] if have.get("board") != "else" else []}          # where 12 volts go is not known of another board
            elif i == "box-data":
                out |= {"list": k["fit"].box(state), "live": True}
                if not out["list"]:         # an older program, or a page that tells nothing of its modules
                    return self._answer(k, "modules", state, req) if "modules" in k["shown"] else out
            return out
        if i == "area-done" and (told := area.tell(state, k["app"])):
            # With the numbers there is nothing to look for; with no field open it says where they will stand.
            return out | told | {"code": i, "parts": [] if state["field"] else filled, "page": "program"} | ({"live": True} if state["field"] else {})
        if i == "no-steer":
            code = rules.steering(state)
            own = code == "unknown" and rules.told(state)
            filled = [[findings.say(own, k["app"]), None]] if own else k["why"].get(code) or k["why"].get("unknown") or filled
            out["code"] = code
        # What the program found out comes first, then where it stands in the program.
        elif found := findings.tell(i, state, {c: "".join(t for t, _ in p) for c, p in k["why"].items()}, k["app"]):
            code, lines = found
            out |= {"code": code, "lead": k["why"].get(code, []), "list": lines}
        elif state.get("sim") and i in IN_SIM:
            out |= {"code": IN_SIM[i], "lead": k["why"].get(IN_SIM[i], []), "list": []}
        # How it drove comes before that: it was measured just now.
        if (i in DROVE or out.get("code") == "wheels") and not state.get("sim") and (drove := self._drove(k, drive, state)):
            if i == "no-steer":
                out |= {"lead": filled, "list": drove["list"]}
                filled = []
            else:
                out |= drove | {"list": drove["list"] + self._begins(k, drive, state) + out.get("list", [])}
        return out | {"parts": filled, "page": e["page"] if e["page"] in PAGES else "program"}

    @staticmethod
    def _begins(k, drive, state):
        """How the passes began, and what the driver may do about it: a line for those after a turn by hand, one for those after the program's own."""
        far = lambda cm: f"{max(1, round(cm / 2.54))} in" if state.get("inches") else f"{max(1, round(cm))} cm"
        way = lambda m: f"{max(1, round(m / 0.3048))} ft" if state.get("inches") else f"{max(1, round(m))} m"
        return [["look", " ".join("".join(t for t, _ in k["why"].get(c, [])) for c in codes).replace("{from}", f"\u2066{far(cm)}\u2069").replace("{way}", f"\u2066{way(m)}\u2069")]
                for codes, cm, m in steer.begins(steer.clean(drive) or {})]

    def _drove(self, k, drive, state):
        """What the networks make of the last minutes that AutoSteer drove; None when the page tells nothing of them."""
        if not isinstance(drive, dict) or "sums" not in drive or "drove" not in k["why"]:
            return None
        if self.thinks is None:         # half a megabyte each, read at the first such question
            try:
                self.thinks = steer.Judge(os.path.join(self.folder, "steer.json")), steer.Adviser(os.path.join(self.folder, "advise.json"))
            except FileNotFoundError:
                return None
        judge, adviser = self.thinks
        say = lambda code: "".join(t for t, _ in k["why"].get(code, []))
        far = lambda cm: f"\u2066{max(1, round(cm / 2.54))} in\u2069" if state.get("inches") else f"\u2066{max(1, round(cm))} cm\u2069"
        filled = lambda text, before, after: text.replace("{from}", far(before)).replace("{to}", far(after))
        sums = steer.clean(drive)
        if sums is None:
            return {"code": "drove-little", "lead": k["why"]["drove-little"], "list": []}
        sums = steer.with_checks(sums, findings.checks(state))
        causes = judge.causes(sums)
        sure, off = causes[0][1] >= steer.SURE, max(0.0, 10 ** sums.get("off", -1) - 0.1)
        both = lambda c: say("is-" + c) + " " + say("do-" + c)
        others = [c for c, p in causes[1:4] if p >= steer.MAYBE and c != "fine"]
        first = causes[0][0]
        lines = [["good" if first == "fine" else "bad", both(first)]] + [["look", say("may-be") + " " + say("is-" + c)] for c in others] if sure else \
                [["look", both(c)] for c in [first, *others]]
        out = {"code": "drove" if sure else "drove-unsure", "cause": first, "lead": k["why"]["drove" if sure else "drove-unsure"], "list": lines}
        # Did it help, what was set after the last question?
        before = drive.get("before")
        if type(before) in (int, float) and 0 < before < 1000 and sums["seconds"] >= 40:
            better = off < 0.95 * before
            out["list"] = [["good" if better else "look", filled(k["panel"]["set-better" if better else "set-worse"], before, off)]] + out["list"]
            out["back"] = not better
        if first in steer.SETTING and off >= steer.LEAST and not out.get("back"):
            new, stays = adviser.propose(sums, first)
            if new and 1 - stays >= steer.WORTH:
                out["set"] = {"say": filled(say("advise"), off, off * stays), "off": off,
                              "all": [[steer.SETS[n][0], k["app"].get(steer.SETS[n][1], steer.SETS[n][1]), was, is_] for n, (was, is_) in new.items()]}
        return out

    @staticmethod
    def now(state):
        """The questions that fit the machine at this moment, then those that are asked most."""
        s, out = state, []
        if s.get("sim"):
            out.append("simulator")
        elif s.get("lost"):
            out.append("no-gps")
        elif s.get("ntrip") and s.get("data") is False:
            out.append("no-ntrip")
        if False in (s.get("modules") or {}).values() and not s.get("sim"):
            out.append("modules")
        if s.get("operator") is False:
            out.insert(0, "grey-buttons")
        if s.get("steer") is False or s.get("idle"):
            out.append("no-steer")
        # What the dot on the "?" stands for must be in sight.
        if not s.get("sim"):
            out = ["tractor-check"] * bool(findings.bad(s)) + ["what-to-set"] * bool(findings.held(s)) + out
        return list(dict.fromkeys(out + ["no-steer", "line", "open-field", "all-ready"]))
