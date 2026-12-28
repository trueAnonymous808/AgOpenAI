"""Speech to text on the machine itself: a program of whisper.cpp with a small model, started for one question and ended after it.
What was said does not leave the machine. It wants a processor with AVX2 and 480 MB of memory while it runs (docs/TRIAL.md)."""
import os
import subprocess
import tempfile

from .cloud import Away

MOST = 44 + 16 * 32000      # a WAV of 16 kHz, 16 bit, mono: 16 seconds
SPARE = 700 * 1024          # KB of memory that must be free
WAIT = 25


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


def hear(program, model, sound, wait=WAIT):
    """What was said, "" when there were no words."""
    # At most half of the processor's cores, and two: the steering goes on beside it.
    threads = max(1, min(2, (os.cpu_count() or 2) // 2))
    # In memory where that is possible: the recording is never written on the disk.
    with tempfile.TemporaryDirectory(dir="/dev/shm" if os.access("/dev/shm", os.W_OK) else None) as folder:
        path = os.path.join(folder, "said.wav")
        with open(path, "wb") as f:
            f.write(sound)
        try:
            done = subprocess.run([program, "-np", "-ng", "-t", str(threads), "-m", model, path], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=wait, check=True)
        except (OSError, subprocess.SubprocessError):
            raise Away("failed") from None
    return " ".join(done.stdout.decode("utf-8", "replace").split())
