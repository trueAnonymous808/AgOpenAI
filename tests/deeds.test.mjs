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
    'autosteer.toggle': () => !m.op.autoSteer && !m.line ? tell('AutoSteer not available - no active track') : flip(m.op, 'autoSteer'),
    'section.master': () => { flip(m.op, 'sectionAuto'); if (m.op.sectionAuto) m.op.sectionManual = false; },
    'section.manual': () => { flip(m.op, 'sectionManual'); if (m.op.sectionManual) m.op.sectionAuto = false; },
    'youturn.toggle': () => flip(m.op, 'youturn'), 'contour.toggle': () => { flip(m.op, 'contour'); if (m.strip === false) setTimeout(() => { m.op.autoSteer = false; }, 80); },
    'headland.toggle': () => m.headland ? flip(m.tools, 'headlandOn') : tell('No headland defined'),
    'youturn.manualLeft': () => { m.op.executing = m.room; }, 'youturn.manualRight': () => { m.op.executing = true; },
    'display.toggleTheme': () => flip(m.config.display, 'isDayMode'), 'flag.placeHere': () => { m.flags++; },
    'track.snapPivot': () => { m.op.nudgeOffset += m.xte; m.xte = 0; },
    'track.cycle': () => { m.at = (m.at + 1) % m.names.length; m.op.autoSteer = false; }, 'track.cycleBack': () => { m.at = (m.at + m.names.length - 1) % m.names.length; m.op.autoSteer = false; },
  };
  for (const [way, sign] of [['Left', -1], ['Right', 1]]) for (const [name, part] of [['nudge', 1], ['fineNudge', 0.25]])
    does[`track.${name}${way}`] = () => { m.op.nudgeOffset += sign * part * m.config.autosteer.nudgeDistance / 100; };
  m.xte = 0; m.heading = 0.1;
  m.round = () => { m.heading += Math.PI; m.op.nudgeOffset = -m.op.nudgeOffset; };       // the program tells the offset as the driver sees it
  const deeds = Deeds.make({ send: c => { m.sent.push(c); assert.ok(does[c], c); if (!m.deaf) setTimeout(does[c], m.slow); }, linked: () => m.link, mine: () => m.mine, said: () => m.said, flags: () => m.flags,
    tick: () => ({ op: m.op, tools: m.tools, activeTrackName: m.names[m.at], crossTrackError: m.xte, pose: { heading: m.heading } }), config: () => m.config });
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
], async (id, how, sent) => {
  const m = program(how);
  if (how.xte) m.xte = how.xte;
  assert.deepEqual(await m.act(id), { done: true, was: false });
  assert.deepEqual(m.sent, sent);
}));

test('what is so already is not switched over', () => all([
  ['steer-on', { op: { autoSteer: true } }], ['steer-off', {}], ['sections-on', { op: { sectionAuto: true } }], ['sections-off', {}], ['turns-off', {}], ['contour-off', {}], ['headland-off', {}], ['day', {}], ['line-here', {}],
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
test('a line that is not followed is left alone', async () => {
  const m = program({ op: { contour: true } });
  for (const id of ['line-left', 'line-right', 'line-here', 'line-next', 'line-before', 'line-back']) assert.deepEqual(await m.act(id), { done: false, why: 'failed', contour: true }, id);
  assert.deepEqual(m.sent, []);
  const none = program({ names: [''] }), turning = program({ op: { executing: true } });          // "under the tractor already", with no line or in a turn, where the distance is another one
  assert.equal((await none.act('line-here')).was ?? false, false); assert.deepEqual([none.sent, (await turning.act('line-here')).was ?? false], [['track.snapPivot'], false]);
});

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

test('on, but the module does not steer: told', async () => {
  const m = program({ op: { moduleNotSteering: true } });
  assert.deepEqual(await m.act('steer-on'), { done: true, was: false, idle: true });
  assert.deepEqual(await m.act('steer-on'), { done: true, was: true, idle: true });
  m.op.moduleNotSteering = false;
  assert.deepEqual(await m.act('steer-on'), { done: true, was: true });
});

test('how things are now, for the tiles', () => {
  const m = program({ op: { autoSteer: true, moduleNotSteering: true, sectionManual: true, nudgeOffset: -0.05 } });
  assert.deepEqual(m.now(), { steer: true, sections: true, turns: false, contour: false, headland: false, able: true, idle: true, day: true, name: 'AB 1', off: -5, step: 20, mine: true });
  m.link = false;
  assert.equal(m.now(), null);
});
