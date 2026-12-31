"""Hungarian orders as people say them: with their articles, which the lists leave out."""
N = set("""szimulátort szimulátor szimulációt szimuláció szimulátorból szimulációból traktort kormányzást kormányt kormánykereket robotkormányt robotkormányzást robotpilótát önvezetést automata automatikus önálló szakaszokat szakaszolást szakaszvezérlést szakaszt fordulást fordulót összes vonalat nyomot nyomvonalat vonalra
nyomvonalra következő előző szomszéd kontúrt kontúrkövetést kontúrvezetést kontúr fordulósávot forgósávot forgót táblavéget helyet pontot éjszakai esti sötét nappali világos traktor traktorhoz tábla sor""".split())
V = set("""kapcsold kapcsolja tedd rakd vedd indítsd kezdd aktiváld állítsd hagyd engedd add nyisd zárd told toljad vidd húzd hozd igazítsd válaszd kérem kövesd kövessük jelöld jegyezd átveszem visszaveszem váltsd állj ugorj menj fordulj válts zárd fejezd lépj indulj álljon menjen induljon""".split())
A = set("zászlót jelet jelölőt".split())
def natural(t, r):
    w, out = t.split(), []; low = [x.lower().strip(".,!") for x in w]; verb = V & set(low); one = {"csinálj", "tegyél", "rakj", "tűzz"} & set(low)
    for i, x in enumerate(low):
        before = low[i - 1] if i else ""
        if verb and x in N and before not in N | {"minden", "egy", "a", "az"} and not {"módra", "nézetre"} & set(low) and low != ["válts", x]: out.append("az" if x[0] in "aáeéiíoóöőuúüű" else "a")
        elif one and (x in A or x in ("fordulót", "fordulást")) and r.random() < 0.6: out.append("egy")
        out.append(w[i])
    return " ".join(out)
if __name__ == "__main__":
    import json, random, glob
    seen = {tuple(v[:2]) + (v[2],) for f in glob.glob("orders/hu-*[0-9].json") for v in json.load(open(f, encoding="utf8")).values()}; r = random.Random(1); s = sorted(x[2] for x in seen); r.shuffle(s); print(len(s), " | ".join(natural(t, r) for t in s[:60]))
