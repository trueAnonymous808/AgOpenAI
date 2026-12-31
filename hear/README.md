# Hearing

The recogniser that writes down what was said is [Parakeet TDT 0.6B v3](https://huggingface.co/nvidia/parakeet-tdt-0.6b-v3) of NVIDIA. It was made for whole sentences in a quiet
room. Here it is taught further: with people from videos in five languages, and with the farmer's own words, orders, numbers, yes and no, in cab noise and from afar.

It runs on the machine, as before. Nothing that anybody says to it is kept or sent.

| Program | What it does |
|---|---|
| `tie.py` | What a language does not write: `knowledge/tie/<language>.bin` |
| `prepare.py`, `sift.py` | Make the video speech ready, and keep those pieces whose text belongs to their sound |
| `speak.py`, `natural.py`, `relabel.py` | Have made voices say lessons of the farmer's words; Hungarian also with its articles; lengths in words |
| `teach.py`, `lean.py` | Teach it on a graphics card with 8 GB; the sound is spoilt in another way each time (echo, engine, distance, loudness) |
| `names.py`, `parts.py`, `pack.py` | Put what was learned into the file that `parakeet-cli` reads, packed to 4 bits |
| `run.py`, `orders.py` | Have it write down recordings, and count how many orders, or yes and no, the helper understands |

They work in `trial/work/hear/`, which is not in the repository. No recording is passed on here, only what was learned from them.

## How well

Made voices that it was not taught with, in a quiet room and in cab noise 10 dB below the voice. Of 100 orders (180 in Hungarian, 60 in each of the others), so many the helper did at once
or asked back rightly. "Hungarian, as spoken" has the articles, "kapcsold be *a* kormányzást". Nothing wrong was done at once with the taught one.

| Orders understood, quiet / cab | Hungarian | Hungarian, as spoken | German | English | Polish | Ukrainian |
|---|---|---|---|---|---|---|
| As NVIDIA made it | 84 / 82 | 58 / 45 | 97 / 84 | 77 / 67 | 92 / 90 | 87 / 65 |
| **Taught** | **99 / 98** | **99 / 93** | **98 / 93** | **85 / 85** | **96 / 97** | **93 / 90** |

| Yes and no, quiet / cab | Hungarian | German | English | Polish | Ukrainian |
|---|---|---|---|---|---|
| As NVIDIA made it | 33 / 21 | 73 / 45 | 83 / 85 | 82 / 60 | 55 / 34 |
| **Taught** | **88 / 83** | **98 / 94** | **93 / 89** | **97 / 90** | **78 / 80** |

The words of yes and no are the same ones in the lessons, only the voices are not. One of 620 answers was taken for its opposite: a Ukrainian "угу" for a no.

People who read sentences about anything, 2 to 3.6 seconds long, in a room with cab noise: of 100 words that it wrote, so many nobody had said ([docs/TRIAL.md](../docs/TRIAL.md#real-people)).

| | Hungarian, 30 pieces | Hungarian, 106 others | German | English | Polish | Ukrainian |
|---|---|---|---|---|---|---|
| As NVIDIA made it, tied to the language | 40 | 30 | 11 | 11 | 20 | 24 |
| **Taught** | **29** | **23** | **14** | **12** | **18** | **15** |

German got no better, and 30 pieces do not tell whether it got worse. The questions of the [trial](../docs/TRIAL.md) are found as often as before: Hungarian in cab noise 85 of 100 (89 before),
in loud noise 75 (70), German 88 (92) and 57 (48), the others the same within a point or two, but for Ukrainian in loud noise, 90 (82).

It was not measured with a farmer in a real cab. The other languages of the model were not taught, and the helper does not use it for them.

## Again

`trial/work/hear/` needs `big/` (the model as `transformers` reads it), `f16.bin`, the files of YODAS in `yodas/` as `<name>.tar.gz` and `<name>.txt`, and Python with `torch`, `transformers`, `safetensors`,
`numpy`. Then `prepare.py`, `sift.py`, `names.py`; `speak.py` for each voice and `relabel.py`; `teach.py <minutes> <folder> [folder to go on from]`; `pack.py <folder> <out.bin>`.
It was taught for about three hours in all on an RTX 4070 of a laptop.

## What it was taught with, and whose it is

| From | Licence |
|---|---|
| [Parakeet TDT 0.6B v3](https://huggingface.co/nvidia/parakeet-tdt-0.6b-v3), NVIDIA; the file for `parakeet-cli` is `ggml-parakeet-tdt-0.6b-v3-f16.bin` of `ggml-org/parakeet-GGUF`. **It was changed here** | CC-BY 4.0 |
| Speech from YouTube videos that their makers gave free: [YODAS 1.1](https://huggingface.co/datasets/espnet/yodas1.1), files `hu000` 0, 1 and 3, `de000`, `en000`, `pl000`, `uk000` 0 | CC-BY 4.0, the videos CC-BY 3.0 |
| Voices of [Piper](https://huggingface.co/rhasspy/piper-voices): anna, imre (hu), kerstin (de), darkman, mc_speech (pl) | CC0 |
| Piper's vctk, 109 speakers of English: CSTR VCTK Corpus 0.92, University of Edinburgh | CC-BY 4.0 |
| [Supertonic 3](https://huggingface.co/Supertone/supertonic-3), eight of its ten made voices | Open RAIL-M |

The voices that it is measured with are others: berta (hu), thorsten (de), ljspeech (en), gosia (pl), lada (uk), and Supertonic's 1 and 6. No sentence of the measuring is among the lessons.
