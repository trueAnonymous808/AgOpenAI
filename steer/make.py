"""Invents the tractors that the fault finder and the adviser learn from. Not one of them is in the exam (steer/exam.json), which others wrote.

  python steer/make.py <how many tractors> <first number> <cases.json>             for the fault finder
  python steer/make.py <how many tractors> <first number> <cases.json> --sets      for the adviser

For the fault finder each tractor is driven sound first, then with one thing wrong or set wrong, on the same ground with the same chance: so it can be seen whether the
fault does any harm at all. For the adviser each is driven with six different sets of settings."""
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
    return c


strong = lambda r, low, high: low * (high / low) ** r.random()
sign = lambda r: r.choice([-1, 1])


def broken(c, cause, r):
    """The same tractor with one thing wrong."""
    c = copy.deepcopy(c)
    s, m, w, g, i = c["settings"], c["motor"], c["sensor"], c["gps"], c["imu"]
    both = lambda least=260: c.update(seconds=max(c["seconds"], least)) or c["pass"].update(length=min(c["pass"]["length"], 230))
    if cause == "gain-low":
        s["autosteer.proportionalGain"] = max(1, round(0.5 / m["degSPerPwm"] / strong(r, 1, 6)))
        s["autosteer.minPwm"] = max(1, round(m["friction"] * r.uniform(0.6, 1)))
    elif cause == "gain-high":
        m["degSPerPwm"] = round(strong(r, 0.25, 0.6), 2)
        m["friction"] = round(r.uniform(3, 20), 1)
        m["maxDegS"] = round(r.uniform(30, 60))
        m["deadS"] = round(r.uniform(0.06, 0.2), 3)
        s["autosteer.proportionalGain"] = round(strong(r, 60, 200))
        s["autosteer.minPwm"] = round(m["friction"] * r.uniform(1, 2.5) + 3)
        s["autosteer.maxPwm"] = round(r.uniform(180, 255))
    elif cause == "min-pwm-low":
        m["friction"] = round(strong(r, 35, 90), 1)
        m["degSPerPwm"] = round(max(m["degSPerPwm"], 0.08), 3)
        s["autosteer.minPwm"] = max(1, round(m["friction"] * r.uniform(0.02, 0.4)))
        s["autosteer.proportionalGain"] = round(r.uniform(8, 45))
        s["autosteer.maxPwm"] = round(r.uniform(180, 255))
    elif cause == "motor-weak":
        m["degSPerPwm"] = round(strong(r, 0.008, 0.028), 4)
        m["maxDegS"] = round(strong(r, 2, 8), 1)
        s["autosteer.proportionalGain"] = round(r.uniform(40, 150))
    elif cause == "motor-dead":
        m["deadFrom"] = round(r.uniform(5, c["seconds"] * 0.75))
    elif cause == "look-short":
        s["autosteer.steerResponseHold"] = round(r.uniform(1, 1.7), 1)
        c["speedKmh"] = round(r.uniform(7, 14.2), 1)
        m["deadS"] = round(m["deadS"] * r.uniform(1, 2.5), 3)
    elif cause == "look-long":
        s["autosteer.steerResponseHold"] = round(r.uniform(6, 10), 1)
    elif cause == "play":
        m["playDeg"], w["atMotor"] = round(strong(r, 2, 9), 1), True
    elif cause == "sensor-zero":
        w["zeroDeg"] = round(sign(r) * strong(r, 1.5, 7), 1)
    elif cause == "sensor-scale":
        w["scale"] = round(r.choice([strong(r, 0.35, 0.72), strong(r, 1.4, 2.4)]), 2)
    elif cause == "sensor-jumps":
        if r.random() < 0.65:
            w["jumpsPerMin"], w["jumpDeg"] = round(strong(r, 2, 20), 1), round(strong(r, 2, 10), 1)
        else:
            w["noiseDeg"] = round(strong(r, 0.25, 1), 2)
    elif cause == "sensor-stuck":
        w["stuckFrom"] = round(r.uniform(5, c["seconds"] * 0.75))
    elif cause == "roll-zero":
        i["rollZeroDeg"] = round(sign(r) * strong(r, 0.9, 4), 1)
        both()
    elif cause == "roll-inverted":
        i["rollInverted"] = True
        c["ground"]["slopeDeg"] = round(sign(r) * r.uniform(2.5, 11), 1)
        c["ground"]["slipDeg"] = round(r.uniform(0.08, 0.3), 2)
        both()
    elif cause == "gps-jumps":
        g["jumpsPerMin"], g["jumpM"] = round(strong(r, 1, 10), 1), round(strong(r, 0.06, 0.5), 2)
    elif cause == "no-rtk":
        fix = r.choice([5, 5, 1])
        g["fix"] = fix if r.random() < 0.7 else [[0, 4], [r.randint(20, 90), fix]]
    elif cause == "heading-bad":
        i["kind"] = "imu"
        if r.random() < 0.5:
            i["driftDegMin"] = round(sign(r) * strong(r, 2, 15), 1)
        else:
            i["noiseDeg"] = round(strong(r, 0.4, 2), 2)
    elif cause == "rough":
        c["ground"]["rough"] = round(strong(r, 1.3, 4), 1)
    elif cause == "reversed":
        r.choice([m, w])["inverted"] = True
    else:
        raise ValueError(cause)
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
         "autosteer.integralGain": r.choice([0, 0, round(r.uniform(0.05, 0.6), 2)])}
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
        for k, cause in enumerate(["fine", *r.sample(CAUSES, 4)]):
            out.append({"name": f"t{n}-{k}-{cause}", "seed": 7000 + n, **(c if cause == "fine" else broken(c, cause, r))})
    pathlib.Path(path).write_text(json.dumps(out), encoding="utf-8")
    print(len(out), "cases")


if __name__ == "__main__":
    (sets if "--sets" in sys.argv else main)(int(sys.argv[1]), int(sys.argv[2]), sys.argv[3])
