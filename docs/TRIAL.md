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

The table above had 20 entries to choose from. Now there are 123, with nine ways to ask in each (2026-12-27).

**The same recordings**, heard once, looked up again. Of 100, among the first three:

| | Quiet | **Cab at work** | Loud old cab | |
|---|---|---|---|---|
| Polish | 100 | **98** | 99 | good |
| English | 95 | **94** | 91 | good |
| Turkish | 95 | **95** | 81 | good |
| German | 95 | **90** | 61 | good |
| Ukrainian | 90 | **90** | 89 | good |
| Hungarian | 86 | **85** | 63 | good, barely |
| Romanian | 92 | **85** | 66 | good, barely |
| Chinese | 77 | **79** | 70 | not good enough any more |
| Tamil | 72 | **61** | 20 | not good enough |

With three ways to ask in each entry English had 83 and Hungarian 79 in the cab: more ways to ask make up for more entries.

**New questions**, written (not spoken) by somebody who had seen only the answers:

| | Among three |
|---|---|
| Hungarian | 117 of 123 |
| English | 113 of 123 |
| 31 other languages, 41 questions each | 90 of 100 on average; from 32 of 41 (Brazilian Portuguese, Tamil) to 40 of 41 (Danish, Polish, Chinese) |

**Shown at once.** An answer is shown without asking back when it fits twice as well as the next. That is so for one question in five or six; of these about 6 of 100 were
the wrong ones in the 31 languages, none in English and Hungarian. Below it the other two are offered. The limit was chosen with these questions, on one half of the
languages, and held in the other half. One way to ask ("I hung on another implement") stood in the wrong entry in all languages; the questions showed it, and it was moved.
It cost Hungarian one of the 20 spoken questions.

**Three more entries** (28 December: the tractor check, what the steering learnt, what to set), so 126. The old questions find their entry as before: Hungarian 117 and
English 113 of 123, the 31 languages 89 of 100 (90 before). The new ones, asked by somebody who had not seen them: Hungarian three of three, English two of three, and
"what has it changed by itself lately?" in only 16 of the 31 languages. That one is said in too many ways for a search that compares pieces of words. Ways to ask that
took the direct answer from an old question were taken out again.
The spoken questions in cab noise, looked up again: the same in most languages, English 90 (94 before; one question that stood third by a hair and is fourth now),
Romanian 84 (85 before; one recording), which is just under the bar.

## As the browser sends it

The recordings above were WAV files. The panel sends compressed sound (Opus in WebM). The same cab recordings, after Chrome's own compression at 32,000 bits a second:

| Of 100, cab at work | hu | en | de | pl | ro | tr | uk |
|---|---|---|---|---|---|---|---|
| WAV | 92 | 94 | 90 | 98 | 85 | 95 | 90 |
| **Compressed** | **88** | **93** | **94** | **100** | **85** | **96** | **90** |

All seven stay at the bar of 85 or above it, Romanian just so. A few up or down are chance. At 24,000 bits a second Hungarian was clearly worse (78, by the older count), so 32,000 it is; 48,000 was no better.

One thing is counted otherwise than above: "the clock is wrong, where do I change it" was written when only the entry "language" told that. Now there is an entry
"clock", which tells it too, so it counts as right. For Hungarian that makes 92 out of 87; the others do not change.

One question of each language was also spoken the whole way: a browser with the recording as its microphone, the panel, the service, and the Worker's code with whisper.cpp in
place of Cloudflare's model (`node tests/panel.mjs --whisper hu`). In all seven the right entry was among the three.

## On the tablet itself

Can the machine hear without internet? The same recordings with Parakeet TDT 0.6B v3 (NVIDIA, CC-BY-4.0), packed to 4 bits: a file of 356 MB, run by a small program of
whisper.cpp. It knows 24 of the 33 languages, Hungarian among them; not Turkish, Serbian, Norwegian, Japanese, Chinese, Tamil, Gujarati, Urdu and Vietnamese.

| Of 100, among the first three | hu | en | de | pl | ro | uk |
|---|---|---|---|---|---|---|
| Quiet | 94 | 94 | 90 | 100 | 90 | 92 |
| **Cab at work** | **88** | **92** | **92** | **99** | **80** | **93** |
| Loud old cab | 69 | 87 | 49 | 100 | 49 | 82 |
| Whisper large-v3-turbo, cab at work | 92 | 94 | 90 | 98 | 85 | 90 |

Five of six reach the bar of 85; Romanian does not. The other 18 languages are not measured.

**Time and memory** on the small cores of an i9-13900H, from the start of the program to the text, at best of two:

| | 4.7 s of speech | 15 s of speech |
|---|---|---|
| 4 small cores with AVX2 (the kind that is in an Intel N100) | 1.5 s | 2.5 s |
| 2 of them | 2.1 s | 4.8 s |
| 1 of them | 5.6 s | 17 s |
| 4 without AVX2, as in old Atoms | 6.9 s | 20 s |
| 2 without AVX2 | 14 s | not measured |

It takes 405 to 477 MB of memory while it runs, and none afterwards. A real tablet has a slower clock than this laptop, so its times are longer; no tablet was
measured. So: only on a processor with AVX2, and not where memory is short. What it does to the steering beside it is not measured either.

`python trial/tablet.py` with the file `ggml-parakeet-tdt-0.6b-v3-q4_0.bin` from `ggml-org/parakeet-GGUF` at Hugging Face in `trial/work/tablet/`
(SHA-256 `aa7fe2f5fb47d863ca23e8b1d490632d63a2599f515268b6d6bd656158dad45e`).

## Real people

All of the above were made voices. On 31 December 30 people's sentences of each language were cut to 2 to 3.6 seconds, as long as a question, and put into a room (the
echo 3 dB below the voice, gone in 0.4 s) with cab noise 10 dB below the voice. They are from the test part of FLEURS (Google, CC-BY 4.0), and the recogniser is the one that
runs on the tablet. Of 100 words that it wrote, so many nobody had said:

| | hu | de | en | pl | uk |
|---|---|---|---|---|---|
| As it is | 54 | 13 | 12 | 18 | 26 |
| **Tied to the language that is set** | **36** | **12** | **12** | **19** | **23** |

Thirty pieces are few: packing the same model anew, which only rounds its numbers a little otherwise, already moved the Hungarian 36 to 40. With 106 other Hungarian pieces, made
in the same way, it is 35 as it is and **30** tied to its language, so the first thirty were hard ones.

Hungarian is far worse than the others. The recogniser guesses the language by itself, and in noise and echo it slips: Hungarian speech came out as English, Swedish, Finnish or in
Cyrillic letters. It can not be told the language, but it can be held back from writing what the language does not write: `knowledge/tie/<language>.bin` has a number for each of
its 8192 pieces of words, from how often they stand in 60,000 sentences of each language ([hear/tie.py](../hear/tie.py)), and the service changes them in the model on its way to
the program (`service/aoa/local.py`). The file of the model stays as it is. What stands in the helper's own questions is held back a little at most: "RTK" and "CAN" are in no other sentence.

36 of 100 is still poor. 30 pieces are few, the room is worked out, and these people read sentences about anything, not about guidance.

Then the recogniser was taught further, with people from videos and with the farmer's own words. What came of it, and how: [hear/README.md](../hear/README.md).

## What it tells

- In seven languages hearing costs nearly nothing in cab noise. What is missed there is missed in writing too: one question in twenty, mostly "it does not find
  the section box". That is for the entries to put right.
- With noise as loud as the voice, whole sentences come out wrong, and it depends much on the voice (Hungarian: 9 to 18 of 20). So the panel shows
  what it understood, and offers other answers beside the first.
- Giving the recogniser a list of the subject's words does not help in cab noise (Hungarian 95 to 94, German 95 to 95, Chinese 88 to 87) and does harm in Tamil (74 to 62).
  It is left out.
- Tamil and Chinese get typing or ready questions, no button for speaking, until something better is found.

## What it does not tell

- **Made voices speak more clearly than people** ([above](#real-people)), and the noise is worked out, not recorded. A real cab, a dialect, a child's or an old voice, a poor
  microphone at arm's length: all untried.
- 20 questions are few. With them, 95 of 100 can be anything from 76 to 99, and 88 from 67 to 96.
- The recordings cover 20 of the 126 entries, the questions in 31 languages 42 of them.
- Some of the new questions fit two entries ("how many hectares did I do"); only one was counted as right.
- 24 more languages are not measured.
- Cloudflare's own copy of the model was not tried.
- The questions were written by a program that had not seen the entries. No native speaker checked them.

## Again

`python trial/get.py` (3.2 GB, the list is `trial/downloads.json`), a virtual environment in `trial/work/venv` with `piper-tts==1.9.2`, then
`trial/work/venv/Scripts/python trial/run.py [language ...]`. With `--noise cab.wav` a recording of a real cab takes the place of the made noise.
All nine languages took 28 minutes on a laptop with an RTX 4070.
