// The figure on the screen: ui/pet.js, what it decides without a page. How it goes and points is tried in tests/panel.mjs.
import assert from 'node:assert/strict';
import { createRequire } from 'node:module';
import { test } from 'node:test';
const require = createRequire(import.meta.url), { KINDS, POSES, roams, beside, parts, move } = require('../ui/pet.js'), { plain } = require('../ui/spot.js');

test('it walks about by itself only while the tractor stands and nobody does anything', () => {
  const stands = { at: 99000, speed: 0, engaged: false }, now = 100000, quiet = { sample: stands, now, touched: 0, busy: false, calm: false };
  assert.equal(roams(quiet), true);
  assert.equal(roams({ ...quiet, sample: { ...stands, engaged: true } }), false, 'steering is on');
  assert.equal(roams({ ...quiet, sample: { ...stands, speed: 1.2 } }), false, 'it drives');
  assert.equal(roams({ ...quiet, sample: { ...stands, speed: -0.5 } }), false, 'it drives back');
  assert.equal(roams({ ...quiet, sample: { ...stands, speed: NaN } }), false, 'nobody knows how fast');
  assert.equal(roams({ ...quiet, sample: { ...stands, at: now - 6000 } }), false, 'nothing heard of the tractor for six seconds');
  assert.equal(roams({ ...quiet, sample: null }), false, 'nothing ever heard of it');
  assert.equal(roams({ ...quiet, touched: now - 5000 }), false, 'the screen was touched a moment ago');
  assert.equal(roams({ ...quiet, busy: true }), false, 'the panel is open, or it shows something');
  assert.equal(roams({ ...quiet, calm: true }), false, 'the screen is to keep still');
});

test('it stands beside the button and never on it, wherever that is', () => {
  const size = 96, wide = 1280, high = 800;
  for (const [w, h] of [[58, 58], [300, 40], [900, 30]]) for (const x of [0, 60, 300, 640, 1000, wide - w]) for (const y of [0, 47, 400, high - h]) {
    if (x < 0 || x + w > wide) continue;
    const a = beside({ x, y, w, h }, size, wide, high), apart = a.x + size <= x || a.x >= x + w || a.y + size <= y || a.y >= y + h;
    assert.ok(apart, `on the button: ${JSON.stringify({ x, y, w, h, a })}`);
    assert.ok(a.x >= 0 && a.y >= 0 && a.x + size <= wide && a.y + size <= high, `off the screen: ${JSON.stringify({ x, y, w, h, a })}`);
    assert.ok(a.turn === 1 || a.turn === -1);
    assert.equal(a.turn, a.x + size / 2 < x + w / 2 ? 1 : -1, 'it looks at the button');
  }
});

test('every figure has every pose, and moves no part that it does not have', () => {
  assert.deepEqual(KINDS, ['bird', 'sign', 'ear']);
  for (const kind of KINDS) for (const pose of POSES) for (const t of [0, 0.3, 1.7]) {
    const has = new Set(parts(kind)), does = move(kind, pose, t, 20);
    for (const [part, how] of Object.entries(does)) { assert.ok(has.has(part), `${kind} has no ${part}`); assert.ok(!/NaN|undefined/.test(how), `${kind} ${pose} ${part}: ${how}`); }
  }
});

test('a name is the same with its arrow, its dots and in another case, in every writing', () => {
  assert.equal(plain('▶ Full'), plain('full'));
  assert.equal(plain('Configure Tool…'), plain('Configure tool'));
  assert.equal(plain(' Gain /\n PWM '), plain('Gain / PWM'));
  assert.notEqual(plain('Tool'), plain('Tools'));
  for (const one of ['கருவி', 'સાધન', 'آلہ', '工具', 'Поле']) assert.ok(plain(one).length >= 2, one);
  assert.notEqual(plain('கருவி'), plain('கருவ'), 'the signs of the vowels count');
});
