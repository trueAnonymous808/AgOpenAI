"""python run.py <out.json> <model: q4_0 | q4_k | q8_0 | f16 | whisper> <folder of wavs> [cpu]: what was written down, {file: text}"""
import os, pathlib
os.chdir(pathlib.Path(__file__).resolve().parents[1] / "trial/work/hear")
import json, pathlib, shutil, subprocess, sys, time, tempfile
out, model, folder = sys.argv[1:4]; cpu = "cpu" in sys.argv; R = pathlib.Path("../whisper/Release")
with tempfile.TemporaryDirectory(dir=".") as d:
    files = [shutil.copy(f, d) for f in sorted(pathlib.Path(folder).glob("*.wav"))]; t = time.time()
    if model == "whisper": c = [R / "whisper-cli.exe", "-m", "../model/ggml-large-v3-turbo.bin", "-l", "hu", "-nt", "-np", "-otxt"]
    else: c = [R / "parakeet-cli.exe", "-np", "-otxt", "-t", "4", "-m", "../tablet/ggml-parakeet-tdt-0.6b-v3-q4_0.bin" if model == "q4_0" else model + ".bin"] + (["-ng"] if cpu else [])
    for i in range(0, len(files), 100): subprocess.run([*map(str, c), *files[i:i + 100]], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)         # a command can not be longer
    got = {}
    for f in files:
        p = [x for x in (pathlib.Path(f + ".txt"), pathlib.Path(f).with_suffix(".txt")) if x.exists()]
        got[pathlib.Path(f).name] = " ".join(p[0].read_text(encoding="utf8", errors="replace").split()) if p else None
json.dump(got, open(out, "w", encoding="utf8"), ensure_ascii=False); print(out, len(got), "none:", sum(v is None for v in got.values()), f"{time.time() - t:.0f} s")
