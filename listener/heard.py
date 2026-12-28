"""Which of the made calls the machine's recogniser understands in a still room: some made voices garble so short a text, and nobody could hear the name in that.

  python listener/heard.py [test | teach]        writes trial/work/listener/said/heard/<voice>.json: {number of the call: understood}"""
import json
import pathlib
import subprocess
import sys
import tempfile
import wave

import numpy as np

TOP = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(TOP / "service"))
from aoa import name  # noqa: E402
from teach import WORK, said  # noqa: E402

MOST = 400          # calls of one voice


def main(use):
    program, model = next((TOP / "trial/work/whisper").rglob("parakeet-cli.exe")), next((TOP / "trial/work/tablet").glob("*.bin"))
    (WORK / "said" / "heard").mkdir(exist_ok=True)
    for voice, kinds in said(use).items():
        to = WORK / "said" / "heard" / f"{voice}.json"
        if to.exists():
            continue
        out, order = {}, np.random.default_rng(1).permutation(len(kinds["name"]))[:None if voice == "kokoro_mixed" else MOST * 3 if use == "teach" else 600].tolist()       # the same first ones as in measure.py
        with tempfile.TemporaryDirectory() as folder:
            for i in order:
                with wave.open(f"{folder}/{i}.wav", "wb") as w:
                    w.setparams((1, 2, 16000, 0, "NONE", ""))
                    w.writeframes(np.concatenate([np.zeros(6000, np.int16), kinds["name"][i][0], np.zeros(9000, np.int16)]).astype("<i2").tobytes())
            for at in range(0, len(order), 200):
                some = [f"{i}.wav" for i in order[at:at + 200]]
                subprocess.run([program, "-np", "-otxt", "-m", model, *some], cwd=folder, capture_output=True, check=True)
            for i in order:
                text = pathlib.Path(f"{folder}/{i}.wav.txt")
                out[i] = name.called(text.read_text(encoding="utf-8", errors="replace").strip()) is not None if text.exists() else None
        to.write_text(json.dumps(out), encoding="utf-8")
        print(voice, f"{sum(map(bool, out.values()))} of {len(out)} understood, {sum(v is None for v in out.values())} without a text", flush=True)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "test")
