"""Fitting the parts on a tractor, and how they work. Everything said here was read in the drawings, the firmware or the makers' papers (docs/HARDWARE.md), and is chosen by rules: never made up.
What the driver has (knowledge/fit.json, "asks") is told by touch or in words, stays on this machine, and picks what is said."""
import re

from .said import fold

STILL = 50          # degrees of the wheels: no sensor reads beyond STILL on a real axle (the firmware stops steering there, too)


def clean(have, asks):
    """What the page says that the driver has, without what is not known here."""
    return {k: v for k, v in have.items() if v in asks.get(k, ())} if isinstance(have, dict) else {}


SIGNS = "\u0e00-\u0eff\u3040-\u30ff\u4e00-\u9fff"           # writings that put no space between two words
VOWELS = "\u0900-\u0dff"                                  # Indian writings, where the sign of a vowel is no letter to \\w
BEFORE, AFTER = rf"(?:(?<![\w{VOWELS}])|(?<=[{SIGNS}]))", rf"(?![\w{VOWELS}])"


def _sign(text):
    return re.search(f"[{SIGNS}]", text)


class Fit:
    """data: knowledge/fit.json; texts: knowledge/fit/<language>.json"""

    def __init__(self, data, texts):
        self.data, self.texts = data, texts
        begins = lambda word: ("" if _sign(word) else BEFORE) + re.escape(fold(word))
        self.words = {w: re.compile("|".join(map(begins, all_))) for w, all_ in texts["words"].items() if all_}
        # Where only an accent keeps two numbers apart (Norwegian "åttende", the 8th, and "attende", the 18th), it counts.
        all_ = [(w, n) for n, words in enumerate(texts["count"], 1) for w in words.split("|") if w]
        twice = lambda w: len({n for x, n in all_ if fold(x) == fold(w)}) > 1
        self.numbers = [(way, sorted(((way(w), n) for w, n in all_ if (way is not fold) == twice(w)), key=lambda x: -len(x[0]))) for way in (str.lower, fold)]

    def told(self, text, one=False):
        """{"frame": "joint", ...}: what the driver says that there is on the tractor. one: in a question like "Motor or valve?" neither is what there is."""
        text, out = " ".join(fold(text).split()), {}
        for ask, ways in self.data["hear"].items():         # the surer word stands first: a "Keya motor" is not just any motor
            said = [w for w in ways if w in self.words and self.words[w].search(text)]
            if said[:1] == ["keya"] and "motor" in said:
                said.remove("motor")
            if said and not (one and len(said) > 1):
                out[ask] = said[0]
        return out

    def pin(self, text):
        """The number of a pin in a question, None when there is none, or more than one."""
        found = {int(n) for n in re.findall(r"(?<![\d.,])\d+(?![\d]|[.,]\d)", text)}
        for way, words in () if found else self.numbers:
            text = way(text)
            for word, n in words:
                pattern = re.escape(word) if _sign(word) else BEFORE + re.escape(word) + AFTER
                if re.search(pattern, text):
                    found.add(n)
                    text = re.sub(pattern, " . ", text)
        found = {n for n in found if 1 <= n <= 23}
        return found.pop() if len(found) == 1 else None

    def _line(self, code):
        mark, code = ("look", code[1:]) if code[0] == "!" else ("", code)
        return [mark, self.texts["points"][code]]

    def mine(self, have):
        """What is known of the tractor, for the first line of an answer that depends on it."""
        t = self.texts["talk"]
        return f"{t['mine']}: " + ", ".join(t[have[k]] for k in self.data["asks"] if k in have and k != "board") if any(k != "board" for k in have) else ""

    def lines(self, id_, have):
        """What belongs to an answer: everything, or, when it is known what the tractor has, only what fits it."""
        points = self.data["points"].get(id_, [])
        fits = lambda when: all(k not in have or have[k] in v for k, v in when.items())
        depends = any(k in have for _, *when in points for w in when for k in w)
        return ([["", self.mine(have)]] if depends and self.mine(have) else []) + [self._line(code) for code, *when in points if not when or fits(when[0])]

    def plan(self, have, answers):
        """What goes where, in the order in which it is done; answers: the text of each question of this subject."""
        fits = lambda when: all(have.get(k) in v for k, v in when.items())
        return [["", f"{self.texts['talk'][code[5:]]}: {answers[code[1:]]}"] if code[0] == "@" else self._line(code) for code, *when in self.data["plan"] if not when or fits(when[0])]

    def plug(self, have, pin=None):
        """The pins of the big plug for the page to draw, and what is to be said when one was asked for. Which board it is has to be known: a wrong pin burns the electronics."""
        t, boards = self.texts["plug"], self.data["plug"]
        out = {"text": {k: t[k] for k in ("side", "which", "unknown", "pin", "sure")}, "pins": {b: [[g, t[code]] for g, code in all_] for b, all_ in boards.items()}, "names": {b: self.texts["talk"][b] for b in (*boards, "else")}}
        if pin:
            name, board = t["pin"].replace("{n}", str(pin)), have.get("board")
            said = {b: out["pins"][b][pin - 1][1] for b in boards}
            out["pin"] = pin
            said = {b: s if s[-1] in ".!。！।۔" else s + "." for b, s in said.items()}
            if board in said:
                out["said"] = f"{name}: {said[board]}"
            elif len(set(said.values())) == 1 and board != "else":
                out["said"] = f"{name}: {said['v4']}"
            else:
                out["said"] = f"{name}. " + (t["unknown"] if board == "else" else " ".join(f"{out['names'][b]}: {s}" for b, s in said.items()))
        return out

    def box(self, state):
        """What the modules tell just now. Only what the program's page has: nothing is guessed."""
        t, box = self.texts["box"], state.get("box") or {}
        number = lambda k, most: box[k] if type(box.get(k)) in (int, float) and abs(box[k]) <= most else None
        side = lambda n: f"\u2066◄ {-n:.1f}°\u2069" if n <= -0.05 else f"\u2066{n:.1f}° ►\u2069" if n >= 0.05 else "\u20660.0°\u2069"
        steer, out = (state.get("modules") or {}).get("steer"), []
        if state.get("sim"):
            out.append(["look", t["sim"]])
        elif steer is False:
            return [["bad", t["silent"]]]
        elif steer:
            out.append(["good", t["answers"]])
        if (n := number("angle", 400)) is not None:
            out.append(["bad", t["angle-far"].replace("{n}", side(n))] if abs(n) > STILL else ["", t["angle"].replace("{n}", side(n))])
        if (n := number("roll", 90)) is not None:
            out.append(["", t["roll"].replace("{n}", side(n))])
        elif not state.get("sim") and "box" in state:
            out.append(["look", t["no-roll"]])
        for name, most in (("pwm", 255), ("load", 100)):
            if (n := number(name, most)) is not None:
                out.append(["", t[name].replace("{n}", f"\u2066{abs(n) / most:.0%}\u2069".replace("%", " %"))])
        return out + ([["", t["more"]]] if "box" in state and not state.get("sim") else [])
