"""The network that understands what is asked: a small reader of 33 languages (12 layers and fewer), and what our own teaching puts on top of it.

It begins as multilingual-e5-small (Microsoft, MIT licence), which knows languages but nothing of tractors. Written out here in full, so that ui/mind.js can count the same."""
import json
import math
import pathlib

import torch
from safetensors.torch import load_file
from tokenizers import Tokenizer
from torch import nn

TOP = pathlib.Path(__file__).resolve().parent.parent
WORK = TOP / "trial" / "work" / "mean"
BASE = WORK / "small"
MOST = 64           # pieces of words of a question, with what stood before it
START, PAD, END = 0, 1, 2


class Layer(nn.Module):
    def __init__(self, wide, heads, inner):
        super().__init__()
        self.heads = heads
        self.q, self.k, self.v, self.o = (nn.Linear(wide, wide) for _ in range(4))
        self.n1, self.n2 = nn.LayerNorm(wide, eps=1e-12), nn.LayerNorm(wide, eps=1e-12)
        self.up, self.down = nn.Linear(wide, inner), nn.Linear(inner, wide)

    def forward(self, x, mask, drop):
        b, n, w = x.shape
        cut = lambda t: t.view(b, n, self.heads, w // self.heads).transpose(1, 2)
        y = nn.functional.scaled_dot_product_attention(cut(self.q(x)), cut(self.k(x)), cut(self.v(x)), attn_mask=mask)
        x = self.n1(x + nn.functional.dropout(self.o(y.transpose(1, 2).reshape(b, n, w)), drop, self.training))
        return self.n2(x + nn.functional.dropout(self.down(nn.functional.gelu(self.up(x))), drop, self.training))


class Mind(nn.Module):
    """classes: what a sentence can mean. The mean of all pieces is what the last step looks at."""
    def __init__(self, classes, words, wide=384, heads=12, inner=1536, layers=12, places=512, drop=0.1):
        super().__init__()
        self.words, self.places = nn.Embedding(words, wide), nn.Embedding(places, wide)
        self.first = nn.LayerNorm(wide, eps=1e-12)
        self.layers = nn.ModuleList(Layer(wide, heads, inner) for _ in range(layers))
        self.last, self.drop = nn.Linear(wide, classes), drop

    def read(self, ids):
        there = ids != PAD
        x = self.first(self.words(ids) + self.places(torch.arange(ids.shape[1], device=ids.device))[None])
        x = nn.functional.dropout(x, self.drop, self.training)
        mask = there[:, None, None, :]
        for layer in self.layers:
            x = layer(x, mask, self.drop)
        there = there[:, :, None].to(x.dtype)
        return (x * there).sum(1) / there.sum(1)

    def forward(self, ids):
        return self.last(nn.functional.dropout(self.read(ids), self.drop, self.training))


def begin(classes, layers=12, keep=None, folder=BASE):
    """The network with what the base model knows. Fewer layers: evenly chosen ones of it. keep: the numbers of the pieces of words that stay."""
    size = json.loads((folder / "config.json").read_text(encoding="utf-8"))
    from_ = load_file(folder / "model.safetensors")
    from_ = {k.removeprefix("bert.").removeprefix("roberta."): v for k, v in from_.items()}
    skip = 2 if size["model_type"] == "xlm-roberta" else 0          # that family counts its places from 2
    if keep:
        from_["embeddings.word_embeddings.weight"] = from_["embeddings.word_embeddings.weight"][keep]
    m = Mind(classes, len(keep) if keep else size["vocab_size"], size["hidden_size"], size["num_attention_heads"], size["intermediate_size"], layers, size["max_position_embeddings"] - skip)
    put = lambda to, name: (to.weight.data.copy_(from_[name + ".weight"]), to.bias.data.copy_(from_[name + ".bias"]))
    m.words.weight.data.copy_(from_["embeddings.word_embeddings.weight"])
    # Every sentence is of kind 0 to the base model: that is the same everywhere, so it goes into the places.
    m.places.weight.data.copy_(from_["embeddings.position_embeddings.weight"][skip:] + from_["embeddings.token_type_embeddings.weight"][0])
    put(m.first, "embeddings.LayerNorm")
    all_ = size["num_hidden_layers"]
    for n, layer in enumerate(m.layers):
        at = f"encoder.layer.{round(n * (all_ - 1) / max(layers - 1, 1)) if layers < all_ else n}."
        for to, name in ((layer.q, "attention.self.query"), (layer.k, "attention.self.key"), (layer.v, "attention.self.value"), (layer.o, "attention.output.dense"),
                         (layer.n1, "attention.output.LayerNorm"), (layer.up, "intermediate.dense"), (layer.down, "output.dense"), (layer.n2, "output.LayerNorm")):
            put(to, at + name)
    nn.init.normal_(m.last.weight, std=1 / math.sqrt(size["hidden_size"]))
    nn.init.zeros_(m.last.bias)
    for part in m.modules():
        if isinstance(part, nn.LayerNorm):
            part.eps = size["layer_norm_eps"]
    return m


def reader(keep=None, folder=BASE):
    """Cuts a text into its pieces. keep: only these pieces are known, and they get new numbers."""
    text = (folder / "tokenizer.json").read_text(encoding="utf-8")
    if keep:
        whole = json.loads(text)
        vocab = whole["model"]["vocab"]
        whole["model"]["vocab"] = [vocab[n] for n in keep]
        whole["added_tokens"] = [a for a in whole["added_tokens"] if a["id"] < 4]
        text = json.dumps(whole)
    tok = Tokenizer.from_str(text)
    return tok.compile() if hasattr(tok, "compile") else tok             # quicker from version 1.0 of tokenizers on; it cuts the same


def pieces(tok, texts, before=None):
    """The numbers of the pieces: <s> what stood before </s> what is said </s>."""
    cut = lambda all_: [e.ids for e in tok.encode_batch(all_, add_special_tokens=False)]
    said, stood = cut(texts), cut(before) if before else [[]] * len(texts)
    return [[START] + (b[:24] + [END] if b else []) + s[:MOST - 27] + [END] for s, b in zip(said, stood)]


def block(rows, device):
    long = max(map(len, rows))
    return torch.tensor([r + [PAD] * (long - len(r)) for r in rows], device=device)
