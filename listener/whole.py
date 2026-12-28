"""The whole way of a call, as on the machine: "Hey Agronika" and a question, said in the cab's noise by voices that nothing was taught with; the listener in the page wakes; the
machine's recogniser writes down what was said; the name is looked for in it. And what other people say in the cab for hours: how often does the helper take it for a call?

  trial/work/gpu/Scripts/python listener/whole.py hear [net.pt] [limit] [seed]   after listener/teach.py and trial/get.py: every call and every hour of talk, with what was written down,
                                                                          into trial/work/listener/whole.json. Without a limit that of ui/agronika.json
  trial/work/gpu/Scripts/python listener/whole.py                         tells from it how many calls are answered, and how often other people are
  trial/work/gpu/Scripts/python listener/whole.py choose                  looks on one half of it for the best rule of service/aoa/name.py, and tells of the other half"""
import base64
import concurrent.futures
import itertools
import json
import pathlib
import random
import struct
import subprocess
import sys
import tempfile
import wave

import numpy as np

TOP = pathlib.Path(__file__).resolve().parent.parent
sys.path[:0] = [str(TOP / "trial"), str(TOP / "service")]
sys.path.append(str(TOP / "mind"))      # behind this folder: both have a teach.py
import noise  # noqa: E402
from aoa import name  # noqa: E402
from measure import DONE, LEVELS, Hears, cab_at, rings, scale  # noqa: E402
from run import said_as  # noqa: E402
from sound import HOP, RATE, TICK  # noqa: E402
from speak import WORK, tight  # noqa: E402
from teach import people  # noqa: E402

VOICES = {"hu": "hu_HU-berta-medium", "en": "en_US-libritts_r-medium", "de": "de_DE-ramona-low", "pl": "pl_PL-mc_speech-medium", "uk": "uk_UA-lada-medium"}
CALLS = {"hu": ["Hé, Agronika!", "Hej Agronika,", "Hé Agronika,", "Agronika!", "Na, Agronika,"], "en": ["Hey Agronika,", "Hey, Agronika!", "Hi Agronika,", "Agronika,", "OK Agronika,"],
         "de": ["Hey Agronika,", "Hallo Agronika,", "He, Agronika!", "Agronika,", "Hey, Agronika!"], "pl": ["Hej Agronika,", "Hej, Agronika!", "Agronika,", "Hej Agronika!", "Halo, Agronika,"],
         "uk": ["Гей, Агроніка!", "Агроніка,", "Привіт, Агроніка,", "Гей Агроніка,", "Агроніка!"]}
EACH = 100
MIND = "mind3"          # the network that understands, as mind/teach.py left it: ui/mind.bin is made of it
BEFORE = 2 * RATE       # what the page keeps from before it woke
LATER = 12              # numbers of the listener after it woke that still count for how sure it is, as in ui/ask.js: 0.4 s


def voice(lang, seed):
    """[(what is said, the samples, where the name ends)], in a process of its own."""
    import onnxruntime
    few = onnxruntime.SessionOptions()
    few.intra_op_num_threads = 2
    onnxruntime.SessionOptions = lambda: few
    from piper_tts import PiperVoice, SynthesisConfig
    path = next(p for d in (WORK / "listener/voices/test", WORK / "voices") for p in d.rglob(VOICES[lang] + ".onnx"))
    v, r, out = PiperVoice.load(path), random.Random(seed), []
    asked = [q for some in json.loads((TOP / "trial/questions.json").read_text(encoding="utf-8"))[lang].values() for q in ([some] if isinstance(some, str) else some)]
    many = v.config.num_speakers
    for n in range(EACH):
        call, q = CALLS[lang][n % len(CALLS[lang])], r.choice(asked)
        conf = SynthesisConfig(speaker_id=r.randrange(many) if many > 1 else None, length_scale=r.uniform(0.8, 1.2), noise_scale=r.uniform(0.5, 0.8), noise_w_scale=r.uniform(0.5, 0.9))
        a, b = (tight(np.concatenate([c.audio_float_array for c in v.synthesize(said_as(lang, t), conf)]), v.config.sample_rate) for t in (call, q))
        out.append((f"{call} {q}", np.concatenate([a, np.zeros(int(r.uniform(0.1, 0.45) * RATE), np.int16), b]).astype(np.float32) / 32768, len(a)))
    return out


def write_down(clips):
    """What the machine's recogniser makes of each."""
    program, model = next((TOP / "trial/work/whisper").rglob("parakeet-cli.exe")), next((TOP / "trial/work/tablet").glob("*.bin"))
    with tempfile.TemporaryDirectory() as folder:
        for i, c in enumerate(clips):
            with wave.open(f"{folder}/{i}.wav", "wb") as w:
                w.setparams((1, 2, RATE, 0, "NONE", ""))
                w.writeframes(np.clip(np.rint(c * 32767), -32768, 32767).astype("<i2").tobytes())
        names = [f"{i}.wav" for i in range(len(clips))]
        with concurrent.futures.ThreadPoolExecutor(3) as pool:
            list(pool.map(lambda at: subprocess.run([program, "-np", "-otxt", "-m", model, *names[at:at + 60]], cwd=folder, capture_output=True, check=True), range(0, len(names), 60)))
        out = [pathlib.Path(folder, s + ".txt").read_text(encoding="utf-8", errors="replace").strip() if pathlib.Path(folder, s + ".txt").exists() else "" for s in names]
    return out


def until_quiet(n, at):
    """Where the page takes the question for finished, in samples; 15 seconds at most."""
    still = 0
    for i in range(at, min(len(n[1]), at + int(15 / TICK))):
        still = 0 if n[1][i] > 0 else still + 1
        if still >= DONE:
            break
    return int(i * 2 * HOP) + HOP


def hear(path, limit, seed=11):
    hears, r, rows, sounds = Hears(path), np.random.default_rng(seed), [], []
    with concurrent.futures.ProcessPoolExecutor(2) as pool:
        said = dict(zip(VOICES, pool.map(voice, VOICES, [seed] * len(VOICES))))

    def woke(row, x, n, at):
        # The page goes on listening while it records, and keeps the highest number of the first moments.
        both = np.minimum(n[0][1:], n[0][:-1])
        rows.append(row | {"sure": round(float(both[max(0, at - 1):at + LATER].max()), 2)})
        sounds.append(x[max(0, at * 2 * HOP - BEFORE):until_quiet(n, at)])
    for lang, calls in said.items():
        for level, db in LEVELS.items():
            for i, (text, x, end) in enumerate(calls):
                x = cab_at(scale(np.concatenate([np.zeros(3 * RATE, np.float32), x, np.zeros(3 * RATE, np.float32)])), hears.cab, db, r)
                n = hears([x])[0]
                at = [a for a in rings(n[0], limit) if 3 * RATE < a * 2 * HOP < 3 * RATE + end + RATE]
                row = {"lang": lang, "level": level, "call": i, "said": text}
                if at:
                    woke(row, x, n, at[0])
                else:
                    rows.append(row)
                    sounds.append(None)
    hours = {}
    for lang, some in people("test").items():       # other people, in the cab's noise, in parts of ten minutes
        x = scale(np.concatenate(some).astype(np.float32) / 32768)
        hours[lang] = len(x) / RATE / 3600
        for part in range(0, len(x), 600 * RATE):
            y = cab_at(x[part:part + 600 * RATE], hears.cab, LEVELS["cab"], r)
            n = hears([y])[0]
            for at in rings(n[0], limit):
                woke({"lang": lang, "level": "cab"}, y, n, at)
    texts = iter(write_down([s for s in sounds if s is not None]))
    for row, s in zip(rows, sounds):
        if s is not None:
            row["heard"] = next(texts)
    (WORK / "listener" / "whole.json").write_text(json.dumps({"limit": limit, "hours": hours, "rows": rows}, ensure_ascii=False, indent=0), encoding="utf-8")


def heard():
    """whole.json, and with each thing that was written down how far it is from the name (far) and how clearly it is a question that the helper knows (known)."""
    import importlib.util
    import torch
    from lessons import CLASSES, leant
    # mind/teach.py, not the teach.py that lies here
    spec = importlib.util.spec_from_file_location("mind_teach", TOP / "mind" / "teach.py")
    mind = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mind)
    d = json.loads((WORK / "listener" / "whole.json").read_text(encoding="utf-8"))
    rows = [r for r in d["rows"] if "heard" in r]
    net, tok, _ = mind.taught(MIND)
    shares = mind.numbers(leant(net), tok, [("", r["heard"] or ".") for r in rows]).exp()
    knows = torch.tensor([c not in ("unknown", "more", "same") for c in CLASSES])
    for r, known in zip(rows, shares[:, knows].max(1).values.tolist()):
        r.update(known=known, far=name.place(r["heard"])[0])
    return d


def opens(r, *rule):
    """Does the helper answer? As service/aoa/name.py and ui/ask.js do it together."""
    return "heard" in r and bool(name.letters(r["heard"])) and name.needs(r["far"], r["sure"], *rule) <= min(1, r["known"])


def counted(d, half=None, *rule):
    """({level: {language: share of the calls that are answered}}, how often an hour it opens for others). half: 0 or 1, only that half of the calls and of the others' languages."""
    mine = lambda n: half is None or n % 2 == half
    langs = sorted(d["hours"])
    hours = sum(h for lang, h in d["hours"].items() if mine(langs.index(lang)))
    wrong = sum(opens(r, *rule) for r in d["rows"] if "call" not in r and mine(langs.index(r["lang"])))
    share = lambda some: sum(some) / max(1, len(some))
    return {level: {lang: share([opens(r, *rule) for r in d["rows"] if r.get("call") is not None and r["lang"] == lang and r["level"] == level and mine(r["call"])]) for lang in VOICES}
            for level in LEVELS}, wrong / hours


def choose():
    d = heard()
    for most in (0.3, 1, 1.5):
        best = (-1, None)
        for rule in itertools.product((0.5, 1, 1.5, 2, 2.5, 3), (0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6), (0.5, 1, 1.5, 2, 2.5, 3, 3.5, 4, 4.5)):
            calls, wrong = counted(d, 0, *rule)
            # The worst language counts as much as all of them together: everybody is to be heard.
            good = sum(calls["cab"].values()) / len(VOICES) + min(calls["cab"].values()) + sum(calls["loud"].values()) / len(VOICES) / 2
            if wrong <= most and good > best[0]:
                best = good, rule
        calls, wrong = counted(d, 1, *best[1])
        print(f"at most {most} an hour on one half: NEAR, STEEP, KNOWN = {best[1]}; on the other half {wrong:.2f} an hour,", {level: {k: round(100 * v) for k, v in some.items()} for level, some in calls.items()})


def tell():
    d = heard()
    calls, others = [r for r in d["rows"] if "call" in r], [r for r in d["rows"] if "call" not in r]
    answered, often = counted(d)
    print(f"limit {d['limit']:.2f}; of {EACH} calls in each language: the listener woke / the helper answers")
    for level in LEVELS:
        woke = {lang: np.mean(["heard" in r for r in calls if r["lang"] == lang and r["level"] == level]) for lang in VOICES}
        print(f"{level:6}", {lang: f"{100 * woke[lang]:.0f} / {100 * answered[level][lang]:.0f} %" for lang in VOICES}, f"all {100 * np.mean(list(answered[level].values())):.1f} %")
    print("missed in the cab, for example:", *[f"{r['said']} -> {r['heard']} ({r['sure']}, {r['known']:.2f})" for r in calls if r["level"] == "cab" and "heard" in r and not opens(r)][:12], sep="\n  ")
    hours = sum(d["hours"].values())
    print(f"other people, {hours:.1f} hours in {len(d['hours'])} languages: the listener woke {len(others) / hours:.1f} times an hour, the helper opened {often:.2f} times an hour:",
          *[(r["lang"], r["sure"], round(r["known"], 2), r["heard"][:80]) for r in others if opens(r)][:12], sep="\n  ")


if __name__ == "__main__":
    what, *more = sys.argv[1:] or ["tell"]
    if what == "hear":
        hear(more[0] if more else WORK / "listener" / "net.pt",
             float(more[1]) if len(more) > 1 else struct.unpack("<If", base64.b64decode(json.loads((TOP / "ui/agronika.json").read_text())["net"])[:8])[1], *map(int, more[2:]))
    (choose if what == "choose" else tell)()
