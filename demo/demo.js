'use strict';
/* A made-up machine: what the terminal's page would tell the service is set here by hand. */
const $ = id => document.getElementById(id), params = new URLSearchParams(location.search);
let lang = LANGS[params.get('lang')] ? params.get('lang') : 'en', page = 'program';
const SAID = { '': '', 'RTK lost': 'AutoSteer disengaged - RTK fix lost', 'No strip': 'AutoSteer disengaged - no contour strip to follow', 'Too fast': 'AutoSteer disengaged - above maximum steering speed (25.0 km/h)',
  'Wheels the wrong way': 'AutoSteer off: steering runaway: the wheels turned away from the steer angle (at 12.1°, asked for -3.0°).',
  'Switch at the steering': 'AutoSteer off: steer module stopped steering (switch, button or kickout)' };
const m = { app: true, operator: true, steer: false, line: true, lost: false, rtk: true, sim: false, simSpeed: 0, fixes: false, ntrip: true, data: true, steerModule: true, idle: false, said: '', box: { angle: -3.4, roll: 1.2, pwm: 0, load: 12 }, tune: true, found: false, changed: false, suggests: false, deaf: '',
  field: { total: 200000, worked: 155000, covered: 149000, rate: 2.7 } };
// As AgOpenWeb writes them: sentences joined by \x1e, their values after \x1f.
const FOUND = "2\tPlay\t{value}\x1fvalue=2.4°\tMuch play: check the steering joints and the steer angle sensor's mounting\n", CHECKS = '1\tSteer angle sensor zero\t{value}\x1fvalue=0.2°\t\n1\tTurning speed\tleft {left}, right {right}\x1fleft=21°/s\x1fright=22°/s\t\n0\tRange of the sensor\tLearning...\t';
const TUNED = '14:05\tRoll zero\x1e({old} → {new})\x1fold=0.10°\x1fnew=0.35°\x1ePasses both ways disagree: the zero is off\n13:20\tLook-ahead\x1e({old} → {new})\x1fold=2.4\x1fnew=2.6\x1eWeaves across the line: longer look-ahead';
const state = () => ({ app: m.app, operator: m.operator, steer: m.steer, idle: m.idle, line: m.line, lost: m.lost, fix: m.rtk ? 4 : 1, sim: m.sim,
  ntrip: m.ntrip, data: m.data, deaf: m.deaf, modules: { steer: m.steerModule }, ...(m.box ? { box: { ...m.box, angle: m.sim ? 0 : m.box.angle } } : {}), field: m.field, tune: m.tune, checks: (m.found ? FOUND : '1\tPlay\t{value}\x1fvalue=0.6°\t\n') + CHECKS, tuned: m.changed ? TUNED : '',
  held: m.suggests ? 'Roll zero\x1eStarting value {start}, suggested {new}\x1fstart=0.10°\x1fnew=1.90°' : '', ...(m.said ? { said: SAID[m.said], ago: 5 } : {}) });
// How it steers: what is set, and a drive of the test rig (tests/drive.json) with a gain that is far too high.
const set = {}; let drives = null, at = 0;
const tool = { offset: 0, overlap: 0, turns: false };
// How far it leans to the right, as the program reads it, while it stands.
let leans = 0;
setInterval(() => { if (leans) ask.drive({ t: at += 0.1, engaged: false, line: 0, speed: 0, pwm: 0, roll: leans }); }, 100);
const tuned = () => ({ ...(drives?.learnt || {}), gain: set.proportionalGain, minPwm: set.minPwm, maxPwm: set.maxPwm, hold: set.steerResponseHold, integral: set.integralGain });
async function drive() {
  drives = await (await fetch('/drive.json')).json();
  Object.assign(set, drives.set);
  drives.samples.forEach((s, i) => ask.drive({ ...Object.fromEntries(drives.names.map((n, k) => [n, s[k]])), t: at + i / 10 }));
  at += drives.samples.length / 10 + 60;
}
const LABELS = { app: 'Guidance program answers', operator: 'This screen has the control', steer: 'AutoSteer is on', idle: 'Module says: not steering', line: 'A line is chosen',
  lost: 'No position', rtk: 'RTK fix', sim: 'Simulator', fixes: 'A receiver sends positions: no simulator then', ntrip: 'NTRIP switched on', data: 'Correction arrives', steerModule: 'Steering module heard',
  tune: 'Automatic tuning is on', found: 'The tractor check found play', changed: 'The tuning changed something', suggests: 'The tuning suggests something' };

// What the program's buttons do, and that it refuses what can not be. With ?act=0 the page can do nothing, as in an older AgOpenOS.
const op = { sectionAuto: false, sectionManual: false, youturn: false, contour: false, executing: false, nudgeOffset: 0 }, tools = { headlandOn: false, skipRows: 0, skipMode: 0, tramMode: 0, autoTrack: false }, sections = [0, 0, 0, 0, 0, 0], view = { scale: 4, tilt: 0, steep: 1.1 }, config = { autosteer: { nudgeDistance: 20 }, display: { isDayMode: true } };
const names = ['AB 1', 'AB 2'], sent = []; let chosen = 0, flags = 0, heading = 0;
// At the end of the field the tractor turns round, and the program tells the offset as the driver sees it from then on.
const turnRound = () => { heading += Math.PI; op.nudgeOffset = -op.nudgeOffset; };
const flip = (o, n) => () => { o[n] = !o[n]; }, shift = cm => () => { op.nudgeOffset += cm / 100; }, change = way => () => { chosen = (chosen + way + names.length) % names.length; m.steer = op.youturn = false; };
let told = null;
const turn = () => { if (!m.steer) told = { text: 'Enable autosteer first', at: performance.now() }; else if (m.line) { op.executing = true; setTimeout(() => { op.executing = false; }, 4000); } };
// As the program does it: the buttons for all of them set each one, too.
const all = () => { sections.fill(op.sectionAuto ? 5 : op.sectionManual ? 1 : 0); };
const COMMANDS = { 'autosteer.toggle': () => { m.steer = !m.steer && m.line && !m.lost; if (m.steer && op.contour) setTimeout(() => { m.steer = false; m.said = 'No strip'; draw(); }, 100); }, 'section.master': () => { flip(op, 'sectionAuto')(); op.sectionManual = false; all(); }, 'section.manual': () => { flip(op, 'sectionManual')(); op.sectionAuto = false; all(); }, 'youturn.toggle': flip(op, 'youturn'),
  'contour.toggle': flip(op, 'contour'), 'headland.toggle': flip(tools, 'headlandOn'), 'youturn.manualLeft': turn, 'youturn.manualRight': turn, 'display.toggleTheme': flip(config.display, 'isDayMode'), 'flag.placeHere': () => { flags++; },
  'sim.toggleEnable': () => { if (m.fixes && !m.sim) return; m.sim = !m.sim; m.steer = false; }, 'sim.speedUp': () => { m.simSpeed = Math.min(25, m.simSpeed + 0.5); }, 'sim.stop': () => { m.simSpeed = 0; },
  'youturn.skipCycle': () => { tools.skipRows = (tools.skipRows + 1) % 10; }, 'youturn.skipToggle': () => { tools.skipMode = (tools.skipMode + 1) % 3; }, 'track.autoTrack': flip(tools, 'autoTrack'), 'tram.cycle': () => { tools.tramMode = (tools.tramMode + 1) % 4; },
  'track.resetNudge': () => { op.nudgeOffset = 0; }, 'section.toggle': n => { sections[n] = { 0: 5, 1: 0 }[sections[n]] ?? 1; },
  'track.snapPivot': shift(3), 'track.cycle': change(1), 'track.cycleBack': change(-1), 'track.nudgeLeft': shift(-20), 'track.nudgeRight': shift(20), 'track.fineNudgeLeft': shift(-5), 'track.fineNudgeRight': shift(5) };
const deeds = AgronikaDeeds.make({ send: c => { sent.push(c); setTimeout(() => { const [what, n] = c.split('|'); COMMANDS[what](n); draw(); }, 120); }, linked: () => m.app, mine: () => m.operator, said: () => told, flags: () => flags, ...(params.get('sim') === '0' ? {} : { sim: () => ({ on: m.sim, speed: m.simSpeed, ten: false }) }), config: () => config, view: { get: () => view, set: v => Object.assign(view, v) },
  tick: () => ({ sections, op: { ...op, autoSteer: m.steer, autoSteerAvail: m.line, moduleNotSteering: m.idle }, tools, activeTrackName: m.line ? names[chosen] : '', crossTrackError: 0.03, pose: { heading } }) });
function el(tag, props, ...kids) { const e = Object.assign(document.createElement(tag), props); e.append(...kids); return e; }
const ask = AgOpenAI.mount({
  box: document.querySelector('main'), button: $('st-ask'), lang: () => lang, rtl: () => RTL.includes(lang), state,
  call: async r => (await fetch('/api/ask', { method: 'POST', body: JSON.stringify(r) })).json(),
  where: async names => AgronikaSpot.find(names, $('demo')),       // the made-up machine stands for the program's page
  page: name => { page = name; draw(); }, tuned, tool: () => tool, ...(params.get('act') === '0' ? {} : { act: deeds.act, now: deeds.now }),
  apply: async all => { await window.applies?.(); for (const [n, v] of Object.entries(all)) n === 'tool.offset' ? (tool.offset = v, m.steer = false) : set[n] = v; draw(); },
});
function draw() {
  $('t1').textContent = STR.en['tab-program']; $('t2').textContent = STR.en['tab-system'];
  $('tab-program').classList.toggle('on', page === 'program'); $('tab-system').classList.toggle('on', page !== 'program');
  document.documentElement.lang = lang;
  const choose = el('select', { onchange: e => { lang = e.target.value; ask.close(); } }, ...Object.entries(LANGS).map(([v, n]) => el('option', { value: v, textContent: n, selected: v === lang })));
  const said = el('select', { onchange: e => { m.said = e.target.value; } }, ...Object.keys(SAID).map(s => el('option', { value: s, textContent: s || '-', selected: s === m.said })));
  $('demo').replaceChildren(el('h1', { textContent: 'A made-up machine' }), el('p', { textContent: 'Set how it is, then touch the sign at the left. Open page: ' + page }), choose,
    ...Object.entries(LABELS).map(([k, label]) => el('label', { className: 'row' }, el('input', { type: 'checkbox', checked: m[k], onchange: e => { m[k] = e.target.checked; } }), el('span', { className: 'name', textContent: label }))),
    el('p', { textContent: 'The program said just now:' }), said,
    el('p', { textContent: 'Steering: ' + (Object.entries(set).map(([n, v]) => n + ' ' + v).join(', ') || 'nothing driven yet') }), el('button', { id: 'drove', textContent: 'Drive two minutes', onclick: async () => { await drive(); draw(); } }),
    el('p', { textContent: `Implement: ${tool.offset} m to the right, ${tool.overlap} m overlap. Leans to the right, degrees:` }), el('input', { id: 'leans', type: 'number', value: leans, onchange: e => { leans = +e.target.value; } }));
}
$('tab-program').onclick = () => { page = 'program'; draw(); };
$('tab-system').onclick = () => { page = 'ready'; draw(); };
draw();
