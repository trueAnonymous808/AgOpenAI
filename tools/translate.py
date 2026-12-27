"""One language as one text file, to translate and to put back.

    python tools/translate.py out en en.txt      writes the texts of a language
    python tools/translate.py in de de.txt       checks de.txt and writes knowledge/*/de.json when it is whole
    python tools/translate.py add de new.txt     the same with only the new texts; the others stay as they are
    python tools/translate.py show de            every answer as the driver sees it, with the names from the programs

In the file: a line "# id", then for an entry a line of ways to ask with " | " between them, then the answer. For the reasons
(why:...) and the texts of the panel (panel:...) only the text. AgOpenOS and AgOpenWeb must be beside this folder."""
import json
import pathlib
import sys

TOP = pathlib.Path(__file__).resolve().parent.parent
sys.path[:0] = [str(TOP / "service")]
from aoa import texts  # noqa: E402

KNOW = TOP / "knowledge"
NAMES = (str(TOP.parent / "AgOpenOS/rootfs/usr/share/aow/ui"), str(TOP.parent / "AgOpenWeb/Shared/AgOpenWeb.RemoteServer/wwwroot/i18n"))
LONGEST = {"why": 330, "panel": 110, "panel:consent": 200}


def plain(ask):
    return "".join(c for c in ask.casefold() if c.isalnum())


def out(lang, path):
    lines = [f"# {i}\n{' | '.join(e['ask'])}\n{e['answer']}\n" for i, e in texts.load(KNOW, lang).items()]
    for kind in ("why", "panel"):
        lines += [f"# {kind}:{k}\n{v}\n" for k, v in texts.read(KNOW / kind / f"{lang}.json").items()]
    pathlib.Path(path).write_text("\n".join(lines), encoding="utf-8", newline="\n")


def put(lang, path, more=False):
    english = texts.load(KNOW, "en")
    want = {i: None for i in english} | {f"{kind}:{k}": v for kind in ("why", "panel") for k, v in texts.read(KNOW / kind / "en.json").items()}
    own, app = texts.os_names(NAMES[0], lang), texts.app_names(NAMES[1], lang)
    trial = {plain(q) for q in texts.read(TOP / "trial/questions.json").get(lang, {}).values()}
    know, rest, wrong, owner = {}, {"why": {}, "panel": {}}, [], {}
    if more:
        know, rest = texts.load(KNOW, lang), {kind: texts.read(KNOW / kind / f"{lang}.json") for kind in rest}
        owner = {plain(a): i for i, e in know.items() for a in e["ask"]}
    for block in ("\n" + pathlib.Path(path).read_text(encoding="utf-8-sig")).split("\n# ")[1:]:
        i, *lines = [line.strip() for line in block.split("\n") if line.strip()]
        say = lambda what: wrong.append(f"{i}: {what}")
        if i not in want:
            say("no such id")
            continue
        entry = want.pop(i) is None
        if len(lines) != (2 if entry else 1):
            say(f"{len(lines)} lines instead of {2 if entry else 1}")
            continue
        text = lines[-1]
        kind, _, key = i.partition(":")
        source = text if lang == "en" else english[i]["answer"] if entry else texts.read(KNOW / kind / "en.json")[key]
        if set(texts.marks(text)) != set(texts.marks(source)):
            say(f"the names in braces are not those of the English text: {sorted(set(texts.marks(source)) ^ set(texts.marks(text)))}")
        elif (shown := texts.fill(text, own, app)) is None or "{" in shown or "}" in shown:
            say("a brace is wrong, or a name is not in the programs")
        if len(texts.MARK.sub("x" * 12, text)) >= (330 if entry else LONGEST.get(i, LONGEST[kind])):
            say(f"too long, {len(texts.MARK.sub('x' * 12, text))} letters with 12 for each name")
        if not entry:
            rest[kind][key] = text
            continue
        asks = [a.strip() for a in lines[0].split("|")]
        if len(asks) != 9:
            say(f"{len(asks)} ways to ask instead of 9")
        for a in asks:
            if not 2 < len(a) < 90 or "{" in a:
                say(f"this way to ask is too short, too long or has a brace: {a}")
            if owner.setdefault(plain(a), i) != i:
                say(f"asked the same way as {owner[plain(a)]}: {a}")
        # The first one is the title. What the trial asks with is left out, or the trial would prove nothing.
        kept = {}
        for a in asks:
            if plain(a) not in trial:
                kept.setdefault(plain(a), a)
        know[i] = {"ask": list(kept.values()), "answer": text}
    rest = {kind: {key: rest[kind][key] for key in texts.read(KNOW / kind / "en.json") if key in rest[kind]} for kind in rest}
    wrong += [f"{i}: is missing" for i in want if i not in know and i.partition(":")[2] not in rest.get(i.partition(":")[0], {})]
    if wrong:
        sys.exit("\n".join(wrong) + f"\n{len(wrong)} to put right, nothing written")
    for folder, data in (("lang", {i: know[i] for i in english}), *rest.items()):
        (KNOW / folder / f"{lang}.json").write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")
    print(f"{lang}: {len(know)} entries, {len(rest['why'])} reasons, {len(rest['panel'])} texts of the panel written")


def show(lang):
    own, app = texts.os_names(NAMES[0], lang), texts.app_names(NAMES[1], lang)
    for i, e in texts.load(KNOW, lang).items():
        print(f"{i}: {e['ask'][0]}\n    {texts.fill(e['answer'], own, app)}")
    for code, text in texts.read(KNOW / "why" / f"{lang}.json").items():
        print(f"why:{code}\n    {texts.fill(text, own, app)}")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    {"out": out, "in": put, "add": lambda lang, path: put(lang, path, True), "show": show}[sys.argv[1]](*sys.argv[2:])
