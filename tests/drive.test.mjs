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
