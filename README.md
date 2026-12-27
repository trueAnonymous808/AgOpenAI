# AgOpenAI

A helper for the farmer on the terminal of [AgOpenOS](https://github.com/trueAnonymous808/AgOpenOS): ask it aloud, type, or touch a ready question,
in your own language. It explains and shows. It never steers, switches or changes a setting.

**It is being built and can not be used yet.** What it will be: [DESIGN.md](docs/DESIGN.md).

| Part | State |
|---|---|
| Ready questions | 20 of about 100. Ways to ask in 9 languages, answers in English and Hungarian |
| Finding the answer without internet | Works |
| "Why does it not steer?" | The rules are written and tested with made-up states; not yet joined to the program's page |
| Understanding speech | Measured with made voices and made noise: [TRIAL.md](docs/TRIAL.md) |
| The panel, the part on the internet, reading aloud | Not begun |

No native speaker has checked the texts. Nothing has been tried in a real cab.

## Tests

`python -m unittest discover -s tests` (Python 3, nothing else needed; those of the made noise need `numpy`). With AgOpenOS and AgOpenWeb beside this folder
the names of buttons and the program's messages are checked against them, too.

Licence: Apache 2.0.
