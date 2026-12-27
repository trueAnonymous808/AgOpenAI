"""Does the recogniser of the tablet write the helper's name so that it can be found again, and the question behind it?

  trial/work/venv/Scripts/python trial/name.py [hu en ...]     after trial/get.py; writes trial/work/name.json

Each voice says "Hey Agronika, ..." with some of the trial's questions, in quiet, in the cab's noise and in a loud one."""
import concurrent.futures
import json
import sys

import numpy as np
import run
import tablet
from aoa import texts

CALL = {"hu": "Hé, Agronika! ", "en": "Hey Agronika, ", "de": "Hey Agronika, ", "pl": "Hej Agronika, ", "uk": "Гей, Агроніка! ", "ro": "Hei Agronika, "}
LEVELS = {"quiet": None, "cab": 8, "loud": 0}
QUESTIONS = 4


def spoken(lang):
    """[(question, way, level, path)], in a process of its own."""
    import onnxruntime
    few = onnxruntime.SessionOptions()
    few.intra_op_num_threads = 2            # each language would take all cores otherwise, and all would wait for each other
    onnxruntime.SessionOptions = lambda: few
    asked, cab, folder = texts.read(run.HERE / "questions.json")[lang], run.cab_noise(None), run.WORK / "name" / lang
    folder.mkdir(parents=True, exist_ok=True)
    some = {i: asked[i] for i in list(asked)[::max(1, len(asked) // QUESTIONS)][:QUESTIONS]}
    todo = []
    for (i, way), samples in run.speak(lang, {i: CALL[lang] + q for i, q in some.items()}, folder).items():
        for level, db in LEVELS.items():
            path = folder / f"{i}.{way}.{level}.wav"
            run.write(path, run.noise.mix(samples, np.roll(cab, -way * 4000), db))
            todo.append((some[i], way, level, path))
    return todo


def main(langs):
    with concurrent.futures.ProcessPoolExecutor(len(langs)) as pool:
        todo = [(lang, *t) for lang, some in zip(langs, pool.map(spoken, langs), strict=True) for t in some]
    parts = [todo[at:at + 12] for at in range(0, len(todo), 12)]
    with concurrent.futures.ThreadPoolExecutor(5) as pool:
        heard = [t for some in pool.map(lambda part: tablet.hear([t[4] for t in part]), parts) for t in some]
    rows = [{"lang": t[0], "asked": t[1], "way": t[2], "level": t[3], "heard": h} for t, h in zip(todo, heard, strict=True)]
    (run.WORK / "name.json").write_text(json.dumps(rows, ensure_ascii=False, indent=0), encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv[1:] or list(CALL))
