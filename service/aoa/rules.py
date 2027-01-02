"""Why it does not steer: worked out from what the program's page tells, in the program's own order. No model, no guess.

state (what is not known is left out, or None):
  app       the program answers                    operator  this screen commands the machine
  steer     AutoSteer is on                        idle      it is on, but the module says that it does not steer
  line      a line, curve or contour to follow     lost      no position
  contour   contour mode is on (the panel adds it from what its tiles know)
  fix       4 is RTK                               had_rtk   there was an RTK fix since the start
  sim       the simulator drives                   simSpeed  how fast its tractor goes, km/h (the panel adds it from what its tiles know)
  modules   {"steer": heard, "machine": ..., "imu": ...}
  box       what the modules say now: {"angle": of the wheels, - to the left, "roll": the same, "pwm": 0 to 255, "load": the sensor that feels the driver's hand, 0 to 100}
  said      the program's last message about AutoSteer going off, in English as the program has it; none once it is on again
  ago       seconds since then
  ntrip     the correction is switched on          data      it arrives
  field     what is done and left of the field, False with none open: area.py
and what the program found out about the tractor: findings.py.
"""
from . import findings, joints, steer

KINDS = {"said": str, "ago": (int, float), "simSpeed": (int, float), "fix": int, "modules": dict, "box": dict, "field": (dict, bool)} | findings.KINDS        # the others are true or false


def clean(state):
    """What came from the page, without what has the wrong kind: that counts as not known."""
    return {k: v for k, v in state.items() if isinstance(v, KINDS.get(k, bool)) and not (k in findings.KINDS and len(v) > findings.LONGEST)} if isinstance(state, dict) else {}


# The beginning, or a part, of the program's messages (MainViewModel, GpsPipelineService, AutoSteerRules in AgOpenWeb).
# AgOpenWeb can send a template with its values apart: no part here may hold a value that the program fills in.
SAID = (
    ("wheels", ("steering runaway", "the wheels do not follow", "wheel angle sensor says")),
    ("line-end", ("past end of curve", "end of the recorded path")),
    ("no-line", ("no active track", "no line to follow", "contour off", "track changed", "is hidden", "was deleted", "another line was chosen")),
    ("no-strip", ("no contour strip",)),
    ("wizard", ("steer wizard",)),
    ("settings", ("overlap must be less", "min steer speed must")),
    ("antennas", ("dual antenna", "dual heading")),
    ("rtk-lost", ("rtk fix lost", "no rtk fix")),
    ("gps-lost", ("no gps/guidance update", "sees no satellites", "no position from")),
    ("too-fast", ("above maximum steering speed", "faster than 15 km/h")),
    ("too-slow", ("below minimum steering speed",)),
    ("sim-switched", ("simulator turned",)),
    ("module-off", ("steer module stopped steering", "reached the trip point")),
)
# Only a message that begins so tells why it went off or could not go on. "RTK fix lost: the RTK bridge carries on" does not.
OFF = ("autosteer off:", "autosteer disengaged -", "autosteer disengaged for", "autosteer not available -", "autosteer is off", "guidance stopped", "steer module stopped")
RECENT = 600        # a reason older than ten minutes says nothing about now; only wheels that did not obey stay a reason


def code_of(said):
    """The reason in a message, "unknown" for one that is not in the list, None for no such message."""
    said = (said or "").casefold()
    return next((code for code, parts in SAID if any(p in said for p in parts)), "unknown") if said.startswith(OFF) else None


def told(state):
    """The program's own message when its reason is none of these: then its own words say the most."""
    ago = state.get("ago")
    return state["said"] if ago is not None and 0 <= ago <= RECENT and code_of(state.get("said")) == "unknown" else None


def steering(state):
    """The code of the answer; every code has a text in knowledge/why/."""
    s = state or {}
    if not s.get("app"):
        return "program"
    if s.get("operator") is False:
        return "not-operator"
    # What is wrong now goes first; what was said before comes after it. The simulator needs neither receiver nor module.
    lost, silent = (not s.get("sim") and x for x in (s.get("lost"), (s.get("modules") or {}).get("steer") is False))
    if lost:
        return "gps-lost"
    if s.get("steer"):
        if s.get("sim"):
            return "sim-stands" if s.get("simSpeed") == 0 else "simulator"
        return "module-silent" if silent else "module-idle" if s.get("idle") else "steers"
    if silent:
        return "module-silent"
    ago = s.get("ago")
    code = code_of(s.get("said"))
    if ago is None or ago < 0 or (ago > RECENT and code != "wheels"):
        code = None
    # In contour mode no line is followed, so none is missing. Over when contour is off again.
    if code == "no-strip":
        if s.get("contour") is not False:
            return code
        code = None
    if s.get("line") is False:
        return "no-line"
    # "No line" is over when there is a line now. The end of a line is not: a curve stays chosen there.
    if code and not (code == "no-line" and s.get("line")):
        return "rtk-back" if code == "rtk-lost" and s.get("fix") == 4 else code
    return "press" if s.get("line") else "unknown"


CODES = {c for c, _ in SAID} | {"program", "not-operator", "simulator", "sim-stands", "sim-drives", "sim-needs-none", "module-silent", "module-idle", "steers", "rtk-back", "press", "unknown"} | findings.CODES | joints.CODES | steer.CODES
