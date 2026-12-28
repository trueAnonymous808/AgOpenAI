# Writing the measuring questions

A helper on the screen of a tractor answers farmers' questions. Each thing it can explain is one entry in `topics.json` (id, subject, the English answer). You write what a farmer
would really say when they need that answer. Your questions are the exam of the program: it must never have seen them, so they have to be your own.

**Do not open** anything under `knowledge/`, `trial/*.json`, `docs/` or `service/`: the program was taught with those. Read only this file and `topics.json`. No internet.

For each of your languages write one file `test/<lang>.json` (UTF-8, valid JSON, beside this file), with three parts:

1. `"asked"`: `{id: {"say": "...", "also": []}}` for **all 126 ids**. One thing a farmer says, in that language, when they want this answer.
   - Spoken or typed in a hurry, everyday words, as a native farmer of that country says it. 3 to 16 words. A question, a complaint, an order or a few words: mix them.
   - Say what the person **wants or suffers from**, not the button's name from the answer (they do not know it). Do not translate from English word by word, and do not write the same
     sentence in all languages: think of a different person each time.
   - About one in six with a small typing mistake, a missing accent, dialect or slang.
   - It has to be clear enough that a good human helper who knows all 126 entries would choose this entry. If such a helper could rightly choose another one as well, put that id into
     `"also"` (seldom more than one in ten, and never more than two ids).
2. `"unknown"`: a list of 14 sentences for which **none** of the 126 entries is the answer: 6 about farming or tractors (weather, prices, seed, engine oil, tyres, law, ...), 4 about this kind of
   program or a computer but about something no entry explains, 4 about anything else (small talk, football, cooking). They should sound as natural as the others.
3. `"follow"`: a list of 12 `{"after": id, "say": "...", "want": ...}`: the farmer has just read the answer of `after` and says something short that can only be understood with it.
   - 6 of them lead to **another entry**: `want` is its id. ("And how do I delete it?" after the entry about making a line: `delete-line`.) The sentence alone, without knowing `after`,
     should not be enough, or be ambiguous. Use pairs that make sense; different ones in each language.
   - 3 of them say that it **did not help** or ask what else could be the reason: `want` is `"more"`.
   - 3 of them ask to **say it again**, slower, or where exactly that was: `want` is `"same"`.

Check at the end with a small script that each file parses, has all 126 ids, 14 and 12 items, and that every id in `also`, `after` and `want` exists. Answer with one line for each language
and tell where you were unsure of the language.
