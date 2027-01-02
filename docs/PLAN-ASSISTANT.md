# The goal: a helper like a good neighbour

Written on 31 December 2026, from what its user asked for on that day.

**Agronika is to be somebody one can talk to about anything, as one talks to a clever friend who farms, too. Above all it knows the guidance program, the machine and the box. It understands clearly
what is said to it: from anybody, from afar, through a bad microphone, and in loud noise.**

It stays what it is: free, without an account, nothing that is said or driven leaves the machine, and it speaks only when it is asked.

## What it can not be

A large assistant on the internet runs on machines that cost more than a farm. This one runs beside the guidance program on a small computer in a cab, without the internet. It will know less, and
think more slowly, than those. So it is measured by what a farmer needs, and it says so when it does not know something. An answer that was made up is worse than none: somebody may drive by it.

## The points, and how each is measured

| | Point | It is reached when |
|---|---|---|
| 1 | **It understands anybody.** Men and women, young and old, whose voices it was never taught with | of 100 words that 200 such people read out near the microphone, no more than 10 are written wrongly |
| 2 | **From afar, through a bad microphone, in noise** | of 100 orders, 90 are understood from afar, 90 through a bad microphone, 80 in noise that is as loud as the voice; never more than 1 in 200 is taken for another one and done |
| 3 | **It says so when it hears badly**, and does not guess | when the voice drowns in the noise it asks to be told again, nearer; it shows what it heard |
| 4 | **Everything on the map at a word**, in 33 languages | every button that a driver uses during work has its words, is done, and is told back; what is not possible is said, with the reason |
| 5 | **It helps in the simulator, too** | it starts, stops and leaves the simulator at a word, explains there what differs from the real tractor, and tells what was found on the real one |
| 6 | **It knows how it all works, and why** | questions on the wheel angle sensor, antenna, box, valve, motor, wiring and RTK are answered from checked sources, each with its reason |
| 7 | **It helps before and during the installation** | the farmer tells it what is on the tractor, and it says where each part goes, what is on each pin of the plug, and what to test first |
| 8 | **It reads the box** | it tells in plain words what the modules report: sensor, switches, voltage, version, and what is wrong with it |
| 9 | **It can talk about other things**, in free words | a small language model on the machine answers 80 of 100 everyday and farming questions rightly in Hungarian and English, begins within 3 seconds, and does not slow the steering. What cannot be reached is written down here |
| 10 | **It keeps the thread** | "and why?", "the other one", "that did not help" are understood from what was said before |
| 11 | **It sounds like a neighbour** | short, warm, plain, at home in the work. No flattery, no lecture, no pretending to be a person |
| 12 | **It is honest** | what is certain, what is likely, and what it does not know are told apart; wiring, hydraulics and anything that can hurt come only from checked sources |

## Where it stands

| | On 1 January 2027 |
|---|---|
| 1, 2 | Not reached. Of 100 words 14 are written wrongly near the microphone, 34 from afar, 24 through a bad one. Of 100 orders in Hungarian 80 are understood from afar, 93 through a bad microphone, 59 in noise as loud as the voice. Three rounds of teaching came so far; the third gave less than the second. Of 4,080 orders in five languages, under hard conditions, none moved the line or the headland wrongly; in 5 the steering was let go in place of something else, and in 6 "on" was taken for "off" or the other way round. How it was measured: [hear/README.md](../hear/README.md) |
| 4 | 37 things at a word, in all 33 languages, each tried in AgOpenWeb itself with its simulator: [PLAN-DEEDS.md](PLAN-DEEDS.md). Still only by hand: a pass to the left or to the right, holding on to a contour line, the colours, and opening or closing a field |
| 5 | Reached in the simulator of AgOpenWeb, in no release yet |
| 6, 7 | Sensor, box, antenna, valve, motor, plug and first tests are answered, from the drawings and the source of the firmware. On a box in the hand nobody has compared the pins with it |
| 8 | The wheel angle, the tilt, the power to the motor, the sensor that feels the hand, and silence are told in plain words. The voltage, the switches and the version are not yet |
| 9 | Not reached with a free language model, and so none is built in: see below |
| 10 | In writing: 92 of 100 second questions in 33 languages are understood from what was answered before (654 questions). In no release yet: [PLAN-MIND.md](PLAN-MIND.md) |
| 12 | Of 888 questions that nothing answers 92 of 100 are told so, and 25 got a wrong answer at once (with 765 subjects; with 504 it was 24 of 955). What is less sure than 30 % is no longer offered as if it were known |
| 3, 11 | Not measured yet. How it sounds only people can tell |

## Free questions: what was tried

200 questions of a farmer, 100 in Hungarian and 100 in English: farming, everyday things, "why", small talk, and some that nobody can answer. What a right answer has to say was written down first. Every answer was
then read and marked: *right* when all of it was there and nothing in it was false.

| | Right of 100 | Something false in it |
|---|---|---|
| English, Qwen3.5-4B | 40 | 27 |
| English, gemma-4-E4B | 37 | 14 |
| English, Ministral-3-3B | 26 | 54 |
| English, gemma-4-E2B | 25 | 39 |
| Hungarian, asked as it is: gemma-4-E4B | 19 | 43 |
| Hungarian, asked as it is: Qwen3.5-4B | 15 | 63 |
| Hungarian, translated into English and back (MADLAD-400 3B): Qwen3.5-4B | 26 | 33 |
| Hungarian, translated into English and back: gemma-4-E4B | 23 | 22 |

Among the false ones were mouldy hay for horses, boiling the poison out of green potatoes, and a tree felled without a hinge. An answer like that is worse than none, so none of these speaks on the farm. They are slow,
too: the smallest of them, on six cores of a desktop processor, begins after half a second to two seconds and needs 4 to 15 for the whole answer. What is answered instead is what was written and checked beforehand.

A third way was to look the answer up instead of making it up: the 60,000 most read articles of the Hungarian Wikipedia, cut into 593,531 pieces, searched by words and by meaning (multilingual-e5-small, on the machine).
For "when was the battle of Mohács", "above how many degrees is it a fever" or "how does a diesel engine work" the piece that is found says it. But only about 14 of the 100 questions are of that kind: how many days a sow
carries, when to prune a peach, how to sharpen a chain saw or what to do with a bloated cow stands in no encyclopedia, and what is found instead is a mouflon, a wood-cutter's film or a virus. How near a piece is to the question
does not tell the two apart (0.84 to 0.92 for both), so the helper could not know when to be silent. It is not built in either.

**And what is built in.** The same 200 questions, asked of the helper with its 504 checked subjects on 1 January 2027: in Hungarian it answers 14 of 100 at once, and 5 or 6 of these answers are what was asked for; the others lie beside it (how to plant
garlic got the sowing depth of grain). In English it answers 10. To 80 of 100 it says that it does not know, and names what lies nearest. So it is far from the 80 of this point, but no answer was dangerous. How to get nearer: more subjects, chosen by what these questions ask for.

## The order

1. Hearing (points 1 to 3): without it the rest is of no use. How far it is: [hear/README.md](../hear/README.md).
2. The simulator (5).
3. Installation, the box and how it works (6 to 8). Pins and hydraulics are written by hand from the drawings, never by a language model.
4. The rest of the map at a word (4), and the thread (10).
5. Free questions (9). Which models a small machine can carry was tried and measured first, and none was good enough. So what is known grows by checked answers, subject by subject, and the trial is done again when better small models appear.

## Rules that hold for all of it

- Nothing leaves the machine. What is learned from the driver's own voice, if ever, is asked for first and stays there.
- No order is done on a guess. What sounds only like an order is asked back.
- No spoken warnings, no camera, no word unless asked.
- A new point is finished when its measure is written down here, with how it was measured, also when it was missed.
