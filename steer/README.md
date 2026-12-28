# What is wrong with the steering, and what would serve it better

"Why does it weave?" is answered from how the tractor drove in the last five minutes. Two sets of very small networks, taught here from nothing, do it: one finds the likeliest of 20
causes ([CAUSES.md](CAUSES.md)), the other expects how far from the line the tractor would stay with other settings. They run in plain Python in the helper's service, on the machine,
without internet, in a few hundredths of a second.

**They were taught with invented tractors only**, under the guidance program's real steering code ([RIG.md](RIG.md)). No real tractor has been looked at yet. That is why the helper
says when it is not sure, names what else it may be, and sets nothing without the driver's touch.

| File | What it does |
|---|---|
| `rig.csproj`, `*.cs` | The rig: AgOpenWeb's own guidance in one process with a simulated tractor, module, receiver and field. No network |
| `make.py` | Invents tractors: sound ones, the same with one thing wrong, the same with other settings |
| `../ui/drive.js`, `sums.cjs` | What the page makes of a drive: some 150 numbers such as how far the wheels swing round the angle that was asked for. No position, no name. The rig's drives go through the same code |
| `teach.py`, `advise.py` | Teach the two, and write `../knowledge/steer.json` and `../knowledge/advise.json`. With `--look` they only tell how well it goes with tractors that were kept back |
| `exam.json`, `exam-answers.json` | 60 tractors with a known fault, written by somebody who did not see how the others are made. Only for counting |
| `exam.py` | Counts the exam with the code that runs on the machine, and drives tractors again with the settings that were proposed |

## From nothing

```bash
steer/take.sh && (cd steer && dotnet build -c Release -m:2)           # the rig, see RIG.md
python steer/make.py 60 100 cases.json                                 # 60 tractors from number 100 on, 5 drives each; with --sets for the adviser, 6 drives each
trial/work/rig/rig.exe cases.json drives --jobs 4                      # about 4 minutes
node steer/sums.cjs drives trial/work/steer/sums1.jsonl --clear        # sets1.jsonl for those with other settings; as many chunks as one has patience for
trial/work/venv/Scripts/python steer/teach.py trial/work/steer         # needs numpy and torch
trial/work/venv/Scripts/python steer/advise.py trial/work/steer
python steer/exam.py faults trial/work/rig/rig.exe trial/work/steer/exam
python steer/exam.py settings trial/work/rig/rig.exe trial/work/steer/prove
python steer/exam.py sample trial/work/rig/rig.exe trial/work/steer/sample && WRITE=1 node --test tests/drive.test.mjs
```
