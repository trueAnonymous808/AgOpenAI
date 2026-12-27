"""The helper's name. A small listener in the page only guesses that "Hey Agronika" was said; the machine's recogniser then writes the whole sentence down,
and here it is looked at whether the name stands at its beginning, and what was asked behind it.

It is a word of no language, so it is written in many ways: "Agronica", "Hey Gronika", "Hej, Adronika", "Héjakronika", "Гей, Ароніка"."""
import unicodedata

NAME = "agronika"
MOST = 2        # how far from the name the best place may be; see docs/PLAN-NAME.md for what was measured
BEGIN = 22      # letters: the name is over by then
CYRILLIC = dict(zip("абвгґдеєжзиіїйклмнопрстуфхцчшщыэюя", ["a", "b", "v", "g", "g", "d", "e", "e", "z", "z", "i", "i", "i", "j", "k", "l", "m", "n", "o", "p", "r", "s", "t", "u", "f", "h", "c", "c", "s", "s", "i", "e", "u", "a"], strict=True))
ALIKE = {frozenset(p): 0.5 for p in ("kg", "kt", "kh", "gd", "gh", "rl", "nm", "ao", "ou", "ie", "ae", "bv", "td", "bg", "gv")}


def letters(text):
    """[(plain letter, where it stands in the text)]"""
    out = []
    for at, c in enumerate(text):
        for plain in unicodedata.normalize("NFD", c.lower()):
            plain = CYRILLIC.get(plain, plain)
            if "a" <= plain <= "z":
                out.append(({"c": "k", "q": "k", "y": "i"}.get(plain, plain), at))
    return out


def place(text):
    """(how far the best place is from the name, where the text goes on behind it)"""
    said = letters(text)[:BEGIN]
    row, best = [float(i) for i in range(len(NAME) + 1)], (float(len(NAME)), 0)
    for c, at in said:
        new = [0.0]
        for i, n in enumerate(NAME):
            new.append(min(row[i] + (0 if c == n else ALIKE.get(frozenset((c, n)), 1)), row[i + 1] + 1, new[i] + 1))
        row = new
        if row[-1] <= best[0]:
            best = (row[-1], at + 1)
    return best


def called(text):
    """What was said behind the name, "" when it was the name alone, None when it was not said."""
    far, behind = place(text)
    return text[behind:].lstrip(" ,.!?:;-–—…") if far <= MOST else None
