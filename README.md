# AgOpenAI

A helper for the farmer on the terminal of [AgOpenOS](https://github.com/trueAnonymous808/AgOpenOS): touch a ready question or type your own,
in your own language. It explains and shows. It never steers, switches or changes a setting.

**It is in AgOpenOS since [26.12.27.1](https://github.com/trueAnonymous808/AgOpenOS/releases/tag/v26.12.27.1), behind the "?" at the left.** It works without internet. Asking aloud is written, but not in AgOpenOS yet: [DESIGN.md](docs/DESIGN.md).

| Part | State |
|---|---|
| Ready questions | 126, in all 33 languages of AgOpenOS. The English answers are checked against the source of both programs; every name of a button comes from them |
| Finding the answer without internet | Works. In nine of ten questions the right one is among the three it offers; Tamil and Brazilian Portuguese are weaker: [TRIAL.md](docs/TRIAL.md) |
| "Why does it not steer?" | Looks at what the program says at that moment. Tested with made-up states and in a virtual machine |
| What the tractor check and the self-tuning found | Written, in no release: three questions tell it in the driver's language, and a silent dot on the "?" shows that there is something new. It sets nothing. Tested with made-up findings only |
| Asking by voice | Written, in no release: touch a button and speak. On the machine itself, without internet, in 5 languages; with the internet 2 more, and weak machines. Tried on a laptop with made voices only; a tablet, a real microphone, a real cab and Cloudflare are untried: [TRIAL.md](docs/TRIAL.md), [AGOPENOS.md](docs/AGOPENOS.md) |
| The "?" and its panel | Work in the browser with a made-up machine, and in AgOpenOS |
| Free answers from the internet, reading aloud | Not begun |
| Built into AgOpenOS | Released in 26.12.27.1. In a virtual machine every check of it passes; not yet tried on a real terminal. How it is done: [AGOPENOS.md](docs/AGOPENOS.md) |

No native speaker has checked the texts. Nothing has been tried in a real cab.

## Try it

`python demo/demo.py` and http://localhost:5190/?lang=hu in a browser: a made-up machine to set by hand, and the "?" at the left. It is reached from this computer only.
AgOpenOS and AgOpenWeb must be beside this folder: the names of the buttons come from them.

## Texts

One language is one text file while it is worked on: `python tools/translate.py out hu hu.txt`, change it, `python tools/translate.py in hu hu.txt`. It says what is wrong before
anything is written. `show hu` prints every answer with the real names in it.

## Tests

`python -m unittest discover -s tests` (Python 3, nothing else needed; those of the made noise need `numpy`), `node --test tests/cloud.test.mjs tests/listen.test.mjs tests/drive.test.mjs tests/mind.test.mjs` and `node tests/panel.mjs` (Node 24, Chrome). With AgOpenOS and AgOpenWeb beside this folder
the names of buttons and the program's messages are checked against them, too.

Licence: Apache 2.0.
