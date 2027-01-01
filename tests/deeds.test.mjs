// What operates the guidance program (ui/deeds.js), against a stand-in that switches over as the program does: node --test tests/deeds.test.mjs
import test from 'node:test';
import assert from 'node:assert/strict';
import { createRequire } from 'node:module';
const Deeds = createRequire(import.meta.url)('../ui/deeds.js');

// As AgOpenWeb does it: buttons switch over, and what is not possible is refused with a sentence.
function program(how = {}) {
  const m = { link: true, mine: true, line: true, room: true, slow: 60, sent: [], said: null, names: ['AB 1', 'AB 2'], at: 0, flags: 0, headland: true, deaf: false, tools: { headlandOn: false },
    config: { autosteer: { nudgeDistance: 20 }, display: { isDayMode: true } }, ...how };
  m.op = { autoSteer: false, autoSteerAvail: true, sectionAuto: false, sectionManual: false, youturn: false, contour: false, executing: false, nudgeOffset: 0, ...how.op };
  const tell = text => { m.said = { text, at: performance.now() }; }, flip = (o, n) => { o[n] = !o[n]; };
  const does = {
    'autosteer.toggle': () => !m.op.autoSteer && !m.line ? tell('AutoSteer not available - no active track') : (flip(m.op, 'autoSteer'),
      m.op.autoSteer && m.op.contour && m.strip === false && setTimeout(() => { m.op.autoSteer = false; tell('AutoSteer disengaged - no contour strip to follow'); }, 260)),
    'section.master': () => { flip(m.op, 'sectionAuto'); if (m.op.sectionAuto) m.op.sectionManual = false; m.sections = m.sections.map(() => m.op.sectionAuto ? 2 : 0); },
    'section.manual': () => { flip(m.op, 'sectionManual'); if (m.op.sectionManual) m.op.sectionAuto = false; m.sections = m.sections.map(() => m.op.sectionManual ? 1 : 0); },
    'youturn.toggle': () => flip(m.op, 'youturn'), 'contour.toggle': () => { flip(m.op, 'contour'); if (m.strip === false) setTimeout(() => { m.op.autoSteer = false; }, m.drop || 80); },
    'headland.toggle': () => m.headland ? flip(m.tools, 'headlandOn') : tell('No headland defined'),
    'youturn.manualLeft': () => { if (m.no) tell(m.no); else if (m.late) { tell('RTK lost'); setTimeout(() => { m.op.executing = true; }, m.late); } else m.op.executing = m.room; }, 'youturn.manualRight': () => { m.op.executing = true; },
    'display.toggleTheme': () => flip(m.config.display, 'isDayMode'), 'flag.placeHere': () => { m.flags++; },
    'track.autoTrack': () => flip(m.tools, 'autoTrack'), 'track.resetNudge': () => { m.op.nudgeOffset = 0; }, 'youturn.skipCycle': () => { m.tools.skipRows = ((m.tools.skipRows || 0) + 1) % 10; },
    'youturn.skipToggle': () => { m.tools.skipMode = ((m.tools.skipMode || 0) + 1) % 3; m.tools.skipRows = m.tools.skipMode ? Math.max(1, m.chosen || 0) : m.chosen || 0; },
    'tram.cycle': () => { m.tools.tramMode = m.lines ? (m.tools.tramMode ? 0 : 2) : ((m.tools.tramMode || 0) + 1) % 4; },
    'track.snapPivot': () => { m.op.nudgeOffset += m.xte; m.xte = 0; },
    'track.cycle': () => { m.at = (m.at + 1) % m.names.length; m.op.autoSteer = m.op.youturn = false; }, 'track.cycleBack': () => { m.at = (m.at + m.names.length - 1) % m.names.length; m.op.autoSteer = m.op.youturn = false; },
  };
  m.sim = { on: false, speed: 0, ten: false, ...how.sim };
  Object.assign(does, {
    'sim.toggleEnable': () => m.fixes && !m.sim.on ? tell('Simulator not turned on: a GPS receiver is sending fixes') : (flip(m.sim, 'on'), setTimeout(() => { m.op.autoSteer = false; }, 40)),
    'sim.speedUp': () => { m.sim.speed = Math.min(25, m.sim.speed + 0.5); }, 'sim.stop': () => { m.sim.speed = 0; },
  });
  for (const [way, sign] of [['Left', -1], ['Right', 1]]) for (const [name, part] of [['nudge', 1], ['fineNudge', 0.25]])
    does[`track.${name}${way}`] = () => { m.op.nudgeOffset += sign * part * m.config.autosteer.nudgeDistance / 100; };
  // A touch: off, automatic, on. The program tells 0 for off, 1 for on, and 2 to 5 for automatic.
  m.sections ||= Array(4).fill(m.op.sectionAuto ? 2 : m.op.sectionManual ? 1 : 0);
  for (let n = 0; n < 4; n++) does[`section.toggle|${n}`] = () => { m.sections[n] = { 0: 5, 1: 0 }[m.sections[n]] ?? 1; };
  for (const n of [1, 2]) does[`section.toggleZone|${n}`] = () => { for (const i of n === 1 ? [0, 1] : [2, 3]) m.sections[i] = { 0: 5, 1: 0 }[m.sections[i]] ?? 1; };
  m.xte = 0; m.heading = 0.1;
  m.round = () => { m.heading += Math.PI; m.op.nudgeOffset = -m.op.nudgeOffset; };       // the program tells the offset as the driver sees it
  const deeds = Deeds.make({ send: c => { m.sent.push(c); assert.ok(does[c], c); if (!m.deaf) setTimeout(does[c], m.slow); }, linked: () => m.link, mine: () => m.mine, said: () => m.said, ...(m.view ? { view: { get: () => ({ ...m.view, steep: 1.1 }), set: v => { m.view = v; } } } : {}), flags: () => m.flags, ...(how.sim === null ? {} : { sim: () => m.sim }), ...('bounded' in how ? { bounded: () => how.bounded } : {}),
    tick: () => m.old || ({ op: m.op, tools: m.tools, sections: m.sections, activeTrackName: m.names[m.at], crossTrackError: m.xte, pose: { heading: m.heading } }), config: () => m.config });
  return Object.assign(m, deeds);
}
const all = (cases, act) => Promise.all(cases.map(async c => { try { await act(...c); } catch (e) { e.message = `${c[0]}: ${e.message}`; throw e; } }));

test('each deed sends what the button sends, and is done when the program tells it back', () => all([
  ['steer-on', {}, ['autosteer.toggle']], ['steer-off', { op: { autoSteer: true } }, ['autosteer.toggle']],
  ['sections-on', {}, ['section.master']], ['sections-off', { op: { sectionAuto: true } }, ['section.master']], ['sections-off', { op: { sectionManual: true } }, ['section.manual']],
  ['turns-on', {}, ['youturn.toggle']], ['turns-off', { op: { youturn: true } }, ['youturn.toggle']], ['turn-left', {}, ['youturn.manualLeft']], ['turn-right', {}, ['youturn.manualRight']],
  ['contour-on', {}, ['contour.toggle']], ['contour-off', { op: { contour: true } }, ['contour.toggle']], ['headland-on', {}, ['headland.toggle']], ['headland-off', { tools: { headlandOn: true } }, ['headland.toggle']],
  ['line-here', { xte: 0.31 }, ['track.snapPivot']], ['flag', {}, ['flag.placeHere']], ['night', {}, ['display.toggleTheme']],
  ['day', { config: { autosteer: {}, display: { isDayMode: false } } }, ['display.toggleTheme']],
  ['sim-on', {}, ['sim.toggleEnable']], ['sim-off', { sim: { on: true, speed: 5 } }, ['sim.toggleEnable']], ['sim-stop', { sim: { on: true, speed: 5 } }, ['sim.stop']], ['sim-stop', { sim: { on: true, speed: -2 } }, ['sim.stop']],
  ['sim-go', { sim: { on: true } }, Array(16).fill('sim.speedUp')], ['sim-go', { sim: { on: true, ten: true } }, Array(2).fill('sim.speedUp')], ['sim-go', { sim: { on: true, speed: -2 } }, Array(20).fill('sim.speedUp')],
], async (id, how, sent) => {
  const m = program(how);
  if (how.xte) m.xte = how.xte;
  assert.deepEqual(await m.act(id), { done: true, was: false });
  assert.deepEqual(m.sent, sent);
}));

test('one section, or one zone, by its number', () => all([
  ['off, from automatic', {}, 'section-off', 1, { done: true, was: false, cm: 1 }, ['section.toggle|0', 'section.toggle|0'], [0, 0, 1, 5]], ['off, from on', {}, 'section-off', 3, { done: true, was: false, cm: 3 }, ['section.toggle|2'], [2, 0, 0, 5]],
  ['on: automatic', {}, 'section-on', 2, { done: true, was: false, cm: 2 }, ['section.toggle|1'], [2, 5, 1, 5]], ['off already', {}, 'section-off', 2, { done: true, was: true, cm: 2 }, [], [2, 0, 1, 5]], ['on already', {}, 'section-on', 3, { done: true, was: true, cm: 3 }, [], [2, 0, 1, 5]],
  ['there is none', {}, 'section-off', 5, { done: false, why: 'failed', few: 4 }, [], [2, 0, 1, 5]], ['no field', { sections: [] }, 'section-off', 1, { done: false, why: 'failed' }, [], []], ['which one?', {}, 'section-off', null, { done: false, why: 'failed', few: 4 }, [], [2, 0, 1, 5]],
  ['a zone', { sections: [5, 5, 0, 0], config: { tool: { isSectionsNotZones: false, zones: 2, zoneRanges: [0, 2, 4] } } }, 'section-on', 2, { done: true, was: false, cm: 2 }, ['section.toggleZone|2'], [5, 5, 5, 5]],
], async (name, how, id, cm, came, sent, now) => { const m = program({ sections: [2, 0, 1, 5], ...how }); assert.deepEqual([await m.act(id, { cm }), m.sent, m.sections], [came, sent, now]); }));

// "All sections off" was told as done while one that was switched on by its number went on spraying.
test('all of them, when some were switched by their number', () => all([
  ['off, but for one', { sections: [0, 0, 1, 0] }, 'sections-off', ['section.toggle|2'], [0, 0, 0, 0]], ['off, two of them automatic', { sections: [5, 0, 1, 2] }, 'sections-off', ['section.toggle|0', 'section.toggle|0', 'section.toggle|2', 'section.toggle|3', 'section.toggle|3'], [0, 0, 0, 0]],
  ['off, with the button on', { op: { sectionAuto: true }, sections: [2, 0, 1, 5] }, 'sections-off', ['section.master'], [0, 0, 0, 0]], ['off, by hand', { op: { sectionManual: true }, sections: [1, 0, 1, 1] }, 'sections-off', ['section.manual'], [0, 0, 0, 0]],
  ['on, but for one', { op: { sectionAuto: true }, sections: [2, 0, 1, 5] }, 'sections-on', ['section.toggle|1'], [2, 5, 1, 5]], ['on, one of them already', { sections: [0, 0, 5, 0] }, 'sections-on', ['section.master'], [2, 2, 2, 2]],
  ['a zone off', { sections: [0, 0, 1, 1], config: { tool: { isSectionsNotZones: false, zones: 2, zoneRanges: [0, 2, 4] } } }, 'sections-off', ['section.toggleZone|2'], [0, 0, 0, 0]],
], async (name, how, id, sent, now) => { const m = program(how); assert.deepEqual([await m.act(id), m.sent, m.sections], [{ done: true, was: false }, sent, now]); }));

test('without a line there is none to put back to its place', async () => { const m = program({ names: [''], op: { nudgeOffset: 0 } }); assert.equal((await m.act('line-zero')).done, false); });

test('the rows that are skipped, tram lines, the nearest line, and the line back to its place', () => all([
  ['two rows', { tools: {} }, 'skip', 2, 2, ({ tools }) => tools.skipRows === 2], ['round again', { tools: { skipRows: 8 } }, 'skip', 1, 3, ({ tools }) => tools.skipRows === 1], ['none', { tools: { skipRows: 7 } }, 'skip-off', null, 3, ({ tools }) => tools.skipRows === 0],
  ['none, from every other', { tools: { skipRows: 2, skipMode: 1 }, chosen: 2 }, 'skip-off', null, 10, ({ tools }) => !tools.skipRows && !tools.skipMode], ['none, from what is worked', { tools: { skipRows: 1, skipMode: 2 } }, 'skip-off', null, 1, ({ tools }) => !tools.skipRows && !tools.skipMode],
  ['tram lines', { tools: {} }, 'tram-on', null, 1, ({ tools }) => tools.tramMode === 1], ['gone', { tools: { tramMode: 1 } }, 'tram-off', null, 3, ({ tools }) => tools.tramMode === 0], ['gone, only lines', { tools: { tramMode: 2 }, lines: true }, 'tram-off', null, 1, ({ tools }) => tools.tramMode === 0],
  ['the nearest', { tools: {} }, 'pick-on', null, 1, ({ tools }) => tools.autoTrack], ['and not', { tools: { autoTrack: true } }, 'pick-off', null, 1, ({ tools }) => !tools.autoTrack], ['back', { op: { nudgeOffset: 0.35 } }, 'line-zero', null, 1, ({ op }) => op.nudgeOffset === 0],
], async (name, how, id, cm, touches, so) => {
  const m = program(how), r = await m.act(id, { cm });
  assert.deepEqual(r, { done: true, was: false, ...(cm ? { cm } : {}) }); assert.equal(m.sent.length, touches); assert.ok(so(m));
  assert.equal((await m.act(id, { cm })).was, true); assert.equal(m.sent.length, touches);
}));
test('a number that makes no sense skips nothing', async () => { const m = program(); for (const cm of [null, 0, 10, 2.5]) assert.equal((await m.act('skip', { cm })).done, false); assert.deepEqual(m.sent, []); });

test('the map comes nearer and tilts on this screen, without control or a link; a page that can not do it does nothing', async () => {
  const m = program({ view: { scale: 4, tilt: 0 }, mine: false, link: false });
  assert.deepEqual(await m.act('zoom-in'), { done: true, was: false }); assert.ok(Math.abs(m.view.scale - 6.8) < 1e-9);
  await m.act('zoom-out'); assert.ok(Math.abs(m.view.scale - 4) < 1e-9);
  assert.deepEqual(await m.act('flat'), { done: true, was: true }); await m.act('deep'); assert.equal(m.view.tilt, 1.1); assert.deepEqual(await m.act('deep'), { done: true, was: true });
  m.view.scale = 199.9; assert.deepEqual(await m.act('zoom-in'), { done: true, was: true }); assert.deepEqual(m.sent, []);
  assert.deepEqual(await program().act('zoom-in'), { done: false, why: 'failed' });
});

test('what is so already is not switched over', () => all([
  ['steer-on', { op: { autoSteer: true } }], ['steer-off', {}], ['sections-on', { op: { sectionAuto: true } }], ['sections-off', {}], ['turns-off', {}], ['contour-off', {}], ['headland-off', {}], ['day', {}], ['line-here', {}],
  ['sim-on', { sim: { on: true } }], ['sim-off', {}], ['sim-stop', { sim: { on: true } }], ['sim-go', { sim: { on: true, speed: 3 } }],
], async (id, how) => {
  const m = program(how);
  assert.deepEqual(await m.act(id), { done: true, was: true });
  assert.deepEqual(m.sent, []);
}));

test('the line goes by the step that is set, as near as it comes, and it says how far', () => all([
  ['line-right', null, 20, ['track.nudgeRight']], ['line-right', 5, 5, ['track.fineNudgeRight']], ['line-left', 25, 25, ['track.nudgeLeft', 'track.fineNudgeLeft']],
  ['line-left', 7, 5, ['track.fineNudgeLeft']], ['line-right', 1, 5, ['track.fineNudgeRight']],
], async (id, cm, went, sent) => {
  const m = program();
  assert.deepEqual(await m.act(id, { cm }), { done: true, was: false, cm: went });
  assert.deepEqual(m.sent, sent);
  assert.ok(Math.abs(Math.abs(m.op.nudgeOffset) - went / 100) < 1e-9);
}));

// real/deeds.mjs found it in the program itself: the driver's right is the other side of the line after the turn at the end of the field.
test('a shift is undone to where the line was, on the way back, too', () => all([
  ['the same way', {}, 'line-right', 10, false, 'line-left', 0], ['turned round', {}, 'line-right', 10, true, 'line-right', 0], ['the other side', {}, 'line-left', 5, true, 'line-left', 0],
  ['it was shifted before', { op: { nudgeOffset: 0.3 } }, 'line-left', 20, true, 'line-left', -0.3], ['and lies at nought now', { op: { nudgeOffset: -0.1 } }, 'line-right', 10, true, 'line-right', 0.1],
], async (name, how, id, cm, round, back, off) => {
  const m = program(how);
  assert.equal((await m.act(id, { cm })).done, true);
  if (round) m.round();
  assert.deepEqual(await m.act('line-back'), { done: true, was: false, cm, id: back });
  assert.ok(Math.abs(m.op.nudgeOffset - off) < 1e-9, `${m.op.nudgeOffset}`);
  assert.deepEqual(m.sent.filter(c => c.endsWith(back === 'line-right' ? 'Left' : 'Right')).length > 0, !round);
}));
test('nothing to undo: no shift, or another line now', async () => {
  const m = program();
  assert.deepEqual(await m.act('line-back'), { done: false, why: 'failed' });
  await m.act('line-right', { cm: 5 }); await m.act('line-next');
  assert.deepEqual(await m.act('line-back'), { done: false, why: 'failed' });
  assert.deepEqual(m.sent, ['track.fineNudgeRight', 'track.cycle']);
});
// Measured in the program itself: with nothing to follow it switches the steering off 30 to 85 ms after it says that contour is on.
test('contour switches the steering off a moment later: told, too', async () => {
  const off = program({ op: { autoSteer: true }, strip: false }), on = program({ op: { autoSteer: true } });
  assert.deepEqual(await Promise.all([off.act('contour-on'), on.act('contour-on')]), [{ done: true, was: false, stopped: true }, { done: true, was: false }]);
});
// In the program itself "turn left" with the steering off was refused at once, and told four seconds later.
test('refused with words: told a second later, not after the whole wait; other words do not end it', async () => {
  const no = program({ no: 'Enable autosteer first' }), other = program({ late: 700 }), from = performance.now();
  const [a, b] = await Promise.all([no.act('turn-left').then(r => [r, performance.now() - from]), other.act('turn-left')]);
  assert.deepEqual(a[0], { done: false, why: 'failed', said: 'Enable autosteer first' });
  assert.ok(a[1] < 1600, `${a[1]} ms`); assert.deepEqual(b, { done: true, was: false });
});
// The program takes the steering on, and off again 0.1 s later (once 0.26 s), when there is nothing to follow or it goes too fast. "It is on" was told, and nobody steered.
test('the steering that does not stay on is not told as on; switched off by the driver it was', async () => {
  const m = program({ op: { contour: true }, strip: false }), off = program(), soon = program();
  const [a, b, c] = await Promise.all([m.act('steer-on'), off.act('steer-on'), new Promise(r => setTimeout(r, 200)).then(() => off.act('steer-off'))]);
  assert.deepEqual(a, { done: false, why: 'failed', said: 'AutoSteer disengaged - no contour strip to follow' });
  assert.deepEqual([b, c, off.op.autoSteer, off.sent.length], [{ done: true, was: false }, { done: true, was: false }, false, 2]);
  assert.deepEqual(await Promise.all([soon.act('steer-on'), soon.act('steer-off')]), [{ done: true, was: false }, { done: true, was: false }]);      // before it was on at all
});
// "Off" 20 ms after "on" can be done between two looks of "on". That waited two seconds more for what had been, and refused every other deed meanwhile.
test('on, and off again before anybody saw it: the next deed is taken', async () => {
  const m = program(), on = m.act('steer-on'); m.slow = 5;
  const off = await new Promise(r => setTimeout(r, 20)).then(() => m.act('steer-off'));
  assert.deepEqual([off, m.op.autoSteer, m.sent.length], [{ done: true, was: false }, false, 2]);
  assert.deepEqual(await Promise.race([on, new Promise(r => setTimeout(r, 200, 'it still waits'))]), { done: true, was: false });
  assert.deepEqual(await m.act('sections-on'), { done: true, was: false });
});
// AgOpenWeb calls its link quiet when nothing came for 0.8 s, and gives it up after 2.5 s. An order in between was refused at once, "off" as well.
test('the link is quiet for a moment: the order waits for it', async () => {
  const quiet = (m, ms) => { m.link = false; setTimeout(() => { m.link = true; }, ms); return m; };
  const off = quiet(program({ op: { sectionAuto: true } }), 400), steers = quiet(program({ op: { autoSteer: true } }), 400), gone = quiet(program(), 5000), both = quiet(program(), 300);
  // What stands there when the link is back is old until the next one comes: the program ended the steering meanwhile, and a touch would make "on" of it.
  const old = quiet(program({ op: { autoSteer: true } }), 300); old.old = { op: { ...old.op }, tools: {}, activeTrackName: 'AB 1', pose: { heading: 0 } }; old.op.autoSteer = false; setTimeout(() => { old.old = null; }, 420);
  const soon = () => ({ until: Date.now() + 1500 }), on = both.act('steer-on', soon()), from = performance.now();
  const all = await Promise.all([off.act('sections-off', soon()), steers.act('steer-off', soon()), gone.act('flag', soon()), old.act('steer-off', soon()), new Promise(r => setTimeout(r, 100)).then(() => both.act('steer-off', soon()))]);
  assert.deepEqual(all.slice(0, 4), [{ done: true, was: false }, { done: true, was: false }, { done: false, why: 'link' }, { done: true, was: true }]);
  assert.deepEqual([off.sent, steers.op.autoSteer, gone.sent, old.sent, old.op.autoSteer], [['section.master'], false, [], [], false]);
  await on; assert.deepEqual([both.op.autoSteer, both.sent, all[4].done], [false, [], true]);              // "off" said after "on" counts
  assert.ok(performance.now() - from < 2500);
});
// The computer's clock is set by the GPS or the network at any moment. Set back by a minute, "steering on" waited for the link all that time, and switched it on when nobody thought of it any more.
test('the clock of the computer may be set meanwhile', async () => {
  const m = program(), real = Date.now; m.link = false;
  try {
    const on = m.act('steer-on', { until: Date.now() + 600 }); setTimeout(() => { Date.now = () => real() - 60000; }, 100); setTimeout(() => { m.link = true; }, 1200);
    assert.deepEqual(await on, { done: false, why: 'link' });
  } finally { Date.now = real; }
  assert.deepEqual([m.op.autoSteer, m.sent], [false, []]);
});
// The order comes from the system's page, and each page counts performance.now() from its own beginning: a limit in it let an order wait for minutes, or refused all of them. So the limit is a time of day.
test('the limit comes from another page, and is never longer than two seconds', async () => {
  const late = program(), back = program(), from = performance.now(); late.link = back.link = false; setTimeout(() => { late.link = true; }, 900);
  const first = late.act('steer-on', { until: Date.now() + 600 }).then(r => [r, performance.now() - from]);
  const far = back.act('steer-on', { until: Date.now() + 3600000 }).then(r => [r, performance.now() - from]);      // the clock was set back by an hour on the way
  const [[one, ms], [two, more]] = await Promise.all([first, far]);
  assert.deepEqual([one, two, late.sent, back.sent, late.op.autoSteer], [{ done: false, why: 'link' }, { done: false, why: 'link' }, [], [], false]);
  assert.ok(ms < 850 && more < 2300, `${ms} ${more}`);
});
// The steering, and a moment later the sections, as fingers do it: whether the steering stays on is looked at beside it.
test('the next deed does not wait until the steering has proved to stay on', async () => {
  for (const [first, how] of [['steer-on', {}], ['contour-on', { op: { autoSteer: true } }]]) {
    const m = program(how), a = m.act(first); await new Promise(r => setTimeout(r, 200));
    assert.deepEqual(await m.act('sections-on'), { done: true, was: false }, first);
    const c = m.act('headland-on'); assert.deepEqual([await a, await c], [{ done: true, was: false }, { done: true, was: false }], first);
  }
  // "Off" just when contour is about to end the steering by itself: a touch of the button then would make "on" of it.
  for (const late of [70, 100, 120, 140]) {
    const m = program({ op: { autoSteer: true }, strip: false }), a = m.act('contour-on'); await new Promise(r => setTimeout(r, late));
    assert.equal((await m.act('steer-off')).done, true); await a; assert.deepEqual([m.op.autoSteer, m.sent], [false, ['contour.toggle']], `${late} ms`);
  }
  // The same with another deed done in between, which is ready before contour ends the steering.
  const m = program({ op: { autoSteer: true }, strip: false, slow: 5, drop: 260 }), a = m.act('contour-on'); await new Promise(r => setTimeout(r, 60));
  assert.equal((await m.act('sections-on')).done, true); assert.equal(m.op.autoSteer, true);
  await m.act('steer-off'); await a; await new Promise(r => setTimeout(r, 300)); assert.deepEqual([m.op.autoSteer, m.sent], [false, ['contour.toggle', 'section.master']]);
});
// The switch for the steering waits the whole time: "it did not work", and then it steers, must never be.
test('words do not cut short the steering', async () => {
  const m = program({ slow: 1500 }); setTimeout(() => { m.said = { text: 'RTK lost', at: performance.now() }; }, 30);
  assert.deepEqual(await m.act('steer-on'), { done: true, was: false });
});
test('a line that is not followed is left alone', async () => {
  const m = program({ op: { contour: true } });
  for (const id of ['line-left', 'line-right', 'line-here', 'line-next', 'line-before', 'line-back']) assert.deepEqual(await m.act(id), { done: false, why: 'failed', contour: true }, id);
  // The program makes no turn in contour mode, and hides its buttons: "at the end of the field it turns by itself" was told, and it drove over the boundary.
  for (const id of ['turns-on', 'turn-left', 'turn-right', 'pick-on']) assert.deepEqual(await m.act(id), { done: false, why: 'failed', contour: true }, id);
  assert.deepEqual(m.sent, []);
  const both = program({ op: { youturn: true } }); assert.deepEqual(await both.act('contour-on'), { done: true, was: false, contour: true });
  const none = program({ names: [''] }), turning = program({ op: { executing: true } });          // "under the tractor already", with no line or in a turn, where the distance is another one
  assert.equal((await none.act('line-here')).was ?? false, false); assert.deepEqual([none.sent, (await turning.act('line-here')).was ?? false], [['track.snapPivot'], false]);
});

// Coming out of a turn the tractor looks back along the next row, and the program still takes the side from the row before: "to the right" went to the left.
test('in a turn nothing is shifted, and no other turn is begun', async () => {
  const m = program(); await m.act('line-right', { cm: 10 }); m.sent.length = 0; m.op.executing = true;
  for (const id of ['line-left', 'line-right', 'line-here', 'line-back', 'turn-left', 'turn-right']) assert.deepEqual(await m.act(id), { done: false, why: 'failed', turning: true }, id);
  assert.deepEqual(m.sent, []); m.op.executing = false; m.round();
  assert.deepEqual(await m.act('line-back'), { done: true, was: false, cm: 10, id: 'line-right' });                       // and the undoing is not lost
});
test('automatic turns: what ends them is told, and that none comes without a boundary', async () => {
  const m = program({ op: { autoSteer: true, youturn: true }, bounded: true }), bare = program({ bounded: false });
  assert.deepEqual(await m.act('line-next'), { done: true, was: false, name: 'AB 2', stopped: true, ended: ['turns-off'] });
  assert.deepEqual(await m.act('turns-on'), { done: true, was: false }); assert.deepEqual(await m.act('turns-off'), { done: true, was: false });
  assert.deepEqual([await bare.act('turns-on'), await bare.act('turns-on'), await bare.act('turns-off')], [{ done: true, was: false, bare: true }, { done: true, was: true, bare: true }, { done: true, was: false }]);
});
test('all the sections on, or off, taken back: each is as it was', () => all([
  ['one was off', { op: { sectionAuto: true }, sections: [5, 5, 0, 5] }, 'sections-on', [5, 5, 0, 5], { id: 'sections-on', before: true }],
  ['all off but one', { op: { sectionAuto: true }, sections: [5, 5, 0, 5] }, 'sections-off', [5, 5, 0, 5], { id: 'sections-on', before: true }],
  ['all were on', { op: { sectionAuto: true } }, 'sections-off', [2, 2, 2, 2], { id: 'sections-on' }], ['all were off', {}, 'sections-on', [0, 0, 0, 0], { id: 'sections-off' }],
  ['by hand, one off', { op: { sectionManual: true }, sections: [1, 0, 1, 1] }, 'sections-off', [1, 0, 1, 1], { id: 'sections-on', before: true }],
  ['zones', { op: { sectionAuto: true }, sections: [5, 5, 0, 0], config: { tool: { isSectionsNotZones: false, zones: 2, zoneRanges: [0, 2, 4] } } }, 'sections-on', [5, 5, 0, 0], { id: 'sections-on', before: true }],
], async (name, how, id, back, told) => {
  const m = program(how), on = m.op.sectionAuto; await m.act(id);
  assert.deepEqual(await m.act('sections-back'), { done: true, was: false, ...told }, name); assert.deepEqual([m.sections.map(c => c && 1), m.op.sectionAuto], [back.map(c => c && 1), on], name);
  await m.act('sections-back'); assert.equal(m.sections.every(c => !c === (id === 'sections-off')), true, name + ', and the undoing undone');
  // What somebody switched since stays.
  if (name === 'one was off') { await m.act('sections-back'); await m.act('sections-on'); await m.act('section-off', { cm: 1 }); await m.act('sections-back'); assert.deepEqual(m.sections, [0, 5, 0, 5]); }
}));
test('the next line: its name, and that the steering went off because of it', async () => {
  const m = program({ op: { autoSteer: true } });
  assert.deepEqual(await m.act('line-next'), { done: true, was: false, name: 'AB 2', stopped: true });
  assert.deepEqual(await m.act('line-before'), { done: true, was: false, name: 'AB 1' });
});

test('what does not work is never called done', () => all([
  ['no line', { line: false }, 'steer-on', { done: false, why: 'failed', said: 'AutoSteer not available - no active track' }],
  ['no headland', { headland: false }, 'headland-on', { done: false, why: 'failed', said: 'No headland defined' }],
  ['the program is silent', { deaf: true }, 'steer-on', { done: false, why: 'failed' }],
  ['one line only', { names: ['AB 1'] }, 'line-next', { done: false, why: 'failed' }],
  ['another screen has the control', { mine: false }, 'steer-on', { done: false, why: 'control' }],
  ['no program', { link: false }, 'steer-on', { done: false, why: 'link' }],
], async (name, how, id, is) => {
  const m = program(how);
  assert.deepEqual(await m.act(id), is);
  if (is.why !== 'failed') assert.deepEqual(m.sent, []);
}));

test('nothing that is not in the list, too late, too far, or twice at once', async () => {
  const m = program();
  for (const id of ['field.close', 'constructor', '__proto__', 'steer', 'steer-toggle', 'line-up', 'toString-on', '', null, 7, 'autosteer.toggle']) assert.equal((await m.act(id)).done, false, String(id));
  for (const cm of [0, -5, 201, NaN, '20', Infinity]) assert.equal((await m.act('line-left', { cm })).done, false, String(cm));
  assert.deepEqual(await m.act('steer-on', { until: Date.now() - 1 }), { done: false, why: 'late' });
  assert.deepEqual(m.sent, []);
  const both = await Promise.all([m.act('steer-on'), m.act('steer-on')]);
  assert.deepEqual([both.map(r => r.done), m.sent, m.op.autoSteer], [[true, false], ['autosteer.toggle'], true]);
  m.op.executing = true;
  assert.equal((await m.act('turn-left')).done, false);                                    // it turns already
});

// Whoever says "steering off" sees that something is wrong. The button only switches over, so one touch too many would switch it on.
test('the steering goes off whatever else is under way, and stays off', async () => {
  const wait = ms => new Promise(r => setTimeout(r, ms));
  const on = { op: { autoSteer: true } };
  await Promise.all([
    async () => {                                                                          // a turn that the program never begins
      const m = program({ ...on, room: false }), turn = m.act('turn-left');
      await wait(400);
      assert.deepEqual(await m.act('steer-off'), { done: true, was: false });
      assert.deepEqual([m.sent, m.op.autoSteer], [['youturn.manualLeft', 'autosteer.toggle'], false]);
      assert.equal((await m.act('flag')).done, false);                                     // the turn is still looked for, and nothing else goes past it
      assert.deepEqual(await turn, { done: false, why: 'failed', stopped: true });
      assert.equal((await m.act('flag')).done, true);
    },
    async () => {                                                                          // the turn does begin
      const m = program(on), both = await Promise.all([m.act('turn-left'), m.act('steer-off')]);
      assert.deepEqual([both.map(r => r.done), m.sent.length, m.op.autoSteer], [[true, true], 2, false]);
    },
    async () => {                                                                          // on, and at once off again: the program has not told yet that it is on
      const m = program({ slow: 300 }), first = m.act('steer-on');
      await wait(30);
      const off = await m.act('steer-off');
      await first; await wait(700);
      assert.deepEqual([off.done, m.sent.length, m.op.autoSteer], [true, 2, false]);
    },
    async () => {                                                                          // on is refused: then a second touch would be one too many
      const m = program({ line: false }), first = m.act('steer-on');
      const off = await m.act('steer-off');
      m.line = true;
      assert.deepEqual([(await first).done, off, m.sent.length, m.op.autoSteer], [false, { done: true, was: true }, 1, false]);
    },
    async () => {                                                                          // twice at once
      const m = program({ ...on, slow: 200 }), both = await Promise.all([m.act('steer-off'), wait(100).then(() => m.act('steer-off'))]);
      await wait(500);
      assert.deepEqual([both.map(r => r.done), m.sent, m.op.autoSteer], [[true, true], ['autosteer.toggle'], false]);
    },
    async () => {                                                                          // the next line switches it off by itself
      const m = program(on), next = m.act('line-next'), off = await m.act('steer-off');
      await next; await wait(300);
      assert.deepEqual([off.done, m.sent, m.op.autoSteer], [true, ['track.cycle'], false]);
    },
    async () => {                                                                          // on, while it goes off
      const m = program({ ...on, slow: 200 }), off = m.act('steer-off');
      assert.equal((await m.act('steer-on')).done, false);
      assert.deepEqual([(await off).done, m.sent.length, m.op.autoSteer], [true, 1, false]);
    },
    async () => {                                                                          // the program does not listen: told
      const m = program({ ...on, deaf: true });
      assert.deepEqual(await m.act('steer-off'), { done: false, why: 'failed' });
    },
  ].map(f => f()));
});

// The steering does not come on, and half a second later the sections are touched: these wait for it, and go on.
test('two at nearly the same moment: one after the other', async () => {
  const m = program({ line: false }), first = m.act('steer-on');
  await new Promise(r => setTimeout(r, 300));
  const second = m.act('sections-on', { until: Date.now() + 1500 });
  assert.deepEqual([(await first).done, (await second).done, m.sent], [false, true, ['autosteer.toggle', 'section.master']]);
  const shifts = program();
  const both = await Promise.all([shifts.act('line-left'), shifts.act('line-right')]);
  assert.deepEqual(both.map(r => r.done), [true, true]); assert.ok(Math.abs(shifts.op.nudgeOffset) < 1e-9);
});

test('on, but the module does not steer: told', async () => {
  const m = program({ op: { moduleNotSteering: true } });
  assert.deepEqual(await m.act('steer-on'), { done: true, was: false, idle: true });
  assert.deepEqual(await m.act('steer-on'), { done: true, was: true, idle: true });
  m.op.moduleNotSteering = false;
  assert.deepEqual(await m.act('steer-on'), { done: true, was: true });
});

test('how things are now, for the tiles', () => {
  const m = program({ op: { autoSteer: true, moduleNotSteering: true, sectionManual: true, nudgeOffset: -0.05 } });
  assert.deepEqual(m.now(), { steer: true, sections: true, turns: false, contour: false, headland: false, pick: false, sim: false, able: true, idle: true, day: true, name: 'AB 1', off: -5, step: 20, mine: true, simSpeed: 0 });
  m.link = false;
  assert.equal(m.now(), null);
});

test('the simulator: only where the page tells of it, its tractor only while it is on, and the steering that ends with it is told', async () => {
  for (const id of ['sim-on', 'sim-off', 'sim-go', 'sim-stop']) { const m = program({ sim: null }); assert.equal((await m.act(id)).done, false, id); assert.deepEqual(m.sent, [], id); assert.ok(!('sim' in m.now()), id); }
  for (const id of ['sim-go', 'sim-stop']) { const m = program({}); assert.equal((await m.act(id)).done, false, id); assert.deepEqual(m.sent, [], id); }
  const m = program({ op: { autoSteer: true }, sim: { on: true, speed: 8 } });
  assert.deepEqual([m.now().sim, m.now().simSpeed], [true, 8]);
  assert.deepEqual(await m.act('sim-off'), { done: true, was: false, stopped: true });
  const n = program({ fixes: true });
  assert.deepEqual(await n.act('sim-on'), { done: false, why: 'failed', said: 'Simulator not turned on: a GPS receiver is sending fixes' });
  assert.equal(program({ sim: { on: true, speed: 1.5, ten: true } }).now().simSpeed, 15);
});
