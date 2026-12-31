"""Writes knowledge/tie/<language>.bin: what a language does not write, one byte for each piece of a word that the recogniser knows.

    python hear/tie.py <folder with tokenizer.json and <code>_sentences.tsv.bz2>

tokenizer.json is that of nvidia/parakeet-tdt-0.6b-v3 at Hugging Face, the sentences are those of https://downloads.tatoeba.org/exports/per_language/
(CC BY 2.0). A byte is held back from how readily the piece is written, in steps of 1/25: 250 for what never stands in 60,000 sentences of the language,
less for what is seldom there but common in another one, 0 for the rest, for digits, signs and marks; and never more than 25 for
what stands in the helper's own questions: "RTK" and "CAN" are in no other sentence. It needs numpy and tokenizers."""
import bz2
import itertools
import json
import pathlib
import random
import re
import sys

import numpy as np
from tokenizers import Tokenizer

TOP = pathlib.Path(__file__).parent.parent
CODES = {"hu": "hun", "de": "deu", "en": "eng", "pl": "pol", "uk": "ukr"}
SENTENCES, NEVER, SELDOM, OURS = 60000, 10, 0.5, 1
PIECES, MORE = 8192, 6          # after the pieces: the empty one, and the five lengths


def counted(folder, know):
    out = []
    for code in CODES.values():
        with bz2.open(folder / f"{code}_sentences.tsv.bz2", "rt", encoding="utf-8") as f:
            all_ = [line.split("\t")[2].strip() for line in itertools.islice(f, SENTENCES * 4 // 3)]
        random.Random(1).shuffle(all_)
        n = np.zeros(PIECES)
        for k in range(0, SENTENCES, 5000):         # little by little: all at once took minutes and gigabytes
            some = know.encode_batch(all_[k:min(k + 5000, SENTENCES)], add_special_tokens=False)
            n += np.bincount(list(itertools.chain.from_iterable(one.ids for one in some)), minlength=PIECES)
        out.append(n / n.sum() * 1e6)
    return np.array(out)


def ours(lang, know):
    asked = itertools.chain.from_iterable(q["ask"] for q in json.loads((TOP / f"knowledge/lang/{lang}.json").read_bytes()).values())
    names = json.loads((TOP / "knowledge/spoken.json").read_bytes())[lang]
    return sorted({i for text in (*asked, *names) for i in know.encode(re.sub(r"\{.*?\}", "", text), add_special_tokens=False).ids if i < PIECES})


def held(often, mine, words, own, seldom=SELDOM):
    back = np.clip(-seldom * np.log((often[mine] + 0.3) / (np.maximum(often.max(0), 1) + 0.3)), 0, NEVER)
    back[often[mine] == 0] = NEVER
    back[own] = np.minimum(back[own], OURS)
    back[[w.startswith("<") or not any(c.isalpha() for c in w) for w in words]] = 0
    return np.round(back * 25).astype("u1").tobytes() + bytes(MORE)


if __name__ == "__main__":
    folder = pathlib.Path(sys.argv[1])
    know = Tokenizer.from_file(str(folder / "tokenizer.json"))
    words, often = [know.id_to_token(i) for i in range(PIECES)], counted(folder, know)
    (TOP / "knowledge/tie").mkdir(exist_ok=True)
    for i, lang in enumerate(CODES):
        data = held(often, i, words, ours(lang, know))
        (TOP / "knowledge/tie" / f"{lang}.bin").write_bytes(data)
        print(lang, "held back entirely", data.count(250), "a little", sum(0 < b < 250 for b in data))
