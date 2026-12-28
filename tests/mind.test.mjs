// What the driver means, counted in the page: ui/mind.js with ui/mind.bin against what the taught network said where it was made (mind/pack.py).
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { createRequire } from 'node:module';
import { test } from 'node:test';
const { Mind } = createRequire(import.meta.url)('../ui/mind.js');
const file = readFileSync(new URL('../ui/mind.bin', import.meta.url)), told = JSON.parse(readFileSync(new URL('mind.json', import.meta.url), 'utf8'));
const mind = new Mind(file.buffer.slice(file.byteOffset, file.byteOffset + file.length));
const entries = JSON.parse(readFileSync(new URL('../knowledge/entries.json', import.meta.url), 'utf8')).map(e => e.id);

test('it knows every entry, and nothing else', () => assert.deepEqual(mind.classes, [...entries, 'unknown', 'more', 'same']));

test('it cuts a text into the same pieces', () => { for (const t of told) assert.deepEqual(mind.numbers(t.say, t.before), t.pieces, t.say); });

test('it understands the same, and soon enough', () => {
  let other = 0, off = 0; const took = [];
  for (const t of told) {
    const start = performance.now(), [[best, share]] = mind.sure(t.say, t.before); took.push(performance.now() - start);
    other += best !== t.is; off += Math.abs(share - t.share);
  }
  assert.ok(other <= told.length * 0.03, `${other} of ${told.length} understood otherwise`); assert.ok(off / told.length < 0.04, `the shares differ by ${off / told.length}`);
  took.sort((a, b) => a - b); console.log(`half within ${took[took.length >> 1].toFixed(0)} ms, all within ${took.at(-1).toFixed(0)}; ${other} of ${told.length} otherwise, shares ${(off / told.length).toFixed(3)} apart`);
});

test('nothing, signs only and very much text do no harm', () => { for (const s of ['', '   ', '???', '\u{1f69c}'.repeat(50), 'traktor '.repeat(500)]) { const [[, share]] = mind.sure(s, s); assert.ok(share > 0 && share <= 1, s); } });
