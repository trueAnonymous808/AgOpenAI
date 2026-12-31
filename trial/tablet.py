"""The trial's recordings, heard by the recogniser that is small enough for a tablet (Parakeet TDT 0.6B v3, 4 bits, by whisper.cpp's parakeet-cli).

  trial/work/venv/Scripts/python trial/tablet.py [hu en ...] [another.bin]     after trial/get.py and trial/run.py

It knows 24 of the 33 languages: not Turkish, Serbian, Norwegian, Japanese, Chinese, Tamil, Gujarati, Urdu and Vietnamese."""
import concurrent.futures
import subprocess
import sys

import run
from aoa import texts


MODEL = next((a for a in sys.argv[1:] if a.endswith(".bin")), None)


def hear(files):
    exe, model = next((run.WORK / "whisper").rglob("parakeet-cli.exe")), MODEL or next((run.WORK / "tablet").glob("*.bin"))
    say = lambda some: subprocess.run([exe, "-np", "-m", model, *some], capture_output=True, check=True).stdout.decode("utf-8", "replace").replace("\r", "")
    out = []
    for at in range(0, len(files), 50):
        some = files[at:at + 50]
        lines = say(some).strip("\n").split("\n")
        # One without words, or with two lines: each by itself.
        out += lines if len(lines) == len(some) else [" ".join(say([f]).split()) for f in some]
    return out


def main(langs):
    asked = texts.read(run.HERE / "questions.json")

    def one(job):
        lang, noise = job
        files = sorted((run.WORK / "sound" / lang).glob(f"*.{noise}.wav"))
        return run.judge(lang, [(f.name.split(".")[0], noise, f) for f in files], hear(files), asked[lang])
    with concurrent.futures.ThreadPoolExecutor(4) as pool:
        rows = [r for some in pool.map(one, [(lang, noise) for lang in langs for noise in run.LEVELS]) for r in some]
    run.show(rows, langs)


if __name__ == "__main__":
    main([a for a in sys.argv[1:] if not a.endswith(".bin")] or ["hu", "en", "de", "pl", "ro", "uk"])
