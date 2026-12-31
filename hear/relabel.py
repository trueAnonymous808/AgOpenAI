"""Lengths in the lessons in words, as they are said: a word heard badly is asked back, a wrong digit is done. relabel.py -> yodas/*-own*.good.json"""
import os, pathlib
os.chdir(pathlib.Path(__file__).resolve().parents[1] / "trial/work/hear")
import json, pathlib, re, sys; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "service")); from aoa import deeds
V = [1, 2, 3, 4, 5, 6, 7, 8, 10, 12, 15, 20, 25, 30, 40, 50]
W = {"hu": "egy kettő három négy öt hat hét nyolc tíz tizenkettő tizenöt húsz huszonöt harminc negyven ötven", "de": "ein zwei drei vier fünf sechs sieben acht zehn zwölf fünfzehn zwanzig fünfundzwanzig dreißig vierzig fünfzig",
     "en": "one two three four five six seven eight ten twelve fifteen twenty twenty_five thirty forty fifty", "pl": "jeden dwa trzy cztery pięć sześć siedem osiem dziesięć dwanaście piętnaście dwadzieścia dwadzieścia_pięć trzydzieści czterdzieści pięćdziesiąt",
     "uk": "один два три чотири п'ять шість сім вісім десять дванадцять п'ятнадцять двадцять двадцять_п'ять тридцять сорок п'ятдесят"}
for l, w in W.items():
    w = dict(zip(V, [x.replace("_", " ") for x in w.split()])); assert len(w) == 16; know = json.load(open(f"../../../knowledge/deeds/{l}.json", encoding="utf8")); D = deeds.Deeds(know, l); units = "|".join(sorted(map(re.escape, know["cm"]), key=len, reverse=True)); n = m = lost = 0; ex = []
    way = next(x for s in know["deeds"]["line-left"]["say"] for x in deeds.ways(s) if "{n}" in x); bad = [v for v in V if (D.heard(way.replace("{n}", f"{w[v]} {know['cm'][1]}")) or {}).get("cm") != v]
    for f in sorted(pathlib.Path("yodas").glob(f"{l}-own*.json")):
        if "good" in f.name or "own9" in f.name: continue
        g = f.with_suffix(".good.json"); d = json.load(open(g if l == "hu" and f.stem[-1] in "1234" and len(f.stem) == 7 and g.exists() else f, encoding="utf8")); out = []
        for q in d:
            t = re.sub(rf"\b(\d+) ({units})(?!\w)", lambda x: f"{w[int(x[1])]} {x[2]}" if int(x[1]) in w else x[0], q[2]); m += 1; n += t != q[2]
            if l == "hu" and re.search(rf"\b(kettő|tizenkettő) |\bcm (t|re|rel)\b", t): lost += 1; continue                                  # people say "két"; what the voice said is not sure
            if t != q[2] and len(ex) < 4: ex.append(t)
            out.append([q[0], q[1], t])
        json.dump(out, open(g, "w", encoding="utf8"), ensure_ascii=False)
    print(l, m, "pieces,", n, "lengths in words,", lost, "left out; not understood as words:", bad, ex)
