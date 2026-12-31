"""What the guidance program found out about the tractor and changed in its steering by itself, in the driver's language.
The program measures and learns; this only tells it. Nothing is worked out anew here, and nothing is set.

state, as the program's page has it (OperatorText in AgOpenWeb; what is not known is left out):
  checks    the tractor check: a line each of state, name, detail, advice, with tabs. State 0 is still measured, 1 good, 2 worth a look, 3 wrong.
            Empty: nothing was measured yet, as on a new installation
  tune      automatic tuning is on             tuned     its changes, the newest first: a line each of "HH:mm", tab, text
  held      what it would set, but its limits leave to the driver, a line each
  inches    lengths are shown in inches
"""
import re

SENTENCE, VALUE = "\x1e", "\x1f"
KINDS = {"checks": str, "tuned": str, "held": str}
LONGEST = 20000             # signs of one of them; the program keeps 30 changes
MOST = 12                   # changes that are shown
UNITS = {"m": ("m", "ft", 3.28084), "cm": ("cm", "in", 1 / 2.54), "kmh": ("km/h", "mph", 0.621371)}
SETTINGS = ("Steer angle sensor zero", "Antenna to the side")      # of the tractor check, what is put right in the settings and not on the tractor
MEASURE = re.compile(r"[-+]?\d")
CODES = {"find-sim", "find-sim-was", "find-good", "find-learns", "find-bad", "tune-off", "tune-none", "tune-did", "set-none", "set-some", "good", "measured", "play"}


def say(wire, app, inches=False):
    """A message of the program in the driver's language, as js/operator-text.js puts it together."""
    out = []
    for sentence in wire.split(SENTENCE):
        template, *values = sentence.split(VALUE)
        text = app.get(template, template)
        for value in values:
            name, _, is_ = value.partition("=")
            name, _, unit = name.partition(":")
            if unit in UNITS:
                try:
                    metric, other, times = UNITS[unit]
                    is_ = f"{float(is_) * times:.0f} {other}" if inches else f"{float(is_):.0f} {metric}"
                except (ValueError, OverflowError):
                    pass
            # A measure runs from left to right in every language: the minus stays before it and the unit behind it.
            text = text.replace("{" + name + "}", f"\u2066{is_}\u2069" if MEASURE.match(is_) else is_)
        # "0.10° → 0.35°" runs from left to right in every language: turned round, it would say the opposite.
        out.append(f"\u2066{text}\u2069" if "→" in text else text)
    return " ".join(out)


def checks(state):
    rows = [line.split("\t") for line in state.get("checks", "").split("\n")]
    return [(int(r[0]), *r[1:]) for r in rows if len(r) == 4 and r[0] in ("0", "1", "2", "3") and r[1]]


def unmeasured(state):
    """The program tells, but there is no result yet. Not a word then that could be read as "all is well"."""
    rows = checks(state)
    return all(r[0] == 0 for r in rows) if rows else state.get("checks") == ""


def bad(state):
    return sorted((r for r in checks(state) if r[0] >= 2), key=lambda r: -r[0])


def held(state):
    # The others in that list the program tries again by itself.
    return [line for line in state.get("held", "").split("\n") if VALUE + "new=" in line]


def tell(question, state, why, app):
    """(code of the first sentence, [[mark, text], ...]), None when the program does not tell. mark: "bad", "look", "good", "wait" or "" .
    The simulator measures nothing. What was found on the real tractor before is told there all the same."""
    told = _tell(question, state, why, app)
    if not state.get("sim") or question not in ("tractor-check", "what-learnt", "what-to-set"):
        return told
    lines = [line for line in told[1] if line[0] != "wait"] if told else []
    return ("find-sim-was", lines) if lines else ("find-sim", [])


def _tell(question, state, why, app):
    word = lambda wire: say(wire, app, state.get("inches"))
    name = lambda r: why.get("play", word(r[1])) if r[1] == "Play" else word(r[1])         # AgOpenWeb up to 26.12.27.1 says "Play", which is also the word on a button
    if question == "tractor-check":
        rows, wrong = checks(state), bad(state)
        if not rows:
            return ("find-learns", []) if unmeasured(state) else None
        lines = [["bad" if r[0] == 3 else "look", f"{word(r[3] or r[1])} ({name(r)}: {word(r[2])})"] for r in wrong]
        for mark, is_, title in (("good", 1, "good"), ("wait", 0, "measured")):
            if names := [name(r) for r in rows if r[0] == is_]:
                lines.append([mark, why.get(title, "") + " " + ", ".join(names)])
        return "find-bad" if wrong else "find-good" if any(r[0] == 1 for r in rows) else "find-learns", lines
    if question == "what-learnt":
        if "tune" not in state:
            return None
        changes = [line.split("\t", 1) for line in state.get("tuned", "").split("\n") if "\t" in line and not line.split("\t", 1)[1].startswith("Implement:")]
        if changes:
            return "tune-did", [["", f"{at[:5]}  {word(text)}"] for at, text in changes[:MOST]]
        return "tune-none" if state["tune"] else "tune-off", []
    if question == "what-to-set":
        if not {"tune", "held"} & state.keys() and not checks(state) and not unmeasured(state):
            return None
        lines = [["look", word(r[3])] for r in bad(state) if r[1] in SETTINGS and r[3]] + [["look", word(line)] for line in held(state)]
        return "set-some" if lines else "find-learns" if unmeasured(state) else "set-none", lines
    return None
