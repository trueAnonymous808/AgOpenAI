# Plan: a helper that understands

**Goal** (the owner, 28 December): Agronika is to become a helper that deserves the word AI, taught by ourselves, on the farmer's machine, without internet. Seven points, each with
a measure that was written down before anything was taught:

| | What | Good enough when | Measured with |
|---|---|---|---|
| 1 | **Hears** its name | In cab noise at least 9 of 10 calls noticed in hu, en, de, pl, uk; wakes at most twice an hour by mistake | `listener/measure.py`, [PLAN-NAME.md](PLAN-NAME.md) |
| 2 | **Understands** what is asked in free words | The first answer is right in 9 of 10, in **each** of the 33 languages | 126 questions in each language, 4,158 in all; with the subjects added since then 2,000 more |
| 3 | **Talks**: keeps what was said before | 8 of 10 questions that only make sense after the last answer | 12 in each language |
| 4 | **Is honest**: says when it does not know | 9 of 10 questions that no entry answers | 14 in each language |
| 5 | **Reasons**: finds the cause from the state and the measured steering | 45 of 50 made-up faults | Made by a simulated tractor with that fault |
| 6 | **Helps the steering**: proposes a setting and proves it | The distance from the line is smaller in the simulator; nothing is set without the driver's touch | The same simulated tractor |
| 7 | **Is quick** and does not disturb | An answer within 3 seconds; the steering not measurably later | On few and slow cores |

What does not change: free, no registration, nothing leaves the machine, it speaks only when it is asked, and the answers stay the ready ones, checked against the programs' own sources.
So it can choose the wrong answer, but it can not invent one.

## The exam

The questions of 2 to 4 were written for this by writers who had seen what the entries answer, but none of the sentences that the program is taught with. They are looked at only to
count. What is chosen (a limit, a size, when to stop) is chosen with the older questions in `trial/questions-all.json` and `trial/questions-third.json`, 1,554 in all.
Where a good human helper could rightly give another answer too, the writer named it beforehand, and it counts as right. The numbers are given with that and without.

126 questions tell a share of 90 % to about five more or less. So a language at 88 may be as good as one at 92; the table shows them all.

## Points 2 to 4: how it was taught, and how it did

**What it is.** A network that reads 33 languages, eight layers deep, 58 MB, in a thread of its own in the page (`ui/mind.js`, plain JavaScript). It says for a sentence, together with the
question that was answered before it, which of 768 things is meant: one of the 765 entries, "nothing that I know", "that did not help", or "say that again". So it chooses among checked answers
and can not make one up.

What follows down to "With 504 subjects" was measured with the 126 entries of 26.12.28.1 to 26.12.31.1, a network of 44 MB.

**What it learnt from.** 109,000 sentences that were written for it in all 33 languages ([WAYS.md](../mind/WAYS.md), [MORE.md](../mind/MORE.md)), with typing mistakes, missing accents and small
letters put in on the way. It began as [multilingual-e5](https://huggingface.co/intfloat/multilingual-e5-small) (Microsoft, MIT), which knows the languages and nothing of tractors. Two bigger
networks were taught first, one of 12 layers and twice as wide, one of 12 layers. The small one learnt the sentences, and from what the big ones made of them, and of as many sentences
that were mixed from pieces. That last step made the difference:

| Way | Asked, first answer right | Languages under 90 | Does not know, and says so | Second question |
|---|---|---|---|---|
| The search for words, as in 26.12.27.1 | 68.8 % | all 33 | - | - |
| First: six layers, fewer lessons | 92.5 % | 6 | 78.0 % | 74.6 % |
| Eight layers, all lessons, mixed sentences | 96.8 % | none, the least is Lithuanian with 93 | 97.1 % | 89.8 % |
| **The same, and lessons that ask why** | **97.5 %** | **none**, the least is Slovak with 93 | **97.3 %** | **92.9 %** |

The exam, as said above: 4,156 questions, 451 that nothing answers, 393 that lean on the answer before. It was counted once for each way. With one of three answers offered the right one is
among them in 99.6 %. The exam is no copy of the lessons: of the 2,988 questions that share the fewest letters with any lesson 96.3 % are right, too. What was chosen (how readily it says that
it does not know, from which share on it answers at once) was chosen with lessons that were kept back, on which it does worse than in the exam: 88, 91 and 85 %. They are the harder ones,
written about what lies close together, and only one answer counts.

**Asked why.** "Why does the tractor weave?" was mixed up with "Why does it not steer?", because hardly any lesson asked why. So 167 such sentences were written for each language
([WHY.md](../mind/WHY.md)), and by others, who saw none of them, an exam of 45 questions and 10 that nothing answers (`mind/exam/why.json`). Of 1,485 the first answer was right in 84.4 % before
(27 languages under 90) and is in **93.9 %** now (Spanish and Latvian have 89); one of three in 99.5 %. Of 326 that nothing answers 96.0 % are told so.

**With 504 subjects.** On 1 January 2027 the network was taught anew, with what was written since: fitting, the box, soil, crops, weather, the household of a farm, and company
([WIDE.md](../mind/WIDE.md)). Its exam got 1,972 questions on the new subjects, 385 that nothing answers although they sound alike, and 261 that lean on the answer before (`mind/exam/wide.json`), by writers who saw
none of the lessons. In no release yet.

| | 126 subjects | **504 subjects** |
|---|---|---|
| The older questions, 4,156: first answer right | 97.5 % | **96.4 %**, in no language under 90 (Slovenian) |
| one of three | 99.6 % | 99.4 % |
| Those on the new subjects, 1,972: first answer right | - | **92.0 %**; 8 languages are under 90, the least are Tamil and Vietnamese with 82 |
| one of three | - | 97.8 % |
| Asked why, 1,485 | 93.9 % | 93.7 % |
| Leans on the answer before: older, 393, and new, 261 | 92.9 % | **91.9 %** and 91.2 % |
| Nothing answers it, and it says so: older, 306, why, 264, and new, 385 | 97.3 % of the older and others | 91.8 %, 88.3 % and 95.3 % |

So four times as many subjects cost one in a hundred of the old ones, and it more often names a subject where it should say that it has none: of these 955 questions 24 got a wrong answer at once. The eight languages are to
get more lessons. In the page an answer takes about half a second on a laptop, the slowest 1.2.

**With 765 subjects.** The same evening 261 more came in: the animals of a farm, garden, orchard and vineyard, household, health, workshop, and why things in nature are as they are. The network was
taught anew with all of them, nearly four hours on the laptop. In the same exam:

| | 504 subjects | **765 subjects** |
|---|---|---|
| The older questions, 4,156: first answer right | 96.4 % | **96.0 %**, in no language under 90 (Slovenian) |
| one of three | 99.4 % | 99.4 % |
| The 1,972 of `exam/wide.json`: first answer right | 92.0 % | **92.5 %**; 5 languages are under 90, the least are Tamil and Vietnamese with 82 |
| Asked why, 1,485 | 93.7 % | 92.6 % |
| Leans on the answer before: older, 393, and newer, 261 | 91.9 % and 91.2 % | 92.9 % and 88.5 % |
| Nothing answers it, and the network says so: older, 285, why, 218, and newer, 385 | 91.8 %, 88.3 % and 95.3 % | 93.3 %, **75.2 %** and 93.5 % |
| The same as the page does it (see below): told so, and answered wrongly at once | 92 % and 24 of 955 | 92 % and 25 of 888 |

What got worse are the questions that ask why and that nothing answers: many of them are about the kitchen, the house and the cow, where it knows something now and did not before. Half of these guesses are
so unsure that the page does not say them, but 17 of the 218 got a wrong answer at once; in the other two groups it was 8 of 670. They need more lessons. There are fewer
such questions in the exam than there were because the new subjects answer some: how long to boil an egg, why the evening sky is red. 19 were found only by looking at what the network had answered (10 have an
answer, with 9 one could think either); without that correction the row of the network would be 91.1, 71.3 and 93.5 %.

The exam was written before these 261 subjects and has no questions on them. 112 of our own, 72 Hungarian and 40 English, written by one who knew the names of the subjects and the lessons of ten of them: 103 got the
right first answer. That is a small check in two languages, not an exam.

**What the page does with it.** With a share of 50 % or more it answers at once and names what else may be meant; with less it asks "which do you mean?". Under 30 % it says that it does not know that, and names what lies nearest: of
the lessons that were kept back the right one was among the three that it would have offered in 69 % from 30 to 40 %, and in 39 % below.

**Said aloud.** The questions of the [trial of speech](TRIAL.md), 20 in each language, each said in five ways by made voices in the noise of a cab at work, as the machine's own recogniser wrote them down with its
mistakes in them. Of 100, the first answer is right (the search before, now), and the right one is among three:

| | Hungarian | English | German | Polish | Ukrainian | Romanian |
|---|---|---|---|---|---|---|
| The search for words, first answer | 75 | 82 | 61 | 77 | 71 | 54 |
| **The network, first answer** | **89** | **98** | **97** | **99** | **93** | **76** |
| The network, among three | 94 | 100 | 99 | 99 | 95 | 94 |
| In a loud old cab, first answer | 63 | 93 | 45 | 90 | 74 | 44 |

Romanian had 81 before the lessons that ask why; the others have as much as then or more. What is missing in the loud old cab the recogniser did not understand. "The clock is wrong" counts as right with the answer about the clock, too, which there was not yet when the questions were written.

**What this does not tell.** All sentences, those of the exam too, were written by a program, not said by farmers; no native speaker has read them. Sentences as a recogniser writes them
down in a loud cab are harder. A second question has 12 sentences in each language: Estonian, Finnish, Turkish and Brazilian Portuguese had 9 of 12 right.

## Point 1: its name

Of 100 calls in cab noise it answers 95 in Hungarian, 95 in English, **89 in German**, 100 in Polish and 90 in Ukrainian, and other people open it 0.8 times in an hour in which they talk without a
pause. So German misses the nine of ten by one, in a second count of other calls by three. The way there and the numbers: [PLAN-NAME.md](PLAN-NAME.md).

## Points 5 and 6: the steering

**What it is.** The page sums up how the tractor drove (`ui/drive.js`: some 180 numbers, none of them a place or a name). Small networks in plain Python (`service/aoa/steer.py`) tell from them
which of 20 causes is the likeliest, and which settings would hold the line better. They were taught with invented tractors under the guidance program's own steering code
([steer/RIG.md](../steer/RIG.md), [steer/README.md](../steer/README.md)).

| | Goal | Measured |
|---|---|---|
| Finds the fault | 45 of 50 | **56 of 57** in the third exam, and 90 of 95 in the second, each counted once |
| Leaves a sound tractor alone | - | 37 of 40 in the third exam; 8 of 15 in the second, before the lessons were made anew |
| Proposes settings that hold the line better | A smaller distance in the simulator | 117 of 200 new tractors got a proposal; **113 were nearer to the line with it**, 1 clearly further off; in the middle 6.1 cm before, 2.3 cm after |
| How long it takes | 3 seconds | 9 ms for the cause, 69 ms for the settings |

Nothing is set without the driver's touch, and one touch puts the old settings back.

## Point 7: quick, and out of the way

`node tests/panel.mjs --steering <rig>`: the guidance program's own steering code keeps to the clock, two hundred rounds a second for a minute, while the helper is asked without a pause, listens
for its name, and the recogniser writes down a sentence every ten seconds. Everything ran on so many processors (threads) of a laptop. As on the terminal the steering goes before the others.

| | Rounds more than 10 ms late, of 12,100 | More than 50 ms | The latest | Typed question to answer |
|---|---|---|---|---|
| Four processors, the steering alone | 1 | 0 | 10 ms | |
| beside the page, nobody asks | 2 | 0 | 15 ms | |
| **the helper asked without a pause** | **2** | **0** | **13 ms** | 0.4 to 1.1 s, all within 2.1 |
| Two processors, the steering alone | 30 | 0 | 27 ms | |
| beside the page, nobody asks | 75 | 0 | 39 ms | |
| **the helper asked without a pause** | **36** | **5** | **74 ms** | 0.5 s, all within 2.3 |

- With four processors nothing can be measured. With two, five rounds in a minute came later than without it: there the page can stop listening while AutoSteer is on (`deaf`, [AGOPENOS.md](AGOPENOS.md)).
- **Without going first** the steering was disturbed on four processors, too: 28 rounds more than 50 ms late instead of 2. So `CPUWeight` and `Nice` of the two services must stay as they are.
  Windows is stricter about who goes first than Linux is; the real terminal has to show it.
- Asked aloud, writing down the sentence comes on top: 0.7 s on the whole laptop, 1 to 4 s on four processors and 2.6 s on two for half of the sentences. So on a weak machine an answer to
  a spoken question can take longer than the three seconds. Once, with other programs at work, it took 40 s; the service gives up after 25.
