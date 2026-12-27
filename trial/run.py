"""The trial of speech: speaks each question in several ways, adds cab noise, has it recognised, and looks whether the right entry comes up.

  python trial/get.py                                         once
  trial/work/venv/Scripts/python trial/run.py [hu en ...]     writes trial/work/result.json and prints the table
"""
import argparse
import concurrent.futures
import json
import pathlib
import subprocess
import sys
import wave

HERE = pathlib.Path(__file__).resolve().parent
WORK = HERE / "work"
sys.path.insert(0, str(HERE.parent / "service"))
import noise  # noqa: E402
import numpy as np  # noqa: E402
import score  # noqa: E402
from aoa import search, texts  # noqa: E402

LEVELS = {"quiet": None, "idle": 15, "cab": 8, "loud": 0}
GATE = "cab"
WAYS = 5
SPEED = [1.0, 0.85, 1.15, 0.95, 1.05]       # length of the sounds: below 1 is faster
KNOW = HERE.parent / "knowledge"


def write(path, samples):
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1), w.setsampwidth(2), w.setframerate(noise.RATE)
        w.writeframes(samples.tobytes())


# The Ukrainian voice knows small Cyrillic letters only and leaves out all else: said as people say it there.
SPELT = {"uk": {"gps": "джі пі ес", "rtk": "ер ті кей", "ntrip": "ен тріп", "wifi": "вай фай", "usb": "ю ес бі"}}


def said_as(lang, text):
    if lang in SPELT:
        text = text.lower()
        for word, spelt in SPELT[lang].items():
            text = text.replace(word, spelt)
    return text


def speak(lang, questions, folder):
    """{(id, way): samples at 16 kHz}, kept on the disk."""
    from piper_tts import PiperVoice, SynthesisConfig
    voices, out = None, {}
    for i, text in questions.items():
        for way in range(WAYS):
            path = folder / f"{i}.{way}.said.wav"
            if not path.exists():
                voices = voices or [PiperVoice.load(p) for p in sorted((WORK / "voices" / lang).glob("*.onnx"))]
                v = voices[way % len(voices)]
                people = v.config.num_speakers
                conf = SynthesisConfig(speaker_id=(way * 7 + 3) % people if people > 1 else None, length_scale=SPEED[way])
                with wave.open(str(path) + ".part", "wb") as w:
                    v.synthesize_wav(said_as(lang, text), w, syn_config=conf)
                pathlib.Path(str(path) + ".part").replace(path)
            with wave.open(str(path)) as w:
                out[i, way] = noise.to_rate(np.frombuffer(w.readframes(w.getnframes()), np.int16), w.getframerate())
    return out


def hear(lang, files, prompt):
    """[text] in the order of the files, by the model that the Worker uses too."""
    exe = next((WORK / "whisper").rglob("whisper-cli.exe"))
    out = []
    for at in range(0, len(files), 60):
        some = files[at:at + 60]
        cmd = [str(exe), "-m", str(next((WORK / "model").glob("*.bin"))), "-l", lang.split("-")[0], "-nt", "-np", "-oj"]
        cmd += ["--prompt", prompt] if prompt else []
        subprocess.run(cmd + [str(f) for f in some], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
        for f in some:
            told = json.loads(pathlib.Path(str(f) + ".json").read_text(encoding="utf-8", errors="replace"))
            out.append(" ".join(p["text"].strip() for p in told["transcription"]))
    return out


def prepare(lang, asked, cab, mark, fewer):
    """Speaks and mixes one language, in a process of its own. [(id, noise, path)]"""
    folder = WORK / "sound" / lang
    folder.mkdir(parents=True, exist_ok=True)
    todo = []
    for (i, way), samples in speak(lang, dict(list(asked.items())[:fewer]), folder).items():
        for name, db in LEVELS.items():
            path = folder / f"{i}.{way}.{name}{mark}.wav"
            if not path.exists():
                at = way * 4000
                write(path, noise.mix(samples, np.roll(cab, -at), db))
            todo.append((i, name, path))
    return todo


# "The clock is an hour out, how do I change the time zone?" was written when only "language" told that. Now "clock" does, too.
ALSO = {"language": "clock"}


def judge(lang, todo, heard, asked):
    index = search.Index({i: e["ask"] for i, e in texts.load(KNOW, lang).items()})
    rows = [{"lang": lang, "noise": n, "id": i, "file": p.name, "heard": t} for (i, n, p), t in zip(todo, heard, strict=True)]
    # What the search does with the question as it is written: the most that hearing can reach.
    rows += [{"lang": lang, "noise": "written", "id": i, "file": "", "heard": q} for i, q in asked.items()]
    for r in rows:
        r["found"] = [r["id"] if x == ALSO.get(r["id"]) else x for x, _ in index.find(r["heard"])]
    return rows


def cab_noise(path):
    if not path:
        kept = WORK / "cab.wav"
        if not kept.exists():
            write(kept, np.rint(np.clip(np.array(noise.cab(12, seed=5)) * 0.15, -1, 1) * 32767).astype(np.int16))
        path = kept
    with wave.open(str(path)) as w:
        if (w.getframerate(), w.getnchannels(), w.getsampwidth()) != (noise.RATE, 1, 2):
            raise SystemExit("the noise must be 16 kHz, mono, 16 bit")
        raw = np.frombuffer(w.readframes(w.getnframes()), np.int16) / 32768
    return raw / np.sqrt(np.mean(raw ** 2))


def main():
    p = argparse.ArgumentParser()
    p.add_argument("langs", nargs="*")
    p.add_argument("--fewer", type=int, help="only so many questions of each language, for a quick try")
    p.add_argument("--prompt", help="JSON {language: words of the subject}, given to the recogniser")
    p.add_argument("--noise", help="a WAV of a real cab, 16 kHz mono 16 bit")
    p.add_argument("--levels", help="only these noises, such as cab,loud")
    p.add_argument("--sent", action="store_true", help="the cab recordings after the browser's compression, made by: node tests/panel.mjs --sent hu ...")
    p.add_argument("--name", default="result")
    a = p.parse_args()
    cab, mark = cab_noise(a.noise), "." + a.name if a.noise else ""
    asked, prompts, rows = texts.read(HERE / "questions.json"), texts.read(a.prompt) if a.prompt else {}, []
    langs = a.langs or list(asked)
    if a.sent:
        for l in langs:
            todo = [(p.name.split(".")[0], GATE, p) for p in sorted((WORK / "sound" / l).glob("*.sent.wav"))]
            rows += judge(l, todo, hear(l, [t[2] for t in todo], ""), asked[l])
        return show(rows, langs)
    # The speaking and mixing uses the processor, the recognising the graphics card: both at the same time.
    with concurrent.futures.ProcessPoolExecutor(6) as makers, concurrent.futures.ThreadPoolExecutor(2) as hearers:
        made = {makers.submit(prepare, l, asked[l], cab, mark, a.fewer): l for l in langs}
        hearing = {}
        for f in concurrent.futures.as_completed(made):
            l, todo = made[f], f.result()
            todo = [t for t in todo if not a.levels or t[1] in a.levels.split(",")]
            hearing[hearers.submit(hear, l, [t[2] for t in todo], prompts.get(l, ""))] = l, todo
        for f in concurrent.futures.as_completed(hearing):
            l, todo = hearing[f]
            rows += judge(l, todo, f.result(), dict(list(asked[l].items())[:a.fewer]))
            print(l, "done", flush=True)
    (WORK / f"{a.name}.json").write_text(json.dumps(rows, ensure_ascii=False, indent=0), encoding="utf-8")
    show(rows, langs)


def show(rows, langs):
    t = score.table(rows)
    levels = [n for n in ["written", *LEVELS] if any(r["noise"] == n for r in rows)]
    print(f"{'':8}" + "".join(f"{n:>16}" for n in levels))
    for lang in langs:
        cells = [t[lang, n] for n in levels]
        print(f"{lang:8}" + "".join(f"{100 * c['three'] / c['of']:.0f} ({100 * c['low']:.0f}..{100 * c['high']:.0f})".rjust(16) for c in cells), "  good" if t.get((lang, GATE), {}).get("good") else "  NOT good enough")


if __name__ == "__main__":
    main()
