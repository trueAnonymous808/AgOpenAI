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
