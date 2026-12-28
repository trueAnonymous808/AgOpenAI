# Plan: a helper that understands

**Goal** (the owner, 28 December): Agronika is to become a helper that deserves the word AI, taught by ourselves, on the farmer's machine, without internet. Seven points, each with
a measure that was written down before anything was taught:

| | What | Good enough when | Measured with |
|---|---|---|---|
| 1 | **Hears** its name | In cab noise at least 9 of 10 calls noticed in hu, en, de, pl, uk; wakes at most twice an hour by mistake | `listener/measure.py`, [PLAN-NAME.md](PLAN-NAME.md) |
| 2 | **Understands** what is asked in free words | The first answer is right in 9 of 10, in **each** of the 33 languages | 126 questions in each language, 4,158 in all |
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

**What it is.** A network that reads 33 languages, eight layers deep, 44 MB, in a thread of its own in the page (`ui/mind.js`, plain JavaScript). It says for a sentence, together with the
question that was answered before it, which of 129 things is meant: one of the 126 entries, "nothing that I know", "that did not help", or "say that again". So it chooses among checked answers
and can not make one up.

**What it learnt from.** 109,000 sentences that were written for it in all 33 languages ([WAYS.md](../mind/WAYS.md), [MORE.md](../mind/MORE.md)), with typing mistakes, missing accents and small
letters put in on the way. It began as [multilingual-e5](https://huggingface.co/intfloat/multilingual-e5-small) (Microsoft, MIT), which knows the languages and nothing of tractors. Two bigger
networks were taught first, one of 12 layers and twice as wide, one of 12 layers. The small one learnt the sentences, and from what the big ones made of them, and of as many sentences
that were mixed from pieces. That last step made the difference:

| Way | Asked, first answer right | Languages under 90 | Does not know, and says so | Second question |
|---|---|---|---|---|
| The search for words, as in 26.12.27.1 | 68.8 % | all 33 | - | - |
| First: six layers, fewer lessons | 92.5 % | 6 | 78.0 % | 74.6 % |
| **Now: eight layers, all lessons, mixed sentences** | **96.8 %** | **none**, the least is Lithuanian with 93 | **97.1 %** | **89.8 %** |

The exam, as said above: 4,156 questions, 451 that nothing answers, 393 that lean on the answer before. It was counted once for each way. With one of three answers offered the right one is
among them in 99.6 %. The exam is no copy of the lessons: of the 2,988 questions that share the fewest letters with any lesson 96.3 % are right, too. What was chosen (how readily it says that
it does not know, from which share on it answers at once) was chosen with lessons that were kept back, on which it does worse than in the exam: 88, 91 and 85 %. They are the harder ones,
written about what lies close together, and only one answer counts.

**What the page does with it.** With a share of 50 % or more it answers at once and names what else may be meant; with less it asks "which do you mean?". Of what nothing answers 3 in 100 get a
wrong answer at once.

**What this does not tell.** All sentences, those of the exam too, were written by a program, not said by farmers; no native speaker has read them. Sentences as a recogniser writes them
down in a loud cab are harder. A second question has 12 sentences in each language: Estonian, Finnish, Turkish and Brazilian Portuguese had 9 of 12 right.
