# How AgOpenOS includes it

Ready questions and "Why does it not steer?" are in AgOpenOS since 26.12.27.1. Since 26.12.28.1 (this repository at 92d7518) also free questions, what the program found out about the tractor,
"Why does it weave?" and setting better values by a touch. Asking by voice, its name and reading aloud are in it since 26.12.29, operating the machine since 26.12.31.1 (953f517).

**New since 953f517, and what AgOpenOS has to do for it**

| What | Where | Without it |
|---|---|---|
| 765 subjects, fitting, sums, small talk | Nothing: `service/aoa/` and `knowledge/` are copied whole, `mind.bin` has 58 MB now. The service takes about 60 MB with one language and 70 with two (35 and 45 before; measured on Windows), and answers `open` before what only a question needs is ready | |
| The simulator at a word | `sim` in `AgronikaDeeds.make`, "Operating the machine" | These four are not offered |
| The map nearer, farther, tilted, from above | `view`, the same place | These four are not offered |
| "No turn comes by itself: the field has no boundary" | `bounded`, the same place | It is not said |
| One section, skipped rows, tram lines, the nearest line, the line back to its place | The new commands in the list that `publish-app.sh` checks; what `act` gives and takes goes through as it is | |
| "What does the box say now?" | `box` in `ready()`, "What the control box says" | The state of the modules is told |
| "How much is left?" | `field` in `ready()`, "What is done and left of the field" | It says where the numbers stand, as before |

## What speaking needed

Naming a newer commit in `ASK_REF` is not enough: everything goes on as before, and nobody is told why.

| Where | What changes | For |
|---|---|---|
| `.github/workflows/build.yml` | `ASK_REF`: the commit that brings reading aloud, or later | both |
| `build/build.sh` | Copies `ask.js`, `ask.css`, `drive.js`, `mind.js` and `mind.bin`. `ui/listen.js` and `ui/agronika.json` as well | asking by voice, the name |
| `server.py` | Lets `open`, `find` and `answer` through. `hear` and `say` as well | `hear` for asking, `say` for reading aloud |
| `aow-ask.service` | `MemoryMax=128M` is too little for either, and `/data/speech` has to be readable | both |
| `build/publish-app.sh`, `build/agopenweb-aow-language.js`, `app.js` | `ui/deeds.js` goes into the **program's** page, and the two pages carry a deed there and what came of it back: "Operating the machine" below | operating it |
| the rest | "Asking by voice" and "Reading aloud" below | |

## What goes where

| From here | On the terminal |
|---|---|
| `service/aoa/` | `/usr/lib/aow/aoa/` |
| `knowledge/`, with the folder `deeds`, without anything else | `/usr/share/aow/aoa/` |
| `ui/deeds.js`, `ui/spot.js` | into the program's page, beside `agopenweb-aow-language.js` |
| `ui/ask.js`, `ui/ask.css`; `ui/spot.js`, `ui/pet.js` for the figure that points at the buttons; `ui/drive.js` for how it steers; `ui/mind.js`, `ui/mind.bin` for free questions; and for speaking `ui/listen.js`, `ui/agronika.json` | `/usr/share/aow/ui/` (served as `/ui/ask.js` and so on, like the others; `mind.*` and the last two are fetched from beside `ask.js`, only when the panel or the microphone is opened) |

Python's own library is enough. AgOpenOS names one commit of this repository in its build, as it does for AgOpenWeb.

The names of buttons come from the installed programs, so an answer never names a button the driver does not see:

- AgOpenOS's own: `i18n.js` and `lang-*.json` in `/usr/share/aow/ui`.
- AgOpenWeb's: its texts are **inside** the program file, not on the disk. So `build/publish-app.sh` must copy them out, in the same step that builds the program:
  `cp -r "$www/i18n" "$out/i18n"`. They then change together with the program, and go back with it, too. `en.json` must be among them.

## The service

systemd holds the socket and starts the service at the first question, so the start of the machine costs nothing. `aow-ask.socket`:

```ini
[Unit]
Description=AgOpenAI, the helper: its socket

[Socket]
ListenStream=/run/aow-ask/ask.sock
SocketGroup=aowsys
SocketMode=0660

[Install]
WantedBy=sockets.target
```

`aow-ask.service`, with a user of its own that may do nothing else:

```ini
[Unit]
Description=AgOpenAI, the helper
After=agopenweb.service
PartOf=agopenweb.service
StartLimitIntervalSec=0

[Service]
ExecStart=/bin/sh -c 'dir=$(cat /run/aow/app-dir 2>/dev/null); [ -d "$dir/i18n" ] || dir=/opt/agopenweb; exec /usr/bin/python3 -m aoa.serve /run/aow-ask/ask.sock /usr/share/aow/aoa /usr/share/aow/ui "$dir/i18n"'
WorkingDirectory=/usr/lib/aow
DynamicUser=true
CPUWeight=20
Nice=10
MemoryMax=128M
OOMScoreAdjust=500
PrivateNetwork=true
RestrictAddressFamilies=AF_UNIX
ProtectSystem=strict
ProtectHome=true
PrivateTmp=true
NoNewPrivileges=true
InaccessiblePaths=-/data
```

`PartOf`: another version of the program means other names, so it ends with the old one, and the next question starts it again. `After`: not before the new version is chosen. It has no network and does not see `/data`: it can send nothing and read no field.
It writes no question down. When it stops, only the helper stops; the guidance does not need it, and it has the smallest share of the processor.

## The server

`server.py` passes a request on, as `together()` does:

```python
ASK = "/run/aow-ask/ask.sock"

def ask(req):
    """The helper (AgOpenAI): it answers from ready texts."""
    if req.get("do") not in ("open", "find", "answer"):
        raise BadRequest("bad-request")
    ...            # connect, one line of JSON there, one line back, 3 s at most
```

and `"/api/ask": ask` in `POST`. The answers are below 64 KB; `{"error": ...}` comes back when it can not answer.

## The page

`index.html`: the style sheet, `<script src="/ui/ask.js"></script>` before `app.js`, and the button after `<div class="grow"></div>`:

```html
<button type="button" id="st-ask" class="st">?</button>
```

The "?" is what stands there until `ask.js` has come: it puts Agronika's own sign in its place, and gives the button its size and its colours.

`app.js`, once:

```js
const helper = AgOpenAI.mount({
  box: document.querySelector('main'), button: $('st-ask'),
  call: r => api('ask', r), lang: () => lang, rtl: () => RTL.includes(lang),
  state: () => ({ app: !!told, ...told }),
  page: name => name === 'program' ? showProgram() : openSystem(name),     // whatever these are called there
});
```

`helper.close()` when the machine is locked, and while the installer runs there is no button. The panel lies at the left in every language: at the right it would cover the
button that switches AutoSteer off. Its own keyboard (`#aoa-keys`) is used in place of the page's, which has only a to z: the field must not open `osk`, too.

The program goes on being drawn beside the panel: opening it must **not** count as "covered".

## The figure that points at the buttons

An answer names the buttons, and "Show me" opens the page they are on. There a figure goes to the button, points at it and puts a frame round it; when a window opens, it goes on to the next name.
The driver chooses it at the end of the panel's first page: a bird, the button itself, an ear of wheat, or none (the frame stays). Each screen keeps its own choice. The figure makes no sound, takes no touch and lies
under the panel. It walks a few steps by itself only when the tractor stands, nobody steers and nobody has touched the screen for a while.

`ask.js` fetches `spot.js` and `pet.js` from beside itself. On AgOpenOS's own pages it then works without anything else. The program lies in a frame, and only its own page knows where its buttons are, so `spot.js` is
copied into that page, too, and the two pages carry one question:

```js
// In the program's page:
addEventListener('message', e => { if (e.origin === SYSTEM && Array.isArray(e.data?.where)) parent.postMessage({ spot: AgronikaSpot.find(e.data.where), n: e.data.n }, SYSTEM); });

// In the terminal's page, in mount({...}):
where: names => new Promise(r => {
  if (!programShown()) return r(null);                     // the frame is not to be seen: there is nothing to point at
  const n = ++asked; waits.set(n, r); setTimeout(() => { waits.delete(n); r(null); }, 600);
  frame.contentWindow.postMessage({ where: names, n }, new URL(PROGRAM).origin);
}),
// where the program's messages come in:
if ('spot' in e.data) { const r = waits.get(e.data.n), f = frame.getBoundingClientRect(); waits.delete(e.data.n); r?.(e.data.spot && { ...e.data.spot, x: e.data.spot.x + f.x, y: e.data.spot.y + f.y }); }
```

- `names` is a list of `[text, key]`, such as `["Mezőeszközök", "app:Field Tools"]`, to be passed on as it is. Back comes `{n, x, y, w, h}` in pixels, or `null`. Nothing is touched, and no text of the page comes back.
- It is asked every 0.7 s, for two minutes at most, and only while the figure shows something. A look takes up to 11 ms on a desktop computer.
- Without `where` the figure is there and points at AgOpenOS's own buttons only.
- `helper.drive(sample)` ("How the tractor steers" below) tells it that the tractor stands. Without it the figure never walks by itself.
- `PICTURES` and `BEHIND` in `spot.js` name some ids of the program's page, for buttons that are only a picture, or that lie in a shut menu. `real/deeds.mjs` tries every answer on the program itself: run it with each new AgOpenWeb.

## What the program's page has to tell

`build/agopenweb-aow-language.js` sends `ready()` every two seconds. "Why does it not steer?" needs five more of its values; they all exist in the page:

| Name | From |
|---|---|
| `operator` | `iHoldControl` |
| `steer` | `tick.op.autoSteer` |
| `idle` | `tick.op.autoSteer && tick.op.moduleNotSteering` |
| `line` | `tick.op.autoSteerAvail` |
| `said`, `ago` | the last message of the host (`hostText`) that `/^(AutoSteer (off:|disengaged (-|for)|not available -|is off)|Guidance stopped|Steer module stopped)/` fits; seconds since then. Any other message must not take its place, and both are forgotten when AutoSteer comes on |

`msg` is the English text, before `hostText()` puts it into the driver's language. It stays inside the terminal: page, server, service, and is not kept. Messages can name
a field or a line; the filter lets only those about steering through, and the service looks for fixed parts of them and never gives them back.
`publish-app.sh` should check that these names are still there, as it does for the others.

### What it found out about the tractor (since 26.12.28.1)

The program checks the tractor and tunes its own steering while one works, but tells it only in a tab of the steering settings. Three questions tell it here
("Is the tractor's steering in order?", "What did the steering learn today?", "What should I set?"), and a dot on the button shows that there is something new. No sound,
nothing over the map, and nothing is set: the helper only reads. Six more values, added to what `ready()` gives back:

```js
...(typeof config !== 'undefined' && config && config.autosteer ? {
  tune: !!config.autosteer.autoTune, checks: config.autosteer.tractorChecks || '', held: config.autosteer.tuneHeld || '',
  tuned: (config.autosteer.tuneLog || '').split('\n').filter(l => !l.includes('\tImplement:')).join('\n'),     // no names of implements
  inches: !isMetric() } : {}),
```

| Name | What it is |
|---|---|
| `checks` | the tractor check: a line each of state (0 measured, 1 good, 2 look, 3 wrong), name, detail, advice, with tabs |
| `tuned` | the changes of the automatic tuning, the newest first: `HH:mm`, tab, text |
| `held` | what the tuning would set, but its limits leave to the driver |
| `tune`, `inches` | automatic tuning is on; lengths in inches |

`sim` is there already: in the simulator nothing is told and there is no dot. The texts go as the program has them (`OperatorText`: English templates with values); the
service puts them into the driver's language with the program's own translations. Without these values the three answers only say where it stands in the program.
The page asks `state()` every three seconds for the dot; that costs no request.

Send `checks` even when it is empty: empty means that nothing was measured yet, as on a new installation, and the helper then says so. Without the key it says nothing about it.

### What the control box says (new, 31 December)

"What does the box say now?" shows the steering angle, the tilt, the motor's output and the load as long as the card stands there; the driver turns the wheel and looks. "Where does the sensor go?" and
its neighbours need nothing. Four values, all in the page already, added to what `ready()` gives back; they stay in the terminal and nothing is kept:

```js
let leant = false;                                                       // beside ready(): a roll that was never anything but 0 comes from no tilt sensor
...(statusBar && tick ? { box: { angle: statusBar.actualSteerAngle, roll: (leant ||= !!tick.roll) ? tick.roll : null, pwm: tick.chartPwm, load: statusBar.sensorPercent || null } } : {}),
```

| Name | What it is |
|---|---|
| `angle` | degrees of the wheels, + to the right |
| `roll` | degrees of the tractor, + to the right; `null` without a tilt sensor |
| `pwm` | the motor's output, -255 to 255 |
| `load` | the pressure or current sensor that notices the hand at the wheel, in percent; `null` without one |

Raw counts, the supply voltage and the switches are not in the page, so the helper does not claim to know them. Without `box` the question is answered with the state of the modules, as before.
The card asks `state()` once a second while it stands there.

### What is done and left of the field (new, 2 January)

"How many hectares have I done?", "How much is left?" and, while the field is being worked, "When will I be done?" are answered with the numbers of the program's own field card, under the same words, for
as long as the card stands there. They go into what `ready()` gives back, stay in the terminal, and nothing is kept; neither the field's name nor its place is among them:

```js
...(scene && statusBar ? { field: scene.hasField ? { worked: statusBar.workedAreaSqM, total: statusBar.fieldData?.boundaryAreaSqM, covered: statusBar.fieldData?.actualAreaSqM, rate: lastTick?.speed * 3.6 > 2 ? workRateHa(lastTick.speed) : 0 } : false } : {}),
```

| Name | What it is |
|---|---|
| `worked` | m², every pass counted |
| `total` | m² inside the boundary without the inner ones, 0 without a boundary: then nothing is said of what is left |
| `covered` | m² driven at least once. Where much was driven twice, `worked` says that nothing is left while a piece still is: then what is really left is told, too |
| `rate` | hectares an hour just now, 0 below 2 km/h as on the card: then no time is told |

`field: false` means that no field is open, and is said so. With `state().inches` it tells acres. `real/deeds.mjs` takes these very lines from the page of the real program and holds them against its card.

### How the tractor steers (since 26.12.28.1)

With `ui/drive.js` before `ask.js` the helper looks at how AutoSteer drove in the last five minutes. "Why does it weave?" is then answered with the likeliest cause, worked out by small
networks that were taught with invented tractors under the program's own steering code ([steer/CAUSES.md](../steer/CAUSES.md)), and, where settings help, with better ones.
Asked before, nothing is said, no dot, no sound. **Nothing is set unless the driver touches the button _Set it_**, and then _Put the old values back_ stands there as long as it did not get better.

The program's page gathers what it draws anyway, ten times a second, and hands it over with the sign of life, every two seconds:

```js
const drove = [];
setInterval(() => {
  if (typeof tick === 'undefined' || !tick || !tick.op) return;
  const o = tick.op, on = o.autoSteer && !o.moduleNotSteering && !o.executing && !o.contour;
  drove.push([performance.now() / 1000, on ? 1 : 0, o.passNumber, tick.crossTrackError, tick.chartSetSteer, tick.chartActualSteer, tick.chartPwm, tick.roll, tick.chartImuHeading, tick.chartGpsHeading,
    tick.pose.speed * 3.6, tick.fix]);
  if (drove.length > 30) drove.shift();
}, 100);
// in ready(): drove: drove.splice(0), and what is set and learnt now:
...(config && config.autosteer ? (a => ({ tuned10: { gain: a.proportionalGain, minPwm: a.minPwm, maxPwm: a.maxPwm, hold: a.steerResponseHold, integral: a.integralGain,
  wheelbase: config.vehicle.wheelbase, offset: a.learntOffset, dead: a.learntDeadTime, rate: a.learntTurnRate, centre: a.learntCentreCm, method: a.steerMethod } }))(config.autosteer) : {})
```

`method` is new (29 December): the steering method as the page has it, 0 pure pursuit, 1 Stanley, 2 to 6 the others. Without it everything works as before, but the helper may then speak of the look-ahead
(`steerResponseHold`), which does nothing except under pure pursuit. The samples stay as they are. **During a U-turn that the program drives, `engaged` must stay 0 as above, and `chartPwm` must go on being handed over**:
from the motor's work the helper sees that the program turned and not the driver.

It also looks at the beginnings of the passes by themselves (the last twenty, 30 s each): how far beside the line and with how much turned wheels AutoSteer went on, and after how many metres the line was held. When that
costs much, the answer says so with what helps: the wheels straight first, closer to the line, or slower in the program's own turns. Nothing has to be done for it.

`tick.pose.speed` is in m/s, headings and angles in degrees, the distance to the line in metres. No position is among it, and it stays in the page: only sums of it, some 160 numbers without a place or a name,
go to the service on the machine, and only together with a question. In the terminal's page:

```js
const DROVE = ['t', 'engaged', 'line', 'xte', 'asked', 'actual', 'pwm', 'roll', 'imu', 'gps', 'speed', 'fix'];
// at each sign of life:
for (const s of ready.drove || []) helper.drive(Object.fromEntries(DROVE.map((n, i) => [n, s[i]])));
// in mount({...}):
tuned: () => told.tuned10,
apply: async all => {
  if (!told.operator) throw 'no control';       // the panel then says that it did not work
  frame.contentWindow.postMessage({ set: all }, new URL(PROGRAM).origin);
},
```

and in the program's page, only for these five and only with numbers: `transport.send('config.set|autosteer.' + name + ':' + value)` for `proportionalGain`, `minPwm`, `maxPwm`, `steerResponseHold`, `integralGain`.
Behind the last of them `transport.send('autosteer.sendSave')`, as the program's own window does it: only that sends the values to the steer module (PGN 252 and 251) and keeps them in the profile.
Without it the module may go on with the old gain, and the change may be gone after the next start. The same when the old values are put back.
This is the shortest way. AgOpenOS 26.12.28.1 does more, and so should others: a value counts as set only when the program tells it back. There `apply(all)` resolves when it did, and rejects after 4 s at the
latest. A wish that reaches the program's page more than 2 s after the touch is not carried out any more, and a second one while the first is running is rejected at once. A link that has just broken swallows
what is sent, and without this the panel would say "set" all the same. `ask.js` only waits for the promise.
Leave out `apply` and the panel shows the proposal without the button. `drove`, `tuned10` and the like must not be written into any log. The files besides: `knowledge/steer.json` and `knowledge/advise.json`.

### What was measured with a tape

No screen shows an implement that runs beside the place that is set, for the program believes it to be there. The joints of three neighbouring passes show it. The page has a card for them behind
"There is a gap between two passes", and works out from the two numbers how far to the side the implement runs and how much too far apart the passes lie (`service/aoa/joints.py`). It needs three things more:

1. `server.py` lets the request `tape` through, besides `open`, `find`, `answer`, `hear` and `say`.
2. `mount({...})` gets what is set for the implement, in metres. **Without `tool` there is no card and no button**, and everything is as before:

```js
tool: () => told.tool,        // {offset: config.tool.offset, overlap: config.tool.overlap, turns: config.tool.isReversible}
```

3. `apply` gets `{'tool.offset': 0.04}`, alone, never together with settings of the steering, and only after a touch. Allow it from -25 to 25 (metres, + to the right), send `config.set|tool.offset:<m>` and then
   `profile.save`, not `autosteer.sendSave`. As with the others it counts as set when the program tells it back. "Put the old values back" sends the old one the same way.

**The program switches AutoSteer off when the implement's offset is changed** (`MainViewModel.SettingsUnderAutoSteer.cs`). With `steer: true` in the state the page therefore sets nothing and says that AutoSteer has to
be switched off first. Refuse it in `apply` as well: the state may be two seconds old.

The overlap is never set, only told: in a field already begun the passes still to come would move. The card takes what is said, too, in the languages that the machine hears by itself: "left twelve centimetres
wider, right three narrower".

"Check which way the roll is counted" lies behind three questions, once a sample with a `roll` has come. The samples must therefore go on while the tractor stands and AutoSteer is off, as they do above. It sets nothing.

## To try before it is given to anyone

1. The page of a terminal in a virtual machine: open, type, touch, "Show me", all with the simulator on, 1280 × 800 and 800 × 1280, Hungarian, Urdu, Chinese.
2. Each reason once: no line, another screen in control, module pulled out, too fast, RTK lost.
3. `systemctl stop aow-ask.socket aow-ask.service`: the panel says that it does not answer, everything else goes on.
4. The load of the processor with the panel open, and the guidance loop's worst gap, with and without.
5. The dot: comes with something new in the tractor check, goes when the panel is opened, stays away in the simulator.
6. An update of the program and going back: the names in the answers follow.

## Operating the machine

"Switch the steering on", "five centimetres to the right": [PLAN-DEEDS.md](PLAN-DEEDS.md) says what it does and what it never does. Without what follows the panel is as it was, only with the new look: no tiles, and an order is
answered like a question.

**In the program's page** `ui/deeds.js` is the only part that sends a command. It has a list of its own; what is not in it can not be asked for, whatever comes from the other page. As
`agopenweb-aow-language.js` would make it:

```js
let heard = null;                                  // the program's last words, as the driver reads them; hostText() is wrapped there already
const deeds = AgronikaDeeds.make({
  send: c => transport.send(c), tick: () => tick, config: () => config, flags: () => scene?.flags?.length ?? null,
  linked: () => connState === 'connected', mine: () => iHoldControl, said: () => heard,       // heard = { text: words(msg), at: performance.now() }
  sim: () => statusBar && { on: !!statusBar.simEnabled, speed: statusBar.simSpeedKph || 0, ten: !!statusBar.sim10x },
  view: { get: () => ({ scale: pxPerM, tilt: pitch, steep: MAX_PITCH }), set: v => { pxPerM = v.scale; pitch = v.tilt; } },
  bounded: () => !!scene?.boundaries?.length,
});
let was = '', at = 0;                              // how it is: when it changes, and every two seconds
setInterval(() => { const now = JSON.stringify(deeds.now()); if (now !== was || Date.now() - at > 2000) { was = now; at = Date.now(); parent.postMessage({ now: JSON.parse(now) }, SYSTEM); } }, 200);
addEventListener('message', async e => {           // from SYSTEM only, as for the settings
  if (typeof e.data?.act === 'string') parent.postMessage({ acted: await deeds.act(e.data.act, { cm: e.data.cm ?? null, until: e.data.until }), until: e.data.until }, SYSTEM);
});
```

**In `app.js`**, two more for `mount`:

```js
act: (id, { cm, until }) => new Promise(yes => {   // answered by the message with the same "until"; without one within seven seconds: { done: false, why: 'link' }
  frame.contentWindow.postMessage({ act: id, cm, until }, new URL(PROGRAM).origin); ... }),
now: () => seenAt > Date.now() - 5000 ? seen : null,          // the last "now"; null when it is old: then there are no tiles
```

- `until` is a time of `Date.now()`, since `performance.now()` is another one in each page; `act` takes it for two seconds at most. What comes later is not done any more: the driver has long been told "no".
- A deed takes up to two seconds, a turn at the headland up to four, because it is told only when the program itself says that it is so.
- `transport`, `tick`, `config`, `scene`, `connState` and `iHoldControl` belong to the program's page: `publish-app.sh` should check that they are still there, and that these commands are:
  `autosteer.toggle`, `section.master`, `section.manual`, `youturn.toggle`, `youturn.manualLeft`, `youturn.manualRight`, `track.nudgeLeft`, `track.nudgeRight`, `track.fineNudgeLeft`, `track.fineNudgeRight`, `track.snapPivot`,
  `track.cycle`, `track.cycleBack`, `contour.toggle`, `headland.toggle`, `flag.placeHere`, `display.toggleTheme`, `sim.toggleEnable`, `sim.speedUp`, `sim.stop`, `section.toggle`, `section.toggleZone`, `youturn.skipCycle`,
  `youturn.skipToggle`, `track.autoTrack`, `track.resetNudge`, `tram.cycle`.
- `view` is new, too, and `pxPerM`, `pitch` and `MAX_PITCH` belong to the page. With it the map comes nearer, goes farther away and tilts at a word; `now()` then has `view: true`, to be passed on as it is. Without it these four are not
  offered. `cm` is for one section which one it is, and for `skip` how many rows; the answer may have `few`, how many sections there are.
- `sim` is new (31 December), and so is `statusBar` among what belongs to the page. With it the driver can switch the simulator on and off by a word, and while it is on make its tractor drive off and stop. `now()` then has
  `sim` and `simSpeed`: pass them on as they are. Without this line everything is as before, and these four are not offered.
- `bounded` is new: whether the field has a boundary. With `false` the answer to "automatic turns on" says that none will come by itself. `pick`, `simSpeed`, `view` and the rest of `now()` go through as they are.
- Pass on what `act` was given and what it answers as they are. There are two more orders, `line-back` (the last shift undone) and `sections-back` (what was last done to all the sections), and the answer may have `id`, `contour`, `turning`, `bare`,
  `ended`, `before`, `few`, `idle`, `stopped`, `name`, `cm` and `said` beside `done`, `was` and `why`.
- `state().modules.steer` is looked at with "steering on": `false`, and not in the simulator, means that the driver is told that nothing is heard of the module.
- Tried in the page of the real program (26.12.31.3) with its simulator: `real/deeds.mjs`, all of them. Not tried: the message to and fro between the two pages, which is AgOpenOS's.

## Asking by voice

Until a recogniser or an address is there, everything stays as it is: no button, no request to the internet. There are two ways, and the service takes the first that can be:

1. **On the machine**, where the driver has fetched the recogniser, in the languages `here` of `knowledge/speech.json`. Nothing goes out, nothing is asked, no internet is needed.
2. **On the internet** ([CLOUD.md](CLOUD.md)), for weak machines and the other languages of `far`, after the driver's *Yes*.

The first one can be built in without the second: then the service stays without network, as it is today. A proposal, read from AgOpenOS 7da2bc5:

| Where | What changes |
|---|---|
| Image | The program `parakeet-cli` with its libraries, from whisper.cpp (MIT; `whisper-bin-ubuntu-x64.tar.gz` of release b5907 is 10 MB, whether it runs there is not tried), and a file `speech.json`: `{"program": "/usr/lib/aow/.../parakeet-cli", "model": "/data/speech/model.bin", "address": ""}` |
| *System* page, root helper | *Speaking without internet: fetch (356 MB)* and *Remove*. The file is the taught one ([hear/README.md](../hear/README.md)), 355,615,679 bytes: `https://github.com/trueAnonymous808/AgOpenAI/releases/download/hearing-3/parakeet-tdt-0.6b-v3-q4_0-agronika-3.bin`, SHA-256 `30db846768c12466bd5a962809c8872707974b46552d401274405687c2d1d0e9`. Whoever has an older file, `8b1e7694...` (agronika-1) or `aa7fe2f5...` in [TRIAL.md](TRIAL.md), can go on with it, but is understood worse; offer the new one. Offer it only with AVX2 in `/proc/cpuinfo`. The model is by NVIDIA, CC-BY-4.0, and was changed here: its name, its licence and that must be shown |
| `aow-ask.service` | `speech.json` as the last word of `ExecStart`. `MemoryMax=700M`: the recogniser takes up to 480 MB while it runs, and is not started with less than 700 MB free. The folder of the model must be readable, for nobody else's data |
| the same, **only with an address** | No `PrivateNetwork`, `RestrictAddressFamilies=AF_UNIX AF_INET AF_INET6`. The service only ever calls the address in the file |
| `server.py`, `ask()` | `"hear"` as a fourth word; 30 s for it instead of 8 (the service gives up after 25) |
| `server.py`, `do_POST` | 700 KB for `/api/ask`; today everything ends at 64 KB. 15 seconds are 640 KB for the machine itself, and 80 KB for the internet |
| Chromium's rules | `"AudioCaptureAllowed": false` stays, and `"AudioCaptureAllowedUrls": ["http://localhost:5180"]` lets only this page use the microphone, without asking |
| Sound | Chromium must be able to record: the kiosk's user and the sound system |
| `app.js` | Nothing has to change. The driver's *Yes* to the internet is kept in the browser's `localStorage`; if that does not live through a restart, give `mount` the two functions `may` and `allow` |

The recording lies in the machine's memory while it is being heard and is gone afterwards. What goes out on the second way: the recording (WebM/Opus, 4 KB a second), the
language, a number of chance that is new every day. No position, no names, no state. As with every web server, Cloudflare sees the internet address it comes from.

Opening a microphone takes a machine up to a second, and whoever spoke as soon as the button was touched lost the first word. So where the machine hears by itself, and the driver has
touched the button once before (`aoa-spoken` in `localStorage`, or `may('spoken')` and `allow(true, 'spoken')`), the page opens the microphone together with the panel. It closes it with the
panel, or a minute after the last question, and the small green microphone stands at the button as long as it is open. Until the button is touched nothing is recorded or sent: the last two
seconds lie in the browser's sound thread, and 0.4 of them go before the question. Where the internet hears, the microphone opens only at the touch, as before.

### Called by its name

"Agronika, why does it not steer?", without a touch ([PLAN-NAME.md](PLAN-NAME.md)). It comes with the first way and needs nothing more in the image than the two files above. Only where the
machine hears by itself the panel offers it, and it is off until the driver says *Yes*; kept in `localStorage` as `aoa-name`, or by `may('name')` and `allow(yes, 'name')`.
From then on the page keeps the microphone open, a small green microphone stands at the button, and a very small network in the browser's sound thread waits for the word. What it takes
for its name goes to the service as `{"do": "hear", "called": true, "sure": 1.7, ...}`; the service answers `{"called": false}` when the recogniser wrote down nothing like the name, and the
page then shows nothing. In the noise the name is often written down badly ("Hey a kamika"). Then the answer has a `need`, from 0 to 1: so clearly must what was said be a question that the
helper knows, or the page shows nothing either. That is looked at in the page (`ui/mind.js`), which is why the text comes back to it; it goes nowhere else and is dropped.

`state()` may say `deaf`, and then the microphone is closed until it is gone again (the page looks every three seconds):

| `deaf` | When | What the panel says |
|---|---|---|
| `"steering"` | AutoSteer is on, **if** the measurement below shows that hearing disturbs the steering on this machine | That it does not listen while the tractor steers itself |
| `"memory"` | Too little memory is free. Where only the service notices it, it says so itself; also when it got short after the panel was opened, once it has given a voice that was just stopped a second to leave | That there is too little memory |
| `"locked"` | The screen is locked, or shows something else than the guidance | Nothing |

With the button out of sight (`display: none`) it can not be called either.

To try: with a microphone and without; touched twice; no internet; the network slow; little memory; and above all **the steering loop's worst gap while the
machine is hearing**, on 2 and on 4 cores. The recogniser uses two threads at most, with the service's small share of the processor.

## Reading aloud

A question that was spoken is answered aloud, any other when *Read aloud* at the answer is touched; nothing else ever makes a sound ([PLAN-VOICE.md](PLAN-VOICE.md)). Until a voice is there
everything stays as it is: no button, no sound. It needs no internet once the voice is fetched, and no program from elsewhere: the two libraries are packages of Debian trixie.
It does not depend on "Asking by voice" above; with both, a spoken question gets a spoken answer.

| Where | What changes |
|---|---|
| Image | The packages `libonnxruntime1.21` and `libespeak-ng1` (with `espeak-ng-data`, 24 MB). From this repository `service/aoa/aloud.py`, `service/aoa/voice.py`, `knowledge/voices.json` and `knowledge/spoken.json` (how names and short words are said) |
| `speech.json` | `"voices": "/data/speech/voices"` beside what stands there for hearing; alone it is enough, too: `{"voices": "/data/speech/voices"}` |
| *System* page, root helper | *Reading aloud: fetch (63 MB)* and *Remove*; the size is the sum of `size`, 21 to 145 MB. `knowledge/voices.json` says which voice the language of the terminal has (`languages`) and which files it is made of (`voices`): each goes to `/data/speech/voices/<voice>/<name>`, after its size and SHA-256 were checked. Write to another name first and rename: a voice counts as there when all its files have their size. When the terminal is set to another language, offer that one's voice; eleven languages share one |
| the same | Show `licence` and `credit` of the voice there. For Supertonic 3 the licence must be handed on with it: a link to it, or its text |
| `aow-ask.service` | `BindReadOnlyPaths=-/data/speech` in place of making all of `/data` invisible, `MemoryMax=700M` as for hearing (never both at once: the voice ends before the recogniser starts). No network. The voice is a child of the service, so it has the same small share of the processor |
| `server.py`, `ask()` | `"say"` as another word, 30 s for it instead of 8. An answer is one sentence as a WAV in base64, 900 KB at most; the 1 MB that is read back today is enough |
| Chromium's rules | `"AutoplayAllowlist": ["http://localhost:5180"]`: after a call by name nobody has touched the screen, and without this Chromium may keep the page silent. If it does, the answer is only shown |
| `app.js` | Nothing |

What the service answers: `open` has `"aloud": true` when there is a voice for the language and memory for it. `{"do": "say", "lang": "hu", "text": "...", "at": 0}` gives `{"sound": "<WAV in base64>", "left": 2}`,
the first sentence of the text and how many follow; `"at": 1` the next. `{"sorry": "failed"}` when it could not be said.

To try: the volume beside a running engine; the warning tones of the program while it reads (they must come through as always); a touch while it reads; closing the panel; locking the screen
(`helper.close()` ends it, too); a change of the language; too little memory; and **the steering loop's worst gap while it reads**, on 2 and on 4 cores.
