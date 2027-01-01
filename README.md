# AgOpenAI

<img src="docs/sign.svg" width="72" align="right" alt="Agronika's sign">

A helper for the farmer on the terminal of [AgOpenOS](https://github.com/trueAnonymous808/AgOpenOS): touch a ready question or type your own,
in your own language. It explains and shows. The newest version, in no release yet, also does what you ask for: "switch the steering on", "five centimetres to the right". It never does anything by itself, and changes a setting of the steering only when you touch the button for it.

**It is in AgOpenOS since [26.12.27.1](https://github.com/trueAnonymous808/AgOpenOS/releases/tag/v26.12.27.1), behind Agronika's own sign at the left, the one in the picture.** Up to 26.12.31 it was a "?". It works without internet. Free questions and what is wrong with the steering are in it since [26.12.28.1](https://github.com/trueAnonymous808/AgOpenOS/releases/tag/v26.12.28.1). Asking aloud, being answered aloud and its name are written, but not in AgOpenOS yet: [DESIGN.md](docs/DESIGN.md).

| Part | State |
|---|---|
| Ready questions | 126, in all 33 languages of AgOpenOS. The English answers are checked against the source of both programs; every name of a button comes from them |
| Finding the answer without internet | In AgOpenOS, where the network below is not there: looks for the words; in nine of ten questions the right answer is among the three it offers: [TRIAL.md](docs/TRIAL.md) |
| Understanding free words | In AgOpenOS since 26.12.28.1: a network of our own teaching in the page. The first answer is right in 97 of 100 questions that it had never seen, in no language in less than 93; it keeps the conversation (93 of 100 second questions) and says when it does not know (97 of 100): [PLAN-MIND.md](docs/PLAN-MIND.md) |
| "Why does the tractor weave?" | In AgOpenOS since 26.12.28.1: from how the tractor drove it tells which of 20 causes is the likeliest (55 of 60 made-up faults, and 59 of 60 sound tractors left in peace; what is in 26.12.28.1 is weaker, above all under the steering method Automatic) and proposes better settings (56 of 59 made-up tractors were nearer to the line with them). In the simulator only: [steer/README.md](steer/README.md) |
| What a tape says of the joints | Written, in no release: the driver measures the joints of three passes, types or says the numbers, and it works out how far beside the implement runs, sets the offset at a touch, and tells how much too far apart the passes lie. In the simulator, with a tape's error, 76 of 82 made-up tractors had more even joints with the offset it proposed, the other six were up to 1.3 cm more uneven (in the middle about 10 cm uneven before, 1.6 after). No real field yet: [steer/README.md](steer/README.md) |
| Called by its name, "Agronika" | Written, in no release, and off until the driver switches it on: in made cab noise it answers 95 of 100 calls in Hungarian and English, 89 in German, 100 in Polish, 90 in Ukrainian; other people open it less than once in an hour of talk. Made voices only: [PLAN-NAME.md](docs/PLAN-NAME.md) |
| "Why does it not steer?" | Looks at what the program says at that moment. Tested with made-up states and in a virtual machine |
| What the tractor check and the self-tuning found | In AgOpenOS since 26.12.28.1: three questions tell it in the driver's language, and a silent dot on the button shows that there is something new. It sets nothing. Tested with made-up findings only |
| Asking by voice | Written, in no release: touch a button and speak. On the machine itself, without internet, in 5 languages; with the internet 2 more, and weak machines. Tried on a laptop with made voices only; a tablet, a real microphone, a real cab and Cloudflare are untried: [TRIAL.md](docs/TRIAL.md), [AGOPENOS.md](docs/AGOPENOS.md) |
| The button and its panel | Work in the browser with a made-up machine, and in AgOpenOS |
| Operating the machine | Written, in no release: 20 things such as steering, sections, a turn, the line and a flag, by a word, by typing or at a touch, in all 33 languages. When it did not hear well it asks first, and it says "done" only when the program itself says so. Tried in AgOpenWeb itself with its simulator, not on a tractor: [PLAN-DEEDS.md](docs/PLAN-DEEDS.md) |
| Reading aloud | Written, in no release: a spoken question is answered aloud, any other at a touch, in all 33 languages, on the machine alone. 22 languages have a voice that was taught by native speakers. A recogniser understands the made voices about as well as people; of people only one Hungarian heard them, and none in a cab: [PLAN-VOICE.md](docs/PLAN-VOICE.md) |
| Free answers from the internet | Not begun |
| Built into AgOpenOS | Released in 26.12.27.1 and 26.12.28.1. In a virtual machine every check of it passes; not yet tried on a real terminal. How it is done: [AGOPENOS.md](docs/AGOPENOS.md) |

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

`python -m unittest discover -s tests` (Python 3, nothing else needed; those of the made noise need `numpy`), `node --test tests/cloud.test.mjs tests/listen.test.mjs tests/drive.test.mjs tests/mind.test.mjs tests/deeds.test.mjs` and `node tests/panel.mjs` (Node 24, Chrome). The orders in AgOpenWeb itself, without a network (.NET 10): `bash real/take.sh && dotnet build real/real.csproj -c Release && node real/deeds.mjs`. With AgOpenOS and AgOpenWeb beside this folder
the names of buttons and the program's messages are checked against them, too.

Licence: Apache 2.0.
