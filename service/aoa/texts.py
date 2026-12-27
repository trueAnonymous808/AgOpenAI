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
