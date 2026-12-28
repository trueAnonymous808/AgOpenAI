// The page's listener counts the same as the one that was taught, keeps up easily, and does not mind in what pieces the sound comes.
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { createRequire } from 'node:module';
import { test } from 'node:test';
import { runInNewContext } from 'node:vm';
const { Listener, Bell, unpack } = createRequire(import.meta.url)('../ui/listen.js');
const from = process.env.LISTEN || new URL('.', import.meta.url).pathname.replace(/^\/(\w:)/, '$1');
const bin = Buffer.from(JSON.parse(readFileSync(process.env.LISTEN ? `${from}/agronika.json` : new URL('../ui/agronika.json', import.meta.url), 'utf8')).net, 'base64');
const net = () => unpack(Uint8Array.from(bin).buffer);
const { sound, name, numbers } = JSON.parse(readFileSync(`${from}/listen.json`, 'utf8'));
const raw = Buffer.from(sound, 'base64'), x = Float32Array.from({ length: raw.length / 2 }, (_, i) => raw.readInt16LE(2 * i) / 32768);

test('the same numbers as in Python', () => {
  const got = new Listener(net()).hear(x);
  assert.equal(got.length, numbers.length);
  const off = Math.max(...got.flatMap((v, i) => v.map((n, k) => Math.abs(n - numbers[i][k]))));
  assert.ok(off < 0.05, `off by ${off}`);
});

test('in small pieces the same, and after a reset again', () => {
  const ear = new Listener(net()), whole = ear.hear(x), pieces = [];
  ear.reset();
  for (let i = 0, n = 1; i < x.length; i += n, n = n * 7 % 1501 + 1) pieces.push(...ear.hear(x.subarray(i, i + n)));
  assert.deepEqual(pieces, whole);
});

test('silence and a sound that is far too loud give numbers', () => {
  const ear = new Listener(net());
  for (const v of [...ear.hear(new Float32Array(32000)), ...ear.hear(new Float32Array(32000).fill(1)), ...ear.hear(Float32Array.from({ length: 32000 }, (_, i) => i % 2 ? 1 : -1))]) assert.ok(v.every(Number.isFinite));
});

test('it hears the call where the name ends', () => {
  const it = net(), bell = new Bell(it.limit), quiet = new Float32Array(16000).map(() => (Math.random() - 0.5) / 500), at = [];
  new Listener(it).hear(Float32Array.from([...quiet, ...x, ...quiet])).forEach(([n], i) => { if (bell.ring(n)) at.push(i * 0.032 - 1 - name / 16000); });
  assert.equal(at.length, 1);
  assert.ok(Math.abs(at[0]) < 0.5, `${at[0]} s after the name`);
});

test('one call counts once', () => {
  const bell = new Bell(1), times = [...Array(200).keys()].filter(i => bell.ring(i >= 20 && i < 40 || i === 90 || i >= 120 && i < 130 ? 3 : -5));
  assert.deepEqual(times, [21, 121]);
});

test('another file is not taken for the network', () => { assert.throws(() => unpack(new ArrayBuffer(64))); });

test('a second of sound takes a small part of a second', () => {
  const ear = new Listener(net()), long = new Float32Array(16000 * 20).map(() => Math.random() / 10);
  ear.hear(long);
  const start = process.cpuUsage(); ear.hear(long); const { user } = process.cpuUsage(start);
  console.log(`      ${(user / 200000).toFixed(2)} % of a core`);
  assert.ok(user < 20e6 * 0.05);
});

test('whoever speaks as soon as the microphone opens is not cut off', () => {
  let Made;
  runInNewContext(readFileSync(new URL('../ui/listen.js', import.meta.url), 'utf8'), { AudioWorkletProcessor: class { port = { postMessage: m => this.got.push(m) }; got = []; }, registerProcessor: (_, made) => { Made = made; } });
  const asked = x.slice(name);
  for (const from of [0, 9000, 22000]) for (const loud of [1, 0.05]) {
    const ear = new Made({ processorOptions: { net: Uint8Array.from(bin).buffer } });
    ear.port.onmessage({ data: { record: true } });
    for (let i = from; i + 128 <= asked.length; i += 128) ear.process([[asked.slice(i, i + 128).map(v => v * loud)]]);
    let still = 0, spoke = 0;
    for (const { voice } of ear.got.filter(m => !('heard' in m))) {          // as in ui/ask.js
      if (voice > 0) { still = 0; spoke++; } else still++;
      assert.ok(still < (spoke >= 5 ? 28 : 190), `from ${from}, ${loud} as loud: silent for ${still}`);
    }
    assert.ok(spoke >= 5, `only ${spoke} numbers with speech`);          // enough for ui/ask.js to take it for a question
  }
});

// Many a microphone gives nothing, or next to nothing, for a moment after it is opened. The room that came then was taken for speech, and the question was over before anybody spoke.
let seed = 7; const room = (s, loud) => Float32Array.from({ length: 16000 * s }, () => ((seed = seed * 48271 % 2147483647) / 1073741823.5 - 1) * loud), nothing = s => new Float32Array(16000 * s);
const begins = { 'at once': () => [], ...Object.fromEntries([0.02, 0.05, 0.1, 0.3, 0.5, 1, 2].map(s => [`${s} s of nothing`, () => [nothing(s)]])),
  'half a second that is hardly anything': loud => [room(0.5, loud / 100)], 'a bit and then a gap': loud => [room(0.02, loud), nothing(0.3)] };

test('a microphone that begins with nothing does not end the question before it is asked', () => {
  for (const [what, before] of Object.entries(begins)) for (const loud of [0.001, 0.01]) {
    const ear = new Listener(net()), spoken = sounds => { ear.settle(); ear.asked = true; return sounds.flatMap(s => ear.hear(s)).filter(([, voice]) => voice > 0).length; };
    const none = spoken([...before(loud), room(1.5, loud)]);
    assert.ok(none < 5, `${what}, a room of ${loud}: ${none} times speech`);
    assert.ok(spoken([...before(loud), x.subarray(name)]) > 20, `${what}: what is said right behind it is not heard`);
  }
});

// The name comes out of the silence, too, and what is loud there is the name itself: beginning anew cost its first part. Of 77 calls behind three seconds of nothing 67 were heard, without it 74.
test('while it waits for the name nothing begins anew', () => {
  for (const [what, before] of Object.entries(begins)) {
    const sounds = [...before(0.01), x], as = opens => { const ear = new Listener(net()); ear.settle(); if (!opens) ear.opens = 0; return sounds.flatMap(s => ear.hear(s)); };
    assert.deepEqual(as(true), as(false), what);
  }
});
