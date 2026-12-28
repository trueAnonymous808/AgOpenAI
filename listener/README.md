# The listener

A very small network that waits for one word, "Agronika". It runs in the page ([ui/listen.js](../ui/listen.js)), nothing it hears leaves the machine, and it may be mistaken now
and then: the machine's recogniser looks at every call again. Why and how well: [docs/PLAN-NAME.md](../docs/PLAN-NAME.md).

| Program | What it does |
|---|---|
| `get.py` | Fetches the voices and the read sentences, about 8 GB, into `trial/work/listener`; `check.py` looks whether all of it is what `downloads.json` names |
| `speak.py` | Has the made voices say the name in the ways of 28 languages, words that are like it, and sentences |
| `sound.py` | The network, how sound becomes numbers, and the made cab noise |
| `heard.py` | Asks the machine's recogniser which of the made calls it understands in a still room. What it does not was garbled when it was made, and is not taught |
| `scenes.py`, `teach.py` | Make up what the microphone could hear, and teach it, on the graphics card |
| `measure.py` | Measures it with voices, people and a cab noise that it was not taught with, and writes `ui/agronika.json` for the page and `tests/listen.json` for the tests |
| `whole.py` | Measures the whole way of a call: the listener wakes, the recogniser writes down what was said, the second look decides. This is what the driver notices. `choose` looks for the rule of that second look |

Needed besides Python 3: `numpy`, `torch`, `onnxruntime`, `piper-tts`, and the voices of the trial (`trial/downloads.json`). A graphics card with 8 GB is enough.

## What it was taught with, and whose it is

Only what may be used for anything. No recording is passed on here, only what the network has learnt.

| From | Licence |
|---|---|
| Voices of [Piper](https://huggingface.co/rhasspy/piper-voices), one speaker each: anna, imre (hu), thorsten (de), darkman, gosia (pl), mihai (ro), jirka (cs), lili (sk), dimitar (bg), denis (ru), davefx (es), paola (it), cadu (pt-BR), harri (fi), nst (sv), nvcc, talesyntese (no), kokoro (ja) | CC0. They were made from two base voices: rdh (CC0) and reader 92 of the Hi-Fi TTS data (CC-BY 4.0) |
| Piper's vctk, 109 speakers of English: CSTR VCTK Corpus 0.92, University of Edinburgh | CC-BY 4.0 |
| Piper's sharvard, 2 speakers of Spanish: Sharvard Corpus, University of Edinburgh | CC-BY 3.0 |
| Piper's news, 4 speakers of Estonian: Speech Corpus of Estonian News Sentences, University of Tartu | CC-BY |
| 160 voices that do not exist, each mixed from two of the 55 of [Kokoro-82M](https://huggingface.co/hexgrad/Kokoro-82M) | Apache-2.0 |
| People who read sentences in 32 languages: [FLEURS](https://huggingface.co/datasets/google/fleurs), Google | CC-BY 4.0 |
| Cab noise | Made by `sound.py` |

Looked at and left out: the voices `mls` (fr, nl), `vais1000` (vi) and `ukrainian_tts` (uk), which can not say so short a text: the recogniser found the name in none of the tries. `mls` (de),
of the same making, was not tried. And the ready
features of openWakeWord, whose data are for non-commercial use only. The voices named under `test` in `downloads.json` are only used for measuring.
