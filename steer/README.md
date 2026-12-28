# What is wrong with the steering, and what would serve it better

"Why does it weave?" is answered from how the tractor drove in the last five minutes. Two sets of very small networks, taught here from nothing, do it: one finds the likeliest of 20
causes ([CAUSES.md](CAUSES.md)), the other expects how far from the line the tractor would stay with other settings. They run in plain Python in the helper's service, on the machine,
without internet, in a few hundredths of a second.

**They were taught with invented tractors only**, under the guidance program's real steering code ([RIG.md](RIG.md)). No real tractor has been looked at yet. That is why the helper
says when it is not sure, names what else it may be, and sets nothing without the driver's touch.

| File | What it does |
|---|---|
| `rig.csproj`, `*.cs` | The rig: AgOpenWeb's own guidance in one process with a simulated tractor, module, receiver and field. No network |
| `make.py` | Invents tractors: sound ones, the same with small things that do no harm, with one thing wrong, with other settings |
| `../ui/drive.js`, `sums.cjs` | What the page makes of a drive: some 180 numbers such as how far the wheels swing round the angle that was asked for. No position, no name. The rig's drives go through the same code |
| `teach.py`, `advise.py` | Teach the two, and write `../knowledge/steer.json` and `../knowledge/advise.json`. With `--look` they only tell how well it goes with tractors that were kept back |
| `again.py` | Drives the adviser's tractors again with what it proposes for them: a network that is asked for the best of a thousand settings finds those where it is mistaken, so it has to see what became of its proposals |
| `exam.json`, `exam-answers.json` | 60 tractors with a known fault, written by somebody who did not see how the others are made. Counted once, then looked at: what was missed there made the lessons better, so it proves nothing any more |
| `exam2.json`, `exam3.json` and their answers | 110 and 97 others, each written after that by somebody who saw neither the lessons nor the exams before. The second was looked at in the same way; the third was counted once |
| `exam.py` | Counts the exam with the code that runs on the machine, and drives tractors again with the settings that were proposed |

## How well it does (28 December)

| | |
|---|---|
| The third exam, counted once: 57 tractors with a fault, 40 sound but not perfect ones | **56 of 57 faults and 37 of 40 sound tractors right**; the right one is always among the first two |
| Tractors that were kept back, 8600 drives with faults from hardly to be noticed to very strong | 95 % right; weakest are play (88 %), jumps of the sensor, rough ground and a bad heading (90 %) |
| Better settings: 200 tractors that nobody was taught with, set by somebody from well to badly | 117 got a proposal. **113 of them were nearer to the line with it**, 1 clearly further off; in the middle 6.1 cm before and 2.3 cm after |

It took three exams. In the first 44 of 52 faults were found; its misses showed that the lessons left gaps between sound and broken. In the second it was 90 of 95 faults, but 7 of 15 sound
tractors were blamed for something: every sound tractor of the lessons had been a perfect one. Since then the lessons have tractors "as they are in most yards", too, and what does no harm
counts as sound. What sound means (within 5.5 cm, wheels that do not swing) was told to the writer of the third exam; how the lessons are made was not.

All of it is the simulator. A real tractor has more than one thing wrong at a time, and faults that nobody thought of.

## From nothing

```bash
steer/take.sh && (cd steer && dotnet build -c Release -m:2)           # the rig, see RIG.md
python steer/make.py 60 100 cases.json                                 # 60 tractors from number 100 on, 7 drives each; with --sets for the adviser, 6 drives each
trial/work/rig/rig.exe cases.json drives --jobs 4                      # about 4 minutes
node steer/sums.cjs drives trial/work/steer/sums1.jsonl --clear        # sets1.jsonl for those with other settings; as many chunks as one has patience for
trial/work/venv/Scripts/python steer/teach.py trial/work/steer         # needs numpy and torch
trial/work/venv/Scripts/python steer/advise.py trial/work/steer
python steer/again.py trial/work/rig/rig.exe trial/work/steer 15 24      # what became of its proposals, for sets15 to sets24; then steer/advise.py once more
python steer/exam.py faults trial/work/rig/rig.exe trial/work/steer/exam exam3
python steer/exam.py settings trial/work/rig/rig.exe trial/work/steer/prove 200 920000
python steer/exam.py sample trial/work/rig/rig.exe trial/work/steer/sample && WRITE=1 node --test tests/drive.test.mjs
```
