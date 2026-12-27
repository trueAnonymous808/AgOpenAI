"""Answers from the machine itself: no internet, no model. The page asks, this looks up. Only what is spoken goes out, to become text (cloud.py)."""
import base64
import os
import secrets
import threading
import time

from . import cloud, rules, search, texts

PAGES = {"program", "ready", "wifi", "mobile", "wired", "screen", "region", "fields", "worklog", "usb", "together", "update", "service", "test", "power"}
TOPICS = ("steering", "gps", "work", "fields", "vehicle", "networks", "machine", "help")
SURE = 0.45         # one answer is shown at once only when it fits this well ...
AHEAD = 2.0         # ... and so much better than the next. Otherwise the driver chooses.
LONGEST = 300       # signs of a question


class Refused(Exception):
    pass


class Helper:
    """knowledge: this repository's folder; os_ui: AgOpenOS's pages; app_i18n: the guidance program's languages;
    address: a file {"address": "https://..."} of what turns speech into text. Without one nothing can be spoken."""

    def __init__(self, knowledge, os_ui, app_i18n, address=None):
        self.folder, self.os_ui, self.app_i18n = knowledge, os_ui, app_i18n
        self.entries = texts.read(os.path.join(knowledge, "entries.json"))
        self.kept = {}
        self.spoken = set(texts.read(os.path.join(knowledge, "speech.json")))       # heard well enough in the trial
        self.address, self.day = address, (None, "")
        self.lock, self.hearing = threading.Lock(), threading.Lock()

    def _where(self, lang):
        """Where to send what is said in this language, or None."""
        try:
            to = texts.read(self.address)["address"] if self.address and isinstance(lang, str) and lang in self.spoken else None
        except (OSError, ValueError, KeyError, TypeError):
            return None
        return to if cloud.usable(to) else None

    def _hear(self, req):
        lang, sound = req.get("lang"), req.get("sound")
        to = self._where(lang)
        if not to:
            raise Refused("unknown")
        try:
            sound = base64.b64decode(sound, validate=True)
        except (ValueError, TypeError):
            raise Refused("bad-request") from None
        if not sound.startswith(cloud.WEBM) or len(sound) > cloud.MOST:
            raise Refused("bad-request")
        # A number of chance, another one every day: it only counts the questions of a machine.
        today = time.strftime("%Y-%m-%d", time.gmtime())
        if self.day[0] != today:
            self.day = (today, secrets.token_hex(8))
        # One at a time: there is one driver, and a slow connection should not carry two.
        if not self.hearing.acquire(blocking=False):
            raise cloud.Away("failed")
        try:
            return cloud.hear(to, sound, lang, self.day[1])
        finally:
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
        kept = {"stamp": stamp, "shown": shown, "why": {c: p for c, x in why.items() if (p := texts.parts(x, own, app))},
                "panel": self._read("panel", "en") | self._read("panel", lang), "index": search.Index({i: e["ask"] for i, e in shown.items()})}
        # One language in memory: a machine speaks one, and a change is rare.
        self.kept = {lang: kept}
        return kept

    def _read(self, folder, lang):
        for code in (lang, "en"):
            try:
                return texts.read(os.path.join(self.folder, folder, code + ".json"))
            except FileNotFoundError:
                pass
        return {}

    def ask(self, req):
        """One request of the page, one answer. {"do": "open" | "find" | "hear" | "answer", "lang": ..., "state": {...}, "text" | "sound" | "id": ...}"""
        if req.get("do") != "hear":
            with self.lock:
                return self._answered(req)
        try:
            heard = self._hear(req)         # seconds, so the others are not kept waiting
        except cloud.Away as e:
            return {"sorry": str(e)}
        if not heard:
            return {"sorry": "nothing"}
        with self.lock:
            return {"heard": heard[:LONGEST]} | self._answered(req | {"do": "find", "text": heard})

    def _answered(self, req):
        do, k = req.get("do"), self._language(req.get("lang"))
        state = rules.clean(req.get("state"))
        if do == "open":
            topics = {t: [] for t in TOPICS}
            for e in k["shown"].values():
                topics[e["topic"]].append(self._title(e))
            return {"panel": k["panel"], "speak": bool(self._where(req.get("lang"))), "now": [self._title(k["shown"][i]) for i in self.now(state) if i in k["shown"]][:3],
                    "topics": [{"topic": t, "all": all_} for t, all_ in topics.items() if all_]}
        if do == "answer":
            if not isinstance(req.get("id"), str) or req["id"] not in k["shown"]:
                raise Refused("unknown")
            return {"answer": self._answer(k, req["id"], state)}
        if do == "find":
            text = req.get("text")
            if not isinstance(text, str) or not text.strip():
                raise Refused("empty")
            hits = k["index"].find(text[:LONGEST])
            out = {"hits": [self._title(k["shown"][i]) for i, _ in hits]}
            if hits and hits[0][1] >= SURE and (len(hits) == 1 or hits[0][1] >= AHEAD * hits[1][1]):
                out |= {"answer": self._answer(k, hits[0][0], state), "hits": out["hits"][1:]}
            return out
        raise Refused("unknown")

    @staticmethod
    def _title(e):
        # "en": it is in English although the page is not, so the page can not know which way it runs.
        return {"id": e["id"], "ask": e["ask"][0]} | ({"en": True} if e["en"] else {})

    @staticmethod
    def _answer(k, i, state):
        e = k["shown"][i]
        out = Helper._title(e)
        filled = e["parts"]
        if i == "no-steer":
            code = rules.steering(state)
            filled = k["why"].get(code) or k["why"].get("unknown") or filled
            out["code"] = code
        return out | {"parts": filled, "page": e["page"] if e["page"] in PAGES else "program"}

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
        return list(dict.fromkeys(out + ["no-steer", "line", "open-field", "all-ready"]))
