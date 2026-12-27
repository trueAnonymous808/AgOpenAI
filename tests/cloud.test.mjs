// node --test tests/cloud.test.mjs
import assert from 'node:assert/strict';
import { test } from 'node:test';
import worker, { place } from '../cloud/worker.js';
import { cloud } from './fake_cloud.mjs';

const WEBM = [0x1a, 0x45, 0xdf, 0xa3];
const sound = (length = 1000) => Uint8Array.from({ length }, (_, i) => WEBM[i] ?? i % 251);
const number = n => n.toString(16).padStart(16, '0');
function ask({ body = sound(), lang = 'hu', day = number(1), ip = '203.0.113.7', method = 'POST', path = '/v1/hear', size = body?.length } = {}) {
  const headers = { 'X-Lang': lang, 'X-Day': day, 'CF-Connecting-IP': ip };
  if (size !== undefined) headers['Content-Length'] = String(size);
  return new Request('https://x.workers.dev' + path, { method, headers, body: method === 'POST' ? body : undefined });
}
const answer = async (env, what) => { const r = await worker.fetch(ask(what), env); return [r.status, await r.json()]; };

test('the recording arrives whole and the text comes back', async () => {
  const seen = [], env = cloud(async (model, input) => { seen.push([model, input]); return { text: '  Miért nem kormányoz? ' }; });
  for (const length of [4, 1000, 0x6000, 0x6001, 96 * 1024]) {
    const body = sound(length);
    assert.deepEqual(await answer(env, { body, lang: 'zh', day: number(length) }), [200, { text: 'Miért nem kormányoz?' }]);
    const [model, input] = seen.pop();
    assert.equal(model, '@cf/openai/whisper-large-v3-turbo');
    assert.equal(input.language, 'zh');
    assert.deepEqual(new Uint8Array(Buffer.from(input.audio, 'base64')), body);
  }
});

test('what is not a recording never reaches the model', async () => {
  const env = cloud(async () => assert.fail('asked'));
  for (const [what, status] of [[{ method: 'GET' }, 405], [{ path: '/' }, 404], [{ lang: 'xx' }, 400], [{ lang: 'pt-BR' }, 400], [{ day: 'my field' }, 400], [{ day: '' }, 400],
    [{ body: sound(96 * 1024 + 1) }, 413], [{ size: null }, 411], [{ size: 'x' }, 411], [{ size: 999 }, 400], [{ body: Uint8Array.from([1, 2, 3, 4, 5]) }, 400], [{ body: sound(3) }, 400]]) {
    assert.equal((await answer(env, what))[0], status, JSON.stringify(what).slice(0, 80));
  }
  assert.equal(env.kept.all(), '[]');       // and counts for nobody
});

test('the shares of a day', async () => {
  let asked = 0, env = cloud(async () => { asked++; return { text: 'x' }; });
  const many = async (n, what) => { const out = []; for (let i = 0; i < n; i++) out.push((await answer(env, what(i)))[0]); return out.filter(s => s === 200).length; };
  assert.equal(await many(25, () => ({})), 20);
  assert.deepEqual(await answer(env), [429, { error: 'used-up' }]);
  assert.equal(await many(70, i => ({ day: number(100 + i) })), 40);                             // the same address: 60 with those before
  assert.equal(await many(1300, i => ({ day: number(1000 + i), ip: `198.51.${i >> 8}.${i & 255}` })), 1140);      // everybody: 1200
  assert.equal(asked, 1200);
});

test('many at the same time do not get more', async () => {
  const env = cloud(async () => ({ text: 'x' }));
  const got = await Promise.all(Array.from({ length: 50 }, () => answer(env)));
  assert.equal(got.filter(([s]) => s === 200).length, 20);
});

test('nothing about the asker is kept, and nothing at all after midnight', async t => {
  t.mock.timers.enable({ apis: ['Date'], now: Date.parse('2026-12-27T23:50:00Z') });
  const env = cloud(async () => ({ text: 'the long meadow' }));
  for (let i = 0; i < 20; i++) await answer(env);
  assert.doesNotMatch(env.kept.all(), /203\.0\.113|0000000000000001|meadow/);
  assert.equal(env.kept.alarm, Date.parse('2026-12-28T00:00:00Z'));
  assert.equal((await answer(env))[0], 429);
  t.mock.timers.setTime(Date.parse('2026-12-28T00:00:01Z'));          // also when the alarm is late
  assert.equal((await answer(env))[0], 200);
  await env.day.alarm();
  assert.equal(env.kept.all(), '[]');
  assert.equal((await answer(env))[0], 200);
});

test('used up, broken, and silent models', async t => {
  const wrote = ['log', 'error', 'warn', 'info', 'debug'].map(k => t.mock.method(console, k, () => {}));
  const fails = e => cloud(async () => { throw e; });
  assert.deepEqual(await answer(fails(new Error('3036: You have used up your daily free allocation of 10,000 neurons.'))), [429, { error: 'used-up' }]);
  assert.deepEqual(await answer(fails(Object.assign(new Error('x'), { code: 3036 }))), [429, { error: 'used-up' }]);
  assert.deepEqual(await answer(fails(new Error('3040: Capacity temporarily exceeded'))), [503, { error: 'failed' }]);
  assert.deepEqual(await answer(fails(undefined)), [503, { error: 'failed' }]);
  for (const told of [undefined, null, {}, { text: null }, { text: '  ' }]) assert.deepEqual(await answer(cloud(async () => told)), [200, { text: '' }]);
  assert.equal((await answer(cloud(async () => ({ text: 'a'.repeat(9000) }))))[1].text.length, 400);
  assert.ok(wrote.every(w => w.mock.callCount() === 0));
});

test('one connection is one place', () => {
  assert.equal(place('203.0.113.7'), '203.0.113.7');
  assert.equal(place('2001:db8:1:2:aaaa::1'), place('2001:0DB8:0001:0002:bbbb:cccc:dddd:eeee'));
  assert.notEqual(place('2001:db8:1:2::1'), place('2001:db8:1:3::1'));
  assert.equal(place('2001:db8::1'), '2001:db8:0:0');
  assert.equal(place('::1'), '0:0:0:0');
  assert.equal(place(''), '');
});
