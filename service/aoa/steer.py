"""What is wrong with the steering, and which setting would serve it better: worked out by small networks (steer/teach.py, steer/advise.py) from how the
tractor drove, as ui/drive.js sums it up on the page. No position is among it. Nothing is set here: it only tells.

drive, as the page sends it: {"sums": {name: number, ...}}, what ui/drive.js made of the last minutes that AutoSteer drove."""
import math

from . import texts

SURE, MAYBE = 0.5, 0.15         # the share from which one cause is told as the likeliest; from which another is named beside it
WORTH = 0.2                     # settings are proposed when they are expected to bring the tractor at least so much nearer to the line ...
LEAST = 2.5                     # ... and it is at least so far off now (cm): below that there is little to be had
MANY, BEGIN = 3, 6              # the beginnings of the passes are spoken of from so many on, when the tractor is so far off the line in their first ten seconds (cm)
TURNED, BESIDE = 4, 15          # the wheels were still turned (degrees), the tractor was far beside the line (cm) when AutoSteer was switched on
ZERO = 2                        # from so many degrees on a sensor's zero is called wrong
ROOM = 0.6                      # the smallest power of the motor is never raised above this share of the greatest
SETTING = {"gain-low", "gain-high", "min-pwm-low", "look-short", "look-long", "fine"}       # here settings help; what is broken is mended first
# What may be proposed: the program's name, the text beside it on the screen, the limits, whole numbers or how many places.
SETS = {"gain": ("proportionalGain", "Proportional Gain", 1, 200, 0), "minPwm": ("minPwm", "Minimum To Move (low PWM)", 1, 120, 0),
        "hold": ("steerResponseHold", "Steer Response", 1, 10, 1), "maxPwm": ("maxPwm", "Max Limit (high PWM)", 50, 255, 0), "integral": ("integralGain", "Integral", 0, 1, 2)}
# Where one of them is at fault, only the way that mends it.
ONLY = {"gain-low": ("gain", 1), "gain-high": ("gain", -1), "min-pwm-low": ("minPwm", 1), "look-short": ("hold", 1), "look-long": ("hold", -1)}
STEPS = {"gain": (0.4, 0.5, 0.63, 0.8, 1.25, 1.6, 2, 2.5), "minPwm": (0.5, 0.63, 0.8, 1.25, 1.6, 2, 2.5), "hold": (0.6, 0.75, 0.87, 1.15, 1.33, 1.6)}
# As ui/drive.js divides them for the networks
UNIT = {"gain": 10, "minPwm": 10, "maxPwm": 100, "hold": 1, "integral": 1}
# The program's own tractor check, as one of the sums
CHECKS = {"Range of the sensor": "Range", "Steer angle sensor zero": "Zero", "Zero from day to day": "Wander", "Jumps in the sensor's signal": "Signal", "Sensor against the IMU": "Agrees",
          "Motor did not follow": "Follows", "Turning speed": "Speed", "Play in the steering": "Play", "Play": "Play", "Antenna to the side": "Side"}

# The judge's causes, and every text that this needs in knowledge/why/
CAUSES = ("fine", "gain-low", "gain-high", "min-pwm-low", "motor-weak", "motor-dead", "look-short", "look-long", "play", "sensor-zero", "sensor-scale", "sensor-jumps", "sensor-stuck",
          "roll-zero", "roll-inverted", "gps-jumps", "no-rtk", "heading-bad", "rough", "reversed")
CODES = {"drove", "drove-unsure", "drove-little", "may-be", "advise", "begin", "begin-wheels", "begin-near", "begin-room", "begin-own"} | {f"{a}-{c}" for a in ("is", "do") for c in CAUSES}


def more(sums):
    """The sums with some that say plainly what the networks would have to find out: how far the angle shown is from the one that is driven, and whether RTK was away.
    A check of the program that is not among them is still being measured."""
    large = lambda n: math.log2(max(0.2, min(5.0, sums.get(n + "Large", 1))) if sums.get(n + "LargeHas", 0) > 1 else 1)
    a, b = large("gps"), large("imu")
    both = (a + b) / 2 if b else a
    return {"check" + v: 0.5 for v in CHECKS.values()} | sums | {"countsFar": abs(both), "countsMuch": both, "noRtk": min(1.0, 10 * (1 - sums.get("rtk", 1)))}


def layers(net):
    """Pairs of (weights, what is added), as numbers with a point: whole ones among them would be slower."""
    return [([[float(v) for v in row] for row in net[n]], [float(v) for v in net[n + 1]]) for n in range(0, len(net), 2)]


def through(x, layer, last=False):
    rows, more = layer
    out = [sum(map(float.__mul__, row, x)) + b for row, b in zip(rows, more)]
    return out if last else [v if v > 0 else 0.0 for v in out]


class Sums:
    """What both have in common: the sums in their order, each brought to the same size."""
    def __init__(self, path):
        told = self.told = texts.read(path)
        self.names, self.middle, self.wide = told["sums"], told["middle"], told["wide"]
        self.nets = [layers(n) for n in told["nets"]]

    def even(self, sums):
        sums = more(sums)
        return [max(-4.0, min(4.0, (sums.get(n, 0) - m) / w)) for n, m, w in zip(self.names, self.middle, self.wide)]


class Judge(Sums):
    """What is wrong."""
    def causes(self, sums):
        """[(cause, share), ...], the likeliest first."""
        x, total = self.even(sums), [0.0] * len(self.told["causes"])
        for a, b, c in self.nets:
            out = through(through(through(x, a), b), c, True)
            top = max(out)
            e = [math.exp(v - top) for v in out]
            total = [t + v / sum(e) / len(self.nets) for t, v in zip(total, e)]
        # What can not be, or does nothing: the look-ahead under a method that does not go by it, and a zero of the sensor so little out that the program has learnt it. That zero is the angle
        # that keeps the tractor straight.
        never = {*(() if follows(sums) else ("look-short", "look-long")), *(("sensor-zero",) if abs(sums.get("askedBoth", 0)) < ZERO else ())}
        total = [0.0 if c in never else t for c, t in zip(self.told["causes"], total)]
        total = [t / sum(total) for t in total]
        return sorted(zip(self.told["causes"], total), key=lambda v: -v[1])


class Adviser(Sums):
    """Which settings would serve better."""
    def propose(self, sums, cause=None):
        """({setting: (now, better)}, the share of the distance to the line that is expected to stay), or ({}, 1.0). cause: what the judge holds for the likeliest."""
        only, way = ONLY.get(cause, (None, 0))
        now = {n: sums.get(n, 0) * UNIT[n] for n in SETS}
        if not all(now[n] >= SETS[n][2] for n in ("gain", "minPwm", "hold", "maxPwm")):
            return {}, 1.0
        x, many = self.even(sums), len(self.names)
        # The part of the first layer that does not change is worked out once.
        ready = [([sum(map(float.__mul__, row, x)) + v for row, v in zip(*a)], [row[many:] for row in a[0]], b, c) for a, b, c in self.nets]
        log = lambda n, new: math.log2(max(new[n], 1e-3) / max(now[n], 1e-3))

        def expects(new):
            step = [max(-6.0, min(6.0, v)) for v in (log("gain", new), log("minPwm", new), 2 * log("hold", new), 2 * log("maxPwm", new), 3.0 * (new["integral"] - now["integral"]))]
            all_ = []
            for start, rows, b, c in ready:
                h = [v if v > 0 else 0.0 for v in (s + sum(map(float.__mul__, row, step)) for s, row in zip(start, rows))]
                all_.append(through(through(h, b), c, True)[0])
            m = sum(all_) / len(all_)
            return m + math.sqrt(sum((v - m) ** 2 for v in all_) / (len(all_) - 1))       # where the networks do not agree, it counts as worse

        best, least = dict(now), 0.0
        for _ in range(3):
            before = least
            for n, steps in STEPS.items():
                if n == "hold" and not follows(sums):
                    continue
                _, _, low, high, places = SETS[n]
                for s in steps:
                    if n == only and (s - 1) * way < 0:
                        continue
                    new = best | {n: float(round(max(low, min(high, now[n] * s)), places))}
                    # The motor needs room between its smallest and its greatest power to steer at all.
                    if n == "minPwm" and new[n] > now[n] and new[n] > ROOM * now["maxPwm"]:
                        continue
                    # A small change that promises next to nothing is left out.
                    if (e := expects(new)) < least - 0.03:
                        best, least = new, e
            if least > before - 0.01:
                break
        return {n: (now[n], best[n]) for n in SETS if best[n] != now[n]}, math.exp(least)


def follows(sums):
    """Whether the steering method goes by the look-ahead (Steer Response): pure pursuit alone does. Where the page does not tell the method, it may be."""
    return not (sums.get("methodStanley") or sums.get("methodPlans"))


def begins(sums):
    """What there is to tell of the beginnings of the passes: [(texts, cm beside the line, metres until it was held), ...]."""
    much, out = lambda who: sums.get(who + "Many", 0) >= MANY and sums.get(who + "Off", 0) >= BEGIN, []
    if much("begin"):
        wheels, beside = sums.get("beginWheels", 0) >= TURNED, sums.get("beginFrom", 0) >= BESIDE
        why = "begin-wheels" if wheels else "begin-near" if beside else None
        if why:
            out.append((("begin", why, "begin-room"), sums.get("beginFrom", 0), sums.get("beginWay", 0)))
    if much("own"):
        out.append((("begin-own",), sums.get("ownFrom", 0), sums.get("ownWay", 0)))
    return out


def clean(drive):
    """The sums that came from the page, or None when they are not whole."""
    sums = drive.get("sums") if isinstance(drive, dict) else None
    if not isinstance(sums, dict) or len(sums) > 400 or "seconds" not in sums or not all(type(v) in (int, float) and math.isfinite(v) for v in sums.values()):
        return None
    return sums


def with_checks(sums, rows):
    """The sums together with the program's tractor check: [(state, name, ...), ...] of findings.py."""
    return sums | {"check" + CHECKS[name]: (0.5, 0, 1, 1)[state] for state, name, *_ in rows if name in CHECKS}
