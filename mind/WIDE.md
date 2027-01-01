# More ways to ask for the wide knowledge

Agronika, the helper on the screen of a tractor, learns from examples what a farmer means. Beside the program it now knows the tractor, field work, soil, crops, weather, electrics, ISOBUS,
sums, safety and first aid, and a little small talk. For each of these entries a part file holds `{id: {"ask": [six ways], "answer": "..."}}`. You write **twelve more ways to ask** for each,
in one language, as a native farmer of that country speaks. `{"asked": {id: [12 sentences]}}`, the same ids in the same order.

- First read the ways and the answer, so that you know what the entry is about and what is there already. Then twelve that are really different from those and from each other: two of somebody
  who only describes **what he sees, hears or what annoys him**, without the name of the thing; two long and rambling ones, as one talks (12 to 20 words), one of them with something beside the
  point in it; two very short (1 to 4 words); one of an old farmer who does not know the technical word; one of a young contractor with jargon; one as an order; one as a complaint; one with
  typing mistakes or without accents; one as a speech recogniser would write it.
- For a sum, eight of the twelve hold numbers with their units, said as a farmer says them, the numbers in words in half of these.
- **Every sentence must belong to its entry only.** Where entries lie close together (measuring slip and how much slip is good; the lift is slow and the oil is hot; two kinds of smoke), say
  enough to tell which is meant.
- Other verbs, other nouns, other grammar each time. No templates, no translation word by word.
- Part "more" instead holds `"unknown"`: 120 sentences for which **no** entry of any part, nor of `knowledge/lang/<lang>.json`, is the answer: 70 about farming (prices, law, subsidies, which make
  or variety to buy, animals, forestry, garden, wine, repairs that no entry explains, doses of a certain product), 25 about computers and GPS, 25 about anything else; half of them close to an
  entry, but asking for something else than it tells. And `"follow"`: 90 of `{"after": id, "say": "...", "want": ...}`: the farmer has just read the answer of `after` and says something short that
  can only be understood with it: 50 lead to **another entry** (`want` is its id), 20 say that it **did not help** or ask what else it could be (`"more"`), 20 ask to **hear it again** (`"same"`).

Write the sentences yourself, no translation program and no script that puts them together. Do not open `trial/` (but for the files named to you), `tests/` or `mind/exam/`: the exam is there.

## The other 31 languages

Written by hand are the lessons in English and Hungarian (`mind/wide/en.json`, `hu.json`). For the other languages the English ones were put over by a translator that runs on our own computer
(MADLAD-400 3B, Apache 2.0) with a list of farm words that it had to use, and what came back doubled, empty, in another script or without its numbers was thrown out: 7 to 50 of 5,100 sentences. Nobody read them one by one:
they are noisy, only good for lessons, and never shown to a driver. So they are not in this repository; what a driver reads in his language (`knowledge/`) was written for it.
What could be taken from lessons that were there already, moved to their new subject, is in `mind/wide/<lang>.json`. The exam (`mind/exam/wide.json`) was written apart from all of this.
