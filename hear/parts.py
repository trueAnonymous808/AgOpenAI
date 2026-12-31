"""The parts of the packed model file: where each tensor lies, and the words' pieces."""
import struct, numpy as np
BLOCK = {0: (1, 4), 1: (1, 2), 2: (32, 18), 8: (32, 34), 12: (256, 144)}
def parts(path):
    f = open(path, "rb"); i4 = lambda n=1: struct.unpack(f"{n}i", f.read(4 * n))
    assert i4()[0] == 0x67676d6c; h = i4(15); print("numbers", h)
    m, fb = i4(2); f.seek(4 * m * fb, 1); w, = i4(); f.seek(4 * w, 1); f.seek(4 * h[13], 1)
    n, = i4(); words = [f.read(i4()[0]).decode("utf8", "replace") for _ in range(n)]
    at = {}
    while len(b := f.read(12)) == 12:
        d, l, t = struct.unpack("3i", b); dims = i4(d); name = f.read(l).decode()
        per, size = BLOCK[t]; count = int(np.prod(dims)); at[name] = (f.tell(), t, dims); f.seek(count // per * size, 1)
    return words, at
if __name__ == "__main__":
    import sys
    words, at = parts(sys.argv[1]); print(len(words), words[:12], words[-3:]); print({k: v[1:] for k, v in at.items() if "joint" in k or "decoder" in k or "predict" in k})
