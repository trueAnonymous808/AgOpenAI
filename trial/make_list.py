"""Writes downloads.json: every file of the trial with its size and SHA-256, asked from the two sites. Downloads nothing else."""
import json
import pathlib
import urllib.request

HERE = pathlib.Path(__file__).resolve().parent
VOICES = {
    "hu": ["hu/hu_HU/anna/medium/hu_HU-anna-medium", "hu/hu_HU/berta/medium/hu_HU-berta-medium", "hu/hu_HU/imre/medium/hu_HU-imre-medium"],
    "en": ["en/en_US/libritts_r/medium/en_US-libritts_r-medium"],
    "de": ["de/de_DE/thorsten/medium/de_DE-thorsten-medium", "de/de_DE/ramona/low/de_DE-ramona-low"],
    "pl": ["pl/pl_PL/gosia/medium/pl_PL-gosia-medium", "pl/pl_PL/darkman/medium/pl_PL-darkman-medium"],
    "ro": ["ro/ro_RO/mihai/medium/ro_RO-mihai-medium"],
    "tr": ["tr/tr_TR/dfki/medium/tr_TR-dfki-medium"],
    "uk": ["uk/uk_UA/ukrainian_tts/medium/uk_UA-ukrainian_tts-medium"],
    "ta": ["ta/ta_IN/google/medium/ta_IN-google-medium"],
    "zh-Hans": ["zh/zh_CN/huayan/medium/zh_CN-huayan-medium"],
}
WHISPER = ("ggml-org/whisper.cpp", "b5907", "whisper-bin-win-cuda-12.4.0-x64.zip")
MODEL = ("ggerganov/whisper.cpp", "ggml-large-v3-turbo.bin")


def ask(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "curl/8"}), timeout=60) as r:
        return json.load(r)


def face(repo, path):
    folder, name = path.rpartition("/")[::2]
    rows = {r["path"]: r for r in ask(f"https://huggingface.co/api/models/{repo}/tree/main/{folder}")}
    r = rows[path]
    return {"url": f"https://huggingface.co/{repo}/resolve/main/{path}", "size": r["size"], "sha256": r.get("lfs", {}).get("oid")}


def main():
    repo, tag, name = WHISPER
    a = next(a for a in ask(f"https://api.github.com/repos/{repo}/releases/tags/{tag}")["assets"] if a["name"] == name)
    out = {"whisper": {"url": a["browser_download_url"], "size": a["size"], "sha256": a["digest"].removeprefix("sha256:")}, "model": face(*MODEL), "voices": {}}
    for lang, paths in VOICES.items():
        out["voices"][lang] = [{"onnx": face("rhasspy/piper-voices", p + ".onnx"), "json": face("rhasspy/piper-voices", p + ".onnx.json")} for p in paths]
    (HERE / "downloads.json").write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8", newline="\n")
    files = [out["whisper"], out["model"]] + [f for v in out["voices"].values() for x in v for f in x.values()]
    print(len(files), "files", round(sum(f["size"] for f in files) / 1e6), "MB; voices", round(sum(f["size"] for v in out["voices"].values() for x in v for f in x.values()) / 1e6))


if __name__ == "__main__":
    main()
