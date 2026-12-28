"""The voices that read answers aloud.

  python trial/voices.py list                  writes knowledge/voices.json: which voice reads which language, and where its files are, each with its size and SHA-256
  python trial/voices.py get <folder> hu no    fetches the voices of these languages, a folder for each voice, as Helper wants them ("voices" in speech.json)
  python trial/voices.py say <folder> hu "..." has the voice say it: said.wav, and how long that took. The libraries are Debian's, or those that AOA_RUNTIME, AOA_ESPEAK and AOA_DATA name

A file whose size or SHA-256 differs is thrown away. Why these voices: docs/PLAN-VOICE.md."""
import array
import concurrent.futures
import hashlib
import json
import os
import pathlib
import sys
import time
import urllib.request

LIST = pathlib.Path(__file__).resolve().parent.parent / "knowledge/voices.json"
HUB = "https://huggingface.co"
PIPER = "rhasspy/piper-voices", "6992629d6fdfcf57cbf19cae34e747a532a390f6"
CHINESE = "csukuangfj2/vits-piper-zh_CN-chaowen-medium-int8", "19375e11252db7afffa04181e114adab3db4219b"
BASE = "; made from a voice of Piper: Hi-Fi TTS reader 92 (CC-BY 4.0)"
# folder: (where, revision), files, licence, whose it is
VOICES = {
    "supertonic-3": (("csukuangfj2/sherpa-onnx-supertonic-3-tts-int8-2026-05-11", "cca5a0e6c96e1d2c720986bf7e75fcc81dee3ae4"),
                     [n + ".int8.onnx" for n in ("duration_predictor", "text_encoder", "vector_estimator", "vocoder")] + ["tts.json", "unicode_indexer.bin", "voice.bin"],
                     "BigScience Open RAIL-M, https://huggingface.co/Supertone/supertonic-3/blob/main/LICENSE", "Supertonic 3, Supertone Inc."),
    "no_NO-talesyntese-medium": (PIPER, ["no/no_NO/talesyntese/medium/no_NO-talesyntese-medium.onnx"], "CC0", "Piper; NB Tale, Språkbanken, National Library of Norway"),
    "gu_IN-google-medium": (PIPER, ["gu/gu_IN/google/medium/gu_IN-google-medium.onnx"], "CC-BY-SA 4.0", "Piper; OpenSLR 78, Google" + BASE),
    "ta_IN-google-medium": (PIPER, ["ta/ta_IN/google/medium/ta_IN-google-medium.onnx"], "CC-BY-SA 4.0", "Piper; OpenSLR 65, Google" + BASE),
    "ur_PK-aegis_female-medium": (PIPER, ["ur/ur_PK/aegis_female/medium/ur_PK-aegis_female-medium.onnx"], "MIT", "Piper; aegis_female"),
    "vi_VN-vais1000-medium": (PIPER, ["vi/vi_VN/vais1000/medium/vi_VN-vais1000-medium.onnx"], "CC-BY 4.0", "Piper; VAIS-1000 Vietnamese Speech Synthesis Corpus" + BASE),
    "zh_CN-chaowen-medium": (CHINESE, ["zh_CN-chaowen-medium.onnx", "lexicon.txt"], "CC0", "Piper; chaowen, OHF-Voice; word list by the makers of sherpa-onnx (Apache-2.0)" + BASE)}
# language: voice, what the voice calls it ("" where it speaks only one), speaker. Serbian is written here in Latin letters and read as Croatian.
LANGUAGES = {lang: ("supertonic-3", lang.split("-")[0], 0) for lang in "bg cs da de en es et fi fr hr hu it ja lt lv nl pl pt pt-BR ro ru sk sl sr sv tr uk".split()} | {"sr": ("supertonic-3", "hr", 0),
             "no": ("no_NO-talesyntese-medium", "nb", 0), "gu": ("gu_IN-google-medium", "gu", 0), "ta": ("ta_IN-google-medium", "ta", 20), "ur": ("ur_PK-aegis_female-medium", "ur", 0),
             "vi": ("vi_VN-vais1000-medium", "vi", 0), "zh-Hans": ("zh_CN-chaowen-medium", "", 0)}


def open_(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "curl/8"}), timeout=60)


def about(source, path):
    """Size and SHA-256 as the site names them for this revision; of a small text file it names none, so that is read."""
    (repo, revision), url = source, f"{HUB}/{source[0]}/resolve/{source[1]}/{path}"
    with open_(f"{HUB}/api/models/{repo}/tree/{revision}/{path.rpartition('/')[0]}") as r:
        entry = next(e for e in json.load(r) if e["path"] == path)
    if "lfs" in entry:
        return {"name": path.rpartition("/")[2], "url": url, "size": entry["lfs"]["size"], "sha256": entry["lfs"]["oid"]}
    with open_(url) as r:
        body = r.read()
    return {"name": path.rpartition("/")[2], "url": url, "size": len(body), "sha256": hashlib.sha256(body).hexdigest()}


def write():
    out = {}
    for name, (source, files, licence, credit) in VOICES.items():
        files = files + [f + ".json" for f in files if f.endswith(".onnx") and ".int8." not in f]
        out[name] = {"licence": licence, "credit": credit, "files": [about(source, f) for f in files]}
    text = json.dumps({"voices": out, "languages": {lang: dict(zip(("voice", "say", "who"), LANGUAGES[lang])) for lang in sorted(LANGUAGES)}}, ensure_ascii=False, indent=1)
    LIST.write_text(text + "\n", encoding="utf-8", newline="\n")


def fetch(file, folder):
    to = folder / file["name"]
    if to.exists() and to.stat().st_size == file["size"]:
        return
    folder.mkdir(parents=True, exist_ok=True)
    part, digest, size = to.with_name(to.name + ".part"), hashlib.sha256(), 0
    with open_(file["url"]) as r, open(part, "wb") as f:
        while (block := r.read(1 << 20)) and size <= file["size"]:
            f.write(block)
            digest.update(block)
            size += len(block)
    if (size, digest.hexdigest()) != (file["size"], file["sha256"]):
        part.unlink()
        raise SystemExit(f"{to.name}: not the file that was named, thrown away")
    part.replace(to)


def get(folder, *langs):
    all_ = json.loads(LIST.read_text(encoding="utf-8"))
    with concurrent.futures.ThreadPoolExecutor(5) as pool:
        list(pool.map(lambda x: fetch(*x), [(f, pathlib.Path(folder) / v) for v in {all_["languages"][lang]["voice"] for lang in langs} for f in all_["voices"][v]["files"]]))


def say(folder, lang, text):
    sys.path.insert(0, str(LIST.parent.parent / "service"))
    from aoa import aloud, voice
    how, begin = json.loads(LIST.read_text(encoding="utf-8"))["languages"][lang], time.perf_counter()
    libraries = {k: os.environ[n] for k, n in (("runtime", "AOA_RUNTIME"), ("espeak", "AOA_ESPEAK"), ("data", "AOA_DATA")) if n in os.environ}
    v, all_, first = voice.load(os.path.join(folder, how["voice"]), how["say"], how["who"], 2, **libraries), array.array("f"), None
    loaded = time.perf_counter()
    for piece in aloud.sentences(text):
        sound, rate = v.say(piece)
        first = first or time.perf_counter() - loaded
        all_ += sound + array.array("f", [0]) * (rate // 4)
    took, long = time.perf_counter() - loaded, len(all_) / rate
    pathlib.Path("said.wav").write_bytes(voice.wav(all_, rate))
    print(f"{lang}: loaded in {loaded - begin:.1f} s, the first piece after {first:.1f} s, all in {took:.1f} s; it lasts {long:.1f} s, with the pauses")


if __name__ == "__main__":
    {"list": write, "get": get, "say": say}[sys.argv[1]](*sys.argv[2:])
