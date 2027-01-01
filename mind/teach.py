"""Teaches the network what farmers mean.   python mind/teach.py [rounds] [layers] [name] [teacher or -] [small or base]     writes trial/work/mean/<name>.pt
teacher: the name of a bigger taught network, or several joined by +, whose judgement a smaller one learns as well: of the lessons, of as many mixed sentences, and what the first
of them makes of a sentence before it judges. layers may name a taught network to begin with, too: 8:teacher2.
After each round it is kept as <name>-on.pt; begun again in the same way it goes on from there."""
import collections
import queue
import sys
import threading
import time

import torch

from lessons import AT, CLASSES, IDS, Draw, Mix, lessons, older
from model import WORK, Mind, begin, block, pieces, reader
from pack import chosen

HERE = "cuda" if torch.cuda.is_available() else "cpu"


def numbers(m, tok, rows, size=256):
    """What the network says to each: the logarithms of the shares of all classes."""
    m.eval()
    out = []
    with torch.no_grad(), torch.autocast(HERE, torch.bfloat16):
        for n in range(0, len(rows), size):
            some = rows[n:n + size]
            out.append(torch.log_softmax(m(block(pieces(tok, [s for _, s, *_ in some], [b or "" for b, *_ in some]), HERE)).float(), 1).cpu())
    m.train()
    return torch.cat(out)


def first(p, rows):
    """How often the first entry is the right one, in all and by language."""
    best, by = p[:, :len(IDS)].argmax(1).tolist(), collections.defaultdict(list)
    for b, (_, _, c, lang) in zip(best, rows):
        by[lang].append(b == c)
    all_ = [x for v in by.values() for x in v]
    return 100 * sum(all_) / len(all_), sorted((round(100 * sum(v) / len(v)), lang) for lang, v in by.items())


def whole(p, rows):
    """How often the likeliest class of all is the right one, for each kind of lesson that was kept back."""
    by = collections.defaultdict(list)
    for b, (before, _, c, _) in zip(p.argmax(1).tolist(), rows):
        by["after another" if before else "unknown" if CLASSES[c] == "unknown" else "asked"].append(b == c)
    return ", ".join(f"{k} {100 * sum(v) / len(v):.0f}" for k, v in by.items())


def taught(name, keep=None):
    """A taught network and what cuts words into its pieces. keep: it is to work with these pieces instead of its own (networks that were taught at different times know
    different ones); a piece that it does not have is a strange one to it."""
    kept = torch.load(WORK / f"{name}.pt", map_location="cpu")
    net = kept["net"]
    if keep and keep != kept["keep"]:
        own = {piece: n for n, piece in enumerate(kept["keep"])}
        net["words.weight"], kept["keep"] = net["words.weight"][[own.get(piece, 3) for piece in keep]], keep
    m = Mind(len(kept["classes"]), *net["words.weight"].shape, inner=len(net["layers.0.up.weight"]), layers=kept["layers"], places=len(net["places.weight"]))
    m.load_state_dict({k: v.float() for k, v in kept["net"].items()})
    return m.to(HERE), reader(kept["keep"]), kept["keep"]


def full(e):
    return isinstance(e, RuntimeError) and "out of memory" in str(e)


def ahead(rows, size, tok, rounds, mix):
    """The batches of all rounds, made ready while the last one is learned: (pieces, classes), None after each round. The mixed ones stand behind the lessons."""
    ready = queue.Queue(12)

    def make():
        draw = Draw(rows)
        for _ in range(rounds):
            for before, said, class_ in draw.round(size):
                for b, s in ([mix.one() for _ in said] if mix else []):
                    before.append(b), said.append(s)
                ready.put((block(pieces(tok, said, before), "cpu").pin_memory(), torch.tensor(class_).pin_memory()))
            ready.put(None)
    threading.Thread(target=make, daemon=True).start()
    return ready


def main(rounds, layers, name, teacher=None, base="small", size=128, most=99, pieces_=64000, begun=None):
    torch.manual_seed(1)
    if HERE == "cuda":          # Windows lends the card the computer's own memory when it is full, and all gets many times slower: rather tidy up before that
        torch.cuda.set_per_process_memory_fraction(0.84)
    olds = []
    for t in teacher.split("+") if teacher else []:
        olds.append(taught(t, olds[0][2] if olds else None))
    keep = olds[0][2] if olds else chosen(pieces_)
    tok, m = reader(keep), begin(len(CLASSES), layers, keep, WORK / base).to(HERE)
    if begun:                       # evenly chosen layers of a network that was taught already
        from_ = taught(begun, keep)[0]
        m.words, m.places, m.first, m.last = from_.words, from_.places, from_.first, from_.last
        m.layers = torch.nn.ModuleList(from_.layers[round(n * (len(from_.layers) - 1) / (layers - 1))] for n in range(layers))
        m.drop = 0.05
    like = torch.nn.Linear(m.last.in_features, olds[0][0].last.in_features).to(HERE) if olds else None
    for old, *_ in olds:
        old.eval()
    rows, check, back = lessons(most=most), older(), lessons(kept=True)
    print(f"{len(rows)} lessons, {len(check)} to choose with, {sum(p.numel() for p in m.parameters()) / 1e6:.1f} million numbers, on {HERE}", flush=True)
    slow = [p for n, p in m.named_parameters() if n.startswith("last")] + ([*like.parameters()] if olds else [])
    best = torch.optim.AdamW([{"params": [p for n, p in m.named_parameters() if not n.startswith("last")], "lr": 7e-5 if base == "small" else 3e-5}, {"params": slow, "lr": 2e-3}], weight_decay=0.01)
    steps, start, n = rounds * (len(rows) // size), time.time(), 0
    pace = torch.optim.lr_scheduler.LambdaLR(best, lambda s: min((s + 1) / (0.08 * steps + 1), max(0.02, (steps - s) / (0.92 * steps))))
    on, done = WORK / f"{name}-on.pt", 0
    if on.exists():
        was = torch.load(on, map_location=HERE)
        m.load_state_dict(was["net"]), best.load_state_dict(was["best"]), pace.load_state_dict(was["pace"])
        if olds:
            like.load_state_dict(was["like"])
        done, n = was["done"], 50
        torch.manual_seed(1 + done)
        del was
        print(f"goes on after round {done}", flush=True)

    def learn(ids, class_):
        """What a batch teaches is put together with what is there; how wrong it was."""
        size = len(class_)
        with torch.autocast(HERE, torch.bfloat16):
            said = m.read(ids)
            out = m.last(torch.nn.functional.dropout(said, m.drop))
            if olds:
                with torch.no_grad():
                    saw = [old.read(ids) for old, *_ in olds]
                    knows = sum(torch.softmax(old.last(s).float(), 1) for (old, *_), s in zip(olds, saw)) / len(olds)
                alike = 1 - torch.nn.functional.cosine_similarity(like(said).float(), saw[0].float()).mean()
        wrong = torch.nn.functional.cross_entropy(out[:size].float(), class_, label_smoothing=0 if olds else 0.1)
        if olds:
            wrong = 0.1 * wrong + 0.9 * torch.nn.functional.cross_entropy(out.float(), knows) + 2 * alike
        wrong.backward()
        return wrong.detach()

    def halves(ids, class_):
        """The same in two goes, for a batch that the card has no room for."""
        h, size = len(class_) // 2, len(class_)
        parts = [(torch.cat([ids[s], ids[size:][s]]), class_[s]) for s in (slice(0, h), slice(h, None))]
        return sum(learn(*p) for p in parts) / 2

    ready = ahead(rows, size, tok, rounds - done, Mix(rows) if olds else None)
    for one in range(done, rounds):
        total = torch.zeros((), device=HERE)
        while (some := ready.get()) is not None:
            ids, class_ = (t.to(HERE, non_blocking=True) for t in some)
            best.zero_grad()
            try:
                wrong, small = learn(ids, class_), False
            except RuntimeError as e:
                if not full(e):
                    raise
                small = True
            if small:
                best.zero_grad()
                torch.cuda.empty_cache()
                wrong = halves(ids, class_)
                for p in [*m.parameters(), *(like.parameters() if olds else [])]:
                    if p.grad is not None:
                        p.grad /= 2
                print("a batch in two goes", flush=True)
            torch.nn.utils.clip_grad_norm_(m.parameters(), 1.0)
            best.step()
            pace.step()
            total += wrong
            n += 1
            if n == 50:
                print(f"{(time.time() - start) / 50 * steps / 60:.1f} minutes in all", flush=True)
        right, by = first(numbers(m, tok, check), check)
        print(f"round {one + 1}: {total.item() / (steps // rounds):.3f}, first right {right:.1f}, least {by[:6]}, kept back: {whole(numbers(m, tok, back), back)}, {time.time() - start:.0f} s, {torch.cuda.max_memory_reserved() / 2**30 if HERE == 'cuda' else 0:.1f} GB", flush=True)
        torch.save({"net": m.state_dict(), "best": best.state_dict(), "pace": pace.state_dict(), "like": like.state_dict() if olds else None, "done": one + 1}, WORK / "half.pt")
        (WORK / "half.pt").replace(on)          # whole, or the one before
    torch.save({"net": {k: v.half() for k, v in m.state_dict().items()}, "layers": layers, "classes": CLASSES, "keep": keep}, WORK / f"{name}.pt")
    on.unlink()


if __name__ == "__main__":
    a = sys.argv[1:]
    many, _, begun = (a[1] if len(a) > 1 else "12").partition(":")
    main(int(a[0]) if a else 5, int(many), a[2] if len(a) > 2 else "mind", a[3] if len(a) > 3 and a[3] != "-" else None, *a[4:5], begun=begun or None)
