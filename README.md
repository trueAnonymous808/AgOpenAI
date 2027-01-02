# AgOpenAI

**English** · [Magyar](README.hu.md) · [Русский](README.ru.md)

<img src="docs/sign.svg" width="72" align="right" alt="Agronika's sign">

A helper for the farmer on the terminal of [AgOpenOS](https://github.com/trueAnonymous808/AgOpenOS): touch a ready question or type your own,
in your own language, or say it. It explains and shows, and does what you ask for: "switch the steering on", "five centimetres to the right". It never does anything by itself, and changes a setting of the steering only when you touch the button for it.

**It is in AgOpenOS since [26.12.27.1](https://github.com/trueAnonymous808/AgOpenOS/releases/tag/v26.12.27.1), behind Agronika's own sign at the left, the one in the picture.** Up to 26.12.31 it was a "?". It works without internet. Free questions and what is wrong with the steering are in it since [26.12.28.1](https://github.com/trueAnonymous808/AgOpenOS/releases/tag/v26.12.28.1), speaking and listening since [26.12.29](https://github.com/trueAnonymous808/AgOpenOS/releases/tag/v26.12.29), working the program for you since [26.12.31.1](https://github.com/trueAnonymous808/AgOpenOS/releases/tag/v26.12.31.1). What it is to become: [PLAN-ASSISTANT.md](docs/PLAN-ASSISTANT.md).

| Part | State |
|---|---|
| Ready questions | 765, in all 33 languages of AgOpenOS; 26.12.31.1 has 126 of them. On the program itself (checked against the source of both programs; every name of a button comes from them), and, new, on fitting, the box and its plug, RTK, ISOBUS, tractor, soil, crops, weather, safety and first aid, the animals of a farm, garden, orchard and vineyard, household, health, workshop, and why things in nature are as they are. Those come from checked pages, each named: [SOURCES.md](docs/SOURCES.md) |
| Fitting it to your tractor | Written, in no release: you tell it what is on the tractor, and it says where the wheel angle sensor, the box, the antenna and the motor or valve go, with the reason, what is on each pin of the box's plug, and what the box reports now. The pins are written by hand from the drawings: [HARDWARE.md](docs/HARDWARE.md) |
| "How much is left?" | Written, in no release: how much of the field is done and left and how long it still takes, with the numbers that the guidance program has at that moment, in all 33 languages. Tried with the real program and its simulator, not yet on a tractor |
| Sums | Written, in no release: seed, spray, slurry, bales, fuel, areas and units, 22 in all. It hears the numbers in your words, shows what it reckons with, and each can be touched and changed |
| Finding the answer without internet | Where the network below is not there it looks for the words. With 126 subjects the right one was among the three it offers in nine of ten questions ([TRIAL.md](docs/TRIAL.md)); with those of today it is among four in 84 to 90 of 100 |
| Understanding free words | In AgOpenOS since 26.12.28.1: a network of our own teaching in the page. The first answer is right in 97 of 100 questions that it had never seen, in no language in less than 93; it keeps the conversation (93 of 100 second questions) and says when it does not know (97 of 100). That was with 126 subjects. Written, in no release: the same taught with all 765; the first answer is right in 96 of 100 of the old questions and in 92 of 100 on the new subjects, there in no language in less than 82; of 100 that nothing answers 92 are told so: [PLAN-MIND.md](docs/PLAN-MIND.md) |
| "Why does the tractor weave?" | In AgOpenOS since 26.12.28.1: from how the tractor drove it tells which of 20 causes is the likeliest (55 of 60 made-up faults, and 59 of 60 sound tractors left in peace; what is in 26.12.28.1 is weaker, above all under the steering method Automatic) and proposes better settings (56 of 59 made-up tractors were nearer to the line with them). In the simulator only: [steer/README.md](steer/README.md) |
| What a tape says of the joints | In AgOpenOS since 26.12.31.1: the driver measures the joints of three passes, types or says the numbers, and it works out how far beside the implement runs, sets the offset at a touch, and tells how much too far apart the passes lie. In the simulator, with a tape's error, 76 of 82 made-up tractors had more even joints with the offset it proposed, the other six were up to 1.3 cm more uneven (in the middle about 10 cm uneven before, 1.6 after). No real field yet: [steer/README.md](steer/README.md) |
| Called by its name, "Agronika" | In AgOpenOS since 26.12.29, and off until the driver switches it on: in made cab noise it answers 95 of 100 calls in Hungarian and English, 89 in German, 100 in Polish, 90 in Ukrainian; other people open it less than once in an hour of talk. Made voices only: [PLAN-NAME.md](docs/PLAN-NAME.md) |
| "Why does it not steer?" | Looks at what the program says at that moment. Tested with made-up states and in a virtual machine |
| What the tractor check and the self-tuning found | In AgOpenOS since 26.12.28.1: three questions tell it in the driver's language, and a silent dot on the button shows that there is something new. It sets nothing. Tested with made-up findings only |
| Asking by voice | In AgOpenOS since 26.12.29: touch a button and speak. On the machine itself, without internet, in 5 languages. Tried on a laptop with made voices and with recordings of volunteers; a tablet, a real microphone and a real cab are untried. Written, in no release: a recogniser that was taught with 20,000 more people, 1,200 of them Hungarian, noise, distance and bad microphones, which asks back when it hardly heard a word that decides, and says when it heard badly: [hear/README.md](hear/README.md), [TRIAL.md](docs/TRIAL.md), [AGOPENOS.md](docs/AGOPENOS.md) |
| A figure that shows the way | Written, in no release: a bird, the button itself or an ear of wheat, as the driver chooses, or none. It goes to the button that the answer names, points at it, and goes on to the next one. On the program itself, in English and Hungarian, it found the first button of 85 of 129 answers; most of the others explain a setting deep in a window. It makes no sound and walks about only while the tractor stands |
| The button and its panel | Work in the browser with a made-up machine, and in AgOpenOS |
| Operating the machine | In AgOpenOS since 26.12.31.1: 20 things such as steering, sections, a turn, the line and a flag, by a word, by typing or at a touch, in all 33 languages. When it did not hear well it asks first, and it says "done" only when the program itself says so. Written, in no release, 17 more: the simulator on and off, its tractor off and stopped, one section by its number, the rows that are skipped in a turn, tram lines, always the nearest line, the line back to its place, and the map nearer, farther, from above and tilted. Tried in AgOpenWeb itself with its simulator, not on a tractor: [PLAN-DEEDS.md](docs/PLAN-DEEDS.md) |
| Reading aloud | In AgOpenOS since 26.12.29: a spoken question is answered aloud, any other at a touch, in all 33 languages, on the machine alone. 22 languages have a voice that was taught by native speakers. A recogniser understands the made voices about as well as people; of people only one Hungarian heard them, and none in a cab: [PLAN-VOICE.md](docs/PLAN-VOICE.md) |
| Small talk | Written, in no release: 25 things such as a greeting, thanks, a joke, a long day alone, each answered in a few ways |
| Free answers | None yet. Which small language model could run on the machine itself, beside the steering, is being tried: [PLAN-ASSISTANT.md](docs/PLAN-ASSISTANT.md) |
| Built into AgOpenOS | Since 26.12.27.1. In a virtual machine every check of it passes; not yet tried on a real terminal. How it is done: [AGOPENOS.md](docs/AGOPENOS.md) |

No native speaker has checked the texts. Nothing has been tried in a real cab.

## Try it

`python demo/demo.py` and http://localhost:5190/?lang=hu in a browser: a made-up machine to set by hand, and Agronika's sign at the left. It is reached from this computer only.
AgOpenOS and AgOpenWeb must be beside this folder: the names of the buttons come from them.

For the voices: `python trial/voices.py get voices hu`, and a file `speech.json` with `{"voices": "voices"}`; then `python demo/demo.py 5190 speech.json`. It needs ONNX Runtime and eSpeak NG,
on Debian the packages `libonnxruntime1.21` and `libespeak-ng1`; elsewhere `"runtime"`, `"espeak"` and `"data"` in the same file say where the two libraries and eSpeak NG's data are.

## Texts

One language is one text file while it is worked on: `python tools/translate.py out hu hu.txt`, change it, `python tools/translate.py in hu hu.txt`. It says what is wrong before
anything is written. `show hu` prints every answer with the real names in it.

## Tests

`python tests/parts.py` (Python 3, nothing else needed; several parts at once; those of the made noise need `numpy`), `node --test tests/cloud.test.mjs tests/listen.test.mjs tests/drive.test.mjs tests/mind.test.mjs tests/deeds.test.mjs` and `node tests/panel.mjs` (Node 24, Chrome). The orders in AgOpenWeb itself, without a network (.NET 10): `bash real/take.sh && dotnet build real/real.csproj -c Release && node real/deeds.mjs`. With AgOpenOS and AgOpenWeb beside this folder
the names of buttons and the program's messages are checked against them, too.

Licence: Apache 2.0.
