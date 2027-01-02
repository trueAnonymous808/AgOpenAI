"""Speech to text on the machine itself: a program of whisper.cpp with a small model, started for one question and ended after it.
What was said does not leave the machine. It wants a processor with AVX2 and 480 MB of memory while it runs (docs/TRIAL.md)."""
import contextlib
import os
import re
import shutil
import struct
import subprocess
import tempfile
import threading
import time

from .cloud import Away

MOST = 44 + 16 * 32000      # a WAV of 16 kHz, 16 bit, mono: 16 seconds
SPARE = 700 * 1024          # KB of memory that must be free
TAKES = 480 * 1024          # KB that it has while it runs, and gives back at its end
WAIT = 25
DOUBT, FAINT, DIM = 0.85, 0.5, 0.7       # a word is in doubt when the recogniser gives less than this to one of its pieces, and rather wrong than right under the second; all of it was heard badly when the words have no more than this on average
PIECE = re.compile(r' p=([\d.]+) .* word_start=(true|false) "(.*)"\s*$')          # [ 4] id= 555 frame= 13 ... p=0.5713 plog=-0.5598 t0= 104 t1= 112 word_start=true "▁be"


def free(spare, memory="/proc/meminfo"):
    """So many KB of memory are free now. Where one can not look (a demo on Windows), yes."""
    try:
        with open(memory) as f:
            return next(int(line.split()[1]) for line in f if line.startswith("MemAvailable:")) >= spare
    except (OSError, ValueError, StopIteration):
        return True


def strong(cpu="/proc/cpuinfo", memory="/proc/meminfo", spare=SPARE):
    """Enough of a machine for hearing, at this moment."""
    try:
        with open(cpu) as f:
            if " avx2" not in f.read():
                return False
    except OSError:
        return True
    return free(spare, memory)


def there(program, model):
    return all(isinstance(p, str) and os.path.isfile(p) for p in (program, model))


def ready(program, model, back=0):
    """back: KB that will be free again before anything is heard."""
    return there(program, model) and strong(spare=SPARE - back)


def short(program, model, back=0):
    """All is there, and only the memory is short."""
    return there(program, model) and not strong(spare=SPARE - back) and strong(spare=0)


FORMS = {0: (1, 4), 1: (1, 2), 2: (32, 18), 8: (32, 34), 12: (256, 144)}         # how many numbers lie in how many bytes, for each kind of the file
LEAN = b"joint.joint_net.2.bias"        # how readily each piece of a word is written


def place(model):
    """Where in the model file it stands how readily each piece is written: (first byte, how many), or None."""
    try:
        with open(model, "rb") as f:
            some = lambda n=1: struct.unpack(f"<{n}i", f.read(4 * n))
            magic, *numbers = some(16)
            if magic != 0x67676d6c:
                return None
            rows, columns = some(2)
            f.seek(4 * rows * columns, 1)
            f.seek(4 * some()[0], 1)
            f.seek(4 * numbers[13], 1)
            for _ in range(some()[0]):
                f.seek(some()[0], 1)
            while len(head := f.read(12)) == 12:
                sizes, letters, form = struct.unpack("<3i", head)
                count = 1
                for n in some(sizes):
                    count *= n
                if f.read(letters) == LEAN:
                    return (f.tell(), count) if form == 0 else None
                per, size = FORMS[form]
                f.seek(count // per * size, 1)
    except (OSError, struct.error, KeyError, IndexError):
        pass
    return None


def leaning(model, tie):
    """(first byte, bytes) that take the place of those in the model file, so that it keeps to one language; None where that can not be."""
    try:
        with open(tie, "rb") as f:
            held = f.read()
        at, count = place(model)
        if count != len(held):
            return None
        with open(model, "rb") as f:
            f.seek(at)
            was = struct.unpack(f"<{count}f", f.read(4 * count))
        return at, struct.pack(f"<{count}f", *(w - h / 25 for w, h in zip(was, held)))
    except (OSError, TypeError, struct.error):
        return None


def pour(model, at, new, to):
    """The model file into a pipe, with the new bytes in their place."""
    with contextlib.suppress(OSError), open(to, "wb", buffering=0) as out, open(model, "rb", buffering=0) as f:      # the program may end before it has read all
        left = at
        while left and (part := f.read(min(left, 1 << 20))):
            out.write(part)
            left -= len(part)
        out.write(new)
        f.seek(at + len(new))
        shutil.copyfileobj(f, out, 1 << 20)


def sureness(told):
    """[[word, how sure the program is of its least sure piece], ...], from what it tells of each piece (-ps); [] when it tells nothing."""
    words = []
    for line in told.decode("utf-8", "replace").splitlines():
        if m := PIECE.search(line):
            piece, p = m[3].replace("\u2581", ""), float(m[1])
            if m[2] == "true" or not words:
                words.append(["", 1])
            if any(c.isalnum() for c in piece):         # not the full stop
                words[-1] = [words[-1][0] + piece, min(words[-1][1], p)]
    return [w for w in words if w[0]]


def dim(words):
    """It was heard badly: 83 of 100 sentences with two words in five wrong, and 5 of 100 that are right."""
    return bool(words) and sum(p for _, p in words) <= DIM * len(words)


def written(command, model, sound, wait, new=None):
    """What the program wrote, and what it told besides."""
    if new and os.path.isdir("/dev/fd"):            # the file itself stays as it is, and no second one is needed
        out, into = os.pipe()
        try:
            run = subprocess.Popen([*command, f"/dev/fd/{out}", sound], pass_fds=(out,), stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        except OSError:
            os.close(into)
            raise
        finally:
            os.close(out)
        with run:
            threading.Thread(target=pour, args=(model, *new, into), daemon=True).start()
            try:
                text = run.communicate(timeout=wait)
            except subprocess.TimeoutExpired:
                run.kill()
                raise
        if run.returncode:
            raise subprocess.CalledProcessError(run.returncode, command)
        return text
    if new:                                         # a demo on Windows
        copy = sound + ".tied"
        shutil.copyfile(model, copy)
        with open(copy, "r+b") as f:
            f.seek(new[0])
            f.write(new[1])
        model = copy
    run = subprocess.run([*command, model, sound], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=wait, check=True)
    return run.stdout, run.stderr


def hear(program, model, sound, wait=WAIT, tie=None):
    """What was said, "" when there were no words, and how sure it is of each of them. tie: a file of what the language that is set does not write (hear/tie.py)."""
    # At most half of the processor's cores, and two: the steering goes on beside it.
    threads = max(1, min(2, (os.cpu_count() or 2) // 2))
    command, until = [program, "-np", "-ps", "-ng", "-t", str(threads), "-m"], time.monotonic() + wait
    new = leaning(model, tie) if tie else None
    # In memory where that is possible: the recording is never written on the disk.
    with tempfile.TemporaryDirectory(dir="/dev/shm" if os.access("/dev/shm", os.W_OK) else None) as folder:
        path = os.path.join(folder, "said.wav")
        with open(path, "wb") as f:
            f.write(sound)
        try:
            try:
                done, told = written(command, model, path, wait, new)
            except subprocess.CalledProcessError:
                if not new:
                    raise
                done, told = written(command, model, path, max(0.1, until - time.monotonic()))        # it does not take the file so
        except (OSError, subprocess.SubprocessError):
            raise Away("failed") from None
    # It writes a number without the space before it: "right10 cm". "F9P" and "UM982" are names.
    return re.sub(r"(?<=[^\W\d_]{3})(?=\d)", " ", " ".join(done.decode("utf-8", "replace").split())), sureness(told)
