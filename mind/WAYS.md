# Writing sentences to learn from

Agronika, the helper on the screen of a tractor, learns from examples what a farmer means. Every thing it can explain is one entry; `knowledge/lang/<lang>.json` has for each of the 126
ids nine ways to ask (`"ask"`) and the answer, `knowledge/lang/en.json` the same in English. You write **more ways to ask**, in one language, as a native farmer of that country speaks.

**Do not open** `trial/`, `tests/` or `mind/exam/`: the exam is there, and whoever writes the lessons must not know it.

Write `mind/ways/<lang>.json` (UTF-8, valid JSON) with three parts:

1. `"asked"`: `{id: [12 sentences]}` for **all 126 ids**. First read the nine ways and the answer, so that you know what the entry is about and what is there already. Then twelve that are
   really different from those and from each other. For each entry think of twelve situations and people:
   - two from someone who only describes **what he sees or what annoys him**, without naming the thing he needs,
   - two long and rambling, as one talks (12 to 20 words), one with something beside the point in it ("my son set this up last week and now..."),
   - two very short (1 to 4 words), as typed into a search box,
   - one from an old farmer who does not know the technical word and describes it, one from a young contractor who uses jargon and foreign words,
   - one as an order ("show me...", "I want..."), one as a complaint,
   - one with typing mistakes or without accents, one as a speech recogniser would write it (no punctuation, a word misheard).
   Use other verbs, other nouns, other grammar each time. No templates ("How do I X?" twelve times is worth nothing), no translation word by word from English.
   **Every sentence must belong to its entry only.** Where entries lie close together (making, choosing, deleting, moving a line; WiFi missing and WiFi set-up; the gap, the overlap and the
   side offset; new, open, close, delete a field), say enough to tell which is meant.
2. `"unknown"`: 60 sentences for which **no** entry is the answer: 25 about farming and tractors (weather, prices, seed, fertiliser, engine, tyres, law, animals), 20 about computers, this kind
   of terminal, GPS or the steering, but about something that no entry explains, 15 about anything else. They must sound as natural as the others.
3. `"follow"`: 60 of `{"after": id, "say": "...", "want": ...}`: the farmer has just read the answer of `after` and says something short that can only be understood with it.
   30 lead to **another entry** (`want` is its id; different pairs that make sense), 15 say that it **did not help** or ask what else it could be (`"more"`), 15 ask to **hear it again**, slower,
   or where exactly that was (`"same"`).

Write the sentences yourself, no translation program and no script that puts them together. Write the file in several goes, some 20 ids at a time, so that nothing is lost. At the end check with
a small script outside the repository: valid JSON, all 126 ids with 12 different sentences each that are not among the nine, 60 and 60, all ids exist.
