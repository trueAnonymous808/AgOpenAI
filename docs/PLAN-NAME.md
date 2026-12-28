# Plan: calling the helper by its name

**Goal:** "Hey Agronika, why does it not steer?", said at any time, with nothing held down and no panel open. The owner chose the name and the way on 28 December.

## How it works

1. **A listener in the page** (`ui/listen.js`, beside the page's own work; its numbers are in `ui/agronika.json`): a very small network that knows one word only. It keeps the last two
   seconds of sound in memory and nothing else. It may be mistaken now and then, but it should miss little. It also tells whether somebody speaks, so that the end of a question is
   noticed in a noisy cab, too.
2. When it thinks that the name was said, the "?" lights up and the page records until the driver is silent, 15 seconds at most, with the two seconds before it.
3. **The machine's recogniser** writes the sentence down, and `service/aoa/name.py` looks whether the name really stands at its beginning. If not, the recording is dropped and nothing
   is shown. If it does, what stands behind the name is looked up like any question, and the panel opens with the answer.
4. The name alone opens the panel and listens for the question.

Touching the microphone button once does the same as the name. The button is no longer held.

## Rules

- Off until the driver has switched it on, with one sentence about what it means: the microphone is open all the time, the sound stays on the machine and is not kept.
- Only where the machine hears by itself (`"speak": "here"`). A false alarm must never send what is said in the cab to the internet. Elsewhere one touch starts it.
- A small sign shows that it listens. One touch switches it off.
- The helper still says nothing unless it was asked, and it opens nothing when the name was not found in the text.
- The steering comes first: AgOpenOS measures it. Where the listener or the recogniser disturbs it, it does not run while AutoSteer is on, and the panel says so (`"steering"`); the same
  where too little memory is free (`"memory"`).
- The microphone button lights up when the first sound has arrived, not when it is touched: from then on nothing is lost.

## Measured: the second look (28 December)

`trial/name.py`: four questions, five ways of speaking each, with "Hey Agronika" before them, by made voices and made cab noise, heard by the recogniser of the tablet.

| 20 each | hu | en | de | pl | uk | ro |
|---|---|---|---|---|---|---|
| Name found, quiet | 20 | 20 | 18 | 20 | 20 | 20 |
| Name found, cab | 19 | 20 | 18 | 20 | 20 | 19 |
| Name found, loud | 6 | 17 | 11 | 19 | 19 | 15 |
| Name found and right entry among three, cab | 17 | 19 | 16 | 20 | 20 | 15 |

In 52,528 other sentences (what the recogniser wrote down of the trial's questions, and the ready questions and answers in 33 languages) the name was "found" 96 times, most often in
words such as "hranica" and "grafika". These would also have to deceive the listener first. The limit was chosen on these same sentences, so it is a little flattered.

## The listener: how it is taught

| What | From where | Size |
|---|---|---|
| Teaching program | PyTorch for the processor, from PyPI | 132 MB and small helpers |
| The name, in many voices | Piper: 21 voices of 17 languages, one of them with 109 speakers, each only if its own licence allows it ([listener/README.md](../listener/README.md)) | 1.6 GB |
| People who say other things | FLEURS, read sentences in 32 languages, CC-BY-4.0: the first 40 MB of each for teaching, 20 MB of other people for measuring | 1.9 GB |
| Cab noise | made (`listener/sound.py`; for measuring another one, `trial/noise.py`), until there is a recording of a real cab | - |

- Voices and speakers that it is tested with are never among those it is taught with, and neither are the FLEURS speakers.
- Not used: the ready features of openWakeWord and what is taught with them, because their data are for non-commercial use only.
- It runs in plain JavaScript, tested with Node on the same sounds as in Python. No library, no server.

**It is good enough when**, in the cab's noise, it misses at most one call in ten in every language that the machine hears, and wakes the recogniser by mistake at most twice in an hour of
other speech; after the second look less than once in ten hours. And when it needs less than 3 % of one core of the tablet.

**Can not be known before a real cab:** the microphone's place, the radio, several people talking, a real diesel.
