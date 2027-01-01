"""The helper's name. A small listener in the page only guesses that "Hey Agronika" was said; the machine's recogniser then writes the whole sentence down,
and here it is looked at whether the name stands at its beginning, and what was asked behind it.

It is a word of no language, so it is written in many ways: "Agronica", "Hey Gronika", "Hej, Adronika", "Héjakronika", "Гей, Ароніка"."""
import unicodedata

NAME = "agronika"
MOST = 2        # how far from the name the best place may be; see docs/PLAN-NAME.md for what was measured
# In the noise the recogniser makes "Hey a kamika" of the name, or "Fia", or nothing. So three things count together: how near to the name it is, how sure the listener was, and
# whether what follows is a question that the helper knows, which people who talk of something else hardly ever ask: listener/whole.py choose chose these with calls and with hours of talk.
# KNOWN was 4 with the recogniser as it was made. The taught one (hear/) writes the name down better, so less has to be guessed.
NEAR, STEEP, KNOWN = 1.5, 0.4, 2.5
MUCH = 4.0      # surer than this the listener may be, it does not count: what was written down has a word in it, too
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
    """(how far the best place is from the name, where the text goes on behind it)

    The last letter is easily swallowed, and then the first one of the order is as good for it: "Agronik, take over" was "ake over", and "Hey Agronic, I take over" switched the steering on. So the name ends where
    a word ends, and a word that only begins when the name is nearly over is no part of it."""
    said = letters(text)[:BEGIN]
    row, far = [float(i) for i in range(len(NAME) + 1)], {}
    for c, at in said:
        new = [0.0]
        for i, n in enumerate(NAME):
            new.append(min(row[i] + (0 if c == n else ALIKE.get(frozenset((c, n)), 1)), row[i + 1] + 1, new[i] + 1))
        row = new
        far[at] = row[-1]
    best = min(far.values(), default=float(len(NAME)))
    if best >= len(NAME):
        return float(len(NAME)), 0
    within = lambda at: 0 <= at < len(text) and (text[at].isalpha() or unicodedata.category(text[at])[0] == "M")
    places = [at for at, d in far.items() if d == best]
    whole = next((at for at in places if not within(at + 1)), None)
    if whole is not None:
        return best, whole + 1
    at = places[-1]
    first = last = at
    while within(first - 1):
        first -= 1
    while within(last + 1):
        last += 1
    before = max((i for i in far if i < first), default=None)
    if before is not None and far[before] <= MOST:
        return best, first
    return best, (last if last - at <= 2 else at) + 1             # "Agronikám"; but "Agronikakapcsold"


def called(text):
    """What was said behind the name, "" when it was the name alone, None when it was not said."""
    far, behind = place(text)
    return text[behind:].lstrip(" ,.!?:;-–—…") if far <= MOST else None


def needs(far, sure, near=NEAR, steep=STEEP, known=KNOWN):
    """How clearly what follows has to be a question that the helper knows: 0 not at all, 1 altogether, and beyond that nothing helps."""
    return max(0.0, (far - near - steep * max(-9.0, min(MUCH, sure))) / known)


def look(text, sure):
    """For a call that the listener in the page thinks it heard: (what was said behind the name, how clearly that has to be a question that the helper knows: 0 not at all).
    None instead of what was said: it was not called. sure: how much it sounded like the name to the listener."""
    rest, far = called(text), place(text)[0]
    need = needs(far, sure)
    if need >= 1 or not letters(text):
        return None, 1.0
    if rest is None:            # hardly to be found: nothing is cut off, unless there is room for nothing but the name
        rest = "" if need == 0 and len(letters(text)) <= len(NAME) + 4 else text
    return rest, round(need, 3)
