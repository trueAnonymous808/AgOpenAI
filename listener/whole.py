"""The whole way of a call, as on the machine: "Hey Agronika" and a question, said in the cab's noise by voices that nothing was taught with; the listener in the page wakes; the
machine's recogniser writes down what was said; the name is looked for in it. And what other people say in the cab for hours: how often does the helper take it for a call?

  trial/work/gpu/Scripts/python listener/whole.py [net.pt] [limit]      after listener/teach.py and trial/get.py; without a limit that of ui/agronika.json"""
import base64
import concurrent.futures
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
EACH = 60
BEFORE = 2 * RATE       # what the page keeps from before it woke


def voice(lang):
    """[(what is said, the samples, where the name ends)], in a process of its own."""
    import onnxruntime
    few = onnxruntime.SessionOptions()
    few.intra_op_num_threads = 2
    onnxruntime.SessionOptions = lambda: few
    from piper_tts import PiperVoice, SynthesisConfig
    path = next(p for d in (WORK / "listener/voices/test", WORK / "voices") for p in d.rglob(VOICES[lang] + ".onnx"))
    v, r, out = PiperVoice.load(path), random.Random(11), []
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
    out = []
    with tempfile.TemporaryDirectory() as folder:
        for i, c in enumerate(clips):
            with wave.open(f"{folder}/{i}.wav", "wb") as w:
                w.setparams((1, 2, RATE, 0, "NONE", ""))
                w.writeframes(np.clip(np.rint(c * 32767), -32768, 32767).astype("<i2").tobytes())
        for at in range(0, len(clips), 60):
            some = [f"{i}.wav" for i in range(at, min(at + 60, len(clips)))]
            subprocess.run([program, "-np", "-otxt", "-m", model, *some], cwd=folder, capture_output=True, check=True)
            out += [pathlib.Path(folder, s + ".txt").read_text(encoding="utf-8", errors="replace").strip() if pathlib.Path(folder, s + ".txt").exists() else "" for s in some]
    return out


def until_quiet(n, at):
    """Where the page takes the question for finished, in samples; 15 seconds at most."""
    still = 0
    for i in range(at, min(len(n[1]), at + int(15 / TICK))):
        still = 0 if n[1][i] > 0 else still + 1
        if still >= DONE:
            break
    return int(i * 2 * HOP) + HOP


def main(path, limit):
    hear, r = Hears(path), np.random.default_rng(3)
    with concurrent.futures.ProcessPoolExecutor(3) as pool:
        said = dict(zip(VOICES, pool.map(voice, VOICES)))
    todo, woke = [], {}
    for lang, calls in said.items():
        for level, db in LEVELS.items():
            for text, x, end in calls:
                x = cab_at(scale(np.concatenate([np.zeros(3 * RATE, np.float32), x, np.zeros(3 * RATE, np.float32)])), hear.cab, db, r)
                n = hear([x])[0]
                at = [a for a in rings(n[0], limit) if a * 2 * HOP > 3 * RATE]
                woke.setdefault((lang, level), []).append(bool(at) and at[0] * 2 * HOP < 3 * RATE + end + RATE)
                if woke[lang, level][-1]:
                    todo.append((lang, level, text, x[max(0, at[0] * 2 * HOP - BEFORE):until_quiet(n, at[0])]))
    got, missed = {k: [] for k in woke}, []
    for (lang, level, text, _), t in zip(todo, write_down([c for *_, c in todo])):
        ok = name.called(t) is not None
        got[lang, level].append(ok)
        if not ok and level == "cab":
            missed.append(f"{text} -> {t}")
    print(f"limit {limit:.2f}; of {EACH} calls in each language: the listener woke / the name was found, too, so that the helper answers")
    for level in LEVELS:
        print(f"{level:6}", {lang: f"{100 * np.mean(woke[lang, level]):.0f} / {100 * sum(got[lang, level]) / EACH:.0f} %" for lang in VOICES}, f"all {100 * sum(sum(got[lang, level]) for lang in VOICES) / EACH / len(VOICES):.1f} %")
    print("missed in the cab, for example:", *missed[:12], sep="\n  ")
    # Other people, in the cab's noise.
    clips, hours, wakes = [], 0, 0
    for lang, some in people("test").items():
        x = cab_at(scale(np.concatenate(some).astype(np.float32) / 32768), hear.cab, LEVELS["cab"], r)
        n = hear([x])[0]
        hours += len(x) / RATE / 3600
        for at in rings(n[0], limit):
            wakes += 1
            clips.append((lang, x[max(0, at * 2 * HOP - BEFORE):until_quiet(n, at)]))
    wrong = [(lang, t) for (lang, _), t in zip(clips, write_down([c for _, c in clips])) if name.called(t) is not None]
    print(f"other people, {hours:.1f} hours in all languages: the listener woke {wakes / hours:.1f} times an hour, the helper opened {len(wrong) / hours:.2f} times an hour:", *wrong[:12], sep="\n  ")


if __name__ == "__main__":
    limit = float(sys.argv[2]) if len(sys.argv) > 2 else struct.unpack("<If", base64.b64decode(json.loads((TOP / "ui/agronika.json").read_text())["net"])[:8])[1]
    main(sys.argv[1] if len(sys.argv) > 1 else WORK / "listener" / "net.pt", limit)
