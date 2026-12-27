# AgOpenAI

A helper for the farmer on the terminal of [AgOpenOS](https://github.com/trueAnonymous808/AgOpenOS): ask it aloud, type, or touch a ready question,
in your own language. It explains and shows. It never steers, switches or changes a setting.

**It is being built and can not be used yet.** What it will be: [DESIGN.md](docs/DESIGN.md).

| Part | State |
|---|---|
| Ready questions | 123, in all 33 languages of AgOpenOS. The English answers are checked against the source of both programs; every name of a button comes from them |
| Finding the answer without internet | Works. In nine of ten questions the right one is among the three it offers; Tamil and Brazilian Portuguese are weaker: [TRIAL.md](docs/TRIAL.md) |
| "Why does it not steer?" | The rules are written and tested with made-up states; not yet joined to the program's page |
| Understanding speech | Measured with made voices and made noise: [TRIAL.md](docs/TRIAL.md) |
| The "?" and its panel | Work in the browser with a made-up machine; not yet in AgOpenOS |
| The part on the internet, reading aloud | Not begun |
| Built into AgOpenOS | On a trial branch, in no release. In a virtual machine every check of it passes (2026-12-27, `.github/workflows/trial.yml`); not yet tried on a real terminal. How it is done: [AGOPENOS.md](docs/AGOPENOS.md) |

No native speaker has checked the texts. Nothing has been tried in a real cab.

## Try it

`python demo/demo.py` and http://localhost:5190/?lang=hu in a browser: a made-up machine to set by hand, and the "?" at the left. It is reached from this computer only.
AgOpenOS and AgOpenWeb must be beside this folder: the names of the buttons come from them.

## Texts

One language is one text file while it is worked on: `python tools/translate.py out hu hu.txt`, change it, `python tools/translate.py in hu hu.txt`. It says what is wrong before
anything is written. `show hu` prints every answer with the real names in it.

## Tests

`python -m unittest discover -s tests` (Python 3, nothing else needed; those of the made noise need `numpy`). With AgOpenOS and AgOpenWeb beside this folder
the names of buttons and the program's messages are checked against them, too.

Licence: Apache 2.0.
