# Trial of speech, 27 December 2026

**Does the right ready answer come up when somebody asks in a cab?** With made voices and made noise: yes in eight of nine languages. Tamil no.

20 questions for each language, each said in five ways (voice, speed), in four noises: 3,600 recordings. Recognised by Whisper large-v3-turbo (whisper.cpp),
the open model that Cloudflare offers too. Then looked up by `service/aoa/search.py`. Numbers: of 100 recordings, how many had the right entry among the first
three hits. The bar is 85 in cab noise.

| | Written | Quiet | Engine idling | **Cab at work** | Loud old cab | |
|---|---|---|---|---|---|---|
| Hungarian | 95 | 95 | 95 | **95** | 72 | good |
| English | 95 | 95 | 92 | **93** | 91 | good |
| German | 95 | 95 | 95 | **95** | 68 | good |
| Polish | 95 | 95 | 95 | **95** | 94 | good |
| Romanian | 95 | 95 | 95 | **94** | 82 | good |
| Turkish | 100 | 100 | 100 | **100** | 94 | good |
| Ukrainian | 95 | 95 | 95 | **95** | 94 | good |
| Chinese | 95 | 89 | 89 | **88** | 80 | good, barely |
| Tamil | 95 | 84 | 83 | **74** | 40 | not good enough |

## Again with all 123 entries

The table above had 20 entries to choose from. With all 123 the same recordings were looked up again (2026-12-27; heard once, only the search was run anew):

| Of 100 recordings | Quiet | **Cab at work** | Loud old cab |
|---|---|---|---|
| English, 3 ways to ask in each entry | 83 | 83 | 81 |
| English, 9 ways | 95 | **95** | 94 |
| Hungarian, 3 ways | 83 | 79 | 55 |
| Hungarian, 9 ways | 91 | **90** | 68 |

More entries made it worse, more ways to ask put it right. And 123 new questions, one for each entry, written (not spoken) by somebody who had seen only the answers:

| Of 123 | Right one first | Among three | Shown at once | of these wrong |
|---|---|---|---|---|
| English | 83 | 113 (92%) | 30 | 3 |
| Hungarian | 94 | 117 (95%) | 29 | 1 |

The other languages have the entries' names and three ways to ask for 20 entries only. They are measured when their texts are written.

## What it tells

- In seven languages hearing costs nearly nothing in cab noise. What is missed there is missed in writing too: one question in twenty, mostly "it does not find
  the section box". That is for the entries to put right.
- With noise as loud as the voice, whole sentences come out wrong, and it depends much on the voice (Hungarian: 9 to 18 of 20). So the panel shows
  what it understood, and offers other answers beside the first.
- Giving the recogniser a list of the subject's words does not help in cab noise (Hungarian 95 to 94, German 95 to 95, Chinese 88 to 87) and does harm in Tamil (74 to 62).
  It is left out.
- Tamil gets typing and ready questions, no button for speaking, until something better is found.

## What it does not tell

- **Made voices speak more clearly than people**, and the noise is worked out, not recorded. A real cab, a dialect, a child's or an old voice, a poor microphone at
  arm's length: all untried.
- 20 questions are few. With them, 95 of 100 can be anything from 76 to 99, and 88 from 67 to 96.
- The table of nine languages had 20 entries to choose from. Only English and Hungarian are measured with all 123, and those recordings cover 20 of them.
- 24 more languages are not measured.
- The recordings were WAV files. The browser's compressed sound and Cloudflare's own copy of the model were not tried.
- The questions were written by a program that had not seen the entries. No native speaker checked them.

## Again

`python trial/get.py` (3.2 GB, the list is `trial/downloads.json`), a virtual environment in `trial/work/venv` with `piper-tts==1.9.2`, then
`trial/work/venv/Scripts/python trial/run.py [language ...]`. With `--noise cab.wav` a recording of a real cab takes the place of the made noise.
All nine languages took 28 minutes on a laptop with an RTX 4070.
