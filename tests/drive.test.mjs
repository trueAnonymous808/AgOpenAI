// How it drove, summed up in the page: ui/drive.js with a drive of the test rig.
import assert from 'node:assert/strict';
import { readFileSync, writeFileSync } from 'node:fs';
import { createRequire } from 'node:module';
import { test } from 'node:test';
const { Drive } = createRequire(import.meta.url)('../ui/drive.js');
const read = name => JSON.parse(readFileSync(new URL('../' + name, import.meta.url), 'utf8'));
const { set, learnt, names, samples } = read('tests/drive.json');
const tuned = { ...learnt, gain: set.proportionalGain, minPwm: set.minPwm, maxPwm: set.maxPwm, hold: set.steerResponseHold, integral: set.integralGain };
const drive = (d, from = 0, many = samples.length, change = s => s) => { samples.slice(0, many).forEach((s, i) => d.add(change({ ...Object.fromEntries(names.map((n, k) => [n, s[k] === null ? NaN : s[k]])), t: from + i / 10 }))); return d; };

test('all that the networks were taught with is there, and nothing is no number', () => {
  const sums = drive(new Drive()).sums(tuned);
  for (const v of Object.values(sums)) assert.ok(Number.isFinite(v));
  for (const file of ['knowledge/steer.json', 'knowledge/advise.json']) for (const n of read(file).sums) assert.ok(n in sums || n.startsWith('check') || ['countsFar', 'countsMuch', 'noRtk'].includes(n), `${file}: ${n}`);
  assert.ok(sums.seconds > 60 && sums.seconds < 120);
  assert.equal(sums.gain * 10, set.proportionalGain);
});

test('the sums that the tests of the service go by', () => {
  const sums = drive(new Drive()).sums(tuned);
  if (process.env.WRITE) return writeFileSync(new URL('sums.json', import.meta.url), JSON.stringify(Object.fromEntries(Object.entries(sums).map(([n, v]) => [n, +v.toPrecision(6)]))));        // WRITE=1 after a change of drive.js or of the drive
  const told = read('tests/sums.json');
  for (const n in sums) assert.ok(Math.abs(sums[n] - told[n]) <= 1e-4 * Math.max(1, Math.abs(sums[n])), n);
});

test('too little was driven', () => {
  assert.equal(new Drive().sums(tuned), null);
  assert.equal(drive(new Drive(), 0, 90).sums(tuned), null);
  assert.equal(drive(new Drive(), 0, samples.length, s => ({ ...s, engaged: 0 })).sums(tuned), null);
  assert.ok(drive(new Drive(), 0, 90).sums(tuned, 'AutoSteer off: steering runaway: the wheels turned away from the steer angle (at 12.1 degrees, asked for -3.0).'));       // then little is enough
});

test('what the page does not know makes no hole', () => {
  for (const n of ['roll', 'imu', 'gps', 'pwm', 'fix', 'actual']) for (const v of Object.values(drive(new Drive(), 0, samples.length, s => ({ ...s, [n]: undefined })).sums(tuned))) assert.ok(Number.isFinite(v), n);
  for (const v of Object.values(drive(new Drive()).sums({}))) assert.ok(Number.isFinite(v));
});

test('five minutes are kept, no more, and it is quick', () => {
  const d = new Drive();
  for (let n = 0; n < 5; n++) drive(d, n * 200);
  assert.ok(d.count <= 3000);
  const start = performance.now(), sums = d.sums(tuned), took = performance.now() - start;
  assert.ok(sums.seconds <= 300); assert.ok(took < 400, `${took} ms`);
});

test('no position is among it', () => {
  assert.deepEqual(Object.keys(drive(new Drive()).sums(tuned)).filter(n => /^lat(?!e|ency)|lon|east|north$|field|name/i.test(n)), []);
});

// A pass that begins `from` cm beside the line and comes onto it in `s` seconds, the wheels `over` degrees over at first; then it holds it, 2 cm to the side all along.
const pass = (d, at, line, { from = 40, s = 8, over = 9, seconds = 60, speed = 7.2 } = {}) => {
  for (let i = 0; i < 20; i++) d.add({ t: at + i / 10, engaged: 0, line, xte: from / 100, asked: 0, actual: 25, pwm: 0, roll: 0, imu: 0, gps: 0, speed, fix: 4 });
  for (let i = 0; i < seconds * 10; i++) d.add({ t: at + 2 + i / 10, engaged: 1, line, xte: (2 + from * Math.max(0, 1 - i / 10 / s)) / 100, asked: 0, actual: 0.5 + over * Math.max(0, 1 - i / 20), pwm: 10, roll: 0, imu: 0, gps: 0, speed, fix: 4 });
  return at + 2 + seconds;
};
const near = (a, b, by, what) => assert.ok(Math.abs(a - b) <= by, `${what}: ${a}, not ${b}`);

test('the beginnings of the passes are told by themselves', () => {
  const d = new Drive();
  let at = 0;
  for (let line = 1; line < 6; line++) at = pass(d, at, line, { from: line % 2 ? 40 : -40 });
  const sums = d.sums(tuned);
  assert.equal(sums.beginMany, 5);
  near(sums.beginFrom, 40, 1, 'cm beside the line when it went on');
  near(sums.beginWheels, 9, 0.5, 'degrees that the wheels stood over');
  near(sums.beginWay, 14, 1.5, 'metres until it held the line');       // 5 cm are left after 7 of the 8 s, at 2 m/s
  near(sums.beginOff, 21, 2, 'cm off in the first ten seconds');
  assert.ok(sums.off < Math.log10(3), 'how it holds the line is told without them');
});

test('beginnings older than the five minutes are still known, the last twenty of them', () => {
  const d = new Drive();
  let at = 0;
  for (let line = 1; line < 30; line++) at = pass(d, at, line, { from: line < 10 ? 100 : 20, seconds: 40 });
  assert.equal(d.sums(tuned).beginMany, 20);
  near(d.sums(tuned).beginFrom, 20, 1, 'only the last ones');
});

test('what is no beginning is not taken for one', () => {
  const d = new Drive();
  let at = pass(d, 0, 1);
  const go = (from, line, seconds) => { for (let i = 0; i < seconds * 10; i++) d.add({ t: from + i / 10, engaged: 1, line, xte: 0.5, asked: 0, actual: 0, pwm: 10, roll: 0, imu: 0, gps: 0, speed: 7, fix: 4 }); return from + seconds; };
  at = go(at, 2, 40);              // another line while it steers
  at = go(at + 5, 2, 40);          // the page did not look for 5 s
  assert.equal(d.sums(tuned).beginMany, 1);
  at = pass(d, at, 3, { seconds: 12 });        // over before anybody can tell
  assert.equal(d.sums(tuned).beginMany, 1);
  assert.equal(drive(new Drive()).sums(tuned).beginMany, 0);
});

test('which method steers is told, as far as the page knows it', () => {
  const by = method => { const s = drive(new Drive()).sums({ ...tuned, method }); return [s.methodPure, s.methodStanley, s.methodPlans, s.methodChosen]; };
  assert.deepEqual([undefined, 0, 1, 2, 3, 4, 5, 6].map(by), [[0, 0, 0, 0], [1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 1, 0], [0, 0, 1, 0], [0, 0, 1, 0], [0, 0, 1, 1], [0, 0, 1, 1]]);
});

test('a beginning behind the program\'s own U-turn is counted by itself', () => {
  const d = new Drive();
  let at = 0;
  for (let line = 1; line < 5; line++) {
    for (let i = 0; i < 80; i++) d.add({ t: at + i / 10, engaged: 0, line, xte: 2, asked: 20, actual: 19, pwm: i % 3 ? 60 : 0, roll: 0, imu: 0, gps: 0, speed: 6, fix: 4 });       // the motor turns the wheels although it is told as not engaged
    at = pass(d, at + 8, line, { from: 25, over: 3 }) + 1;
  }
  assert.equal(d.sums(tuned).ownMany, 0);        // two seconds by hand lay between
  const own = new Drive();
  for (at = 0; own.begins.length < 4; at += 50) {
    for (let i = 0; i < 480; i++) own.add({ t: at + i / 10, engaged: i > 80 ? 1 : 0, line: at, xte: i > 80 ? 0.25 * Math.max(0, 1 - (i - 80) / 60) : 2, asked: 20, actual: 19, pwm: i % 3 ? 60 : 0, roll: 0, imu: 0, gps: 0, speed: 6, fix: 4 });
  }
  const sums = own.sums(tuned);
  assert.deepEqual([sums.ownMany, sums.beginMany], [4, 0]);
  near(sums.ownFrom, 25, 1, 'cm beside the line at the end of the turn');
});
