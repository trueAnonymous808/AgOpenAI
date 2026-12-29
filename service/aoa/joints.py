"""What a tape measure tells that no screen can show: where the implement truly runs.

Three neighbouring passes, each driven the other way. Whoever stands in the middle one and looks the way it was driven measures the joint on the left and the one on the right, in cm: + wider than
it should be, - narrower. An implement that runs 3 cm further to the right than the program believes does so in every pass, as that one is driven: the joint on the left gets 6 cm wider, the
one on the right 6 cm narrower. Passes that lie too far apart make both wider. So the two numbers tell the two things apart.

What it can not tell: a shift to the same side of the field in both directions, as when a roll is counted the wrong way round on an even slope. Then all joints are even, and the whole field lies beside.

The limits below were measured with the rig (steer/joints.py): so far off is the reckoning, at one, two and three places, in 19 of 20 cases."""
import math
import statistics

CODES = {"tape", "lean-right", "lean-wrong", "lean-do", "lean-sure"} | {"tape-" + c for c in "right left far close width good few differs screen first worse set roll".split()}      # texts in knowledge/why
MOST, PLACES = 100, 3           # cm that a joint may be out: more is no joint, or a number typed wrong; how many places are taken
BESIDE = (4, 3, 2)              # cm to the side that are sure enough to be told, at one, two, three places
WIDE = (5, 4, 3)                # the same for the distance of the passes
APART, UNLIKE = 6, 12           # the places differ by more than this to the side, or in the distance of the passes: then no setting is to blame. So with 15 of 180 made-up tractors
SCREEN, LONG = 1, 60            # cm to one side that the screen shows as well, over so many seconds, in both directions


def clean(places):
    """[(left, right), ...] in cm, or None."""
    if not isinstance(places, list) or not 1 <= len(places) <= PLACES:
        return None
    for p in places:
        if not isinstance(p, list) or len(p) != 2 or not all(type(x) in (int, float) and math.isfinite(x) and abs(x) <= MOST for x in p):
            return None
    return [tuple(p) for p in places]


def screen(sums):
    """How far to the right of the line the tractor steers by what its own screen shows, whichever way it drives (cm). That is the steering, and no tape is needed for it."""
    by = sums.get("bothWays", 0) if sums and sums.get("two") and sums.get("seconds", 0) >= LONG else 0
    return by if abs(by) >= SCREEN else 0


def reckon(places, sums=None):
    """beside: cm that the implement runs to the right of where the program believes it, no more than what is left without that which the screen shows; wide: cm that the passes lie too far apart. 0 when it is not sure enough.
    apart: the places differ too much; screen: see above."""
    n, sides, widths = len(places), [(left - right) / 4 for left, right in places], [(left + right) / 2 for left, right in places]
    seen, whole, wide = screen(sums), statistics.mean(sides), statistics.mean(widths)
    # The steering may lose what it does beside the line one day, as the program learns it away. So the smaller of the two: then the joints get more even now, and are still more even after that.
    beside = min(whole, whole - seen, key=abs) if whole * (whole - seen) > 0 else 0
    return {"beside": round(beside) if abs(beside) >= BESIDE[n - 1] else 0, "wide": round(wide) if abs(wide) >= WIDE[n - 1] else 0, "screen": seen,
            "apart": max(sides) - min(sides) > APART or max(widths) - min(widths) > UNLIKE}
