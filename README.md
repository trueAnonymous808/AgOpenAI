# AgOpenAI

A helper for the farmer on the terminal of [AgOpenOS](https://github.com/trueAnonymous808/AgOpenOS): ask it aloud, type, or touch a ready question,
in your own language. It explains and shows. It never steers, switches or changes a setting.

**It is being built and can not be used yet.** What it will be: [DESIGN.md](docs/DESIGN.md).

| Part | State |
|---|---|
| Ready questions | 123, in English and Hungarian, checked against the source of both programs. The other 31 languages still get the English answers |
| Finding the answer without internet | Works: of 123 questions written by somebody else, 113 (English) and 117 (Hungarian) have the right one among the three it offers |
| "Why does it not steer?" | The rules are written and tested with made-up states; not yet joined to the program's page |
| Understanding speech | Measured with made voices and made noise: [TRIAL.md](docs/TRIAL.md) |
| The "?" and its panel | Work in the browser with a made-up machine; not yet in AgOpenOS |
| The part on the internet, reading aloud | Not begun |

No native speaker has checked the texts. Nothing has been tried in a real cab.

## Try it

`python demo/demo.py` and http://localhost:5190/?lang=hu in a browser: a made-up machine to set by hand, and the "?" at the left. It is reached from this computer only.
AgOpenOS and AgOpenWeb must be beside this folder: the names of the buttons come from them.

## Tests

`python -m unittest discover -s tests` (Python 3, nothing else needed; those of the made noise need `numpy`). With AgOpenOS and AgOpenWeb beside this folder
the names of buttons and the program's messages are checked against them, too.

Licence: Apache 2.0.
