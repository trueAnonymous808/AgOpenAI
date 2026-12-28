"""How well the taught network hears, with voices, people and a cab noise that it was not taught with. Writes ui/agronika.json, which the page needs.

  trial/work/gpu/Scripts/python listener/measure.py [another net.pt] [another limit]

Calls that a made voice could not say so that anybody understands them count against the listener, too. What the machine's recogniser understands in a still room
(listener/heard.py) is therefore told beside it: it has to understand the call as well, or nothing opens."""
import base64
import collections
import json
import pathlib
import struct
import sys
import zlib

import numpy as np
import torch
from scenes import Ears
from sound import FRAME, HOP, RATE, STEPS, TICK, WIDE, Net

TOP = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(TOP / "trial"))
import noise  # noqa: E402
from teach import HERE, WORK, level, people, said  # noqa: E402

LEVELS = {"quiet": None, "cab": 8, "loud": 0}
REST = 45
DONE = 28
FIRST = ("hu", "en", "de", "pl", "uk")         # the languages that the machine hears by itself, and that are measured well enough
LIMIT = -4.5        # above it the listener wakes. It is low: listener/whole.py showed that the recogniser and what is asked sort out nearly all that it wakes for by mistake

HUSH = 2.7          # so sure it has to be that somebody speaks. At 0 the cab's noise counted for speech in 44 % of the time, and 40 of 100 questions seemed to go on; so it is 1 or 2


def rings(n, limit):
    """Where the name was heard, as Bell in ui/listen.js finds it."""
    both, out, rest = np.minimum(n[1:], n[:-1]), [], -1
    for at in np.flatnonzero(both > limit) + 1:
        if at > rest:
            out.append(int(at))
            rest = at + REST
    return out


def quiet(voice, begin):
    """When the page takes the question for finished, as in ui/ask.js: nobody spoke for DONE numbers."""
    still = 0
    for at in range(begin, len(voice)):
        still = 0 if voice[at] > 0 else still + 1
        if still >= DONE:
            return at
    return len(voice) + 999


def cab_at(clip, cab, db, r):
    if db is None:
        return clip + r.normal(size=len(clip)).astype(np.float32) * 1e-4
    at = r.integers(0, len(cab) - 1)
    return clip + np.resize(np.roll(cab, -at), len(clip)) * level(clip) / 10 ** (db / 20)


def scale(x):
    return x * (0.1 / max(level(x), 1e-4))


def pack(net, limit):
    """The numbers in the order of unpack() in ui/listen.js, each layer with what evens it out already worked in."""
    s, out = {k: v.cpu().double().numpy() for k, v in net.state_dict().items()}, [struct.pack(f"<IfII{len(STEPS)}I", 0x4E474132, limit, WIDE, len(STEPS), *STEPS)]

    def rows(w):
        for row in w.reshape(len(w), -1):
            size = max(np.abs(row).max() / 32767, 1e-12)
            out.append(struct.pack("<f", size) + np.rint(row / size).astype("<i2").tobytes())

    def even(name, w):
        k = s[name + ".weight"] / np.sqrt(s[name + ".running_var"] + 1e-5)
        rows(w * k.reshape(-1, *[1] * (w.ndim - 1)))
        out.append((s[name + ".bias"] - s[name + ".running_mean"] * k).astype("<f4").tobytes())
    even("even", s["first.weight"])
    for i in range(len(net.blocks)):
        rows(s[f"blocks.{i}.time.weight"])
        even(f"blocks.{i}.even", s[f"blocks.{i}.mix.weight"][:, :, 0])
    rows(s["last.weight"][:, :, 0])
    out.append(s["last.bias"].astype("<f4").tobytes())
    return b"".join(out)


class Hears:
    def __init__(self, path):
        self.net, self.ears, self.cab = Net().to(HERE), Ears().to(HERE), np.array(noise.cab(12, seed=5), np.float32)
        self.net.load_state_dict(torch.load(path, map_location=HERE))
        self.net.last.bias.data[1] -= HUSH
        self.net.eval()

    def __call__(self, sounds):
        """The numbers of the network for each of the sounds."""
        long = max(map(len, sounds))
        x = np.zeros((len(sounds), long), np.float32)
        for row, s in zip(x, sounds):
            row[:len(s)] = s
        with torch.no_grad():
            out = self.net(self.ears(torch.from_numpy(x).to(HERE))).cpu().numpy()
        return [o[:, :((len(s) - FRAME) // HOP + 2) // 2] for o, s in zip(out, sounds)]


def listen(hear, clips, lang):
    """What it makes of people who say other things."""
    r = np.random.default_rng(zlib.crc32(lang.encode()))
    x = scale(np.concatenate(clips).astype(np.float32) / 32768)
    return len(x) / RATE / 3600, {name: hear([cab_at(x, hear.cab, db, r)])[0][0] for name, db in LEVELS.items()}


def alone(hear, part):
    """What it makes of noise in which nobody speaks: (seconds, its numbers)."""
    r, n = np.random.default_rng(part), 300 * RATE
    x = r.normal(size=n) * 1e-3 if part == 0 else np.resize(hear.cab, n) * [0.003, 0.03, 0.2][part % 3]
    return n / RATE, hear([x.astype(np.float32)])[0]


def called(hear, voice, kinds):
    """What it makes of calls, and of words that are like the name: [(voice, kind, how it was read, whether the recogniser understands it, noise, the highest limit at
    which it is heard, how long the question was over when it noticed)]"""
    r, out = np.random.default_rng(zlib.crc32(voice.encode())), []
    clear = json.loads(p.read_text(encoding="utf-8")) if (p := WORK / "said" / "heard" / f"{voice}.json").exists() else {}
    todo = [(kind, i) for kind in ("name", "alike") for i in np.random.default_rng(1).permutation(len(kinds[kind]))[:600 if voice.startswith("en_US") else 220]]
    for at in range(0, len(todo), 20):
        jobs = []
        for kind, i in todo[at:at + 20]:
            clip, _, text = kinds[kind][i]
            after = kinds["talk"][r.integers(len(kinds["talk"]))][0] if kinds["talk"] else clip[:0]
            x = np.concatenate([np.zeros(int(1.5 * RATE)), clip, np.zeros(int(r.uniform(0.05, 0.4) * RATE)), after, np.zeros(4 * RATE)]).astype(np.float32) / 32768
            end, stop = (1.5 * RATE + len(clip) - FRAME) / HOP / 2, (len(x) - 4 * RATE - FRAME) / HOP / 2
            jobs += [((voice, kind, text.split(":")[0], clear.get(str(i)), name), end, stop, kind == "name" and len(after), cab_at(scale(x), hear.cab, db, r)) for name, db in LEVELS.items()]
        for (what, end, stop, asks, _), n in zip(jobs, hear([j[4] for j in jobs])):
            both = np.minimum(n[0][1:], n[0][:-1])
            got = float(both[max(0, int(np.ceil(end - 0.3 / TICK)) - 1):int(end + 0.6 / TICK)].max())
            out.append((*what, got, (quiet(n[1], int(end)) - stop) * TICK if asks else None))
    return out


def write(hear, limit, berta):
    """What the page needs, and for the tests a call with a question behind it, and what comes out here: the page must count the same."""
    (TOP / "ui" / "agronika.json").write_text(json.dumps({"net": base64.b64encode(pack(hear.net, limit)).decode()}), encoding="utf-8")
    r = np.random.default_rng(1)
    after = next(c for c, _, _ in berta["talk"] if 2.5 * RATE < len(c) < 3.5 * RATE)
    one = lambda x: hear([x.astype(np.float32) / 32768])[0]
    for clip, _, text in berta["name"]:
        x = np.concatenate([clip, np.zeros(RATE // 7, np.int16), after]).astype(np.int16)
        if text.startswith("hu: h") and "Agronika" in text and len(rings(one(np.concatenate([r.normal(size=RATE) * 20, x]))[0], limit)) == 1:
            out = one(x)
            break
    (TOP / "tests" / "listen.json").write_text(json.dumps({"sound": base64.b64encode(x.astype("<i2").tobytes()).decode(), "name": len(clip), "numbers": [[round(float(v), 3) for v in n] for n in out.T]}), encoding="utf-8")


def main(path, limit=LIMIT):
    hear, voices_ = Hears(path), said("test")
    peaks = collections.defaultdict(list)
    told, voices, over = (collections.defaultdict(collections.Counter) for _ in range(3))
    # How often it wakes in an hour, for each limit with half of the languages
    heard = {g: listen(hear, clips, g) for g, clips in people("test").items()}
    hours, talk = {g: h for g, (h, _) in heard.items()}, {n: {g: t[n] for g, (_, t) in heard.items()} for n in LEVELS}
    langs = sorted(hours)
    often = lambda limit, some, name: sum(len(rings(talk[name][g], limit)) for g in some) / sum(hours[g] for g in some)
    choose = langs[::2]
    at = lambda wakes: next(v for v in np.arange(-8, 12, 0.05) if max(often(v, choose, n) for n in LEVELS) <= wakes)
    print(f"limit {limit:.2f}; wakes in an hour of other people's talk ({sum(hours.values()):.1f} h):", {n: round(often(limit, langs, n), 1) for n in LEVELS})
    print("most:", sorted(((round(len(rings(talk["cab"][g], limit)) / hours[g], 1), g) for g in langs), reverse=True)[:6])
    print("nobody speaks, still room and cab from soft to loud: wakes in an hour, share of the time that it takes for speech:",
          ", ".join(f"{len(rings(n[0], limit)) / sec * 3600:.0f} and {100 * (n[1] > 0).mean():.1f} %" for sec, n in (alone(hear, i) for i in range(4))))
    for v, kinds in voices_.items():
        for voice, kind, read, clear, name, got, done in called(hear, v, kinds):
            for row in (told[kind, name, "all"], told[kind, name, read], voices[kind, name, voice], *([told[kind, name, "clear"], told[kind, name, "clear " + read]] if clear else [])):
                row["of"] += 1
                row["heard"] += got > limit
            if kind == "name" and read[:2] in FIRST and clear is not False:
                peaks[name, read[:2]].append(got)
            if done is not None:
                over[name]["of"] += 1
                over[name]["cut off" if done < 0 else "in time" if done < 2 else "late"] += 1
    share = lambda c: round(100 * c["heard"] / c["of"]) if c["of"] else "-"
    for kind, which in (("name", "all"), ("name", "clear"), ("alike", "all")):
        print(kind, which, {n: f"{share(told[kind, n, which])} % of {told[kind, n, which]['of']}" for n in LEVELS})
    reads = sorted({k[2] for k in told if k[0] == "name"} - {"all", "clear"})
    print("said as in, quiet/cab/loud:", {g: "/".join(str(share(told["name", n, g])) for n in LEVELS) for g in reads})
    print("by the voice, quiet/cab/loud:", {v: "/".join(str(share(voices["name", n, v])) for n in LEVELS) for v in sorted({k[2] for k in voices})})
    print("end of the question:", {n: {k: f"{100 * v / c['of']:.0f} %" for k, v in c.items() if k != "of"} for n, c in over.items()})
    for wakes in (1, 2, 5, 10, 20, 40, 80):
        v = at(wakes)
        print(f"{wakes:3} wakes an hour, limit {v:5.2f}:", {g: "/".join(str(round(100 * np.mean(np.array(peaks[n, g]) > v))) for n in LEVELS) for g in FIRST})
    write(hear, float(limit), voices_["hu_HU-berta-medium"])


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else WORK / "net.pt", *map(float, sys.argv[2:]))
