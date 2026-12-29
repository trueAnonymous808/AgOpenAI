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
| `../ui/drive.js`, `sums.cjs` | What the page makes of a drive: some 160 numbers such as how far the wheels swing round the angle that was asked for. No position, no name. The rig's drives go through the same code |
| `joints.py` | Whether a tape at the joints of three passes tells where the implement runs: invented tractors with a wrong implement's or antenna's place, roll zero or width drive, are measured as a driver would, with the tape's error, get what `../service/aoa/joints.py` proposes, and drive again |
| `teach.py`, `advise.py` | Teach the two, and write `../knowledge/steer.json` and `../knowledge/advise.json`. With `--look` they only tell how well it goes with tractors that were kept back |
| `again.py` | Drives the adviser's tractors again with what it proposes for them: a network that is asked for the best of a thousand settings finds those where it is mistaken, so it has to see what became of its proposals |
| `exam.json`, `exam-answers.json` | 60 tractors with a known fault, written by somebody who did not see how the others are made. Counted once, then looked at: what was missed there made the lessons better, so it proves nothing any more |
| `exam2.json`, `exam3.json` and their answers | 110 and 97 others, each written after that by somebody who saw neither the lessons nor the exams before. Both were looked at since |
| `exam4.json`, `exam5.json` and their answers | 100 and 120 with all steering methods, handed over as real drivers do it, written in the same way. Both were looked at since |
| `exam.py` | Counts the exam with the code that runs on the machine, and drives tractors again with the settings that were proposed |

## How well it does (29 December)

| | |
|---|---|
| The fifth exam: 60 tractors with a fault, 60 sound but not perfect ones, all steering methods, handed over to AutoSteer as real drivers do it | Counted once: 55 of 60 faults, but only 40 of 60 sound ones. 19 of the 20 had a sensor's zero that was 1.1 to 1.8 degrees out, which does nothing on the line. Since then a zero below 2 degrees is no fault: **55 of 60 faults and 59 of 60 sound tractors right**, the right one among the first two in 119 of 120 |
| The same exam with what was released on 28 December | 50 of 60 faults, 23 of 60 sound ones |
| The fourth exam, 100 tractors of the same kind | released: 75 right, 16 of 42 sound ones blamed for something; now 89 and 1 |
| The third exam, under Pure Pursuit, Hybrid and Automatic | released: 93, 82 and 64 of 97; now 92, 88 and 87 |
| Tractors that were kept back, 7981 drives with faults from hardly to be noticed to very strong | 91 % right, sound ones 95 %. Most causes 80 to 99 %; **a roll that is counted the wrong way round only 18 %** ([why](CAUSES.md)) |
| Better settings: 300 tractors that nobody was taught with, set by somebody from well to badly, all steering methods | 59 got a proposal. **56 of them were nearer to the line with it**, 3 further off; in the middle 7.3 cm before and 2.4 cm after |

What went wrong on the way, since it says what the lessons have to be like:

- First exam, 44 of 52 faults: the lessons left gaps between sound and broken.
- Second, 90 of 95 faults, but 7 of 15 sound tractors were blamed for something: every sound tractor of the lessons had been a perfect one. Since then the lessons have tractors "as they are in most yards", too, and what
  does no harm counts as sound.
- Third, 93 of 97. Released with that on 28 December. But every tractor had steered by pure pursuit, had begun its passes straight and close to the line, and AgOpenWeb's new vehicles steer by another method.
- So the lessons were made anew: seven methods, real beginnings, and some U-turns that the program drives. The first ten seconds of each pass are looked at by themselves (`begin...` and `own...` in `../ui/drive.js`): they tell
  how the driver switched on, not what is wrong with the steering. The networks do not see them.
- The fourth exam showed two more faults of the lessons. A sensor's zero that is one degree out had been taught as a fault, though the program learns it. And the inverted roll had been made to count as much as the other
  causes, though there is hardly a sign of it: it was seen in sound tractors on slopes.
- The fifth showed that the first of the two was only half mended. How far a sensor's zero is out need not be guessed by a network: it is the angle that keeps the tractor straight. It is a plain rule now. No exam is left
  that was not looked at.
- One proposal in 29 had set the motor's smallest power above its greatest. It now stays below 60 % of it.

All of it is the simulator. A real tractor has more than one thing wrong at a time, and faults that nobody thought of.

## What a tape says of the joints

An implement that runs beside the place that is set for it shows on no screen. The driver measures the joints left and right of the middle one of three passes; `joints.py` does the same with made-up tractors
(implement, antenna and width mostly less than 12 cm off, half of them not at all, the roll's zero up to 1.5 degrees, with 1 cm of the tape's error), and `../service/aoa/joints.py` works it out.

| | |
|---|---|
| How far off the reckoning is, 110 tractors: in 19 of 20 cases less than | 3.8 cm to the side at one place, 2.5 at two, 1.9 at three; for the distance of the passes 4.7, 3.4 and 2.4 |
| The offset it proposed, other tractors that were driven again with it | 82 proposals, **76 made the joints more even**: the two halves of 46 and 36 from 11.5 to 1.6 cm and from 8.6 to 1.5 in the middle. Six made them up to 1.3 cm more uneven: tractors that steer so unsteadily that no three places tell much |
| The overlap that it tells, but never sets | 41, of which 37 made the distance of the passes more even: from 4.7 to 0.7 cm and from 6.2 to 1.3. Three of the other four were good before and got 2 to 3.4 cm worse |
| Places too different to say anything | 6 of 126 |

A roll that is counted the wrong way round does not show so on an even slope: every pass lies beside to the same side, and the joints are even. Therefore the second card, which asks which side of the leaning tractor is lower.
What the screen itself shows of a tractor that always runs beside the line happened in only two of these tractors; how that is counted is worked out and tested, but not driven.

## From nothing

```bash
steer/take.sh && (cd steer && dotnet build -c Release -m:2)           # the rig, see RIG.md
python steer/make.py 60 100 cases.json                                 # 60 tractors from number 100 on, 7 drives each; with --sets for the adviser, 6 drives each
trial/work/rig/rig.exe cases.json drives --jobs 4                      # about 4 minutes
node steer/sums.cjs drives trial/work/steer/sums1.jsonl --clear        # sets1.jsonl for those with other settings; as many chunks as one has patience for
trial/work/venv/Scripts/python steer/teach.py trial/work/steer         # needs numpy and torch
trial/work/venv/Scripts/python steer/advise.py trial/work/steer
python steer/again.py trial/work/rig/rig.exe trial/work/steer 15 24      # what became of its proposals, for sets15 to sets24; then steer/advise.py once more
python steer/exam.py faults trial/work/rig/rig.exe trial/work/steer/exam exam5
python steer/exam.py faults trial/work/rig/rig.exe trial/work/steer/exam exam3 6     # an earlier one, steered by Automatic
python steer/exam.py settings trial/work/rig/rig.exe trial/work/steer/prove 300 931000
python steer/joints.py trial/work/rig/rig.exe trial/work/joints 72 500     # the tape, 72 tractors from number 500 on, a minute and a half
python steer/exam.py sample trial/work/rig/rig.exe trial/work/steer/sample && WRITE=1 node --test tests/drive.test.mjs
```
