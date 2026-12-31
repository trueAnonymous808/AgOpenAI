"""Keeps those pieces of the videos whose text belongs to their sound, by the loss of the recogniser as it was: yodas/<name>.good.json"""
import os, pathlib
os.chdir(pathlib.Path(__file__).resolve().parents[1] / "trial/work/hear")
import sys, json, pathlib, time, numpy as np, torch
names = sys.argv[1:]; sys.argv = ["teach.py", "0", "t-try"]
import teach, lean
from transformers import AutoProcessor, ParakeetForTDT
torch.cuda.set_per_process_memory_fraction(0.5); G = "cuda"; p = AutoProcessor.from_pretrained("big"); m = ParakeetForTDT.from_pretrained("big", dtype=torch.bfloat16, device_map=G).eval(); blank = m.config.blank_token_id; t0 = time.time()
for name in names:
    rows = [r for r in json.load(open(f"yodas/{name}.json", encoding="utf8")) if 0.8 * 16000 <= r[1] <= 12 * 16000 and len(r[2]) <= 30 * r[1] / 16000 + 10]; order = sorted(range(len(rows)), key=lambda i: rows[i][1]); at = 0; loss = np.full(len(rows), 99.0)
    while at < len(order):
        k = max(1, int(16000 * 40 / rows[order[min(at + 40, len(order) - 1)]][1])); some = order[at:at + min(k, 32)]; at += len(some); q = [rows[i] for i in some]
        t = [p.tokenizer(r[2], add_special_tokens=False).input_ids for r in q]; u = max(map(len, t)); y = torch.zeros((len(t), u), dtype=torch.long); into = torch.full((len(t), u + 1), blank)
        for i, s in enumerate(t): y[i, :len(s)] = into[i, 1:len(s) + 1] = torch.tensor(s)
        f = p.feature_extractor([np.array(teach.sound(name, r[0], r[1])) for r in q], sampling_rate=16000, return_tensors="pt", padding=True).to(G)
        with torch.no_grad():
            e = m.get_audio_features(input_features=f.input_features.to(torch.bfloat16), attention_mask=f.attention_mask); have = [x.cpu() for x in lean.table(m.joint, e.pooler_output, m.decoder(into.to(G)), y.to(G), blank, 3)]; n = torch.tensor([len(s) for s in t]); loss[some] = (lean.loss(*have, e.attention_mask.sum(-1).cpu(), n) / n).numpy()
        if at % 2000 < len(some): torch.cuda.empty_cache(); print(name, at, f"{time.time() - t0:.0f} s", flush=True)
    good = [r for r, l in zip(rows, loss) if l < float(os.environ.get("LIMIT", 1.8))]; json.dump(good, open(f"yodas/{name}.good.json", "w", encoding="utf8"), ensure_ascii=False)
    print(name, "of", len(rows), "kept", len(good), "hours", round(sum(r[1] for r in good) / 16000 / 3600, 1), "quarters of the loss", np.round(np.quantile(loss, [.1, .25, .5, .75, .9]), 2), flush=True)
