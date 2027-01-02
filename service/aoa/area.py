"""What is done and what is left of the field that is open: the numbers of the program's own card (renderFieldCard in AgOpenWeb's overlays.js), under the same words.

state["field"] is False with no field open, else
  worked    m2, every pass counted         covered   m2, the ground that was driven at least once
  total     m2 inside the boundary, 0 without one
  rate      hectares an hour, from the speed just now and the width
"""
import math

ACRES, MOST = 2.471053815, 1e11          # acres in a hectare; m2, more than that is no field
TWICE = 0.01            # so much of the field was driven twice before it is told: below that both numbers are as good as the same
LONGEST = 100           # hours; a longer time comes from standing nearly still


def _number(field, k):
    return field[k] if isinstance(field, dict) and type(field.get(k)) in (int, float) and 0 <= field[k] < MOST else None


def hours(state):
    """What is left, in hours at the speed of just now; None where that says nothing: no boundary, nothing left, or the tractor stands."""
    worked, total, rate = (_number(state.get("field"), k) for k in ("worked", "total", "rate"))
    n = (total - worked) / 1e4 / rate if worked is not None and total and rate else 0
    return n if 0 < n < LONGEST else None


def meant(sure):
    """"When will I be done?" is a sum when nothing is known of the field. While it is being worked it asks for what is left there: the shares of both, [[meaning, share], ...] as the network gives them."""
    both = [p for i, p in sure if i in ("area-done", "sum-time")]
    return sorted([("area-done", sum(both)), *((i, p) for i, p in sure if i != "area-done")], key=lambda x: -x[1]) if both else sure


def tell(state, app):
    """{"lead", "list"} for the answer, None when the page tells nothing of it. app: the program's words in the language of the driver."""
    f, word = state.get("field"), lambda w: app.get(w) or w
    if f is False:
        return {"lead": [[word("No field open"), None]], "list": []}
    worked, total, covered = (_number(f, k) for k in ("worked", "total", "covered"))
    if worked is None:
        return None
    line = lambda name, what: f"{word(name)}: \u2066{what}\u2069"
    share = lambda m2: f" ({100 * m2 / total:.0f} %)" if total and m2 <= total else ""
    size = lambda m2: (f"{m2 / 1e4 * ACRES:.2f} ac" if state.get("inches") else f"{m2 / 1e4:.2f} ha") + share(m2)
    out = {"lead": [[line("Worked", size(worked)), None]], "list": []}
    if not total:
        return out | ({"list": [["look", word("The field has no boundary")]]} if total == 0 else {})
    left = max(0, total - worked)
    out["list"].append(["", line("Remaining", size(left))])
    # Every pass counts as worked. With much overlap nothing is left by that number, and a piece still is.
    if covered is not None and (really := max(0, total - covered)) - left > TWICE * total:
        out["list"].append(["look", line("Actual remaining", size(really))])
    if n := hours(state):
        h, m = divmod(math.floor(60 * n + 0.5), 60)
        out["list"].append(["", line("Time left", " ".join([f"{h} h"] * bool(h) + [f"{m} min"] * (bool(m) or not h)))])
    return out
