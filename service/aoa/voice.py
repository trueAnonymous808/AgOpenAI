"""Text to speech on the machine itself. A process of its own (aloud.py starts it): it reads one voice, says what it is given, and is ended soon after, so nothing
of it stays in the memory while nobody asks.

  python3 -m aoa.voice '{"folder": ..., "say": "hu", "who": 0, "threads": 2, "runtime": ..., "espeak": ..., "data": ...}'

In: a line of text. Out: four bytes with the length of a WAV, and the WAV; length 0 when it could not be said.

Python's own library is enough. The two libraries that it calls are packages of Debian: ONNX Runtime (libonnxruntime1.21, MIT), which works the networks out, and
eSpeak NG (libespeak-ng1, GPL-3.0-or-later), which knows how words are pronounced. Three kinds of voices, told apart by what lies in their folder:

- Piper's (VITS): <name>.onnx and <name>.onnx.json; eSpeak NG writes the text in phonetic letters first.
- Piper's for Chinese: lexicon.txt besides, with the sounds of the words; no eSpeak NG.
- Supertonic 3: four networks, which take the letters as they are; much slower, but it speaks languages for which there is no free voice of the first kind."""
import array
import ctypes
import json
import os
import random
import re
import struct
import sys
import time
import unicodedata
from ctypes import CFUNCTYPE, POINTER, byref, c_char_p, c_int, c_int64, c_size_t, c_uint32, c_void_p

RUNTIME, ESPEAK = "libonnxruntime.so.1.21", "libespeak-ng.so.1"
RATE = 22050


class Runtime:
    """ONNX Runtime by its C interface: a table of functions, each of which keeps its place from version to version."""
    API = 16
    CALLS = {"error": (2, c_void_p), "env": (3, c_int, c_char_p, c_void_p), "session": (7, c_void_p, c_void_p, c_void_p, c_void_p),
             "run": (9, c_void_p, c_void_p, c_void_p, c_void_p, c_size_t, c_void_p, c_size_t, c_void_p), "options": (10, c_void_p), "no-pattern": (17, c_void_p),
             "no-arena": (19, c_void_p), "threads": (24, c_void_p, c_int), "tensor": (49, c_void_p, c_void_p, c_size_t, c_void_p, c_size_t, c_int, c_void_p),
             "data": (51, c_void_p, c_void_p), "count": (64, c_void_p, c_void_p), "shape": (65, c_void_p, c_void_p), "memory": (69, c_int, c_int, c_void_p),
             "drop-status": (93, c_void_p), "drop-value": (96, c_void_p), "drop-shape": (99, c_void_p), "option": (130, c_void_p, c_char_p, c_char_p)}

    def __init__(self, library, threads):
        class Base(ctypes.Structure):
            _fields_ = [("api", CFUNCTYPE(c_void_p, c_uint32)), ("version", CFUNCTYPE(c_char_p))]
        base = ctypes.CDLL(library).OrtGetApiBase
        base.restype = POINTER(Base)
        table = base().contents.api(self.API)
        if not table:
            raise OSError("this ONNX Runtime is too old")
        table = ctypes.cast(table, POINTER(c_void_p))
        self.calls = {n: CFUNCTYPE(c_char_p if n == "error" else None if n.startswith("drop") else c_void_p, *types)(table[at]) for n, (at, *types) in self.CALLS.items()}
        self.env, self.options, self.memory = c_void_p(), c_void_p(), c_void_p()
        self.do("env", 3, b"aoa", byref(self.env))
        self.do("options", byref(self.options))
        self.do("threads", self.options, threads)
        # What was worked out is given back at once, and a thread that has nothing to do sleeps: the steering goes on beside it.
        self.do("no-arena", self.options)
        self.do("no-pattern", self.options)
        self.do("option", self.options, b"session.intra_op.allow_spinning", b"0")
        self.do("memory", 1, 0, byref(self.memory))

    def do(self, name, *args):
        if bad := self.calls[name](*args):
            why = self.calls["error"](bad).decode("utf-8", "replace")
            self.calls["drop-status"](bad)
            raise OSError(why)

    def net(self, path):
        out = c_void_p()
        self.do("session", self.env, ctypes.c_wchar_p(path) if os.name == "nt" else path.encode(), self.options, byref(out))
        return out

    def tensor(self, values, *shape):
        """values: an array of "f" or "q". The tensor only points at them, so they are kept with it."""
        out = c_void_p()
        self.do("tensor", self.memory, values.buffer_info()[0], len(values) * values.itemsize, (c_int64 * len(shape))(*shape), len(shape), {"f": 1, "q": 7}[values.typecode], byref(out))
        out.values = values
        return out

    def run(self, net, gives, **takes):
        out = c_void_p()
        self.do("run", net, None, (c_char_p * len(takes))(*(n.encode() for n in takes)), (c_void_p * len(takes))(*(t.value for t in takes.values())), len(takes), (c_char_p * 1)(gives.encode()), 1, byref(out))
        return out

    def drop(self, *tensors):
        for t in tensors:
            self.calls["drop-value"](t)

    def read(self, tensor):
        """The numbers of a result, which is dropped with that."""
        shape, count, at, out = c_void_p(), c_size_t(), c_void_p(), array.array("f")
        self.do("shape", tensor, byref(shape))
        self.do("count", shape, byref(count))
        self.do("data", tensor, byref(at))
        out.frombytes(ctypes.string_at(at, count.value * 4))
        self.calls["drop-shape"](shape)
        self.drop(tensor)
        return out


class Sounds:
    """eSpeak NG: text in phonetic letters."""
    def __init__(self, library, data, say):
        self.lib = ctypes.CDLL(library)
        self.lib.espeak_Initialize.argtypes = [c_int, c_int, c_char_p, c_int]
        self.lib.espeak_TextToPhonemes.argtypes, self.lib.espeak_TextToPhonemes.restype = [POINTER(c_char_p), c_int, c_int], c_char_p
        if self.lib.espeak_Initialize(2, 0, data and data.encode(), 0x8000) < 0 or self.lib.espeak_SetVoiceByName(say.encode()):
            raise OSError("eSpeak NG does not know " + say)

    def write(self, text):
        out = ""
        # Up to the next sign at a time: of the sign itself it says nothing, but the voice needs it.
        for piece in re.findall(r"[^.,:;!?،؛؟।۔]*(?:[.,:;!?،؛؟।۔](?!\s|$)[^.,:;!?،؛؟।۔]*)*[.,:;!?،؛؟।۔]*", text):
            words = piece.rstrip(".,:;!?،؛؟।۔ ")
            if not words:
                continue
            at, said = c_char_p(words.encode()), []
            while at.value is not None:
                said.append(self.lib.espeak_TextToPhonemes(byref(at), 1, 2).decode())
            # "(en)" and the like: a word that is said as in another language.
            out += re.sub(r"\([^)]+\)", "", " ".join(said)) + {"،": ",", "؛": ";", "؟": "?", "।": ".", "۔": "."}.get(sign := piece[len(piece.rstrip()) - 1], sign if sign in ".,:;!?" else "") + " "
        return unicodedata.normalize("NFD", out.strip())


# Chinese has no eSpeak NG here: letters by the words that people say for them, numbers by their digits.
SPELT = dict(zip("ABCDEFGHIJKLMNOPQRSTUVWXYZ", "诶 必 西 弟 衣 艾弗 吉 艾尺 爱 杰 开 艾勒 艾姆 恩 欧 屁 扣 阿尔 艾丝 替 优 维 达不溜 艾克斯 歪 贼".split()))
DIGITS = "零一二三四五六七八九"


def number(digits):
    """1 to 9999 as one says it in Chinese; what is longer digit by digit."""
    whole, _, rest = digits.partition(".")
    if len(whole) > 4:
        said = "".join(DIGITS[int(d)] for d in whole)
    else:
        said, gap = "", False
        for d, unit in zip(whole.zfill(4), "千百十 "):
            if d == "0":
                gap = bool(said)
            else:
                said, gap = said + "零" * gap + DIGITS[int(d)] + unit.strip(), False
        said = re.sub("^一十", "十", said) or DIGITS[0]
    return said + ("点" + "".join(DIGITS[int(d)] for d in rest) if rest else "")


class Piper:
    def __init__(self, runtime, folder, say, who, espeak, data, letters):
        files = os.listdir(folder)
        name = next(f for f in files if f.endswith(".onnx"))
        with open(os.path.join(folder, name + ".json"), encoding="utf-8") as f:
            self.about = json.load(f)
        self.runtime, self.who, self.newer = runtime, who, letters
        self.words = None
        if "lexicon.txt" in files:
            with open(os.path.join(folder, "lexicon.txt"), encoding="utf-8") as f:
                self.words = dict(line.rstrip("\n").split(" ", 1) for line in f if " " in line)
            self.longest = max(map(len, self.words))
        else:
            self.sounds = Sounds(espeak, data, say or self.about["espeak"]["voice"])
            # The newer voices learnt some pairs of vowels, as in "now", as one sound with a number of its own.
            self.signs = re.compile("|".join(["".join(pair) for pair in self.about.get("vowel_clusters", [])] + ["."]))
        self.net = runtime.net(os.path.join(folder, name))

    def letters(self, text):
        """What the network knows numbers for, one after the other, and "_" between them: after every phonetic letter, but in Chinese after every syllable."""
        if self.words is None:
            text = self.sounds.write(text)
            for old, new in self.newer:
                text = re.sub(old, new, text)
            return ["_"] + [y for x in self.signs.findall(text) if x in self.about["phoneme_id_map"] for y in (x, "_")]
        text = re.sub("[A-Za-z]", lambda m: SPELT[m[0].upper()], re.sub(r"\d+(?:\.\d+)?", lambda m: number(m[0]), text))
        out, at = [], 0
        while at < len(text):
            for n in range(min(self.longest, len(text) - at), 0, -1):
                if sounds := self.words.get(text[at:at + n]):
                    out += sounds.split()
                    break
            else:
                n = 1
                out += [text[at], "_"] if text[at] in self.about["phoneme_id_map"] else []
            at += n
        return out

    def say(self, text):
        ids, conf = self.about["phoneme_id_map"], self.about["inference"]
        said = [x for x in self.letters(text) if x in ids]
        if set(said) <= {"_"}:
            return array.array("f"), RATE
        said = array.array("q", [n for x in ["^", *said, "$"] for n in ids[x]])
        r = self.runtime
        takes = {"input": r.tensor(said, 1, len(said)), "input_lengths": r.tensor(array.array("q", [len(said)]), 1),
                 "scales": r.tensor(array.array("f", [conf["noise_scale"], conf["length_scale"], conf["noise_w"]]), 3)}
        if self.about["num_speakers"] > 1:
            takes["sid"] = r.tensor(array.array("q", [self.who]), 1)
        out = r.run(self.net, "output", **takes)
        r.drop(*takes.values())
        return r.read(out), self.about["audio"]["sample_rate"]


class Supertonic:
    STEPS, FEWER = 5, 3        # with fewer it is understood a little worse, but keeps up with itself on a slow machine
    NETS = {"long": "duration_predictor", "words": "text_encoder", "step": "vector_estimator", "sound": "vocoder"}

    def __init__(self, runtime, folder, say, who):
        self.runtime, self.lang, self.steps, self.begun = runtime, say, self.STEPS, False
        with open(os.path.join(folder, "tts.json"), encoding="utf-8") as f:
            about = json.load(f)
        self.rate, self.chunk = about["ae"]["sample_rate"], about["ae"]["base_chunk_size"] * about["ttl"]["chunk_compress_factor"]
        self.deep = about["ttl"]["latent_dim"] * about["ttl"]["chunk_compress_factor"]
        self.ids = array.array("i")
        with open(os.path.join(folder, "unicode_indexer.bin"), "rb") as f:
            self.ids.frombytes(f.read())
        # All speakers one after the other: first what makes their voice, then what makes their pace.
        with open(os.path.join(folder, "voice.bin"), "rb") as f:
            a, b, c, d, e, g = struct.unpack("<6q", f.read(48))
            all_ = array.array("f")
            all_.frombytes(f.read())
        self.voice = runtime.tensor(all_[who * b * c:(who + 1) * b * c], 1, b, c)
        self.pace = runtime.tensor(all_[a * b * c + who * e * g:a * b * c + (who + 1) * e * g], 1, e, g)
        self.nets = {n: runtime.net(os.path.join(folder, file + ".int8.onnx")) for n, file in self.NETS.items()}

    def say(self, text):
        r, f, start = self.runtime, lambda values: array.array("f", values), time.monotonic()
        text = f"<{self.lang}>{unicodedata.normalize('NFKD', text)}</{self.lang}>"
        ids = array.array("q", [n for c in text if ord(c) < len(self.ids) and (n := self.ids[ord(c)]) >= 0])
        letters, mask = r.tensor(ids, 1, len(ids)), r.tensor(f([1] * len(ids)), 1, 1, len(ids))
        seconds = r.read(r.run(self.nets["long"], "duration", text_ids=letters, style_dp=self.pace, text_mask=mask))[0]
        length = max(1, -int(-seconds * self.rate // self.chunk))
        words = r.run(self.nets["words"], "text_emb", text_ids=letters, style_ttl=self.voice, text_mask=mask)
        whole, all_ = r.tensor(f([1] * length), 1, 1, length), r.tensor(f([self.steps]), 1)
        # Out of noise, a little clearer with each step.
        sound = r.tensor(f([random.gauss(0, 1) for _ in range(self.deep * length)]), 1, self.deep, length)
        for n in range(self.steps):
            step = r.tensor(f([n]), 1)
            clearer = r.run(self.nets["step"], "denoised_latent", noisy_latent=sound, text_emb=words, style_ttl=self.voice, latent_mask=whole, text_mask=mask, current_step=step, total_step=all_)
            r.drop(sound, step)
            sound = clearer
        out = r.read(r.run(self.nets["sound"], "wav_tts", latent=sound))
        r.drop(letters, mask, words, whole, all_, sound)
        # The first time everything takes longer: that tells nothing.
        if self.begun and time.monotonic() - start > 0.8 * seconds:
            self.steps = self.FEWER
        self.begun = True
        return out[:int(seconds * self.rate)], self.rate


def wav(samples, rate):
    """16 bit, as loud as it goes without breaking. More than RATE is not needed for speech, only twice the way to the page."""
    if rate == 2 * RATE:
        samples, rate = array.array("f", [(a + b) / 2 for a, b in zip(samples[::2], samples[1::2])]), RATE
    loud = 30000 / max(0.01, max(samples), -min(samples))
    data = array.array("h", [int(x * loud) for x in samples])
    if sys.byteorder == "big":
        data.byteswap()
    data = data.tobytes()
    return b"RIFF" + struct.pack("<I", 36 + len(data)) + b"WAVEfmt " + struct.pack("<IHHIIHH", 16, 1, 1, rate, 2 * rate, 2, 16) + b"data" + struct.pack("<I", len(data)) + data


def load(folder, say=None, who=0, threads=1, runtime=None, espeak=None, data=None, letters=()):
    """letters: patterns and what stands for them, for a voice that learnt from a newer eSpeak NG than the one here, which writes some sounds in another way."""
    with_ = Runtime(runtime or RUNTIME, threads)
    if os.path.exists(os.path.join(folder, "vector_estimator.int8.onnx")):
        return Supertonic(with_, folder, say, who)
    return Piper(with_, folder, say, who, espeak or ESPEAK, data, letters)


def main(about):
    voice = load(**json.loads(about))
    for line in sys.stdin.buffer:
        try:
            samples, rate = voice.say(line.decode().strip())
            sound = wav(samples, rate) if samples else b""
        except (OSError, ValueError):
            sound = b""
        sys.stdout.buffer.write(struct.pack("<I", len(sound)) + sound)
        sys.stdout.buffer.flush()


if __name__ == "__main__":
    main(sys.argv[1])
