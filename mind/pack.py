"""Packs a taught network for the page, every number in one byte.   python mind/pack.py <name>     writes ui/mind.bin"""
import json
import struct
import sys
import unicodedata

import torch

from lessons import TOP, Draw, lessons
from model import BASE, WORK, pieces, reader

SCRIPTS = {"LATIN", "CYRILLIC", "ARABIC", "TAMIL", "GUJARATI", "CJK", "HIRAGANA", "KATAKANA", "KATAKANA-HIRAGANA", "IDEOGRAPHIC", "COMBINING"}


def fits(piece):
    return all(c == "▁" or unicodedata.category(c)[0] not in "LM" or unicodedata.name(c, "?").split()[0] in SCRIPTS for c in piece)


def chosen(many, folder=BASE):
    """The numbers of the pieces that stay: the marks, all single signs, everything that the lessons use, then the most used ones."""
    vocab = json.loads((folder / "tokenizer.json").read_text(encoding="utf-8"))["model"]["vocab"]
    tok = reader()
    keep = {0, 1, 2, 3} | {n for n, (p, _) in enumerate(vocab) if len(p) == 1 and fits(p)}
    rows = lessons()
    for before, said, _ in Draw(rows, 5).round(500):
        keep |= {i for ids in pieces(tok, said, before) for i in ids}
    keep |= {i for ids in pieces(tok, [s for _, s, *_ in rows]) for i in ids}
    for n, (p, _) in enumerate(vocab[:-1]):          # they stand in the order of their use
        if len(keep) >= many:
            break
        if fits(p) and "\n" not in p:
            keep.add(n)
    return sorted(keep)


def bytes_of(w):
    by = w.abs().amax(1).clamp(min=1e-9) / 127
    return (w / by[:, None]).round().clamp(-127, 127).to(torch.int8), by


def pack(net, classes, layers, keep, path, folder=BASE):
    vocab = json.loads((folder / "tokenizer.json").read_text(encoding="utf-8"))["model"]["vocab"]
    vocab = [vocab[n] for n in keep]
    head, data = {"wide": net["words.weight"].shape[1], "heads": 12, "inner": net["layers.0.up.weight"].shape[0], "layers": layers, "classes": classes, "tables": {}}, bytearray()

    def put(b):
        while len(data) % 4:
            data.append(0)
        data.extend(b)
        return len(data) - len(b)
    words = "\n".join(p for p, _ in vocab).encode()
    head["words"] = [put(words), len(words)]
    head["score"] = put(torch.tensor([s for _, s in vocab], dtype=torch.float32).numpy().tobytes())
    head["strange"] = min(s for _, s in vocab) - 10
    for name, w in net.items():
        w = w.float()
        if name == "places.weight":
            w = w[:64]
        if w.dim() == 2:
            q, by = bytes_of(w)
            head["tables"][name] = [*w.shape, put(q.numpy().tobytes()), put(by.numpy().tobytes())]
        else:
            head["tables"][name] = [w.shape[0], 1, put(w.numpy().tobytes()), -1]
    text = json.dumps(head, ensure_ascii=False).encode()
    text += b" " * (-len(text) % 4)
    path.write_bytes(b"AOM1" + struct.pack("<I", len(text)) + text + data)
    return path.stat().st_size


if __name__ == "__main__":
    kept = torch.load(WORK / f"{sys.argv[1]}.pt", map_location="cpu")
    size = pack(kept["net"], kept["classes"], kept["layers"], kept["keep"], TOP / "ui" / "mind.bin")
    print(f"{len(kept['keep'])} pieces, {size / 1e6:.1f} MB")
