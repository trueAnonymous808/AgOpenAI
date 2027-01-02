"""Reads an answer aloud: what there is to say, sentence by sentence, and the process that says it (voice.py). Which voice speaks which language stands in
knowledge/voices.json; a voice is there when the driver has fetched it. Nothing is said without being asked, and nothing of it leaves the machine."""
import itertools
import json
import os
import re
import struct
import subprocess
import sys
import threading
import time

from .cloud import Away

LONGEST = 2000          # signs of a text
# How long a piece may be, see size(): a longer sentence is cut at a comma, the first one early, so that it soon begins; what has none is cut between two words.
# Of 160 the sound has 16 seconds at most, 900 KB on its way to the page.
FIRST, PIECE = 60, 160
START = [sys.executable, "-m", "aoa.voice"]
SPARE = 450 * 1024      # KB of memory that must be free
HOLDS = 120 * 1024      # KB that every voice takes at least
WAIT, IDLE = 25, 20     # seconds for one sentence; without anything to say, until the voice leaves the memory

ENDS = re.compile(r"(?<=[.!?…؟۔।])\s+|(?<=[。！？])|\n+")
# "Hver 21. dag", "am 21. Juni", "pr. hektar": a dot with a small letter behind it ends nothing, nor does that of a day with its article before it.
DAY = re.compile(r"(?<!\w)(?:am|vom|zum|im|der|die|das|dem|den|jeder|jede|jedes|jeden) \d+\.$", re.I)
SHORTENED = re.compile(r"(?<!\w)(?:nr|ca|cca|kb|č|br)\.$", re.I)          # "nr. 5"
MINUS = re.compile(r"(?<![^\s(])(?<!\d )[-\u2212](?=\d)")
BREAKS = re.compile(r"(?<=[,;:،؛])\s+|(?<=[，；：、])")


def ended(text):
    """The sentences of a text."""
    out, from_ = [], 0
    for m in ENDS.finditer(text):
        before, next_ = text[from_:m.start()], text[m.end():m.end() + 1]
        if before.endswith(".") and "\n" not in m[0] and (next_.islower() or DAY.search(before) or next_.isdigit() and SHORTENED.search(before)):
            continue
        out.append(before)
        from_ = m.end()
    return [*out, text[from_:]]


def plain(text):
    """Without the signs that are for the eye only: the voices stumble over them, or say their names."""
    text = re.sub("[\u200b-\u200f\u202a-\u202e\u2060-\u2069\ufeff]", "", text)
    text = re.sub("[„“”\"«»‹›「」『』《》]|(?<!\\w)['‚‘’]|['‘’](?!\\w)", "", text).replace("’", "'")
    text = re.sub(r"\s*\)(?=[^\S\n]*\w)", ", ", re.sub(r"\s*\(\s*", ", ", re.sub(r"…|\.{3}", ".", re.sub("[\u25a0-\u27bf\ufe0f]", "", text)))).replace(")", "")
    text = re.sub(r"\s+/\s+|\s*→\s*|\s+[-–—]\s+", ", ", re.sub(r"(?<=\w)[-–](?=\s)|(?<=\S)/(?=\S)", " ", text))
    return re.sub(r"[^\S\n]+", " ", re.sub(r"\s+([,.;:!?])", r"\1", text)).strip()


def spoken(text, words):
    """Shortened words and foreign names as people say them (knowledge/spoken.json), a short ending with them: {"RTK": "ertéká"} makes "RTK-val" "ertékával"."""
    if not words:
        return text
    keys = "|".join(f"[{k[0].upper()}{k[0]}]{re.escape(k[1:])}" if k[0].islower() else re.escape(k) for k in sorted(words, key=len, reverse=True))
    return re.sub(rf"(?<![A-Za-z\u00c0-\u024f\d])({keys})(?![A-Z\d])(?:-(?=[^\W\d_]{{1,3}}(?!\w)))?", lambda m: words.get(m[1]) or words[m[1][0].lower() + m[1][1:]], text)


# The units that a text writes with their signs. "in", "s" or "l" are words in one language or another, so they stay as they are.
SIGNS = ("km/h", "kg/ha", "t/ha", "l/ha", "l/min", "ha/h", "km", "cm", "mm", "m²", "m³", "m", "kg", "g", "ha", "%", "°C", "°F", "°")

# The same signs as other languages write them.
OTHER = {"см": "cm", "мм": "mm", "км": "km", "м": "m", "м²": "m²", "м³": "m³", "кг": "kg", "г": "g", "га": "ha", "км/ч": "km/h", "км/год": "km/h", "km/t": "km/h", "km/u": "km/h", "т/га": "t/ha", "кг/га": "kg/ha", "л/га": "l/ha", "л/мин": "l/min", "л/хв": "l/min", "℃": "°C"}
FRONT = ("yüzde", "百分之")            # percent, where it is said before its number


def front(units):
    """"yüzde " where that stands before its number, None elsewhere."""
    word = next((w for w in FRONT if w in ((units or {}).get("%") or ())), None)
    return word and (word if word[0] > "\u2e80" else word + " ")


def measured(text, units, words):
    """8 km/h as one says it (units: the words of knowledge/sums, the first of each), in Hungarian its ending with it; "#V" among the other words is a sign that is said so after a number only."""
    all_ = {u: x if isinstance(x, str) else x[0] for u, x in (units or {}).items() if u in SIGNS}
    all_ |= {sign: all_[u] for sign, u in OTHER.items() if u in all_} | {k[1:]: w for k, w in (words or {}).items() if k[0] == "#" and k != "#-"}
    if minus := (words or {}).get("#-"):
        text = MINUS.sub(minus + ("" if minus[0] > "\u2e80" else " "), text)
    if not all_:
        return text
    if percent := front(units):
        text = re.sub(r"%\s?(\d+(?:[.,]\d+)*)|((?:\d+(?:[.,]\d+)*\s?[-–]\s?)?\d+(?:[.,]\d+)*)\s?%", lambda m: percent + (m[1] or m[2]), text)
    any_ = lambda keys: "|".join(map(re.escape, sorted(keys, key=len, reverse=True))) or "(?!)"

    def put(m):
        word, end = all_[m[1] or m[2]], m[3] or ""
        return (" " if m[1] else "") + (word[:-1] + {"a": "á", "e": "é"}[word[-1]] if end and word[-1] in "ae" else word) + end
    return re.sub(rf"(?:(?<=\d)\s?({any_(all_)})|(?<![\w/])({any_(k for k in all_ if '/' in k)}))(?![^\W\u0900-\u0dff\u2e80-\u9fff]|[/²³°%])(?:-([^\W\d_]{{1,4}})(?!\w))?", put, text)


def size(text):
    """How long it takes to say, in letters: a sign of Chinese or Japanese is a syllable or two."""
    return sum(3 if c > "\u2e7f" else 1 for c in text)


def cut(part):
    """What has no comma, between two words, or where it must be."""
    while size(part) > PIECE:
        at = next(n for n, whole in enumerate(itertools.accumulate(map(size, part))) if whole > PIECE)
        at = part.rfind(" ", at // 2, at) + 1 or at
        yield part[:at].strip()
        part = part[at:]
    yield part


def sentences(text, words=None, first=FIRST, units=None):
    """The text in pieces, each of which is said in one go. first: how long the first may be. units: what km/h and the like are called."""
    out = []
    for s in ended(spoken(plain(measured(text, units, words)), words and {k: w for k, w in words.items() if k[0] != "#"})):
        s = s.strip()
        if not re.search(r"\w", s):
            continue
        if not re.search(r"[.!?:…؟۔।。！？：]$", s):
            s += "."
        piece = ""
        for part in [p for b in BREAKS.split(s) for p in cut(b)] if size(s) > (PIECE if out else first) else [s]:
            if piece and size(piece) + size(part) >= (PIECE if out else first):
                out.append(piece)
                piece = ""
            piece = f"{piece} {part}".strip()
        out.append(piece)
    return out


def there(folder, files):
    try:
        return all(os.path.getsize(os.path.join(folder, f["name"])) == f["size"] for f in files)
    except OSError:
        return False


class Reader:
    """The voice's process. It stays for the next sentence, and a little longer."""

    def __init__(self):
        self.lock, self.process, self.about, self.until = threading.RLock(), None, None, 0

    def has(self, about):
        return self.process is not None and self.about == about

    def holds(self):
        return HOLDS if self.process else 0

    def wake(self, about):
        """Begins to load the voice, so that it is ready when the answer is."""
        with self.lock:
            if self.process and (self.about != about or self.process.poll() is not None):
                self.stop()
            if not self.process:
                # At most half of the processor's cores, and two, as for hearing.
                threads = max(1, min(2, (os.cpu_count() or 2) // 2))
                self.process, self.about = subprocess.Popen([*START, json.dumps(about | {"threads": threads})], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                                                            cwd=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), about
            self.until = time.monotonic() + IDLE
            rest = threading.Timer(IDLE + 0.1, self._idle)
            rest.daemon = True
            rest.start()

    def _idle(self):
        with self.lock:
            if time.monotonic() >= self.until:
                self.stop()

    def stop(self):
        process = self.process
        if process:
            process.kill()          # also while it says something: then say() ends, too
        with self.lock:
            if self.process is process and process:
                for end in (process.stdin, process.stdout):
                    try:
                        end.close()
                    except OSError:
                        pass            # what it had not read yet is lost, and may be
                process.wait()
                self.process = None

    def say(self, about, sentence):
        """The WAV of one sentence."""
        with self.lock:
            self.wake(about)
            process, late, size = self.process, threading.Timer(WAIT, self.process.kill), b""
            late.daemon = True
            late.start()
            try:
                process.stdin.write(sentence.replace("\n", " ").encode() + b"\n")
                process.stdin.flush()
                size = process.stdout.read(4)
                sound = process.stdout.read(struct.unpack("<I", size)[0]) if len(size) == 4 else b""
            except (OSError, ValueError):
                sound = b""
            finally:
                late.cancel()
            if sound:
                self.wake(about)        # from now on it may rest
                return sound
            if len(size) != 4:
                self.stop()             # it has ended, or is about to
            raise Away("failed")
