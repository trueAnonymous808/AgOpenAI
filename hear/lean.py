"""The same loss as the library's, row by row in time and with the big table worked out a few frames at a time, so that it fits on the card."""
import torch
import torch.nn.functional as F
from torch.utils.checkpoint import checkpoint
LOW = -1e4
def some(joint, enc, dec, y, blank):
    z = joint(encoder_hidden_states=enc[:, :, None, :], decoder_hidden_states=dec[:, None, :, :]).float(); v = blank + 1
    w = z[..., :v].log_softmax(-1); return w[..., blank], w[:, :, :-1].gather(3, y[:, None, :, None].expand(-1, w.shape[1], -1, 1)).squeeze(3), z[..., v:].log_softmax(-1)
def table(joint, enc, dec, y, blank, step=8):
    all_ = [checkpoint(some, joint, enc[:, i:i + step], dec, y, blank, use_reentrant=False) for i in range(0, enc.shape[1], step)]
    return [torch.cat(p, 1) for p in zip(*all_)]
def loss(b, l, d, frames, letters):
    """b: (N,T,U+1) of the empty piece, l: (N,T,U) of the wanted one, d: (N,T,U+1,5) of the lengths"""
    N, T, U = b.shape; stay = (b[..., None] + d).unbind(1); go = (l[..., None] + d[:, :, :-1]).unbind(1); out, on = [], []
    for t in range(T):
        if t == 0: base = torch.cat([b.new_zeros(N, 1), b.new_full((N, U - 1), LOW)], 1)
        else: base = torch.logsumexp(torch.stack([x for k in range(1, min(4, t) + 1) for x in (out[t - k][k], on[t - k][k])]), 0)
        c = F.pad(go[t][..., 0].cumsum(1), (1, 0)); a = c + torch.logcumsumexp(base - c, 1); out.append((a[..., None] + stay[t]).unbind(-1)); on.append(F.pad(a[:, :-1, None] + go[t], (0, 0, 1, 0), value=LOW).unbind(-1))
    out = torch.stack([torch.stack(r, -1) for r in out], 1); i = torch.arange(N, device=b.device)
    return -torch.logsumexp(torch.stack([torch.where(frames >= k, out[i, (frames - k).clamp(min=0), letters, k], LOW) for k in range(1, 5)]), 0)
if __name__ == "__main__":
    import importlib.util, sys, types, time, pathlib
    src = pathlib.Path("../venv/Lib/site-packages/transformers/loss/loss_tdt.py").read_text(encoding="utf8").replace("from ..utils import logging", "import logging").replace("logging.get_logger", "logging.getLogger"); m = types.ModuleType("x"); exec(src, m.__dict__)
    g = "cuda"; torch.manual_seed(0)
    for N, T, U, V in ((3, 9, 5, 20), (2, 3, 6, 20), (4, 40, 25, 30)):
        z = torch.randn(N, T, U + 1, V + 1, device=g, requires_grad=True); q = torch.randn(N, T, U + 1, 5, device=g, requires_grad=True); y = torch.randint(0, V, (N, U), device=g); f = torch.randint(max(2, T - 3), T + 1, (N,), device=g); u = torch.randint(1, U + 1, (N,), device=g)
        s = time.time(); a = m.tdt_loss(z, q, y, f, u, V, [0, 1, 2, 3, 4], reduction="none"); ga = torch.autograd.grad(a.sum(), (z, q)); s1 = time.time()
        w = z.log_softmax(-1); b = loss(w[..., V], w[:, :, :-1].gather(3, y[:, None, :, None].expand(-1, T, -1, 1)).squeeze(3), q.log_softmax(-1), f, u); gb = torch.autograd.grad(b.sum(), (z, q)); print([round(x, 3) for x in a.tolist()], [round(x, 3) for x in b.tolist()], "slopes apart", max((x - y).abs().max().item() for x, y in zip(ga, gb)), f"{s1 - s:.2f} s, {time.time() - s1:.2f} s", flush=True)
