# Plan of step 1: the trial of speech

**Question:** when somebody asks in a cab, does the right ready answer come up? The design's gate: first or among three hits in 85 of 100, at the
middle noise. See [DESIGN.md](DESIGN.md), "Trial of speech".

**What stays afterwards:** the ready entries and the search. They are the product's own, not made for the trial. `trial/` is a tool.

| File | What it is |
|---|---|
| `knowledge/entries.json` | The entries: `id`, `topic`, `page` |
| `knowledge/lang/<code>.json` | For each id `ask` (three ways to ask) and, where written, `answer` with marks `{os:key}` and `{app:text}` for names on the screen |
| `service/aoa/texts.py` | `load(folder, lang)`, `fill(answer, os_texts, app_texts)`: `None` when a name is not in the installed program |
| `service/aoa/search.py` | `Index({id: [ask, ...]}).find(text, most=3) -> [(id, score)]` |
| `trial/questions.json` | One spoken question for each id and language. Whoever wrote these did not see the `ask` lines |
| `trial/noise.py` | A made cab noise and mixing at a chosen distance in dB |
| `trial/score.py` | Counts hits, with the range that so few questions allow |
| `trial/run.py` | Speaks the questions, adds noise, has them recognised, looks them up, writes the table |

Rules: Python standard library only in `service/`. Nothing in `trial/work/` is committed. Voices that may not be passed on are used here only to
measure, and stay on the computer.

Noise levels (speech against noise, over the time of speech): quiet, +15 dB (engine idling), **+8 dB (closed cab at work; this one counts)**, 0 dB (loud old cab).

Likely to bite: a silent or cut recording; a word made up by the recogniser out of noise alone; "RTK" and "AB" spelt out in the language's own way;
the recogniser answering in another script; a question that fits no entry. Each has a test or a line in the table.
