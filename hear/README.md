# Hearing

The recogniser that writes down what was said is [Parakeet TDT 0.6B v3](https://huggingface.co/nvidia/parakeet-tdt-0.6b-v3) of NVIDIA. It was made for whole sentences in a quiet
room. Here it is taught further: with many people in five languages, and with the farmer's own words, orders, numbers, yes and no, in the noise of a cab, from afar and through bad microphones.

It runs on the machine, as before. Nothing that anybody says to it is kept or sent.

| Program | What it does |
|---|---|
| `tie.py` | What a language does not write: `knowledge/tie/<language>.bin` |
| `prepare.py`, `sift.py` | Make the video speech ready, and keep those pieces whose text belongs to their sound |
| `speak.py`, `natural.py`, `relabel.py` | Have made voices say lessons of the farmer's words; Hungarian also with its articles; lengths in words |
| `people.py` | Thousands of volunteers' voices from Common Voice; 300 of each language are kept apart, to measure with |
| `voices.py` | The lessons once more, each in another voice, blended of three people |
| `world.py` | How a voice reaches the microphone: distance, recorded rooms, engine, recorded noises, bad microphones |
| `teach.py`, `lean.py` | Teach it on a graphics card with 8 GB; the sound is spoilt in another way each time |
| `names.py`, `parts.py`, `pack.py` | Put what was learned into the file that `parakeet-cli` reads, packed to 4 bits |
| `run.py`, `orders.py` | Have it write down recordings, and count how many orders, or yes and no, the helper understands |

They work in `trial/work/hear/`, which is not in the repository. No recording is passed on here, only what was learned from them.

## How well

### People it was never taught with

Volunteers who read a sentence out for [Common Voice](https://commonvoice.mozilla.org), one sentence of each: 200 people in Hungarian, 295 to 299 in each of the others. Of 100 words, so many were
written wrongly. The Hungarian ones were also spoilt as a cab spoils a voice: `world.py`.

| Hungarian, of 100 words wrong | near | from afar | bad microphone | afar and bad microphone | cab noise 5 dB below the voice | as loud as the voice | a bus, 3 dB below | all of it |
|---|---|---|---|---|---|---|---|---|
| As NVIDIA made it | 15 | 42 | 29 | 64 | 47 | 71 | 25 | 82 |
| Taught first (agronika-1) | 16 | 41 | 32 | 59 | 46 | 70 | 26 | 76 |
| **Taught further (agronika-3)** | **14** | **34** | **24** | **50** | **39** | **61** | **20** | **69** |

| Near, of 100 words wrong | German | English | Polish | Ukrainian |
|---|---|---|---|---|
| As NVIDIA made it | 6 | 11 | 4 | 8 |
| Taught first | 8 | 13 | 5 | 9 |
| **Taught further** | **6** | **10** | **4** | **7** |

The first teaching had cost a little of what the recogniser knew of everyday speech; the further ones gave it back. The second one, agronika-2, was never passed on.

### Orders

Made voices that it was not taught with. Of 100 orders (180 in Hungarian, 60 in each of the others), so many the helper did at once or asked back rightly. "Hungarian, as spoken" has the articles,
"kapcsold be *a* kormányzást". The noise in the cab is 10 dB below the voice.

| Orders understood, quiet / cab | Hungarian | Hungarian, as spoken | German | English | Polish | Ukrainian |
|---|---|---|---|---|---|---|
| As NVIDIA made it | 84 / 82 | 58 / 45 | 97 / 84 | 77 / 67 | 92 / 90 | 87 / 65 |
| Taught first | 99 / 98 | 99 / 93 | 98 / 93 | 85 / 85 | 96 / 97 | 93 / 90 |
| **Taught further** | **100 / 99** | **99 / 95** | **100 / 93** | **88 / 83** | **100 / 98** | **92 / 90** |

| Under hard conditions, taught first / **further** | near | from afar | bad microphone | afar and bad microphone | noise 5 dB below | as loud | a bus | all of it |
|---|---|---|---|---|---|---|---|---|
| Hungarian, as spoken | 96 / **98** | 71 / **80** | 87 / **93** | 52 / **71** | 69 / **80** | 39 / **59** | 86 / **96** | 24 / **45** |
| German | | 70 / **80** | 80 / **83** | | 57 / **70** | 40 / **45** | | |
| English | | 75 / **83** | 77 / **80** | | 67 / **85** | 65 / **72** | | |
| Polish | | 93 / **92** | 95 / **98** | | 88 / **92** | 72 / **73** | | |
| Ukrainian | | 85 / **88** | 83 / **92** | | 85 / **87** | 70 / **65** | | |

With 60 orders, two or three more or less are chance.

| Yes and no, quiet / cab | Hungarian | German | English | Polish | Ukrainian |
|---|---|---|---|---|---|
| As NVIDIA made it | 33 / 21 | 76 / 50 | 78 / 80 | 79 / 56 | 55 / 34 |
| Taught first | 88 / 83 | 98 / 94 | 89 / 85 | 94 / 87 | 80 / 80 |
| **Taught further** | **100 / 100** | **97 / 92** | **91 / 89** | **97 / 94** | **83 / 80** |

All three rows were judged by the same program. The words of yes and no are the same ones in the lessons, only the voices are not. Where the third round was wrong and sure of it, three times, a yes was taken for a no: then nothing is done.

### A word that was hardly heard

In loud noise it wrote "kapcsold **be**" where "kapcsold **le**" was said, "two centimetres" for "ten", or "move the line to the **left**" for "to **me**", and the helper did it. But the recogniser tells how sure it
is of each piece of a word (`parakeet-cli -ps`), and there it mostly was not. So an order is asked back when

- one of its words has less than 0.85, and another word that sounds nearly the same would make another order of it; a number always is such a word;
- it moves the line or turns the tractor, and a word that says where to has less than 0.85;
- the word that says what is to be switched has less than 0.5: then it is rather wrong than right.

"Steering off" is done at once in any case: to wait would be the worse mistake.

| 4,080 orders in five languages, in loud noise, from afar, through bad microphones | done at once, rightly | asked back, rightly | the line, the headland or a count was wrong | on for off, or off for on | the steering let go in place of something else |
|---|---|---|---|---|---|
| Without asking how sure it was | 2,607 | 653 | 18 | 23 | 5 |
| **Asked back as above** | **2,108** | **1,152** | **0** | **6** | **5** |

"On" for "off" mostly changes nothing: who says "off" has it on. Of the 1,020 orders that switch something off, 32 were written down as "on"; 29 were unsure and already asked about as "off", and the other 3, all of them German
"an" for "ab", are now asked about, too, because the thing is on already ([PLAN-DEEDS.md](../docs/PLAN-DEEDS.md)). The bounds were chosen on 2,400 of these orders and on a first look at the other 1,680. Before that look another rule stood here, 0.6 for every such word; it
had seemed right on the 2,400 and kept nothing wrong away on the 1,680, so it went. The one order that moves the line wrongly and is caught by the second rule had 0.84: few cases to choose a bound by.

A yes is what an order that was asked back waits for. Of 246 recordings of a no one came out as a yes: "don't", in the noise of the cab, as "Do it", and it was not sure of it. So a yes that sounds like
a no ("do it", or "csináld", which is the end of "ne csináld") is asked once more when it has less than 0.85. That costs 6 of the 337 right ones. One mistake is little to choose a rule by.

When the words of a sentence have no more than 0.7 on average, it says that it heard badly, and asks to be told again, nearer to the microphone. That is so for 83 of 100 sentences with two words in
five wrong, and for 5 of 100 that it wrote down rightly.

### What is not reached

[The goal](../docs/PLAN-ASSISTANT.md) wants 10 words of 100 wrong near the microphone, 90 orders of 100 from afar and 80 in noise that is as loud as the voice. It is 14, 80 and 59 in Hungarian. It was not measured with a farmer
in a real cab. The other languages of the model were not taught, and the helper does not use it for them.

## Again

`trial/work/hear/` needs `big/` (the model as `transformers` reads it), `f16.bin`, the files of YODAS in `yodas/` as `<name>.tar.gz` and `<name>.txt`, and Python with `torch`, `transformers`, `safetensors`,
`numpy`. Then `prepare.py`, `sift.py`, `names.py`; `speak.py` for each voice and `relabel.py`; `teach.py <minutes> <folder> [folder to go on from]`; `pack.py <folder> <out.bin>`.
For the second round `people.py`, `world.py sounds` and `voices.py`, and `teach.py` once more, from the folder of the first. The third round is `teach.py` once more, from the folder of the second, with the same lessons. It was taught for eleven hours in all on an RTX 4070 of a laptop.

## What it was taught with, and whose it is

| From | Licence |
|---|---|
| [Parakeet TDT 0.6B v3](https://huggingface.co/nvidia/parakeet-tdt-0.6b-v3), NVIDIA; the file for `parakeet-cli` is `ggml-parakeet-tdt-0.6b-v3-f16.bin` of `ggml-org/parakeet-GGUF`. **It was changed here** | CC-BY 4.0 |
| Speech from YouTube videos that their makers gave free: [YODAS 1.1](https://huggingface.co/datasets/espnet/yodas1.1), files `hu000` 0, 1 and 3, `de000`, `en000`, `pl000`, `uk000` 0 | CC-BY 4.0, the videos CC-BY 3.0 |
| Sentences read out by volunteers: Mozilla Common Voice 22, the Hungarian train, dev and test parts, and the German, English, Polish and Ukrainian test parts, 82 hours from 20,400 people (1,200 Hungarian), no more than 60 sentences of one person | CC0 |
| Noises recorded in kitchens, streets, offices and vehicles: [DEMAND](https://zenodo.org/records/1227121); its bus was only measured with | CC-BY 4.0 |
| Echoes recorded in rooms: [RIRS_NOISES](https://www.openslr.org/28/) | Apache 2.0 |
| The voices of the lessons were changed with [OpenVoice 2](https://github.com/myshell-ai/OpenVoice) | MIT |
| Voices of [Piper](https://huggingface.co/rhasspy/piper-voices): anna, imre (hu), kerstin (de), darkman, mc_speech (pl) | CC0 |
| Piper's vctk, 109 speakers of English: CSTR VCTK Corpus 0.92, University of Edinburgh | CC-BY 4.0 |
| [Supertonic 3](https://huggingface.co/Supertone/supertonic-3), eight of its ten made voices | Open RAIL-M |

The 300 volunteers of each language that it is measured with are others than those of the lessons. The made voices that it is measured with are others, too: berta (hu), thorsten (de), ljspeech (en), gosia (pl), lada (uk), and Supertonic's 1 and 6. No sentence of the measuring is among the lessons.
