"""Has the name said by many voices, words that sound like it, and whole sentences. One file for each voice in trial/work/listener/said/.

  trial/work/venv/Scripts/python listener/speak.py          after listener/get.py; what is there already is not made again

A voice of one language also says the name as other languages read it: a farmer says it in his own way, and there is not a voice for each."""
import concurrent.futures
import json
import os
import pathlib
import random
import re
import sys
import warnings
import zlib

import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
TOP, WORK = HERE.parent, HERE.parent / "trial" / "work"
SAID = WORK / "listener" / "said"
sys.path[:0] = [str(TOP / "trial"), str(TOP / "service")]
import noise  # noqa: E402

NAMES = ["Agronika", "Agronica", "Ágronika", "Agroníka", "Agronnika"]
CALLS = ["hé", "hey", "hej", "hei", "hallo", "hi", "ei", "oye", "ehi", "ok", "na", "hé te", ""]
ALIKE = ["Veronika", "Hey Veronika", "Monika", "Hey Monika", "harmonika", "elektronika", "electronica", "grafika", "Amerika", "agronomija", "agronom", "hey agronom", "agro", "hey agro",
         "agronika"[3:], "nika", "agrikola", "Agota", "hey Agota", "agropen", "hé agropen", "hektronika", "kronika", "a kronika", "akronim", "agrarika", "hey Annika", "tronika", "diatonika",
         "mechanika", "hey mechanika", "akrobatika", "granica", "a granica", "agrotechnika", "hé technika", "botanika", "hey Google", "hey Siri", "Alexa", "aggregat", "a gron", "agrono", "agroni",
         "hey agroni", "hé agrono", "ironika", "hey Ronika", "Dominika", "hé Dominika", "panika", "a panika", "agrofil", "agrotronik", "hydraulika", "a klinika", "hé Klinika", "Agrippina", "akrilika"]
# espeak-ng's names of the languages that read the name
READ = {"bg": "Агроника", "ru": "Агроника", "uk": "Агроніка", "cs": 0, "da": 0, "de": 0, "en-us": 0, "en-gb-x-rp": 0, "es": 0, "et": 0, "fi": 0, "fr": 0, "hr": 0, "hu": 0, "it": 0, "lt": 0, "lv": 0, "nl": 0, "nb": 0,
        "pl": 0, "pt": 0, "pt-br": 0, "ro": 0, "sk": 0, "sl": 0, "sr": 0, "sv": 0, "tr": 0, "vi": 0}
# Read in these languages "Agronica" is another word: "Agronitsa", and spelled in Turkish "Agronidja". Neither does "Ágronika" tell a Vietnamese reader anything.
OTHER = {(lang, "Agronica") for lang in ("cs", "hr", "hu", "lt", "lv", "pl", "sk", "sl", "sr", "tr")} | {("vi", "Ágronika")}
# The languages that the machine hears by itself, and in which the helper is measured first, are read more often.
OFTEN = [lang for lang in READ for _ in range(3 if lang in ("hu", "en-us", "en-gb-x-rp", "de", "pl", "uk") else 1)]
# What a voice was not taught to say is said by the nearest it knows.
NEAR = {"r": "ɾʁɹ", "ɾ": "rʁɹ", "ʁ": "rɾɹ", "ɹ": "ɾrʁ", "ɑ": "aɐʌ", "a": "ɑɐæ", "ɐ": "əaɑ", "ʌ": "aɐ", "ɔ": "oɒ", "o": "ɔ", "ɒ": "ɔɑ", "ɪ": "i", "i": "ɪ", "ə": "ɐaɛ", "ɡ": "ɣk", "ɣ": "ɡ", "ɦ": "h", "h": "ɦx", "e": "ɛ", "ɛ": "e", "ʔ": ""}
MARKS = set("ˈˌː ")


def reads(r, lang):
    """The name as it is written in that language."""
    return READ.get(lang) or r.choice([n for n in NAMES if (lang, n) not in OTHER])


def near(sounds, known):
    """The sounds as this voice can say them, or None."""
    out = []
    for s in sounds:
        if s in known or s in MARKS:
            out.append(s)
        elif s in NEAR:
            other = next((n for n in NEAR[s] if n in known), None)
            if other is None and NEAR[s]:
                return None
            out += [other] if other else []
        elif s not in "ʲ\u0303\u0329\u032f\u0361":      # small additions that may be missing
            return None
    return out


def sentences(lang):
    """What a driver might say to somebody else, or read aloud: the ready questions."""
    path = TOP / "knowledge" / "lang" / f"{lang}.json"
    if not path.exists():
        return []
    return [a for e in json.loads(path.read_text(encoding="utf-8")).values() for a in e["ask"] if 8 < len(a) < 70]


def tight(samples, rate):
    """16 kHz, without the silence before and after: the last sound of the name is where the clip ends."""
    x = noise.to_rate(np.clip(np.rint(samples * 32767), -32768, 32767).astype(np.int16), rate)
    step = 160
    level = np.sqrt(np.mean(x[:len(x) // step * step].astype(np.float64).reshape(-1, step) ** 2, axis=1))
    loud = np.flatnonzero(level > max(level.max(initial=0) * 0.03, 30))
    return x[loud[0] * step:(loud[-1] + 1) * step] if len(loud) else x[:0]


def one(job):
    path, use, part, parts = job
    warnings.simplefilter("ignore")
    import onnxruntime
    few = onnxruntime.SessionOptions()
    few.intra_op_num_threads = 2
    onnxruntime.SessionOptions = lambda: few
    from piper_tts import PiperVoice, SynthesisConfig
    from piper_tts.phonemize_espeak import EspeakPhonemizer
    to = SAID / use / (path.name.removesuffix(".onnx") + (f"@{part}" if parts > 1 else "") + ".npz")
    if to.exists():
        return f"{to.stem}: there"
    voice, r = PiperVoice.load(path), random.Random(zlib.crc32(path.name.encode()) + part)
    known = {s for s, n in json.loads((path.with_name(path.name + ".json")).read_text(encoding="utf-8")).get("phoneme_counts", {}).items() if n >= 40}
    own, espeak = voice.config.espeak_voice, EspeakPhonemizer()
    people = voice.config.num_speakers
    lang = {"nb": "no", "en-us": "en", "en-gb": "en", "en-gb-x-rp": "en", "es-419": "es", "vi": "vi"}.get(own, own.split("-")[0] if own != "pt-br" else "pt-BR")
    talk = sentences(lang)
    if not known:       # not told with this voice: what its own language needs it was taught
        known = {s for t in talk for p in espeak.phonemize(own, t) for s in p}
    clips, kinds, who, texts = [], [], [], []

    def say(kind, text, person, read=None):
        read = read or own
        parts = [list(p) for p in espeak.phonemize(read, text)]
        if read != own:
            parts = [near(p, known) for p in parts]
            if None in parts:
                return
        conf = SynthesisConfig(speaker_id=person if people > 1 else None, length_scale=r.uniform(0.7, 1.25), noise_scale=r.uniform(0.4, 0.85), noise_w_scale=r.uniform(0.3, 0.95))
        sound = [voice.phoneme_ids_to_audio(voice.phonemes_to_ids(p), conf) for p in parts if p]
        if not sound:
            return
        x = tight(np.concatenate([np.atleast_1d(s) for s in sound]), voice.config.sample_rate)
        # A name that takes longer has been garbled: some voices can not say so short a text.
        if 0.35 * noise.RATE < len(x) < (7 if kind == "talk" else 1.8) * noise.RATE:
            clips.append(x), kinds.append(kind), who.append(person), texts.append(f"{read}: {text}")

    speakers = (list(range(people)) if people < 300 else random.Random(1).sample(range(people), 300))[part::parts]
    rounds = (40 if people > 20 else 90 if people > 1 else 400) if use == "teach" else 16 if people > 20 else 60 if people > 1 else 220
    for n in range(rounds):
        for person in speakers:
            read = own if n % 3 == 0 else r.choice(OFTEN)
            word = reads(r, read)
            call = r.choice(CALLS) if r.random() < 0.8 else ""
            if READ.get(read):
                call = {"": ""}.get(call, r.choice(["гей", "эй", "хей", "ей"]))
            say("name", f"{call}{r.choice([' ', ', ']) if call else ''}{word}{r.choice(['', '.', '!', '?', ','])}", person, read)
            if n % 2 == 0:
                say("alike", r.choice(ALIKE), person, own if n % 4 == 0 else r.choice([k for k, v in READ.items() if not v]))
            if talk and n % 4 == 0:
                say("talk", r.choice(talk), person)
    to.parent.mkdir(parents=True, exist_ok=True)
    ends = np.cumsum([len(c) for c in clips])
    np.savez(to.with_suffix(".part.npz"), sound=np.concatenate(clips), ends=ends, kinds=np.array(kinds), who=np.array(who), texts=np.array(texts))
    to.with_suffix(".part.npz").replace(to)
    return f"{to.stem}: {kinds.count('name')} name, {kinds.count('alike')} alike, {kinds.count('talk')} talk, {ends[-1] / noise.RATE / 60:.0f} min"


def mixed(job):
    """The second maker of voices, Kokoro. Its voices are rows of numbers, and any mixture of two of them is a voice again: somebody who does not exist."""
    part, parts = job
    import onnxruntime
    from piper_tts.phonemize_espeak import EspeakPhonemizer
    home, to = WORK / "listener" / "kokoro", SAID / "teach" / f"kokoro_mixed@{part}.npz"
    if to.exists():
        return f"{to.stem}: there"
    few = onnxruntime.SessionOptions()
    few.intra_op_num_threads = 2
    if "CUDAExecutionProvider" in onnxruntime.get_available_providers():
        import torch  # noqa: F401  brings the libraries of the graphics card
    net = onnxruntime.InferenceSession(str(home / "model.onnx"), few, providers=[p for p in ("CUDAExecutionProvider", "CPUExecutionProvider") if p in onnxruntime.get_available_providers()])
    number = json.loads((home / "tokenizer.json").read_text(encoding="utf-8"))["model"]["vocab"]
    voices = [np.fromfile(p, np.float32).reshape(-1, 256) for p in sorted((home / "voices").glob("*.bin"))]
    espeak, r = EspeakPhonemizer(), random.Random(1000 + part)
    known = set(number)
    clips, kinds, who, texts = [], [], [], []

    def say(kind, text, person, read, style):
        sounds = "".join(s for p in espeak.phonemize(read, text) for s in p)
        for a, b in (("dʒ", "ʤ"), ("tʃ", "ʧ"), ("ts", "ʦ"), ("dz", "ʣ"), ("eɪ", "A"), ("aɪ", "I"), ("oʊ", "O"), ("aʊ", "W"), ("ɔɪ", "Y")) if read.startswith("en") else (("dʒ", "ʤ"), ("tʃ", "ʧ"), ("ts", "ʦ"), ("dz", "ʣ")):
            sounds = sounds.replace(a, b)
        sounds = near([s for s in sounds if s not in "\u0303\u0329\u032f\u0361ʲ"], known)
        if not sounds:
            return
        ids = [number[s] for s in "".join(sounds) if s in number]
        x = net.run(None, {"input_ids": np.array([[0, *ids, 0]], np.int64), "style": style[min(len(ids), len(style) - 1)][None], "speed": np.array([r.uniform(0.75, 1.35)], np.float32)})[0]
        x = tight(np.ravel(x), 24000)
        if 0.35 * noise.RATE < len(x) < (7 if kind == "talk" else 1.8) * noise.RATE:
            clips.append(x), kinds.append(kind), who.append(person), texts.append(f"{read}: {text}")

    for person in range(part, MIXED, parts):
        a, b = r.sample(voices, 2)
        w = r.random()
        rows = min(len(a), len(b))              # one of them is two rows longer
        style = (a[:rows] * w + b[:rows] * (1 - w)).astype(np.float32)
        lang = r.choice(["en-us", "es", "it", "pt-br", "fr"])
        for n in range(30):
            read = r.choice(OFTEN)
            word = reads(r, read)
            call = r.choice(CALLS) if r.random() < 0.8 else ""
            if READ.get(read):
                call = {"": ""}.get(call, r.choice(["гей", "эй", "хей", "ей"]))
            say("name", f"{call}{r.choice([' ', ', ']) if call else ''}{word}{r.choice(['', '.', '!', '?', ','])}", person, read, style)
            if n % 2 == 0:
                say("alike", r.choice(ALIKE), person, r.choice([k for k, v in READ.items() if not v]), style)
            if n % 6 == 0:
                say("talk", r.choice(sentences({"en-us": "en", "pt-br": "pt-BR"}.get(lang, lang))), person, lang, style)
    ends = np.cumsum([len(c) for c in clips])
    np.savez(to.with_suffix(".part.npz"), sound=np.concatenate(clips), ends=ends, kinds=np.array(kinds), who=np.array(who), texts=np.array(texts))
    to.with_suffix(".part.npz").replace(to)
    return f"{to.stem}: {kinds.count('name')} name, {kinds.count('alike')} alike, {kinds.count('talk')} talk, {ends[-1] / noise.RATE / 60:.0f} min"


MIXED = 160         # voices that do not exist


def main(only):
    todo = json.loads((HERE / "downloads.json").read_text(encoding="utf-8"))
    folder = WORK / "listener" / "voices"
    here = {"teach": ["hu/hu_HU-anna", "hu/hu_HU-imre", "de/de_DE-thorsten", "pl/pl_PL-darkman", "pl/pl_PL-gosia", "ro/ro_RO-mihai"],
            "test": ["hu/hu_HU-berta", "en/en_US-libritts_r", "de/de_DE-ramona", "tr/tr_TR-dfki", "ta/ta_IN-google"]}      # fetched for the trial of speech
    voices = [(p, use) for use in ("teach", "test") for p in [folder / use / f"{v}.onnx" for v in todo[use]] + [next((WORK / "voices").glob(v + "*.onnx")) for v in here[use]] if re.search(only, p.name)]
    # A voice of many speakers is shared out among the processes.
    many = lambda p: json.loads(p.with_name(p.name + ".json").read_text(encoding="utf-8"))["num_speakers"]
    jobs = [(p, use, i, parts) for p, use in sorted(voices, key=lambda v: -many(v[0])) for parts in [min(many(p) // 15 + 1, 12)] for i in range(parts)]
    with concurrent.futures.ProcessPoolExecutor(int(os.environ.get("PROCESSES", 0)) or max(1, os.cpu_count() // 2)) as pool:
        more = [pool.submit(mixed, (i, 8)) for i in range(8)] if re.search(only, "kokoro") else []
        for done in concurrent.futures.as_completed([pool.submit(one, j) for j in jobs] + more):
            print(done.result(), flush=True)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else ".")
