"""The sums of the field: hectares from length and width, litres per hectare from a nozzle, kilos of seed. Worked out by rule, never by a model. What was said fills the card, and the driver sees every
number that it was worked out with, and can put it right."""
import math

from .aloud import front
from .numbers import DOT, Units

# How much one of each is of the first.
KINDS = {
    "long": {"m": 1, "km": 1000, "cm": 0.01, "ft": 0.3048, "in": 0.0254, "mi": 1609.344}, "short": {"cm": 1, "mm": 0.1, "m": 100, "in": 2.54, "ft": 30.48},
    "area": {"ha": 1, "m²": 1e-4, "ac": 0.40468564, "km²": 100}, "speed": {"km/h": 1, "mph": 1.609344, "m/s": 3.6}, "tank": {"l": 1, "m³": 1000, "gal": 3.785411784}, "flow": {"l/min": 1, "gal/min": 3.785411784},
    "spray": {"l/ha": 1, "gal/ac": 9.35396}, "mass": {"kg": 1, "g": 0.001, "t": 1000, "lb": 0.45359237}, "heavy": {"t": 1, "kg": 0.001, "lb": 0.00045359237}, "light": {"g": 1, "kg": 1000, "lb": 453.59237},
    "spread": {"kg/ha": 1, "t/ha": 1000, "lb/ac": 1.12085}, "time": {"h": 1, "min": 1 / 60, "s": 1 / 3600}, "seconds": {"s": 1, "min": 60}, "part": {"%": 1}, "count": {"": 1}, "rain": {"mm": 1, "in": 25.4},
    "gain": {"ha/h": 1, "ac/h": 0.40468564}, "crop": {"t/ha": 1, "kg/ha": 0.001, "lb/ac": 0.00112085}, "slant": {"°": 1}, "water": {"m³": 1, "l": 0.001, "gal": 0.003785411784}, "burn": {"l/ha": 1, "gal/ac": 9.35396}}
# "Ten kilometres" is a speed where a speed is asked for, and "two hundred litres" what goes on a hectare.
MEANT = {"speed": {"km": "km/h", "mi": "mph", "m": None}, "spray": {"l": "l/ha", "gal": "gal/ac"}, "spread": {"kg": "kg/ha", "t": "t/ha", "lb": "lb/ac"}, "flow": {"l": "l/min", "gal": "gal/min"}}
METRIC = {"long": "m", "short": "cm", "area": "ha", "speed": "km/h"}
INCHES = {"long": "ft", "short": "in", "area": "ac", "speed": "mph", "tank": "gal", "flow": "gal/min", "spray": "gal/ac", "mass": "lb", "spread": "lb/ac", "gain": "ac/h", "crop": "lb/ac", "rain": "in", "water": "gal", "burn": "gal/ac", "heavy": "lb"}
SAME = [("ha", "ac"), ("m²", "ha"), ("km²", "ha"), ("m", "ft"), ("cm", "in"), ("mm", "in"), ("km", "mi"), ("km/h", "mph"), ("m/s", "km/h"), ("l", "gal"), ("l/ha", "gal/ac"), ("m³", "l"), ("kg", "lb"), ("g", "kg"), ("t", "kg"), ("kg/ha", "lb/ac"), ("t/ha", "kg/ha"), ("bar", "psi")]
SIZES = [dict(all_) for name, all_ in KINDS.items() if name not in ("count", "part", "slant", "gain")] + [{"bar": 1, "psi": 0.0689476}]


# id: ([(field, kind, least, most)], what comes out: {name in the sentence: (number, kind)})
def _seed(seeds, grain, comes): return {"a": (seeds * grain / comes, "spread")}
def _tank(tank, spray, area): return {"a": (tank / spray, "area"), "b": (math.ceil(round(area * spray / tank, 6)), "count"), "c": (area * spray, "tank")}
def _slope(rise, along): return {"a": (100 * rise / along, "part"), "b": (math.degrees(math.atan(rise / along)), "slant")}


SUMS = {
    "sum-area": ([("length", "long", 1, 50000), ("width", "long", 1, 50000)], lambda length, width: {"a": (length * width / 1e4, "area")}),
    "sum-triangle": ([("base", "long", 1, 50000), ("height", "long", 1, 50000)], lambda base, height: {"a": (base * height / 2e4, "area")}),
    "sum-gain": ([("speed", "speed", 0.1, 60), ("width", "long", 0.2, 100)], lambda speed, width: {"a": (speed * width / 10, "gain")}),
    "sum-time": ([("area", "area", 0.01, 10000), ("speed", "speed", 0.1, 60), ("width", "long", 0.2, 100)], lambda area, speed, width: {"a": (area * 10 / speed / width, "time")}),
    "sum-passes": ([("field", "long", 1, 50000), ("width", "long", 0.2, 100)], lambda field, width: {"a": (math.ceil(round(field / width, 6)), "count")}),
    "sum-speed": ([("way", "long", 1, 10000), ("time", "seconds", 1, 7200)], lambda way, time: {"a": (3.6 * way / time, "speed")}),
    "sum-seed": ([("seeds", "count", 1, 2000), ("grain", "light", 0.1, 2000), ("comes", "part", 1, 100)], _seed),
    "sum-plants": ([("plants", "count", 1000, 5000000), ("row", "short", 5, 300)], lambda plants, row: {"a": (1e8 / plants / row, "short")}),
    "sum-spray": ([("flow", "flow", 0.05, 20), ("speed", "speed", 0.5, 40), ("gap", "short", 5, 300)], lambda flow, speed, gap: {"a": (6e4 * flow / speed / gap, "spray")}),
    "sum-nozzle": ([("spray", "spray", 10, 2000), ("speed", "speed", 0.5, 40), ("gap", "short", 5, 300)], lambda spray, speed, gap: {"a": (spray * speed * gap / 6e4, "flow")}),
    "sum-tank": ([("tank", "tank", 10, 40000), ("spray", "spray", 10, 2000), ("area", "area", 0.01, 10000)], _tank),
    "sum-spread": ([("mass", "mass", 0.01, 50000), ("width", "long", 0.2, 100), ("way", "long", 1, 10000)], lambda mass, width, way: {"a": (mass * 1e4 / width / way, "spread")}),
    "sum-feed": ([("need", "spread", 1, 1000), ("holds", "part", 0.1, 100)], lambda need, holds: {"a": (100 * need / holds, "spread")}),
    "sum-all": ([("each", "spread", 0.1, 100000), ("area", "area", 0.01, 10000)], lambda each, area: {"a": (each * area, "mass")}),
    "sum-crop": ([("mass", "heavy", 0.01, 100000), ("area", "area", 0.01, 10000)], lambda mass, area: {"a": (mass / area, "crop")}),
    "sum-dry": ([("mass", "heavy", 0.001, 100000), ("wet", "part", 1, 95), ("dry", "part", 1, 95)], lambda mass, wet, dry: {"a": (mass * (100 - wet) / (100 - dry), "heavy"), "b": (mass - mass * (100 - wet) / (100 - dry), "heavy")} if wet >= dry else None),
    "sum-slip": ([("free", "long", 1, 1000), ("pull", "long", 1, 1000)], lambda free, pull: {"a": (100 * (free - pull) / free, "part")} if free >= pull else None),
    "sum-slope": ([("rise", "long", 0.01, 5000), ("along", "long", 0.1, 50000)], _slope),
    "sum-fuel": ([("tank", "tank", 0.1, 10000), ("area", "area", 0.01, 10000)], lambda tank, area: {"a": (tank / area, "burn")}),
    "sum-round": ([("across", "long", 0.1, 100), ("length", "long", 0.1, 200)], lambda across, length: {"a": (math.pi / 4 * across * across * length, "water")}),
    "sum-rain": ([("rain", "rain", 0.1, 1000), ("area", "area", 0.01, 10000)], lambda rain, area: {"a": (rain * area * 10, "water"), "b": (rain, "count")}),
    "sum-units": ([], None)}
SIGNS = list(dict.fromkeys(u for all_ in SIZES for u in all_)) + ["%", "°C", "°F", "°"]


def written(n, lang):
    """A number as one writes it there, as exactly as anybody needs it."""
    n = round(n * (1 + 1e-12), 0 if abs(n) >= 100 else 1 if abs(n) >= 10 else 2 if abs(n) >= 0.1 else 4)
    text = f"{n:.4f}".rstrip("0").rstrip(".")
    return text if lang in DOT else text.replace(".", ",")


class Sums:
    """texts: knowledge/sums/<language>.json"""

    def __init__(self, texts, lang):
        self.texts, self.lang = texts, lang
        self.own = {u: (x["is"], x["of"]) for u, x in texts.get("own", {}).items()}            # measures that only this country has
        self.units = Units({u: x if isinstance(x, list) else [x] for u, x in texts["units"].items()} | {u: x["words"] for u, x in texts.get("own", {}).items()}, SIGNS + list(self.own), lang)

    def _in(self, kind, unit):
        """What one of a unit is in the first of its kind, None when it is something else."""
        unit = MEANT.get(kind, {}).get(unit, unit)
        if unit in KINDS[kind]:
            return unit, KINDS[kind][unit]
        if unit in self.own and self.own[unit][1] in KINDS[kind]:
            return unit, self.own[unit][0] * KINDS[kind][self.own[unit][1]]
        return None

    def heard(self, id_, text):
        """{field: [number, unit]}: what was said, as far as it is clear which number is for what."""
        fields, said, out = SUMS[id_][0], self.units.found(text, self.lang), {}
        free = lambda unit: [f for f, kind, *_ in fields if f not in out and self._in(kind, unit)] if unit else []
        for at, (n, unit) in enumerate(said):
            if unit is None:                # 300 by 200 m, 250 m long and 120 wide: the same unit
                near = [u for _, u in said[at + 1:at + 2] + said[max(0, at - 1):at] if u and sum(bool(self._in(kind, u)) for _, kind, *_ in fields) > 1]
                unit = near[0] if near else None
            if places := free(unit):
                kind = next(k for f, k, *_ in fields if f == places[0])
                out[places[0]] = [n, self._in(kind, unit)[0]]
        left, bare = [(f, kind) for f, kind, *_ in fields if f not in out], [n for n, u in said if u is None and [n, None] not in out.values()]
        bare = [n for n in bare if n not in [v[0] for v in out.values()]]
        counts = [f for f, kind in left if kind == "count"]
        if len(bare) == len(left) or counts and len(bare) == len(counts):
            for (f, kind), n in zip([x for x in left if len(bare) == len(left) or x[1] == "count"], bare):
                out[f] = [n, None]
        if id_ == "sum-tank" and "tank" in out and "spray" in out and "l" in (out["tank"][1], "") and out["tank"][0] < out["spray"][0]:
            out["tank"][0], out["spray"][0] = out["spray"][0], out["tank"][0]
        return out

    def _unit(self, kind, inches):
        return INCHES.get(kind) if inches and kind in INCHES else next(iter(KINDS[kind]))

    def card(self, id_, values, inches=False):
        """What the page shows: the fields with what is known, and the result when all is there and can be."""
        fields, reckon = SUMS[id_]
        t, shown, known = self.texts["sums"].get(id_, {}), [], {}
        for f, kind, least, most in fields:
            n, unit = values.get(f) or (None, None)
            unit, size = self._in(kind, unit) or (lambda u: (u, KINDS[kind][u]))(self._unit(kind, inches))
            units = [u for u in KINDS[kind] if u] + [u for u in self.own if self._in(kind, u)]
            wrong = n is not None and not least <= n * size * (1 + 1e-9) <= most * (1 + 2e-9)
            shown.append({"key": f, "name": t["names"][f], "value": n, "unit": unit, "units": units} | ({"wrong": True} if wrong else {}))
            if n is not None and not wrong:
                known[f] = n * size
        out = {"id": id_, "fields": shown}
        if len(known) == len(fields) and (got := reckon(**known)):
            signs, words = {}, {}
            for name, (n, kind) in got.items():
                unit = self._unit(kind, inches)
                n = written(n / KINDS[kind][unit], self.lang)
                signs[name], words[name] = f"\u2068{n}{' ' if unit not in ('%', '°') else ''}{unit}\u2069".replace(" \u2069", "\u2069"), self.said(n, unit)
            put = lambda all_: "".join(all_.get(p[1:-1], p) if p[:1] == "{" else p for p in _cut(t["out"]))
            out |= {"out": put(signs), "say": put(words)}
        elif len(known) == len(fields):
            out["wrong"] = True
        return out

    def said(self, n, unit):
        percent = unit == "%" and front(self.texts["units"])
        return percent + n if percent else f"{n} {self.word(unit)}".strip()

    def word(self, unit):
        """How a unit is said aloud."""
        x = self.own[unit] and self.texts["own"][unit]["words"] if unit in self.own else self.texts["units"].get(unit)
        return (x if isinstance(x, str) else x[0]) if x else unit

    def same(self, text):
        """[[what was said, the same in another unit], ...]: 12 acres are 4.86 ha."""
        out = []
        for n, unit in self.units.found(text, self.lang):
            show = lambda n, u: f"\u2068{written(n, self.lang)} {u}\u2069"
            if unit in ("°C", "°F"):
                out.append([show(n, unit), show(n * 1.8 + 32, "°F") if unit == "°C" else show((n - 32) / 1.8, "°C")])
                continue
            size, unit_ = self.own[unit] if unit in self.own else (1, unit)
            for a, b in ([(unit_, unit_)] if unit in self.own else [p if p[0] == unit else p[::-1] for p in SAME if unit in p][:2]):
                kind = next(k for k in SIZES if a in k and b in k)
                out.append([show(n, unit), show(n * size * kind[a] / kind[b], b)])
        return out


def _cut(text):
    out, at = [], 0
    while (a := text.find("{", at)) >= 0:
        b = text.index("}", a) + 1
        out += [text[at:a], text[a:b]]
        at = b
    return out + [text[at:]]
