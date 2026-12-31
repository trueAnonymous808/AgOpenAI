# Plan: calling the helper by its name

**Goal:** "Hey Agronika, why does it not steer?", said at any time, with nothing held down and no panel open. The owner chose the name and the way on 28 December.

## How it works

1. **A listener in the page** (`ui/listen.js`, beside the page's own work; its numbers are in `ui/agronika.json`): a very small network that knows one word only. It keeps the last two
   seconds of sound in memory and nothing else. It may be mistaken now and then, but it should miss little. It also tells whether somebody speaks, so that the end of a question is
   noticed in a noisy cab, too.
2. When it thinks that the name was said, the "?" lights up and the page records until the driver is silent, 15 seconds at most, with the two seconds before it.
3. **The machine's recogniser** writes the sentence down, and `service/aoa/name.py` looks at it a second time. Three things count together: how near to the name the beginning of the
   sentence is, how sure the listener was, and how clearly the rest is a question that the helper knows (`ui/mind.js`). In the noise the recogniser makes "Hey a kamika" of the name, but
   people who talk of something else hardly ever ask how to load a field. If it is not enough, the recording is dropped and nothing is shown. If it is, what stands behind the name is
   answered like any question, and the panel opens with it.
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
  Who has spoken once finds the microphone open with the panel, so that what is said together with the touch is not lost either.

## Measured first: the name in the text alone (28 December)

`trial/name.py`: four questions, five ways of speaking each, with "Hey Agronika" before them, by made voices and made cab noise, heard by the recogniser of the tablet.

| 20 each | hu | en | de | pl | uk | ro |
|---|---|---|---|---|---|---|
| Name found, quiet | 20 | 20 | 18 | 20 | 20 | 20 |
| Name found, cab | 19 | 20 | 18 | 20 | 20 | 19 |
| Name found, loud | 6 | 17 | 11 | 19 | 19 | 15 |
| Name found and right entry among three, cab | 17 | 19 | 16 | 20 | 20 | 15 |

In 52,528 other sentences (what the recogniser wrote down of the trial's questions, and the ready questions and answers in 33 languages) the name was "found" 96 times, most often in
words such as "hranica" and "grafika". These would also have to deceive the listener first. The limit was chosen on these same sentences, so it is a little flattered.
The text alone was not enough: see below.

## The listener: how it is taught

| What | From where | Size |
|---|---|---|
| Teaching program | PyTorch for the graphics card, from pytorch.org | 2.5 GB and small helpers |
| The name, in many voices | Piper: 21 voices of 17 languages, one of them with 109 speakers, and 160 mixed voices of Kokoro, each only if its own licence allows it ([listener/README.md](../listener/README.md)) | 2 GB |
| People who say other things | FLEURS, read sentences in 32 languages, CC-BY-4.0: the first 90 MB of each for teaching, 100 MB of other people for measuring | 6 GB |
| Cab noise | made (`listener/sound.py`; for measuring another one, `trial/noise.py`), until there is a recording of a real cab | - |

- Voices and speakers that it is tested with are never among those it is taught with, and neither are the FLEURS speakers.
- Not used: the ready features of openWakeWord and what is taught with them, because their data are for non-commercial use only.
- It runs in plain JavaScript, tested with Node on the same sounds as in Python. No library, no server.

**It is good enough when**, in the cab's noise, nine of ten calls are answered in every language that the machine hears, and the helper opens at most twice in an hour in which other people
talk without a pause. And when it needs less than 3 % of one core of the tablet.

## Measured: the whole way (28 December)

`listener/whole.py`: "Hey Agronika" and a question, 100 for each language, said by voices that nothing was taught with, in cab noise that nothing was taught with; the listener in the page,
the recogniser of the tablet, the second look. And 17.9 hours of other people in 32 languages, in the same noise.

| Of 100 calls answered | hu | en | de | pl | uk |
|---|---|---|---|---|---|
| Quiet | 100 | 97 | 90 | 100 | 86 |
| **Cab** (speech 8 dB over the noise) | **95** | **95** | **89** | **100** | **90** |
| Loud old cab (as loud as the speech) | 76 | 63 | 64 | 100 | 91 |

Other people opened it 0.8 times in an hour; the listener woke the recogniser 30 times in that hour, and nothing was shown for the other 29.

- The second look also asks how clearly it is a question that the helper knows, so the numbers move with the network that understands. With the one before (without the lessons that ask why)
  Hungarian and English had 97 in the cab, and other people opened it 0.7 times in an hour.
- The rule and the limit were chosen with other calls (those give 97, 93, 86, 100 and 91 in the cab, and 1.2 an hour); the talk is the same both times. **German is just below the nine of
  ten**: of 200 calls 88 % were answered. Seven in a hundred are not noticed, and five more are written down so badly that neither the name nor the question is left.
- "Hey Agronika" is heard better than the name alone: of the calls in the cab that the listener missed most had nothing before the name.
- The end of the question is noticed within 2 seconds in 96 of 100 in the cab, and 2 are cut off. In the loud cab it is late in 19 of 100.
- The first, smaller listener (74,000 numbers, now 309,000) with the name in the text alone: 78, 72, 67, 95 and 92.
- One voice for each language, but for English, is little: another German may be heard better or worse.
- It takes 2 % of one core of a laptop.
- The microphone opened by a touch: whoever spoke at once was not noticed in 37 of 130 questions in the cab, because the listener had nothing behind it yet. It now starts as if it had
  listened to a still room for two seconds; since then all 780 such questions were noticed, and none was cut off.

## With the taught recogniser (31 December)

The recogniser was taught further ([hear/README.md](../hear/README.md)). The same calls and the same talk, made once and written down by both:

| Of 100 calls answered | hu | en | de | pl | uk | Opened by others, 32 languages | the five alone |
|---|---|---|---|---|---|---|---|
| Cab, as it was made | 95 | 95 | 87 | 100 | 82 | 0.95 an hour | 1.0 |
| Cab, taught, the rule as it was (`KNOWN` 4) | 98 | 97 | 92 | 100 | 82 | 1.40 | **3.1** |
| **Cab, taught, `KNOWN` 2.5** | **98** | **97** | **92** | **100** | **82** | **0.73** | **1.0** |
| Loud old cab, as it was made | 80 | 64 | 53 | 99 | 89 | | |
| **Loud old cab, taught, `KNOWN` 2.5** | **81** | **74** | **69** | **100** | **89** | | |

It writes ordinary talk down better, too, so more of it looked like a question that the helper knows; therefore that counts for less now. Every call in the cab that the listener noticed is
answered. What is still missed, the listener misses: in Ukrainian it noticed only 82 this time (90 on 28 December, with other calls; the program of the
made voice now reports a sound that it does not know, which may be why), so Ukrainian is below the nine of ten. The five languages were talked for 2.9 hours only: 1.0 an hour is three times. With the recogniser as it was made and the new rule: 93, 95, 86, 100, 82 in the cab.
- A pause between the touch and the question was not measured then, and it mattered. Asked at once, or half a second, 1.5 or 4 seconds later, 99 of 360 questions in the cab and 116 of 360
  in the loud cab were over before they were asked: the noise sounds a little like speech now and then. Now 0 and 4, because the short silence ends a question only after plain speech, and
  after anything less it takes three seconds. Chosen with Hungarian, German, Ukrainian and English, confirmed with Polish, Romanian, Turkish, Chinese and Tamil. In a still room none was lost.
- A microphone that gives nothing, or next to nothing, for a moment after it is opened: the room that came then was taken for speech. Of 144 questions behind such a beginning 86 were lost, now 2.
  This is only for a question after a touch. While it waited for the name, too, the same rule cost calls with a microphone that gives real zeros where nobody speaks, as some laptops' do: of 222 calls by
  a Hungarian, a German and a Ukrainian voice 189 were heard behind eight seconds of zeros and 176 with zeros between the words, without the rule 208 and 207. Found in AgOpenOS; no release had it.

**Can not be known before a real cab:** the microphone's place, the radio, several people talking, a real diesel.
