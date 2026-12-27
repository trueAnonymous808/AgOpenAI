"""The trial of speech: speaks each question in several ways, adds cab noise, has it recognised, and looks whether the right entry comes up.

  python trial/get.py                                         once
  trial/work/venv/Scripts/python trial/run.py [hu en ...]     writes trial/work/result.json and prints the table
"""
import argparse
import array
import json
import pathlib
import subprocess
import sys
import wave

HERE = pathlib.Path(__file__).resolve().parent
WORK = HERE / "work"
sys.path.insert(0, str(HERE.parent / "service"))
import noise  # noqa: E402
import score  # noqa: E402
from aoa import search, texts  # noqa: E402

LEVELS = {"quiet": None, "idle": 15, "cab": 8, "loud": 0}
GATE = "cab"
WAYS = 5
SPEED = [1.0, 0.85, 1.15, 0.95, 1.05]       # length of the sounds: below 1 is faster
KNOW = HERE.parent / "knowledge"


def slower(samples, rate):
    """To 16 kHz: a mean over the time of one new sample keeps most of what is too high away."""
    if rate == noise.RATE:
        return samples
    step, out, sums, s = rate / noise.RATE, array.array("h"), [0], 0
    for v in samples:
        s += v
        sums.append(s)

    def upto(x):
        i = int(x)
        return sums[i] + (samples[i] * (x - i) if i < len(samples) else 0)
    for k in range(int(len(samples) / step)):
        out.append(int((upto((k + 1) * step) - upto(k * step)) / step))
    return out


def write(path, samples):
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1), w.setsampwidth(2), w.setframerate(noise.RATE)
        w.writeframes(samples.tobytes())


def speak(lang, questions, folder):
    """{(id, way): samples at 16 kHz}, kept on the disk."""
    from piper import PiperVoice, SynthesisConfig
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
                    v.synthesize_wav(text, w, syn_config=conf)
                pathlib.Path(str(path) + ".part").replace(path)
            with wave.open(str(path)) as w:
                out[i, way] = slower(array.array("h", w.readframes(w.getnframes())), w.getframerate())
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


def main():
    p = argparse.ArgumentParser()
    p.add_argument("langs", nargs="*")
    p.add_argument("--prompt", default="", help="words of the subject, given to the recogniser")
    p.add_argument("--noise", help="a WAV of a real cab, 16 kHz mono 16 bit")
    p.add_argument("--name", default="result")
    a = p.parse_args()
    if a.noise:
        with wave.open(a.noise) as w:
            if (w.getframerate(), w.getnchannels(), w.getsampwidth()) != (noise.RATE, 1, 2):
                raise SystemExit("the noise must be 16 kHz, mono, 16 bit")
            raw = [v / 32768 for v in array.array("h", w.readframes(w.getnframes()))]
        size = noise.loudness(raw)
        cab = [v / size for v in raw]
    else:
        cab = noise.cab(12, seed=5)
    asked, rows = texts.read(HERE / "questions.json"), []
    for lang in a.langs or asked:
        folder = WORK / "sound" / lang
        folder.mkdir(parents=True, exist_ok=True)
        index = search.Index({i: e["ask"] for i, e in texts.load(KNOW, lang).items()})
        said, todo = speak(lang, asked[lang], folder), []
        for name, db in LEVELS.items():
            for (i, way), samples in said.items():
                path = folder / f"{i}.{way}.{name}.wav"
                write(path, noise.mix(samples, cab[way * 4000:] + cab[:way * 4000], db))
                todo.append((i, name, path))
        for (i, name, _), text in zip(todo, hear(lang, [t[2] for t in todo], a.prompt)):
            rows.append({"lang": lang, "noise": name, "id": i, "heard": text, "found": [x for x, _ in index.find(text)]})
        # What the search does with the question as it is written: the most that hearing can reach.
        rows += [{"lang": lang, "noise": "written", "id": i, "heard": q, "found": [x for x, _ in index.find(q)]} for i, q in asked[lang].items()]
        print(lang, "done", flush=True)
        (WORK / f"{a.name}.json").write_text(json.dumps(rows, ensure_ascii=False, indent=0), encoding="utf-8")
    t = score.table(rows)
    print(f"{'':8}" + "".join(f"{n:>22}" for n in ["written", *LEVELS]))
    for lang in dict.fromkeys(r["lang"] for r in rows):
        cells = [t[lang, n] for n in ["written", *LEVELS]]
        print(f"{lang:8}" + "".join(f"{100 * c['three'] / c['of']:>9.0f} ({100 * c['low']:.0f}..{100 * c['high']:.0f})".rjust(22) for c in cells), "  good" if t[lang, GATE]["good"] else "  NOT good enough")


if __name__ == "__main__":
    main()
