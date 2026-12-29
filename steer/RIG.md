# The rig: invented tractors under the program's real steering

Agronika is to find out from measurements why a tractor steers badly, and to suggest better settings. Both have to be proven with the guidance program's **own** steering code and
invented tractors with invented faults. This folder holds that rig: a console program in C# (.NET 10) that runs AgOpenWeb's real guidance in one process, closes the loop with a
simulated tractor, and writes down what the program's page would show ten times a second.

## Hard limits

- **AgOpenWeb's own folder is read only.** Never build in it, never edit, fetch, stash or switch there: others work in it. Take the sources with
  `git -C <AgOpenWeb> archive HEAD Shared Directory.Build.props ... | tar -x -C trial/work/web` (what is needed to build the `Shared` projects) and build that copy. `trial/work/` is
  ignored by git. The rig's project finds the copy by a property (`/p:Web=...`, default `../trial/work/web`).
- **No network at all.** The real program listens on UDP 9999 and commands real modules. `IUdpCommunicationService` is replaced by one in memory: what the program sends to the steering
  module goes to the simulated module, and the module's PGN 253 (and 250 where useful) comes back as `DataReceived`. No socket is opened, no web server is started, no NTRIP client connects.
- No code of AgOpenWeb is copied into this repository. It may be referenced; its test rigs may be read as an example (`Tests/AgOpenWeb.DumpReplayScenarios.Tests/ReplayRig.cs`,
  `Tests/AgOpenWeb.FieldJobScenarios.Tests/FieldJobRig.cs`, `TruthMachine.cs`).
- Settings and fields go to a throwaway data folder of each run, never to the user's documents.
- It runs faster than the clock: a pass of 200 seconds should take a few seconds. Where the program takes the wall clock, find its seam for tests (the rigs above show them).

## The simulated tractor

Fixed step of 5 ms (200 Hz), all numbers of the case below. The page's numbers are taken at 10 Hz, the GPS comes at `gps.hz`.

- **Steering law**: AgOpenWeb's own, from the fix to the angle that it sends in PGN 254. Nothing of it is simulated.
- **Module** (as the AiO firmware does it, at 100 Hz):
  `reading = clamp((wheel + sensor.zero) * sensor.scale + noise)` then the program's own zero and counts apply as in the firmware: the settings PGNs decide
  (`steerZero`, `counts per degree`, `Kp`, `lowPWM`, `minPWM`, `highPWM`, Ackermann for the left side);
  `error = reading - asked`; `pwm = Kp * error`; `most = |error| < 3 ? |error| * (highPWM - lowPWM) / 3 + lowPWM : highPWM`; `pwm += sign(pwm) * minPWM`; limited to `±most`.
  Off (pwm 0) when the program does not steer, or below the settings' speed. `PwmDisplay` in PGN 253 is `|pwm|`.
- **Motor**: `rate = motor.degSPerPwm * max(0, |pwm| - motor.friction)`, at most `motor.maxDegS`, first-order lag `motor.lagS`, and a dead time `motor.deadS`.
  Between motor and wheels a play of `motor.playDeg` (backlash: the wheels move only when it is taken up). The ground pushes the wheels about inside the play.
- **Tractor**: bicycle model at the rear axle, `wheelbase`, wheels limited to `±maxSteer`; on a side slope it slips downhill by `ground.slipDeg` per degree of slope; the ground's
  pushes: heading noise (first-order, 2 s) of `ground.rough` degrees/s.
- **Antenna**: `antennaPivot` ahead of the rear axle, `antennaHeight` high, `antennaSide` to the side; the tilt moves it sideways.
- **Receiver**: noise `gps.noiseM` (white) and `gps.wanderM` (first-order, 30 s); `gps.jumpsPerMin` steps of `gps.jumpM` that stay for 1 to 5 s; latency `gps.latencyS`; `gps.fix` (4 RTK, 5 float,
  1 none) with an optional list of times at which it changes.
- **Heading and roll**: `imu.kind` = `dual` ($PAOGI), `imu` ($PANDA with a yaw that has an unknown offset, drift `imu.driftDegMin`, noise) or `none`; roll reads true tilt + `imu.rollZeroDeg` + noise,
  turned round when `imu.rollInverted`.
- **Way**: straight passes up and down an AB line, `pass.length` metres each, the next pass `pass.width` beside it, for `seconds` in all. The turn between them need not be driven: the tractor is put at the start of the
  next pass, 0.3 m beside the line and 2 degrees askew, AutoSteer goes off and on again. Speed `speedKmh`, or a list of `[t, km/h]`.
- `sensor.stuckFrom` (s): the reading stays where it is. `sensor.jumpsPerMin`, `sensor.jumpDeg`. `sensor.inverted`. `motor.inverted`. `motor.deadFrom` (s): it no longer turns.

## In and out

`rig <cases.json> <folder> [--only name] [--jobs n]` : the cases are a JSON list; every field has a default for a sound tractor, so that a case names only what is different:

```json
{"name": "play-1", "seed": 1, "seconds": 240, "speedKmh": 8,
 "tractor": {"wheelbase": 2.8, "maxSteer": 38, "antennaPivot": 0.8, "antennaHeight": 3.0, "antennaSide": 0},
 "motor": {"degSPerPwm": 0.25, "friction": 12, "maxDegS": 30, "lagS": 0.05, "deadS": 0.08, "playDeg": 0.3, "inverted": false, "deadFrom": null},
 "sensor": {"zeroDeg": 0, "scale": 1, "noiseDeg": 0.05, "jumpsPerMin": 0, "jumpDeg": 0, "stuckFrom": null, "inverted": false},
 "gps": {"hz": 10, "noiseM": 0.005, "wanderM": 0.008, "jumpsPerMin": 0, "jumpM": 0, "latencyS": 0.05, "fix": 4},
 "imu": {"kind": "imu", "noiseDeg": 0.05, "driftDegMin": 0, "rollZeroDeg": 0, "rollInverted": false},
 "ground": {"slopeDeg": 0, "slipDeg": 0.1, "rough": 0.3},
 "pass": {"length": 250, "width": 6, "turns": "hand", "starts": [[0.3, 2, 0]]},
 "settings": {}}
```

`settings`: names of the page's command `config.set|<group>.<field>` with their values (`"autosteer.steerResponseHold": 2`), set in the way the page's command sets them. What is not
named keeps the program's own default for a new installation, with sensible values for this tractor (wheelbase, antenna, counts per degree 100, zero 0).

`pass.turns`: `hand`, the driver turns with AutoSteer off, or `own`, the program's own U-turns in a field with an edge 30 m beyond the passes' ends; the length is then the field's, and the speed must be
one figure. `pass.starts`: how the tractor stands when AutoSteer goes on after a turn by hand, one after the other and then from the first again: metres right of the line, degrees askew to the right,
degrees that the wheels stand over to the right.

For each case `<folder>/<name>.csv` at 10 Hz with a header, as the page gets it (the same source as `TickDto` and `StatusBarDto` in `SceneProjector.cs`), then the truth:
`t, engaged, xte, asked, actual, pwm, roll, imuHeading, gpsHeading, fixHeading, speed, fix, line, idle | trueXte, trueWheel, trueHeading, trueRoll, turning, trueAlong`
(degrees, metres, km/h; `trueAlong`: metres along the line's heading, the same way for all passes; `line` counts the passes; empty where the program has no value; `imuHeading` and `gpsHeading` are the page's two chart values).
And `<folder>/<name>.json`: the settings at the start and at the end (all of `AutoSteerConfigDto`, with what it learnt and tuned by itself), the program's messages with their time, the last tractor check, whether AutoSteer went off
by itself and when, and the root mean square and mean of `trueXte` without the first 10 seconds of every pass.

## Done when

- a sound tractor with the defaults holds the line within a few centimetres, on `imu`, `dual` and `none`;
- the same case gives the same numbers twice;
- a worse tractor (`playDeg` 3, or `Kp` far too low, or `sensor.zeroDeg` 2) can be seen in the numbers as one expects it, and what is odd is written down here, below;
- 20 cases run in a few minutes in all on this computer, and `README` lines here say how.

## How to run it

In Git Bash, from the repository's folder. It needs the .NET SDK 10; the first build fetches the program's usual packages from NuGet.

```bash
steer/take.sh                                  # the copy of AgOpenWeb's last commit into trial/work/web; again when the program changed: take.sh [folder] [commit]
cd steer && dotnet build -c Release -m:2 && cd ..      # about 20 seconds; what is built lies in trial/work/rig
trial/work/rig/rig.exe steer/cases.json trial/work/rig-out --jobs 2     # the 24 cases of the list, 20 to 40 seconds in all
trial/work/rig/rig.exe steer/cases.json trial/work/rig-out --only play-3
```

A case of 240 s takes 1.5 to 4.5 seconds (an hour of driving: 8 seconds) and about 180 MB of memory. Several cases run each in a process of its own, `--jobs` at a time (2 if not given). A line
for each case is printed; the exit code is 1 when a case could not be run.

- `take.sh` copies with `git archive`, then changes one thing **in the copy**: the places that ask the computer for the time (`Stopwatch`, `TickCount64`, `DateTime.Now`, two timers, the view
  model's waits) ask the program's own exchangeable clock. Otherwise the age of the module's data, the dead zone and the guidance's watchdog would run on the real clock while the tractor drives
  a hundred times faster. No figure and no rule of the steering is changed.
- `Cases.cs` the cases and their defaults, `Tractor.cs` the tractor and the receiver, `Module.cs` the firmware, `Loop.cs` the run's time and its only thread, `Guidance.cs` the program and what
  stands in for the network, `World.cs` the drive and the output.
- No socket is ever made: the UDP service, the NTRIP client and the network watcher are replaced, the web server, serial ports and task controller are never started. Checked with
  `Get-NetUDPEndpoint` and `Get-NetTCPConnection` during two cases of an hour (none), and by the process never loading `mswsock.dll`, which comes with the first socket.
- The settings and fields of a run lie in `%TEMP%\steer-rig\` and are deleted at its end.

What goes further than the description above, or differs from it:

- **`motor.degSPerPwm` is 0.1 by default, not 0.25** (25 degrees a second at full power). With 0.25 and the program's usual Kp of 50 the wheels of the "sound" tractor hunt by about 2.5 degrees
  nearly twice a second, and on `none` the program's runaway watch switched AutoSteer off. The case `motor-fast` has the 0.25.
- **The module's loop runs at 40 Hz**, as the firmware does (`LOOP_TIME` 25 ms); PGN 254 comes at 100 Hz and each is answered with a PGN 253. `motor.loopHz` changes it.
- As in the firmware, the low PWM is 1.2 times the smallest PWM; the one in PGN 252 is not used. The firmware's own limits are there too: 50 degrees, 25 km/h, 750 ms without PGN 254, three bad
  readings in a row.
- **The turn is driven**, by a driver's hand, in about 19 seconds at 8 km/h that count in `seconds`. Without an IMU the heading comes from the movement: a tractor put down facing the other way would seem to
  drive backwards. The last 12 m go straight to where `pass.starts` wants the tractor, their last 3 m in a bow if the wheels are to stand over; there AutoSteer goes on. In a turn `engaged` is 0, and `line`
  and `trueXte` are those of the next pass already.
- **The program's own U-turns** are looked for by its `TurnPlannerService`, here inside the loop and in the run's time, as AgOpenWeb's own field trials have it. While one is driven `turning` is 1 and `engaged` 0, as
  AgOpenOS's page hands it over.
- `t` begins when AutoSteer goes on for the first time. `xte` and `trueXte` are plus to the right of the line as it is driven; wheels to the right and leaning to the right are plus.
- When AutoSteer goes off by itself, or the tractor is more than 3 m off the line (`takenOver`), the driver steers the rest of the pass by hand and tries again on the next.
- `sensor.atMotor`: the sensor sits on the motor's side of the play. On float the receiver wanders 20 times, without a fix 150 times as far. A list of speeds is joined by straight
  lines, a list of fixes goes in steps. A contact's jump lasts 0.05 to 0.3 s. `slopeDeg`: the ground falls to the right of the first pass.
- `settingsWithoutEffect` names settings that changed nothing on the page: the program drops a wrongly typed name without a word.
- Not there: the machine module, PGN 250, and the IMU summary (PGN 178) that newer firmware sends before each `$PANDA`.

## What was seen

With AgOpenWeb `ea463432`, 240 s at 8 km/h, seed 1. All figures are of `trueXte` without the first 10 s of each pass; "behind" is how far the angle is from the one asked for (spread, degrees).

| case | rms | mean | most | behind | |
|---|---|---|---|---|---|
| sound, `imu` | 2.1 cm | -0.1 | 5.4 | 0.43 | |
| sound, `dual` | 2.1 cm | -0.1 | 5.5 | 0.42 | |
| sound, `none` | 2.4 cm | -0.1 | 6.4 | 0.51 | |
| `playDeg` 3 | 2.1 cm | -0.1 | 5.8 | 0.68 | seen in the wheels, not on the line |
| `playDeg` 3 behind the sensor | 6.1 cm | -0.3 | 15.6 | 0.88 | weaves, one swing in 3 s |
| Kp 2 | 54.7 cm | 1.6 | 165.8 | 4.40 | first pass 76 cm, second 3 cm |
| `sensor.zeroDeg` 2 | 2.2 cm | -0.1 | 5.6 | 0.29 | the program learnt -2.1 degrees and says so |
| roll zero 2 degrees wrong | 10.6 cm | 10.4 | 15.8 | 0.44 | 3 m x sin 2 degrees |
| look-ahead 1 / 8 (usual 3) | 0.9 / 7.1 cm | | 3.0 / 18.5 | | |

The same list run twice, with 2 and with 3 cases at a time, gave the same 48 files byte for byte.

### The beginnings of the passes

With AgOpenWeb `59e7f167`, 29 December. The figures of a pass leave its first 10 seconds out, but on a real tractor they hold a quarter to two thirds of the whole squared distance from the line. What decides them is how
the driver hands over. Distance from the line in the first 10 s (rms), method 6 (Automatic), 7.3 km/h; "as drivers do" are the round figures of real recordings: mostly while the tractor still comes round, 46 cm
beside the line and with the wheels 9 degrees over in the middle.

| AutoSteer goes on | sound | motor of 10 degrees/s | turns 0.6 of the wheels | as in most yards |
|---|---|---|---|---|
| as drivers do | 56 cm | 60 | 56 | 54 |
| there, but with the wheels straight | 11 cm | 12 | 12 | 15 |
| four times closer and straighter, but the wheels over | 35 cm | 41 | 36 | 39 |
| close, straight, wheels straight | 2 cm | 2 | 2 | 3 |

So **straight wheels come first**: closer to the line with the wheels still over, a slow motor or play lets the tractor swing up to a metre past it. The recordings show the same: 5 cm when all was straight, 13 to 15 with
the wheels within 5 degrees, 32 with them further over. The method matters little here, and the look-ahead (`steerResponseHold`) does nothing at all except under pure pursuit.

**The program's own turns** end 1 to 5 cm beside the line on a sound tractor. The first one on a tractor that the program has not learnt yet may miss by 0.4 to 1.3 m (slow motor, less turning than the wheels show); from the
third on it is 1 to 10 cm. Turning slower helps clearly, a larger radius hardly. The rig keeps its speed through the turn, which a driver would not: in AgOpenWeb's own field
simulator, where the operator slows down to under 7 km/h there, the same first turns end 13 cm off on average.

What is odd, and matters to whoever reads the numbers:

- **Most of the sound tractor's 2 cm is the ground**, not the steering: with `ground.rough` 0 it is 0.9 cm. Small faults hide under it. Compare the wheels, not only the line.
- **Play between motor and wheels hardly shows on the line** when the sensor sits on the wheels: the module takes it up by itself. The program's check says 0.0 degrees of play. Play behind the
  sensor makes the tractor weave, and there the check says "much play".
- **A wrong zero is gone after 20 seconds**, because the program learns it; until then the tractor runs up to 14 cm to the side, most of it in the 10 seconds that the figures leave
  out. It is to be found in `learntOffset` and in the mean of `asked` (1.9 degrees on a straight line), not in `xte`.
- **A Kp far too high does no harm here**: Kp 200 holds as well as 50, more calmly even. In the last 3 degrees the firmware's own limit (from the low PWM up to the highest) is the smaller of
  the two. What makes the wheels hunt is a fast motor.
- **A Kp far too low is learnt around**: on the first pass the tractor swings by up to 1.7 m; once the program knows how slowly the wheels turn, it holds 3 cm. The program then blames the
  hydraulics or the motor, not the Kp. A look at the whole drive's rms alone hides that.
- **A wrong roll does not show in `xte`**: the program believes it is on the line (10 cm off with a zero wrong by 2 degrees, 83 cm off on a slope of 8 degrees with the roll inverted). Passes up and
  down are then off to opposite sides on the slope, to the same side of the driver on the flat.
- **Inverted motor or sensor**: AutoSteer goes off after 0.3 s, and the message names both. **Jumps of the sensor** (8 degrees) bring the same message, though nothing is inverted.
- **At 15 km/h AutoSteer goes off by itself**: the usual highest speed is 15 and the measured speed trembles by a few hundredths.
- **In the automatic method** (`steerMethod` 6) the runaway watch switched AutoSteer off once in 14 passes (seed 1), 1.1 s after it went on, with the wheels at -11.8 degrees and -6.9
  asked for: a quick change of the angle asked for looks to it like a runaway. The motor was sound.
