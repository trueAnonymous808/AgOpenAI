"""Invents the tractors that the fault finder and the adviser learn from. Not one of them is in the exam (steer/exam.json), which others wrote.

  python steer/make.py <how many tractors> <first number> <cases.json>             for the fault finder
  python steer/make.py <how many tractors> <first number> <cases.json> --sets      for the adviser

For the fault finder each tractor is driven sound first, then twice as most are, with small things that are not quite right, then four times with one thing wrong or set wrong, on the same
ground with the same chance: so it can be seen whether the fault does any harm at all. Each fault goes from as little as may still do harm to as much as one can think of, without a gap to what is sound. For the adviser each is driven with six different sets of settings."""
import copy
import json
import pathlib
import random
import sys


def tractor(r):
    """A sound tractor on some field, with settings that somebody has set well enough."""
    small = r.random()
    base = r.uniform(1.8, 2.3) if small < 0.15 else r.uniform(2.3, 2.9) if small < 0.7 else r.uniform(2.9, 3.6)
    rate = 10 ** r.uniform(-1.4, -0.55)             # degrees a second for each step of power: 0.04 to 0.28
    friction = r.uniform(4, 40)
    speed = r.choice([r.uniform(3, 6), r.uniform(6, 10), r.uniform(6, 10), r.uniform(10, 14.2)])
    slope = r.choice([0, 0, 0, r.uniform(-3, 3), r.uniform(-9, 9)])
    kind = r.choices(["imu", "dual", "none"], [6, 3, 1])[0]
    c = {"seconds": round(r.choice([r.uniform(60, 160), r.uniform(160, 300)])),
         "speedKmh": round(speed, 1) if r.random() < 0.7 else [[0, round(speed, 1)], [r.randint(40, 200), round(speed, 1)], [260, round(min(14.2, max(3, speed * r.uniform(0.6, 1.5))), 1)]],
         "tractor": {"wheelbase": round(base, 2), "maxSteer": round(r.uniform(28, 48)), "antennaPivot": round(r.uniform(-0.3, 1.8), 2), "antennaHeight": round(r.uniform(2.1, 3.9), 2)},
         "motor": {"degSPerPwm": round(rate, 3), "friction": round(friction, 1), "maxDegS": round(r.uniform(18, 45), 1), "lagS": round(r.uniform(0.02, 0.15), 3), "deadS": round(r.uniform(0.03, 0.16), 3), "playDeg": round(r.uniform(0, 0.8), 2)},
         "sensor": {"noiseDeg": round(10 ** r.uniform(-2, -0.9), 3), "zeroDeg": round(r.gauss(0, 0.25), 2), "scale": round(r.gauss(1, 0.04), 3), "atMotor": r.random() < 0.3},
         "gps": {"hz": r.choice([10, 10, 10, 5]), "noiseM": round(r.uniform(0.003, 0.01), 4), "wanderM": round(r.uniform(0.004, 0.012), 4), "latencyS": round(r.uniform(0.03, 0.15), 3)},
         "imu": {"kind": kind, "noiseDeg": round(10 ** r.uniform(-1.8, -0.9), 3), "driftDegMin": round(r.gauss(0, 0.15), 2), "rollZeroDeg": round(r.gauss(0, 0.12), 2)},
         "ground": {"slopeDeg": round(slope, 1), "slipDeg": round(r.uniform(0.02, 0.25), 2), "rough": round(10 ** r.uniform(-1, -0.15), 2)},
         "pass": {"length": round(r.uniform(110, 420)), "width": round(r.uniform(2.5, 24), 1)}, "settings": {}}
    s = c["settings"]
    # What a careful owner has set: the smallest power moves the motor, the gain fits the motor, the look-ahead fits the speed.
    s["autosteer.minPwm"] = round(min(60, friction * r.uniform(0.9, 1.4) + 3))
    s["autosteer.maxPwm"] = round(r.uniform(140, 250))
    s["autosteer.proportionalGain"] = round(min(200, max(4, r.uniform(1.2, 4.5) / rate)))
    s["autosteer.steerResponseHold"] = round(r.uniform(2.2, 4), 1)
    if r.random() < 0.25:
        s["autosteer.integralGain"] = round(r.uniform(0.05, 0.4), 2)
    # Which method steers: new vehicles start with 6, the older ones keep theirs. Taught with one method only, the fault finder was right with 93 of 97 of the exam's tractors under
    # that one, and with 64 of 97 under method 6.
    s["autosteer.steerMethod"] = r.choices([6, 4, 0, 2, 3, 5, 1], [40, 20, 18, 7, 6, 5, 4])[0]
    driven(c, r)
    return c


def driven(c, r):
    """How the driver turns and hands over to AutoSteer. The figures are what the recordings of a real tractor show, in round numbers: most switch it on while the tractor still comes round."""
    p, how, speed = c.setdefault("pass", {}), r.random(), c.get("speedKmh", 8)
    if how < 0.15:          # the program turns by itself: it needs a field with an edge, and one speed
        p.update(turns="own", length=max(150, p.get("length", 250)))
        c["speedKmh"] = min(10, speed[0][1] if isinstance(speed, list) else speed)
        return
    p["starts"] = []
    for _ in range(12):
        side = r.choice([-1, 1])
        if how < 0.4:       # straight, close to the line, the wheels straight
            aside, askew, wheels = r.uniform(0, 0.2), r.uniform(-2, 2), r.uniform(-1.5, 1.5)
        else:
            aside = min(1.8, 0.45 * 2 ** r.gauss(0, 1.2))
            askew = max(-30, min(8, r.gauss(-12 * aside, 3)))       # it comes towards the line ...
            wheels = max(-20, min(20, r.gauss(-0.8 * askew, 5)))    # ... and the wheels are on their way back
        p["starts"].append([round(side * aside, 2), round(side * askew, 1), round(side * wheels, 1)])


strong = lambda r, low, high: low * (high / low) ** r.random()
sign = lambda r: r.choice([-1, 1])


def broken(c, cause, r):
    """The same tractor with one thing wrong."""
    c = copy.deepcopy(c)
    s, m, w, g, i = c["settings"], c["motor"], c["sensor"], c["gps"], c["imu"]
    both = lambda least=260: c.update(seconds=max(c["seconds"], least)) or c["pass"].update(length=min(c["pass"]["length"], 230))
    if cause == "gain-low":
        s["autosteer.proportionalGain"] = max(1, round(strong(r, 0.08, 0.9) / m["degSPerPwm"]))
        s["autosteer.minPwm"] = max(1, round(m["friction"] * r.uniform(0.6, 1.4)))
    elif cause == "gain-high":
        m["degSPerPwm"] = round(strong(r, 0.12, 0.6), 2)
        m["friction"] = round(r.uniform(3, 20), 1)
        m["maxDegS"] = round(r.uniform(30, 60))
        m["deadS"] = round(r.uniform(0.06, 0.2), 3)
        s["autosteer.proportionalGain"] = min(200, round(strong(r, 6, 100) / m["degSPerPwm"]))
        s["autosteer.minPwm"] = round(m["friction"] * r.uniform(1, 2.5) + 3)
        s["autosteer.maxPwm"] = round(r.uniform(120, 255))
    elif cause == "min-pwm-low":
        m["friction"] = round(strong(r, 20, 90), 1)
        m["degSPerPwm"] = round(max(m["degSPerPwm"], 0.08), 3)
        s["autosteer.minPwm"] = max(1, round(m["friction"] * r.uniform(0.02, 0.5)))
        s["autosteer.proportionalGain"] = round(r.uniform(8, 60))
        s["autosteer.maxPwm"] = round(r.uniform(180, 255))
    elif cause == "motor-weak":
        m["degSPerPwm"] = round(strong(r, 0.008, 0.04), 4)
        m["maxDegS"] = round(strong(r, 2, 9), 1)
        s["autosteer.proportionalGain"] = round(r.uniform(40, 150))
    elif cause == "motor-dead":
        m["deadFrom"] = round(r.uniform(5, c["seconds"] * 0.75))
    elif cause == "look-short":
        s["autosteer.steerResponseHold"] = round(r.uniform(1, 1.9), 1)
        c["speedKmh"] = round(r.uniform(6, 14.2), 1)
        m["deadS"] = round(m["deadS"] * r.uniform(1, 2.5), 3)
    elif cause == "look-long":
        s["autosteer.steerResponseHold"] = round(r.uniform(5, 10), 1)
    elif cause == "play":
        m["playDeg"], w["atMotor"] = round(strong(r, 1.5, 10), 1), True
    elif cause == "sensor-zero":
        w["zeroDeg"] = round(sign(r) * strong(r, 1, 8), 1)
    elif cause == "sensor-scale":
        w["scale"] = round(r.choice([strong(r, 0.35, 0.8), strong(r, 1.25, 2.4)]), 2)
    elif cause == "sensor-jumps":
        if r.random() < 0.65:
            w["jumpsPerMin"], w["jumpDeg"] = round(strong(r, 1, 25), 1), round(strong(r, 1.5, 12), 1)
        else:
            w["noiseDeg"] = round(strong(r, 0.35, 1.6), 2)
    elif cause == "sensor-stuck":
        w["stuckFrom"] = round(r.uniform(5, c["seconds"] * 0.75))
    elif cause == "roll-zero":
        i["rollZeroDeg"] = round(sign(r) * strong(r, 0.7, 5), 1)
        both()
    elif cause == "roll-inverted":
        i["rollInverted"] = True
        c["ground"]["slopeDeg"] = round(sign(r) * r.uniform(2, 12), 1)
        c["ground"]["slipDeg"] = round(r.uniform(0.08, 0.3), 2)
        both()
    elif cause == "gps-jumps":
        g["jumpsPerMin"], g["jumpM"] = round(strong(r, 0.5, 12), 1), round(strong(r, 0.04, 0.6), 2)
    elif cause == "no-rtk":
        fix = r.choice([5, 5, 1])
        g["fix"] = fix if r.random() < 0.7 else [[0, 4], [r.randint(20, 90), fix]]
    elif cause == "heading-bad":
        i["kind"] = "imu"
        if r.random() < 0.5:
            i["driftDegMin"] = round(sign(r) * strong(r, 2, 100), 1)
        else:
            i["noiseDeg"] = round(strong(r, 0.4, 4), 2)
    elif cause == "rough":
        c["ground"]["rough"] = round(strong(r, 1.1, 4.5), 1)
    elif cause == "reversed":
        r.choice([m, w])["inverted"] = True
    else:
        raise ValueError(cause)
    return c


def nearly(c, r):
    """The same tractor as it is in most yards: some things are not quite as they should be, and it steers well all the same. Whether it does is looked at in teach.py."""
    c = copy.deepcopy(c)
    s, m, w, g, i = c["settings"], c["motor"], c["sensor"], c["gps"], c["imu"]
    for what in r.sample(["gain", "gain", "minPwm", "hold", "maxPwm", "sensor", "zero", "zero", "zero", "scale", "play", "imu", "roll", "gps", "rough", "slope"], r.randint(2, 5)):
        if what == "gain":
            s["autosteer.proportionalGain"] = min(200, max(1, round(strong(r, 0.9, 12) / m["degSPerPwm"])))
        elif what == "minPwm":
            s["autosteer.minPwm"] = max(1, round(m["friction"] * r.uniform(0.55, 2) + r.choice([0, 3])))
        elif what == "hold":
            s["autosteer.steerResponseHold"] = round(r.uniform(1.9, 4.8), 1)
        elif what == "maxPwm":
            s["autosteer.maxPwm"] = round(r.uniform(90, 255))
        elif what == "sensor":
            w["noiseDeg"] = round(strong(r, 0.05, 0.3), 2)
        elif what == "zero":
            w["zeroDeg"] = round(r.uniform(-1.5, 1.5), 2)      # up to there the program learns it, and nothing is seen of it
        elif what == "scale":
            w["scale"] = round(r.uniform(0.87, 1.14), 2)
        elif what == "play":
            m["playDeg"] = round(r.uniform(0.5, 1.8), 1)
        elif what == "imu":
            i["noiseDeg"] = round(strong(r, 0.05, 0.35), 2)
        elif what == "roll":
            i["rollZeroDeg"] = round(r.uniform(-0.45, 0.45), 2)
        elif what == "gps":
            g.update(hz=r.choice([5, 10]), noiseM=round(r.uniform(0.006, 0.014), 3), wanderM=round(r.uniform(0.008, 0.018), 3))
        elif what == "rough":
            c["ground"]["rough"] = round(r.uniform(0.4, 1), 2)
        elif what == "slope":
            c["ground"]["slopeDeg"] = round(sign(r) * r.uniform(2, 9), 1)
    return c


CAUSES = ["gain-low", "gain-high", "min-pwm-low", "motor-weak", "motor-dead", "look-short", "look-long", "play", "sensor-zero", "sensor-scale", "sensor-jumps", "sensor-stuck",
          "roll-zero", "roll-inverted", "gps-jumps", "no-rtk", "heading-bad", "rough", "reversed"]


def settings(c, r):
    """What somebody may have set on this tractor: from well to badly."""
    good, far = c["settings"], r.choice([0.35, 0.8, 1.3])
    times = lambda spread: 2 ** max(-3, min(3, r.gauss(0, spread * 1.6)))
    s = {"autosteer.proportionalGain": min(200, max(1, round(good["autosteer.proportionalGain"] * times(far)))),
         "autosteer.minPwm": min(100, max(1, round(good["autosteer.minPwm"] * times(far * 0.8)))),
         "autosteer.steerResponseHold": round(min(10, max(1, good["autosteer.steerResponseHold"] * times(far * 0.6))), 1),
         "autosteer.maxPwm": round(r.choice([good["autosteer.maxPwm"], r.uniform(90, 255)])),
         "autosteer.integralGain": r.choice([0, 0, round(r.uniform(0.05, 0.6), 2)]), "autosteer.steerMethod": good["autosteer.steerMethod"]}
    return good if r.random() < 0.15 else s


def sets(many, first, path):
    out = []
    for n in range(first, first + many):
        r = random.Random(500000 + n)
        c = tractor(r)
        c["ground"]["rough"], c["seconds"] = min(c["ground"]["rough"], 0.5), round(r.uniform(150, 260))
        c["settings"].setdefault("autosteer.integralGain", 0)
        if r.random() < 0.3:            # among them those where the motor is not what it was
            c["motor"]["degSPerPwm"] = round(c["motor"]["degSPerPwm"] * r.uniform(0.4, 2.5), 3)
            c["motor"]["friction"] = round(c["motor"]["friction"] * r.uniform(0.6, 2.2), 1)
        out += [{"name": f"s{n}-{k}-set", "seed": 500000 + n, **(c | {"settings": settings(c, r)})} for k in range(6)]
    pathlib.Path(path).write_text(json.dumps(out), encoding="utf-8")
    print(len(out), "cases")


def main(many, first, path):
    out = []
    for n in range(first, first + many):
        r = random.Random(7000 + n)
        c = tractor(r)
        as_it_is, faults = nearly(c, r), r.sample(CAUSES, 4)
        cases = [("fine", c), ("nearly", as_it_is), ("nearly", nearly(c, r)), *((f, broken(c, f, r)) for f in faults[:2]), *((f, broken(as_it_is, f, r)) for f in faults[2:])]
        out += [{"name": f"t{n}-{k}-{cause}", "seed": 7000 + n, **case} for k, (cause, case) in enumerate(cases)]
    pathlib.Path(path).write_text(json.dumps(out), encoding="utf-8")
    print(len(out), "cases")


if __name__ == "__main__":
    (sets if "--sets" in sys.argv else main)(int(sys.argv[1]), int(sys.argv[2]), sys.argv[3])
