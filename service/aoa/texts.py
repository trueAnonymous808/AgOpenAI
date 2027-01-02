"""The ready entries and the names that stand on the screen."""
import json
import os
import re

MARK = re.compile(r"\{(os|app):([^{}]+)\}")


def read(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def load(folder, lang):
    """{id: {"ask": [...], "answer": "..."}} of one language; {} when there is none."""
    try:
        return read(os.path.join(folder, "lang", lang + ".json"))
    except FileNotFoundError:
        return {}


def marks(answer):
    return MARK.findall(answer)


def fill(answer, os_texts, app_texts):
    """Puts the names in as the installed programs show them. None when one of them does not exist (any more):
    an answer that sends the driver to a button that is not there is worse than none."""
    names = {"os": os_texts, "app": app_texts}
    if any(not names[where].get(key) for where, key in marks(answer)):
        return None
    return MARK.sub(lambda m: names[m[1]][m[2]].rstrip("…:"), answer)


def parts(answer, os_texts, app_texts):
    """The same as fill, in pieces: [[text, of which name on the screen it is, or False], ...], so that the page can make the names stand out and find their buttons."""
    names, out, end = {"os": os_texts, "app": app_texts}, [], 0
    for m in MARK.finditer(answer):
        name = names[m[1]].get(m[2])
        if not name:
            return None
        out += [[answer[end:m.start()], False], [name.rstrip("…:"), f"{m[1]}:{m[2]}"]]
        end = m.end()
    return [p for p in out + [[answer[end:], False]] if p[0]]


# One text of AgOpenOS's i18n.js: 'key': 'text' or "text".
JS_TEXT = re.compile(r"""'([a-z0-9-]+)':\s*(?:'((?:[^'\\]|\\.)*)'|"((?:[^"\\]|\\.)*)")""")


def os_names(ui, lang):
    """The texts of AgOpenOS's own pages. English stands in i18n.js, the others in lang-<code>.json; what is missing there shows in English."""
    with open(os.path.join(ui, "i18n.js"), encoding="utf-8") as f:
        english = f.read().split("\nen: {", 1)[1]
    out = {m[1]: re.sub(r"\\(.)", r"\1", m[2] if m[2] is not None else m[3]) for m in JS_TEXT.finditer(english)}
    if lang != "en":
        try:
            out |= read(os.path.join(ui, f"lang-{lang.lower()}.json"))
        except FileNotFoundError:
            pass
    return out


def app_names(i18n, lang):
    """The texts of the guidance program: the English text is the key, and shows where the language has none.
    What "pt-BR" has no words for is shown in "pt", as the program does."""
    english = {k: k for k in read(os.path.join(i18n, "en.json"))}
    if lang == "en":
        return english | read(os.path.join(i18n, "en.json"))
    for code in dict.fromkeys((lang.split("-")[0], lang)):
        try:
            english |= {k: v for k, v in read(os.path.join(i18n, code + ".json")).items() if v}
        except FileNotFoundError:
            pass
    return english
