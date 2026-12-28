"""The demo with a stand-in for the voices: every sentence becomes a tone, a fifth of a second for each sign of it, and is written down in "said" beside speech.json.

  python tests/aloud_demo.py 0 <speech.json>"""
import array
import json
import math
import os
import pathlib
import runpy
import struct
import sys

TOP = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(TOP / "service"))
from aoa import aloud, voice  # noqa: E402

if sys.argv[1] == "say":
    folder = json.loads(sys.argv[2])["folder"]
    for line in sys.stdin.buffer:
        text = line.decode().strip()
        with open(os.path.join(folder, "said"), "a", encoding="utf-8", newline="\n") as f:
            f.write(text + "\n")
        sound = voice.wav(array.array("f", [math.sin(i / 16) for i in range(voice.RATE * len(text) // 5)]), voice.RATE)
        sys.stdout.buffer.write(struct.pack("<I", len(sound)) + sound)
        sys.stdout.buffer.flush()
else:
    aloud.START = [sys.executable, os.path.abspath(__file__), "say"]
    aloud.there = lambda folder, files: os.path.isdir(folder)
    runpy.run_path(str(TOP / "demo/demo.py"), run_name="__main__")
