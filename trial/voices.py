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
import re
import sys
import time
import urllib.request

LIST = pathlib.Path(__file__).resolve().parent.parent / "knowledge/voices.json"
HUB = "https://huggingface.co"
PIPER = "rhasspy/piper-voices", "6992629d6fdfcf57cbf19cae34e747a532a390f6"
CHINESE = "csukuangfj2/vits-piper-zh_CN-chaowen-medium-int8", "19375e11252db7afffa04181e114adab3db4219b"
BASE = "; made from a voice of Piper: Hi-Fi TTS reader 92 (CC-BY 4.0)"
RDH = "; made from a voice of Piper: rdh (CC0)"
# folder: (where, revision), files, licence, whose it is
VOICES = {
    "supertonic-3": (("csukuangfj2/sherpa-onnx-supertonic-3-tts-int8-2026-05-11", "cca5a0e6c96e1d2c720986bf7e75fcc81dee3ae4"),
                     [n + ".int8.onnx" for n in ("duration_predictor", "text_encoder", "vector_estimator", "vocoder")] + ["tts.json", "unicode_indexer.bin", "voice.bin"],
                     "BigScience Open RAIL-M, https://huggingface.co/Supertone/supertonic-3/blob/main/LICENSE", "Supertonic 3, Supertone Inc."),
    "cs_CZ-jirka-medium": (PIPER, ["cs/cs_CZ/jirka/medium/cs_CZ-jirka-medium.onnx"], "CC0", "Piper; jirka, OHF-Voice" + BASE),
    "de_DE-thorsten-medium": (PIPER, ["de/de_DE/thorsten/medium/de_DE-thorsten-medium.onnx"], "CC0", "Piper; Thorsten-Voice, Thorsten Müller" + RDH),
    "en_US-ljspeech-medium": (PIPER, ["en/en_US/ljspeech/medium/en_US-ljspeech-medium.onnx"], "public domain", "Piper; The LJ Speech Dataset, Keith Ito and Linda Johnson; made by Bryce Beattie"),
    "es_ES-davefx-medium": (PIPER, ["es/es_ES/davefx/medium/es_ES-davefx-medium.onnx"], "CC0", "Piper; davefx, OHF-Voice" + RDH),
    "fi_FI-harri-medium": (PIPER, ["fi/fi_FI/harri/medium/fi_FI-harri-medium.onnx"], "CC0", "Piper; Finnish Single Speaker Speech Dataset, Kyubyong Park" + RDH),
    "fr_FR-siwis-medium": (PIPER, ["fr/fr_FR/siwis/medium/fr_FR-siwis-medium.onnx"], "CC-BY 4.0", "Piper; SIWIS French Speech Synthesis Database, University of Edinburgh" + BASE),
    "gu_IN-google-medium": (PIPER, ["gu/gu_IN/google/medium/gu_IN-google-medium.onnx"], "CC-BY-SA 4.0", "Piper; OpenSLR 78, Google" + BASE),
    "hu_HU-berta-medium": (PIPER, ["hu/hu_HU/berta/medium/hu_HU-berta-medium.onnx"], "CC0", "Piper; berta, OHF-Voice" + BASE),
    "it_IT-paola-medium": (PIPER, ["it/it_IT/paola/medium/it_IT-paola-medium.onnx"], "CC0", "Piper; paola, OHF-Voice" + BASE),
    "nl_NL-ronnie-medium": (PIPER, ["nl/nl_NL/ronnie/medium/nl_NL-ronnie-medium.onnx"], "CC0", "Piper; ronnie, OHF-Voice" + RDH),
    "no_NO-talesyntese-medium": (PIPER, ["no/no_NO/talesyntese/medium/no_NO-talesyntese-medium.onnx"], "CC0", "Piper; NB Tale, Språkbanken, National Library of Norway"),
    "pl_PL-gosia-medium": (PIPER, ["pl/pl_PL/gosia/medium/pl_PL-gosia-medium.onnx"], "CC0", "Piper; gosia, OHF-Voice" + BASE),
    "pt_BR-cadu-medium": (PIPER, ["pt/pt_BR/cadu/medium/pt_BR-cadu-medium.onnx"], "CC0", "Piper; cadu, OHF-Voice" + RDH),
    "ro_RO-mihai-medium": (PIPER, ["ro/ro_RO/mihai/medium/ro_RO-mihai-medium.onnx"], "CC0", "Piper; mihai, OHF-Voice" + RDH),
    "ru_RU-denis-medium": (PIPER, ["ru/ru_RU/denis/medium/ru_RU-denis-medium.onnx"], "CC0", "Piper; denis, OHF-Voice" + RDH),
    "sl_SI-artur-medium": (PIPER, ["sl/sl_SI/artur/medium/sl_SI-artur-medium.onnx"], "CC-BY 4.0", "Piper; Artur, made by ppisljar"),
    "sv_SE-nst-medium": (PIPER, ["sv/sv_SE/nst/medium/sv_SE-nst-medium.onnx"], "CC0", "Piper; NST, Språkbanken, National Library of Norway; made by KBLab, National Library of Sweden"),
    "ta_IN-google-medium": (PIPER, ["ta/ta_IN/google/medium/ta_IN-google-medium.onnx"], "CC-BY-SA 4.0", "Piper; OpenSLR 65, Google" + BASE),
    "uk_UA-lada-medium": (PIPER, ["uk/uk_UA/lada/medium/uk_UA-lada-medium.onnx"], "Apache-2.0", "Piper; lada, speech-uk" + BASE),
    "ur_PK-aegis_female-medium": (PIPER, ["ur/ur_PK/aegis_female/medium/ur_PK-aegis_female-medium.onnx"], "MIT", "Piper; aegis_female"),
    "vi_VN-vais1000-medium": (PIPER, ["vi/vi_VN/vais1000/medium/vi_VN-vais1000-medium.onnx"], "CC-BY 4.0", "Piper; VAIS-1000 Vietnamese Speech Synthesis Corpus" + BASE),
    "zh_CN-chaowen-medium": (CHINESE, ["zh_CN-chaowen-medium.onnx", "lexicon.txt"], "CC0", "Piper; chaowen, OHF-Voice; word list by the makers of sherpa-onnx (Apache-2.0)" + BASE)}
# language: voice, what the voice calls it ("" where it speaks only one), speaker. Serbian is written here in Latin letters and read as Croatian.
LANGUAGES = {lang: ("supertonic-3", lang, 0) for lang in "bg da et hr ja lt lv pt sk tr".split()} | {
    "cs": ("cs_CZ-jirka-medium", "cs", 0), "de": ("de_DE-thorsten-medium", "de", 0), "en": ("en_US-ljspeech-medium", "en", 0),
    "es": ("es_ES-davefx-medium", "es", 0), "fi": ("fi_FI-harri-medium", "fi", 0), "fr": ("fr_FR-siwis-medium", "fr", 0), "gu": ("gu_IN-google-medium", "gu", 0),
    "hu": ("hu_HU-berta-medium", "hu", 0), "it": ("it_IT-paola-medium", "it", 0), "nl": ("nl_NL-ronnie-medium", "nl", 0), "no": ("no_NO-talesyntese-medium", "nb", 0),
    "pl": ("pl_PL-gosia-medium", "pl", 0), "pt-BR": ("pt_BR-cadu-medium", "pt-br", 0), "ro": ("ro_RO-mihai-medium", "ro", 0), "ru": ("ru_RU-denis-medium", "ru", 0),
    "sl": ("sl_SI-artur-medium", "sl", 0), "sr": ("supertonic-3", "hr", 0), "sv": ("sv_SE-nst-medium", "sv", 0), "ta": ("ta_IN-google-medium", "ta", 20),
    "uk": ("uk_UA-lada-medium", "uk", 0), "ur": ("ur_PK-aegis_female-medium", "ur", 0), "vi": ("vi_VN-vais1000-medium", "vi", 0), "zh-Hans": ("zh_CN-chaowen-medium", "", 0)}

# Piper's makers teach with a newer eSpeak NG than Debian's 1.52, and that writes some sounds in another way. A voice that gets letters it never met reads them wrongly: German "braucht" became
# "beaucht". These patterns make the new letters of the old; what Agronika can say comes out the same as with the newer one in 92 to 100 of 100 sentences;
# in Brazilian Portuguese, where the most changed, 97 of 100 letters do, instead of 87.
VOWEL = "aeiouyæøœɐɑɒɔəɛɜɪɨɯʉʊʌʏɵɤ"
CONSONANT = rf"[^\sˈˌː:,.;?!{VOWEL}\u0300-\u036f]"
BEFORE = (rf"(i[ːˑ]?)(?= ?[ˈˌ][{VOWEL}]|[{VOWEL}])", r"\1ʲ")
ANY = (rf"(i[ːˑ]?)(?=[ ˈˌ]*[{VOWEL}])", r"\1ʲ")
LETTERS = {
    "hu": [(rf"i(?=[{VOWEL}])", "iʲ")],
    "cs": [BEFORE],
    "es": [ANY],
    "fr": [ANY],
    "gu": [ANY],
    "pl": [(rf"(i)(?= ?[ˈˌ][{VOWEL}]|[{VOWEL}])", r"\1ʲ")],
    "no": [(rf"((?:iː|ɪ))(?=[ ˈˌ]*[{VOWEL}])", r"\1ʲ")],
    "uk": [(rf"(iː|ɪ)(?=[ ˈˌ]*[{VOWEL}])", r"\1ʲ")],
    "de": [(rf"(?<={CONSONANT})ɾ", "r"), (rf"(?<![aeɔ])ɪ(?=[{VOWEL}])", "ɪʲ")],
    "fi": [(rf"(iː|ɪ)(?=[ ˈˌ]*[{VOWEL}])|(i)(?=[ˈˌ]?[aæ])", r"\1\2ʲ")],
    "it": [("rr", "rɾ"), (rf"(?<=[^{VOWEL}ː])r|(?<={CONSONANT}ː)r|^r|r(?![ˈˌ]?[{VOWEL}ɾ])", "ɾ"), (rf"(iː?|ɪ)(?=[ˈˌ]?[{VOWEL}]|ɾ)", r"\1ʲ")],
    "ro": [(rf"(?<={CONSONANT})r", "ɾ"), (rf"(i)(?= ?[ˈˌ]?[{re.sub('[iɪʊ]', '', VOWEL)}])", r"\1ʲ")],
    "ru": [(r"(?<!\S)ot(?= )", "ʌt"), (r"(?<!\S)([vp])ˈo(?= )", r"\1ʌ")],
    "ta": [(rf"(i)(?=[ˈˌ]?[{VOWEL}]| [ˈˌ][iu])", r"\1ʲ")],
    "pt-BR": [("æ", "ɐ"), ("y", "ɪ"), ("(?<=[ɾr])ə", ""), ("r", "ɾ"), ("lj", "ʎ"), ("aw", "aʊ"), ("ow", "oʊ"), (" [ˈˌ]?eɪŋ(?= )", " e\u0303n"), ("eɪŋ(?=[^ .,:;?!])", "e\u0303n"), ("([ioĩõu])ŋ(?=[^ .,:;?!])", "\\1\u0303n"), ("\u0303\u0303", "\u0303"), ("\u0303ŋ(?=[^ .,:;?!])", "\u0303n"), ("\u0303ŋ (?=[tdszʃʒlnɾ])", "\u0303n "), ("o([ŋm])(?=[ pb])", "o\u0303\\1"), ("ˌ(?=e(st)?[^ ˈ]*(?: |$|[.,:;?!]))", "ˈ"), (rf"(i|(?<![aeoɔ])ɪ)(?= ?[ˈˌ]?[{VOWEL}])", "\\1ʲ")],
}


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
        # A voice of Piper is made in a fifth of the time that it lasts: it need not be cut to begin soon.
        out[name] = {"licence": licence, "credit": credit, "quick": name != "supertonic-3", "files": [about(source, f) for f in files]}
    text = json.dumps({"voices": out, "languages": {lang: dict(zip(("voice", "say", "who"), LANGUAGES[lang])) | ({"letters": LETTERS[lang]} if lang in LETTERS and LANGUAGES[lang][0] != "supertonic-3" else {}) for lang in sorted(LANGUAGES)}}, ensure_ascii=False, indent=1)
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
    v, all_, first = voice.load(os.path.join(folder, how["voice"]), how["say"], how["who"], 2, letters=how.get("letters", ()), **libraries), array.array("f"), None
    loaded = time.perf_counter()
    words = json.loads((LIST.parent / "spoken.json").read_text(encoding="utf-8")).get(lang)
    for piece in aloud.sentences(text, words, aloud.PIECE if how["voice"] != "supertonic-3" else aloud.FIRST):
        sound, rate = v.say(piece)
        first = first or time.perf_counter() - loaded
        all_ += sound + array.array("f", [0]) * (rate // 4)
    took, long = time.perf_counter() - loaded, len(all_) / rate
    pathlib.Path("said.wav").write_bytes(voice.wav(all_, rate))
    print(f"{lang}: loaded in {loaded - begin:.1f} s, the first piece after {first:.1f} s, all in {took:.1f} s; it lasts {long:.1f} s, with the pauses")


if __name__ == "__main__":
    {"list": write, "get": get, "say": say}[sys.argv[1]](*sys.argv[2:])
