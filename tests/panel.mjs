/* Speaking, the whole way: a real browser with a file as its microphone, the panel, the service, and the Worker's own code.

     node tests/panel.mjs                    what is said is not recognised: the "model" gives back a set text
     node tests/panel.mjs --whisper hu de    recognised by whisper.cpp, with recordings of the trial (trial/run.py first)
     node tests/panel.mjs --tablet hu de     recognised by the program and model for the tablet (docs/TRIAL.md)
     node tests/panel.mjs --sent hu de       only makes, of the trial's recordings in cab noise, what is left of them after the browser's compression;
                                             trial/run.py --sent then measures with them

     node tests/panel.mjs --steering <rig>   whether the steering code is ever late because of the helper

   Needs Chrome or Chromium (CHROME=...) and Python (PYTHON=...), and AgOpenOS and AgOpenWeb beside this folder. No account, no internet. */
import assert from 'node:assert/strict';
import { execFile, spawn } from 'node:child_process';
import { existsSync, globSync, mkdirSync, mkdtempSync, readFileSync, readdirSync, rmSync, statSync, writeFileSync } from 'node:fs';
import http from 'node:http';
import { availableParallelism, constants, setPriority, tmpdir } from 'node:os';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { promisify } from 'node:util';
import worker from '../cloud/worker.js';
import { cloud } from './fake_cloud.mjs';

const TOP = fileURLToPath(new URL('..', import.meta.url)), WORK = join(TOP, 'trial/work');
const CHROME = process.env.CHROME || ['/usr/bin/google-chrome', '/usr/bin/chromium', 'C:/Program Files/Google/Chrome/Application/chrome.exe'].find(existsSync);
const PYTHON = process.env.PYTHON || 'python3';
const sleep = ms => new Promise(r => setTimeout(r, ms)), run = promisify(execFile);
const until = async (what, look, most = 20000) => { const end = Date.now() + most; let got; while (!(got = await look())) { if (Date.now() > end) throw Error('waited in vain: ' + what); await sleep(50); } return got; };

function wav(samples, rate = 16000) {
  const b = Buffer.alloc(44 + samples.length * 2);
  b.write('RIFF', 0); b.writeUInt32LE(36 + samples.length * 2, 4); b.write('WAVEfmt ', 8); b.writeUInt32LE(16, 16); b.writeUInt16LE(1, 20); b.writeUInt16LE(1, 22);
  b.writeUInt32LE(rate, 24); b.writeUInt32LE(rate * 2, 28); b.writeUInt16LE(2, 32); b.writeUInt16LE(16, 34); b.write('data', 36); b.writeUInt32LE(samples.length * 2, 40);
  samples.forEach((s, i) => b.writeInt16LE(Math.max(-32768, Math.min(32767, Math.round(s * 32767))), 44 + i * 2));
  return b;
}

// Cloudflare, on this computer.
async function serve(model) {
  const env = cloud(model), got = [], server = http.createServer(async (q, r) => {
    const parts = []; for await (const p of q) parts.push(p);
    const body = Buffer.concat(parts);
    got.push({ headers: q.headers, url: q.url, body });
    const a = await worker.fetch(new Request('http://x' + q.url, { method: q.method, headers: { ...q.headers, 'CF-Connecting-IP': '203.0.113.7' }, body }), env);
    r.writeHead(a.status, { 'Content-Type': 'application/json' }); r.end(Buffer.from(await a.arrayBuffer()));
  });
  await new Promise(r => server.listen(0, '127.0.0.1', r));
  return { got, port: server.address().port, end: () => { server.closeAllConnections(); return new Promise(r => server.close(r)); } };
}

async function browser(folder, sound) {
  const p = spawn(CHROME, ['--headless=new', '--no-first-run', '--remote-debugging-port=0', '--user-data-dir=' + folder, '--use-fake-device-for-media-stream', '--use-fake-ui-for-media-stream',
    `--use-file-for-fake-audio-capture=${sound}%noloop`, '--window-size=1280,800', ...(process.env.CI ? ['--no-sandbox'] : []), 'about:blank'], { stdio: ['ignore', 'ignore', 'pipe'] });
  const address = await new Promise((yes, no) => { let all = ''; p.stderr.on('data', d => { all += d; const m = /DevTools listening on (\S+)/.exec(all); if (m) yes(m[1]); }); p.on('exit', () => no(Error('no browser: ' + all))); p.on('error', no); });
  const ws = new WebSocket(address), waiting = new Map(), told = [], pages = []; let n = 0;
  await new Promise((yes, no) => { ws.onopen = yes; ws.onerror = no; });
  ws.onmessage = e => { const m = JSON.parse(e.data), w = waiting.get(m.id);
    if (m.method === 'Runtime.exceptionThrown') told.push(m.params.exceptionDetails.exception?.description || m.params.exceptionDetails.text);
    if (m.method === 'Runtime.consoleAPICalled') told.push(m.params.args.map(a => a.value ?? a.description).join(' '));
    if (m.method === 'Log.entryAdded') told.push(m.params.entry.text + ' ' + (m.params.entry.url || ''));
    if (w) { waiting.delete(m.id); m.error ? w[1](Error(m.error.message)) : w[0](m.result); } };
  const send = (method, params = {}, sessionId) => new Promise((...w) => { waiting.set(++n, w); ws.send(JSON.stringify({ id: n, method, params, sessionId })); });
  return {
    async page(url, kept = {}) {
      const { targetId } = await send('Target.createTarget', { url: 'about:blank' }), { sessionId } = await send('Target.attachToTarget', { targetId, flatten: true });
      const to = (method, params) => send(method, params, sessionId);
      const js = async (code, ...values) => { const r = await to('Runtime.evaluate', { expression: `(${code})(${values.map(v => JSON.stringify(v)).join(',')})`, awaitPromise: true, returnByValue: true });
        if (r.exceptionDetails) throw Error(r.exceptionDetails.exception?.description || r.exceptionDetails.text); return r.result.value; };
      pages.push(js);
      await Promise.all([to('Page.enable'), to('Runtime.enable'), to('Log.enable')]);
      await to('Page.addScriptToEvaluateOnNewDocument', { source: Object.entries(kept).map(([k, v]) => `localStorage.setItem(${JSON.stringify(k)}, ${JSON.stringify(v)});`).join('')
        // When the panel last showed something else: a person looks at it before touching it (ui/ask.js, CAME).
        + `window.drew = -1e9; new MutationObserver(all => { if (all.some(r => r.target.classList?.contains('aoa-body') && (r.removedNodes.length || !r.previousSibling))) drew = performance.now(); }).observe(document, { childList: true, subtree: true });` });
      await to('Page.navigate', { url });
      await until('page', () => js(`() => document.readyState === 'complete' && location.href !== 'about:blank'`));
      // A page without its panel is told as what it is, with the files that came.
      await until('panel', () => js(`() => !!document.querySelector('#aoa-panel')`), 10000).catch(async e => { throw Error(e.message + ' ' + await js(`() => JSON.stringify({ at: location.href, ready: document.readyState,
        got: performance.getEntriesByType('resource').map(r => [r.name.split('/').pop(), r.responseStatus, r.decodedBodySize]), names: [typeof LANGS, typeof AgOpenAI, typeof ask] })`)); });
      const mouse = async (type, [x, y]) => to('Input.dispatchMouseEvent', { type, x, y, button: 'left', buttons: type === 'mouseReleased' ? 0 : 1, clickCount: 1 });
      const at = selector => until(selector, () => js(`s => { const e = document.querySelector(s); if (!e) return null; e.scrollIntoView({block: 'nearest'}); const r = e.getBoundingClientRect(); return r.width ? [r.x + r.width / 2, r.y + r.height / 2] : null; }`, selector)).catch(async e => { throw Error(e.message + ' ' + await js(`async () => JSON.stringify({ panel: !document.querySelector('#aoa-panel')?.hidden, says: document.querySelector('.aoa-body')?.innerText.slice(0, 90), devices: (await navigator.mediaDevices.enumerateDevices()).map(d => d.kind) })`)); });
      const down = async s => mouse('mousePressed', await at(s)), up = async s => mouse('mouseReleased', await at(s));
      // As a person touches: two touches within 0.4 s on nearly the same spot are one that slipped (ui/ask.js), unless that is what is tried.
      let last = 0;
      return { js, to, at, down, up, async click(s, gap = 600) { await at(s); for (let left; gap && (left = await js(`s => document.querySelector(s)?.closest('.aoa-body') ? drew + 650 - performance.now() : 0`, s)) > 0;) { await sleep(left); await at(s); } await sleep(Math.max(0, last + gap - Date.now())); last = Date.now(); await down(s); await up(s); }, text: () => js(`() => document.querySelector('.aoa-body').innerText`),
        async picture(name) { const { data } = await to('Page.captureScreenshot', {}); mkdirSync(join(WORK, 'pictures'), { recursive: true }); writeFileSync(join(WORK, 'pictures', name + '.png'), Buffer.from(data, 'base64')); } };
    },
    // For a case that failed: what its pages show, and what the browser said.
    async state() {
      const shown = await Promise.all(pages.map(js => Promise.race([sleep(3000).then(() => 'no answer from the page'), js(`() => JSON.stringify({ panel: !document.querySelector('#aoa-panel').hidden, says: document.querySelector('.aoa-body').innerText.slice(0, 120),
        on: [...document.querySelectorAll('.on, .aoa-hears')].map(e => String(e.className.baseVal ?? e.className)), streams: window.streams?.map(s => s.getTracks().map(t => t.readyState).join()) })`).catch(e => e.message)])));
      return [...shown, ...told.slice(-12)].join('\n   ');
    },
    async end() { const gone = new Promise(r => p.on('exit', r)); send('Browser.close').catch(() => {}); await Promise.race([gone, sleep(5000)]); p.kill(); },
  };
}

// A stand-in for the program on the machine: keeps what it was given, and says one text after the other, the last again and again. [2, text]: it takes 2 s longer. { text, sure: 0.5 }: so sure of each word.
const hears = (...says) => folder => {
  const windows = process.platform === 'win32', script = join(folder, 'hear.py'), program = join(folder, windows ? 'hear.cmd' : 'hear'), python = windows ? PYTHON.replace(/^\/(\w)\//, '$1:/') : PYTHON;
  writeFileSync(script, `import os, shutil, sys, time\nn = 0\nwhile os.path.exists(os.path.join(${JSON.stringify(folder)}, f"got{n}.wav")): n += 1\nshutil.copy(sys.argv[-1], os.path.join(${JSON.stringify(folder)}, f"got{n}.wav"))\nsays = ${JSON.stringify(says)}\nsaid = says[min(n, len(says) - 1)]\nif isinstance(said, list): time.sleep(said[0]); said = said[1]\nif isinstance(said, dict):\n    for w in said['text'].split(): sys.stderr.buffer.write(f' p={said["sure"]:.4f} plog=-1 word_start=true "\u2581{w}"\\n'.encode())\n    said = said['text']\nprint(said)\n`);
  writeFileSync(program, windows ? `@"${python}" -X utf8 "${script}" %*\r\n` : `#!/bin/sh\nexec "${python}" -X utf8 "${script}" "$@"\n`, { mode: 0o755 });
  writeFileSync(join(folder, 'model.bin'), 'x');
  return { program, model: join(folder, 'model.bin') };
};
const HU = JSON.parse(readFileSync(join(TOP, 'knowledge/panel/hu.json'), 'utf-8')), VOICE = JSON.parse(readFileSync(join(TOP, 'knowledge/voices.json'), 'utf-8')).languages;
const [DEEDS, EN] = ['hu', 'en'].map(l => JSON.parse(readFileSync(join(TOP, `knowledge/deeds/${l}.json`), 'utf-8')));
const done = (p, id, long = '', words = DEEDS) => until('done: ' + id, () => p.js(`t => document.querySelector('.aoa-did:not(.aoa-not) b')?.innerText === t`, words.deeds[id].did.replace('{n}', long)));
// The button with this on it, touched.
const button = async (p, words, kind = 'button') => { await until(words, () => p.js(`(t, k) => { document.querySelectorAll('[data-touch]').forEach(e => e.removeAttribute('data-touch')); const b = [...document.querySelectorAll('.aoa-body ' + k)].find(e => e.innerText.includes(t)); b?.setAttribute('data-touch', ''); return !!b; }`, words, kind)); await p.click('[data-touch]'); };
const FETCHED = new Set(['hu', 'en', 'fr', 'bg', 'ur'].map(lang => VOICE[lang].voice));       // the voices that are there in these tests

/* One browser with one recording, one demo, one cloud. */
async function stage({ sound, model, here = {}, voices = false }, act) {
  const folder = mkdtempSync(join(tmpdir(), 'aoa-')), mic = join(folder, 'mic.wav'), where = join(folder, 'speech.json'), began = Date.now();
  // For a case that fails: when the recogniser was given something, and how long that was.
  const heard = () => readdirSync(folder).filter(f => /^got\d+\.wav$/.test(f)).map(f => { const s = statSync(join(folder, f)); return `${((s.mtimeMs - began) / 1000).toFixed(1)} s: ${(s.size / 32000).toFixed(1)} s long`; });
  writeFileSync(mic, sound);
  const far = await serve(model);
  if (voices) for (const v of FETCHED) mkdirSync(join(folder, v));
  writeFileSync(where, JSON.stringify({ address: `http://127.0.0.1:${far.port}`, ...(typeof here === 'function' ? here(folder) : here), ...(voices ? { voices: folder } : {}) }));
  const demo = spawn(PYTHON, ['-X', 'utf8', join(TOP, voices ? 'tests/aloud_demo.py' : 'demo/demo.py'), '0', where], { stdio: ['ignore', 'pipe', 'inherit'] });
  let chrome;
  try {
    const url = await new Promise((yes, no) => { let all = ''; demo.stdout.on('data', d => { all += d; const m = /http:\/\/localhost:(\d+)/.exec(all); if (m) yes(`http://127.0.0.1:${m[1]}/`); }); demo.on('exit', () => no(Error('no demo'))); demo.on('error', no); });
    chrome = await browser(join(folder, 'profile'), mic);
    // What the driver agreed to earlier (kept) is there before the page starts.
    await act({ far, where, open: (lang, kept) => chrome.page(url + '?lang=' + lang, kept), chrome, said: (lang = 'hu') => { try { return readFileSync(join(folder, VOICE[lang].voice, 'said'), 'utf-8').trim().split('\n'); } catch { return []; } }, got: n => { try { return readFileSync(join(folder, `got${n}.wav`)); } catch { return null; } } });
  } catch (e) { e.stack += `\n   after ${((Date.now() - began) / 1000).toFixed(1)} s, heard [${heard().join(', ')}]\n   ` + await chrome?.state(); throw e; } finally {
    await chrome?.end(); demo.kill(); await far.end().catch(() => {});
    // The browser may hold its files a little longer. That is no fault of the page, and must not hide one.
    try { rmSync(folder, { recursive: true, force: true, maxRetries: 10, retryDelay: 200 }); } catch (e) { console.log('left behind: ' + e.message); }
  }
}

/* What is said into the browser's microphone: a made voice that says "hey, Agronika" and asks something (tests/listen.json, from listener/measure.py).
   Each time the page opens the microphone the file starts from its beginning, and what comes before the page is ready is lost: hence the silence first. */
const SAID = JSON.parse(readFileSync(join(TOP, 'tests/listen.json'), 'utf-8')), all = Buffer.from(SAID.sound, 'base64');
const both = Array.from({ length: all.length / 2 }, (_, i) => all.readInt16LE(2 * i) / 32768), NAME = both.slice(0, SAID.name), ASKED = both.slice(SAID.name);
const still = s => Array.from({ length: 16000 * s }, () => (Math.random() - 0.5) / 500);
const QUESTION = wav([...still(2), ...ASKED, ...still(20)]), NOTHING = wav(still(20));
// The microphone stays open between two questions, so what is said goes on: the question again and again.
const AGAIN = wav(Array.from({ length: 12 }, () => [...still(2), ...ASKED, ...still(1.5)]).flat());
const MIC = '.aoa-mic';
// One touch after the other on the same spot, timed in the page itself: from here 200 ms can be 400 on a busy computer. Gives whether the steering was on behind each. first: what is touched once before that.
const taps = (p, selector, gap, n, first) => p.js(`async (selector, gap, n, first) => {
  const wait = ms => new Promise(yes => setTimeout(yes, ms)), at = s => { const r = Array.isArray(s) ? { x: s[0], y: s[1], width: 0, height: 0 } : document.querySelector(s).getBoundingClientRect(); return { clientX: r.x + r.width / 2, clientY: r.y + r.height / 2, bubbles: true, cancelable: true, pointerId: 1 }; };
  const touch = a => { for (const t of ['pointerdown', 'pointerup', 'click']) document.elementFromPoint(a.clientX, a.clientY).dispatchEvent(t === 'click' ? new MouseEvent(t, { ...a, detail: 1 }) : new PointerEvent(t, a)); };
  if (first) { touch(at(first)); await wait(gap); }
  const a = at(selector), was = []; for (let i = 0; i < n; i++) { touch(a); await wait(gap); was.push(m.steer); } return was; }`, selector, gap, n, first ?? null);
// A finger on a touch screen: what the browser makes of it, it makes itself.
const finger = async (p, [x, y], hold = 50) => { await p.to('Input.dispatchTouchEvent', { type: 'touchStart', touchPoints: [{ x, y }] }); await sleep(hold); await p.to('Input.dispatchTouchEvent', { type: 'touchEnd', touchPoints: [] }); };
// The program's own button, under everything of hers: how often it was touched stands in window.under.
const UNDER = `() => { const b = document.createElement('button'); b.style.cssText = 'position:fixed;inset:0;z-index:3;opacity:0'; window.under = 0; for (const t of ['pointerdown', 'click']) b.addEventListener(t, () => { under++; }); document.body.append(b); document.querySelector('#st-ask').style.cssText += ';position:relative;z-index:4'; }`;
const tops = p => p.js(`() => [...document.querySelectorAll('.aoa-tile, .aoa-body .aoa-q:not(.aoa-calls)')].slice(0, 12).map(e => Math.round(e.getBoundingClientRect().top))`);
const listens = p => p.js(`() => document.querySelector('.aoa-mic').classList.contains('on')`);
// Touched, spoken, and touched again: then it does not wait for the silence.
const speak = async (p, ms) => { await p.click(MIC); await until('listening', () => listens(p)); await sleep(ms); if (await listens(p)) await p.click(MIC); };
// Every stream that the page opens is remembered, so that one can see whether it was closed; heard: what the listener said of it, for a case that failed; left: how many are open right after the page has done all that opening one takes.
const WATCH = `() => { window.streams = []; window.heard = []; const Node = AudioWorkletNode;
  window.AudioWorkletNode = class extends Node { constructor(...a) { super(...a); this.port.addEventListener('message', ({ data: d }) => { heard.push([performance.now() - since, d.voice, Math.max(...d.sound) * 1000].map(n => Math.round(n * 10) / 10).join('/')); }); } };
  const add = AudioWorklet.prototype.addModule;
  AudioWorklet.prototype.addModule = async function (...a) { await add.apply(this, a); setTimeout(() => { window.left = streams.filter(s => s.getTracks().some(t => t.readyState === 'live')).length; }); }; const real = navigator.mediaDevices.getUserMedia.bind(navigator.mediaDevices);
  navigator.mediaDevices.getUserMedia = async c => { window.since = performance.now(); await window.late; if (window.forbidden) throw new DOMException('no', 'NotAllowedError'); const s = await real(c); streams.push(s); return s; }; }`;
const sign = p => p.js(`() => !!document.querySelector('.aoa-ear')?.classList.contains('on')`);      // the small microphone at the "?"
const closed = p => p.js(`() => streams.every(s => s.getTracks().every(t => t.readyState === 'ended'))`);

// What the page plays: how long each piece is, how loud it was told to be, and whether the last sound was ended.
const PLAYS = `() => { window.plays = []; window.loud = []; window.outs = []; const start = AudioBufferSourceNode.prototype.start, gain = AudioParam.prototype.setTargetAtTime, close = AudioContext.prototype.close;
  AudioBufferSourceNode.prototype.start = function (at) { plays.push([at, this.buffer.duration]); outs.push(this.context); return start.call(this, at); };
  AudioParam.prototype.setTargetAtTime = function (v, ...a) { loud.push(v); return gain.call(this, v, ...a); }; }`;
// A finger timed in the page: touch(x, y) meets whatever lies there by then, when(is, then) waits for something, slow('find', ms) makes the service slower; asked: what was asked of it.
const HANDS = `() => { window.touch = (x, y) => { const a = { clientX: x, clientY: y, bubbles: true, cancelable: true, pointerId: 1 }, e = document.elementFromPoint(x, y);
    for (const t of ['pointerdown', 'pointerup', 'click']) document.elementFromPoint(x, y)?.dispatchEvent(t === 'click' ? new MouseEvent(t, { ...a, detail: 1 }) : new PointerEvent(t, a)); return String(e?.id || e?.className || e?.tagName); };
  window.mid = s => { const r = (typeof s === 'string' ? document.querySelector(s) : s).getBoundingClientRect(); return [r.x + r.width / 2, r.y + r.height / 2]; };
  window.wait = ms => new Promise(yes => setTimeout(yes, ms));
  window.when = (is, then) => new Promise(yes => { const t = setInterval(() => { if (!is()) return; clearInterval(t); yes(then?.()); }, 4); });
  const real = window.fetch, late = {}; window.asked = []; window.slow = (what, ms, then) => { late[what] = [ms, then]; };
  window.fetch = async (u, o) => { const what = typeof o?.body === 'string' ? JSON.parse(o.body).do : ''; if (what) asked.push(what); const a = await real(u, o); if (late[what]) { late[what][1]?.(); await wait(late[what][0]); } return a; }; }`;
const ERRORS = `() => { window.errs = []; window.addEventListener('error', e => errs.push(e.message)); window.addEventListener('unhandledrejection', e => errs.push(String(e.reason?.message || e.reason))); }`;
// A page whose listener can be made to believe that it was called: falsely(how sure).
const FALSELY = `() => { const Node = AudioWorkletNode; window.AudioWorkletNode = class extends Node { constructor(...a) { super(...a); window.node = this; } };
  window.falsely = sure => { node.port.onmessage({ data: { heard: sure, sound: Float32Array.from({ length: 32000 }, () => (Math.random() - 0.5) / 500) } }); node.port.postMessage({ record: true }); }; }`;
// What was typed is looked for. The row for it is a touch away.
const look = async p => { if (await p.js(`() => document.querySelector('.aoa-ask').hidden`)) await p.click('.aoa-keyed'); await p.click('.aoa-ask button'); };
const reads = p => p.js(`() => !!document.querySelector('.aoa-say.on')`), plays = p => p.js('() => plays.length'), ended = p => p.js(`() => outs.at(-1).state === 'closed'`);

// ms: how long the microphone is open already when it is touched.
async function late(kept, ms) {
  const sound = wav([...Array(16000 * 2).fill(0), ...still(2).map(v => v * 10), ...ASKED, ...still(20).map(v => v * 10)]);
  await stage({ sound, model: async () => assert.fail('it went out'), here: hears('Miért nem kormányoz a traktor?') }, async ({ open, got }) => {
    const p = await open('hu', kept);
    await p.js(WATCH);
    await p.click('#st-ask');
    await p.at(MIC); await until('time to touch it', () => p.js(`() => performance.now() - (window.since ?? performance.now() - ${ms}) >= ${ms}`));
    await p.click(MIC);
    await until('answer', async () => (await p.text()).includes('Miért nem kormányoz a traktor?') && p.js(`() => !!document.querySelector('.aoa-a')`));
    const heard = (await p.js('() => heard')).map(h => h.split('/').map(Number)), before = heard.slice(0, heard.findIndex(([, , loud]) => loud > 50));
    assert.ok(before.filter(([, voice]) => voice > 0).length < 5, `speech before the question; ms/voice/loudness: ${before.map(h => h.join('/')).join(' ')}`);
    const all = got(0), loud = Array.from({ length: (all.length - 44) / 2 }, (_, i) => Math.abs(all.readInt16LE(44 + 2 * i))), least = 32768 * 0.05;
    assert.ok(loud.filter(v => v > least).length > 1000, `the question is not in it: ${loud.length / 16} ms`);
  });
}
const CASES = {
  async 'read aloud: the button in every language'() {
    await stage({ sound: NOTHING, model: async () => ({ text: '' }), voices: true }, async ({ open }) => {
      const p = await open('en');
      for (const lang of await p.js('() => Object.keys(LANGS)')) {
        await p.js(`l => { if (!document.querySelector('#aoa-panel').hidden) document.querySelector('#st-ask').click(); lang = l; draw(); document.querySelector('#st-ask').click(); }`, lang);
        await until('list ' + lang, () => p.js(`() => document.querySelector('.aoa-body .aoa-q:not(.aoa-calls)') && document.querySelector('.aoa-body h2')`));
        await p.click('.aoa-body .aoa-q:not(.aoa-calls)');
        await p.at('.aoa-main');
        const say = await p.js(`() => { const b = document.querySelector('.aoa-say'), a = document.querySelector('.aoa-a').getBoundingClientRect(), r = b?.getBoundingClientRect(); return b && [b.innerText, r.left >= a.left && r.right <= a.right, b.scrollWidth <= b.clientWidth + 1]; }`);
        const known = !FETCHED.has(VOICE[lang].voice) ? null : [JSON.parse(readFileSync(join(TOP, `knowledge/panel/${lang}.json`), 'utf-8')).read, true, true];
        assert.deepEqual(say, known, lang);
        if (['fr', 'bg', 'ur'].includes(lang)) { await p.click('.aoa-say'); await until('on', () => p.js(`() => !!document.querySelector('.aoa-say.on')`)); await p.picture('reads-' + lang); }
      }
    });
  },
  async 'read aloud: a spoken question by itself, a typed one at a touch, and a touch ends it'() {
    await stage({ sound: AGAIN, model: async () => assert.fail('it went out'), here: hears('Miért nem kormányoz a traktor?'), voices: true }, async ({ open, said }) => {
      const p = await open('hu');
      await p.js(PLAYS);
      await p.js(`() => { m.line = false; }`);
      await p.click('#st-ask');
      await p.js(`() => { document.querySelector('.aoa-ask input').value = 'Miért nem kormányoz a traktor?'; }`);
      await look(p);
      await p.at('.aoa-say'); await sleep(700);
      assert.deepEqual([said(), await plays(p), await reads(p)], [[], 0, false]);          // typed: not a sound
      assert.equal(await p.js(`() => document.querySelector('.aoa-say').innerText`), HU.read);
      await p.click('.aoa-say');
      await until('it reads', () => plays(p)); assert.ok(await reads(p));
      const text = await p.js(`() => [...document.querySelectorAll('.aoa-a > p')].map(e => e.innerText).join(' ')`);
      await until('the second sentence', async () => await plays(p) > 1);
      const words = s => s.replace(/[^\p{L}\p{N}]+/gu, ' ').trim();
      assert.ok(words(text).startsWith(words(said().slice(0, 2).join(' ').replaceAll('ábé', 'AB'))), `${text}\n${said()}`);
      const [[a, long], [b]] = await p.js('() => plays');
      assert.ok(b >= a + long, 'one after the other');
      await p.picture('reads-hu');
      const live = () => p.js(`() => document.querySelector('#st-ask').classList.contains('aoa-live')`); assert.ok(await live());
      await p.click('.aoa-say');                                   // a touch, and it is quiet
      assert.equal(await reads(p), false); assert.equal(await live(), false); await until('quiet', () => ended(p));
      const before = await plays(p); await sleep(1500); assert.equal(await plays(p), before);
      await p.click(MIC);                                          // asked aloud: answered aloud, without a touch
      await until('it reads by itself', async () => await reads(p) && await plays(p) > before);
      await p.click(MIC);                                          // the next question: it listens and is quiet
      await until('listening', () => listens(p));
      assert.equal(await reads(p), false); await until('quiet for the question', () => ended(p));
      await until('the next answer', () => reads(p));
      await p.click('#st-ask');                                    // the panel closes
      await until('quiet with the panel closed', () => ended(p));
      const q = await open('ta');                                  // no voice for it: no button
      await q.click('#st-ask'); await q.click('.aoa-body .aoa-q:not(.aoa-calls)');
      await q.at('.aoa-main'); assert.equal(await q.js(`() => document.querySelector('.aoa-say')`), null);
    });
  },
  async 'read aloud: nothing found, and somebody who only seems to call'() {
    await stage({ sound: wav([...still(3), ...both, ...still(6), ...both, ...still(20)]), model: async () => assert.fail('it went out'), here: hears('Hej Agronika, brumfliklap?', 'A gróf mondta, hogy esni fog.'), voices: true }, async ({ open, said, got }) => {
      const p = await open('hu', { 'aoa-name': 'yes' });
      await p.js(PLAYS);
      await until('called and answered aloud', () => plays(p), 30000);
      assert.ok(said()[0].length > 5 && HU.none.startsWith(said()[0]), said()[0]);
      await until('softer while the machine looks', () => p.js('() => loud[0] < 0.5'), 30000);
      await until('looked', () => got(1));
      await until('and as loud as before', () => p.js('() => loud[1] === 1'));
    });
  },
  async 'heard badly: it says so, and shows what it heard'() {
    await stage({ sound: QUESTION, model: async () => assert.fail('it went out'), here: hears({ text: 'Miért nem kormányoz a traktor?', sure: 0.5 }), voices: true }, async ({ open, said }) => {
      const p = await open('hu'), dim = () => p.js(`() => document.querySelector('.aoa-dim')?.innerText ?? null`);
      await p.js(PLAYS);
      await p.click('#st-ask');
      await p.at(MIC); await p.click(MIC);
      await until('told', async () => await dim() === HU.dim);
      assert.equal(await p.js(`() => document.querySelector('.aoa-heard').innerText`), 'Miért nem kormányoz a traktor?');
      await until('aloud, too', () => said().some(t => t.length > 5 && HU.dim.startsWith(t)), 30000);
      await p.picture('dim-hu');
    });
  },
  async 'consent, one touch, answer, and no more'() {
    await stage({ sound: QUESTION, model: async () => ({ text: 'Miért nem kormányoz a traktor?' }) }, async ({ far, open }) => {
      const p = await open('hu');
      await p.js(WATCH);
      await p.click('#st-ask');
      await p.at(MIC);
      assert.equal(await p.js(`() => document.querySelector('.aoa-mic').innerText`), HU.say);
      assert.equal(await p.js(`() => document.querySelector('.aoa-calls').hidden`), true);        // called by name only where the machine hears by itself
      await p.click(MIC);
      await until('consent', async () => (await p.text()).includes(HU.consent));
      await p.picture('consent-hu');
      assert.equal(await p.js('() => streams.length'), 0);        // not even the microphone before Yes
      await p.click('.aoa-no');
      assert.ok(!(await p.text()).includes(HU.stop));
      await p.click(MIC); await p.click('.aoa-main:not(.aoa-no)');
      await until('listening', () => listens(p));
      await until('answer', async () => (await p.text()).includes('Miért nem kormányoz a traktor?') && p.js(`() => !!document.querySelector('.aoa-a')`));
      // It noticed by itself that the question was over. The recording begins when the page opens the microphone; a slow machine sees "listening" much later.
      const took = await p.js('() => performance.now() - since') - 2000 - ASKED.length / 16;
      assert.ok(took > 300 && took < 8000, `${took} ms after the question; ms/voice/loudness: ${await p.js(`() => heard.join(' ')`)}`);
      await p.picture('answer-hu');
      assert.ok(await closed(p));
      assert.equal(far.got.length, 1);
      const { headers, url, body } = far.got[0];
      assert.equal(url, '/v1/hear');
      assert.ok(body.length > 1500 && body.length < 12000 + (ASKED.length / 16 + took) * 6, `${body.length} bytes`);
      // What goes out: the sound, the language, a number. Nothing of the machine, its state or its page.
      assert.deepEqual(Object.keys(headers).sort(), ['accept-encoding', 'connection', 'content-length', 'content-type', 'host', 'user-agent', 'x-day', 'x-lang']);
      assert.equal(headers['x-lang'] + headers['user-agent'] + headers['content-type'], 'huAgOpenAIaudio/webm');
      assert.equal(await p.js(`() => document.querySelector('.aoa-ask input').value`), 'Miért nem kormányoz a traktor?');
      await look(p);                           // what was heard can be looked up again by typing
      await until('typed', async () => !(await p.js(`() => !!document.querySelector('.aoa-heard')`)) && p.js(`() => !!document.querySelector('.aoa-a')`));
      await p.click('.aoa-body .aoa-q:last-child');
      await p.click('.aoa-stop');
      await until('gone', async () => !(await p.text()).includes(HU.stop));
      await p.click(MIC);
      await until('asked again', async () => (await p.text()).includes(HU.consent));
      assert.equal(far.got.length, 1);
    });
  },
  // As many a microphone begins: at first nothing, and then the room. That was taken for speech. (Together less than the six seconds that the page waits for a question, however quick it is.)
  async 'a microphone that gives nothing at first'() { await late({}, 0); },
  async 'a microphone that gives nothing at first, opened with the panel'() { await late({ 'aoa-spoken': 'yes' }, 1900); },
  // The cab's noise sounds a little like speech now and then. Whoever thinks for a moment before asking was cut off by that.
  async 'the question is not over before it is asked, though the cab hums'() {
    await stage({ sound: NOTHING, model: async () => assert.fail('it went out'), here: hears('Miért nem kormányoz a traktor?') }, async ({ open, got }) => {
      const p = await open('hu'), HUM = 8, THINKS = 60, ASKS = 30, DONE = 28;
      // In place of the listener: what it says of such a while, every number at once.
      await p.js(`(...parts) => { const Node = AudioWorkletNode; window.AudioWorkletNode = class extends Node { constructor(...a) { super(...a); const port = { postMessage: d => { if (d.record)
        parts.forEach(([many, voice, loud]) => { for (let i = 0; i < many; i++) port.onmessage({ data: { sound: new Float32Array(512).fill(loud), voice, sure: -99 } }); }); } }; Object.defineProperty(this, 'port', { value: port }); } }; }`,
      [HUM, 1, 0.01], [THINKS, -2, 0.01], [ASKS, 5, 0.2], [400, -3, 0.01]);
      await p.click('#st-ask');
      await p.click(MIC);
      await until('answer', async () => (await p.text()).includes('Miért nem kormányoz a traktor?') && p.js(`() => !!document.querySelector('.aoa-a')`));
      assert.equal((got(0).length - 44) / 2 / 512, HUM + THINKS + ASKS + DONE);       // the whole question, and no longer than after any other
    });
  },
  async 'the memory got short: it says so'() {
    await stage({ sound: QUESTION, model: async () => assert.fail('it went out'), here: hears('Miért nem kormányoz a traktor?') }, async ({ open }) => {
      const p = await open('hu');
      await p.js(`() => { const real = window.fetch; window.fetch = (to, how) => String(how?.body).includes('"hear"') ? Promise.resolve(new Response('{"sorry": "deaf-memory"}')) : real(to, how); }`);
      await p.click('#st-ask');
      await speak(p, 4000);
      await until('the reason', async () => (await p.text()).includes(HU['deaf-memory']));
    });
  },
  async 'a microphone that comes later'() {
    await stage({ sound: NOTHING, model: async () => ({ text: '' }) }, async ({ open }) => {
      const p = await open('hu'), shown = () => p.js(`() => !document.querySelector('.aoa-mic').hidden`);
      await p.js(`() => { const real = navigator.mediaDevices.enumerateDevices.bind(navigator.mediaDevices); window.none = true; navigator.mediaDevices.enumerateDevices = async () => window.none ? [] : real(); }`);
      await p.click('#st-ask');
      await until('list', async () => (await p.text()).includes(HU.often));
      await sleep(300);
      assert.equal(await shown(), false);
      await p.js(`() => { window.none = false; navigator.mediaDevices.dispatchEvent(new Event('devicechange')); }`);
      await until('the button', shown);
      await p.js(`() => { window.none = true; navigator.mediaDevices.dispatchEvent(new Event('devicechange')); }`);
      await until('no button', async () => !await shown());
      await p.js(`() => { window.none = false; }`);                // and the browser says nothing of it
      await until('the button again', shown);
    });
  },
  async 'touches, closing, a forbidden microphone, no internet'() {
    let say = 'brumfliklap';
    await stage({ sound: QUESTION, model: async () => { if (say instanceof Error) throw say; return { text: say }; } }, async ({ far, where, open }) => {
      const p = await open('hu');
      await p.js(WATCH);
      await p.js(`() => localStorage.setItem('aoa-speech', 'yes')`);
      await p.click('#st-ask');
      const shows = (what, text) => until(what, async () => (await p.text()).includes(text));
      await p.js('() => { window.late = new Promise(r => { window.come = r; }); }');
      await p.click(MIC); await sleep(150); await p.click('.aoa-x'); await p.click('#st-ask'); await p.at('.aoa-tile');        // closed again before the microphone is ready
      await p.js('() => come()');                                  // now it comes, however long the machine takes for it, and is closed at once: not by the look every three seconds
      await until('the late microphone', () => p.js('() => window.left !== undefined'));
      assert.deepEqual(await p.js('() => [streams.length, left]'), [1, 0]); assert.ok(!await listens(p));
      await p.js('() => { window.late = 0; window.forbidden = true; }');
      await p.click(MIC);
      await shows('forbidden', HU.nomic);
      await p.js('() => { window.forbidden = false; }');
      await p.click(MIC); await until('listening', () => listens(p)); await sleep(900);        // the panel goes while one speaks
      await p.click('#st-ask');
      await sleep(700);
      assert.ok(await closed(p));
      assert.equal(far.got.length, 0);
      await p.click('#st-ask'); await p.at(MIC);
      await speak(p, 3300);
      await shows('nothing found', HU.none); await shows('what was heard', 'brumfliklap');
      say = '  ';
      await speak(p, 3300); await shows('no words', HU.nothing);
      say = Error('3036: You have used up your daily free allocation');
      await speak(p, 3300); await shows('used up', HU['used-up']);
      say = Error('3040: Capacity temporarily exceeded');
      await speak(p, 3300); await shows('broken', HU.failed);
      await far.end();
      await speak(p, 3300); await shows('no internet', HU.offline);
      await p.picture('offline-hu');
      assert.ok(await p.js(`() => document.querySelectorAll('.aoa-body .aoa-q:not(.aoa-calls)').length`) >= 4);
      assert.ok(await closed(p));
      writeFileSync(where, '{"address": ""}');                      // no address: no button, everything else as before
      await p.click('#st-ask'); await p.click('#st-ask');
      await until('list', async () => (await p.text()).includes(HU.often)); await sleep(300);
      assert.ok(await p.js(`() => document.querySelector('.aoa-mic').hidden`));
    });
  },
  async 'fifteen seconds at most, and only in languages that are heard well'() {
    await stage({ sound: wav([...ASKED, ...ASKED, ...ASKED, ...ASKED, ...ASKED, ...ASKED, ...ASKED, ...ASKED, ...still(3)]), model: async () => ({ text: 'RTK' }) }, async ({ far, open }) => {
      const p = await open('de');
      await p.js(`() => localStorage.setItem('aoa-speech', 'yes')`);
      await p.click('#st-ask');
      await p.click(MIC); await until('listening', () => listens(p));
      const start = Date.now();                                    // from here on: a busy computer opens its microphone slowly
      await until('the end by itself', async () => !await listens(p), 25000);
      const took = Date.now() - start;
      assert.ok(took > 13500 && took < 18500, `${took} ms`);
      await until('sent', () => far.got.length);
      assert.ok(far.got[0].body.length < 70000, `${far.got[0].body.length} bytes`);
      const q = await open('ta');
      await q.click('#st-ask');
      await until('list', async () => (await q.text()).length > 20); await sleep(300);
      assert.ok(await q.js(`() => document.querySelector('.aoa-mic').hidden`));
    });
  },
  async 'silence is not sent'() {
    await stage({ sound: NOTHING, model: async () => assert.fail('it went out') }, async ({ far, open }) => {
      const p = await open('hu');
      await p.js(WATCH); await p.js(`() => localStorage.setItem('aoa-speech', 'yes')`);
      await p.click('#st-ask'); await p.click(MIC);
      await until('listening', () => listens(p));
      await until('it gives up', async () => (await p.text()).includes(HU.nothing));
      assert.ok(await closed(p)); assert.equal(far.got.length, 0);
    });
  },
  async 'the machine hears by itself'() {
    await stage({ sound: QUESTION, model: async () => assert.fail('it went out'), here: hears('Miért nem kormányoz a traktor?') }, async ({ far, open, got }) => {
      const p = await open('hu');
      await p.js(WATCH);
      await p.click('#st-ask');
      await p.click(MIC);                                          // at once: nothing leaves, so nothing is asked
      await until('answer', () => p.js(`() => !!document.querySelector('.aoa-a')`));
      assert.ok((await p.text()).startsWith('Miért nem kormányoz a traktor?'));
      assert.equal(far.got.length, 0); assert.equal(await p.js(`() => localStorage.getItem('aoa-spoken')`), 'yes');
      const file = got(0), samples = new Int16Array(file.buffer.slice(file.byteOffset + 44, file.byteOffset + file.length));
      assert.equal(file.toString('latin1', 0, 4) + file.toString('latin1', 8, 16), 'RIFFWAVEfmt ');
      assert.deepEqual([file.readUInt16LE(20), file.readUInt16LE(22), file.readUInt32LE(24), file.readUInt16LE(34), file.readUInt32LE(40), file.readUInt32LE(4)], [1, 1, 16000, 16, file.length - 44, file.length - 8]);
      assert.ok(samples.length > ASKED.length * 0.9 && samples.length < ASKED.length + 5 * 16000, `${samples.length} samples, asked ${ASKED.length}`);
      assert.ok(samples.reduce((most, x) => Math.max(most, Math.abs(x)), 0) > 3000);
      await p.click('.aoa-body .aoa-q:last-child');
      await until('list', async () => (await p.text()).includes(HU.often));
      assert.ok(!(await p.text()).includes(HU.stop));
      const q = await open('tr');                                  // a language that only the internet hears: there it is asked
      await q.click('#st-ask');
      await q.click(MIC);
      await until('consent', async () => (await q.text()).includes('Cloudflare'));
    });
  },
  // Whoever speaks as soon as it is touched lost the first word: opening a microphone takes a machine up to a second.
  async 'who has spoken once finds the microphone open with the panel, and loses no first word'() {
    await stage({ sound: wav([...still(3), ...ASKED, ...still(20)]), model: async () => assert.fail('it went out'), here: hears('Miért nem kormányoz a traktor?') }, async ({ open, got }) => {
      const p = await open('hu', { 'aoa-spoken': 'yes' }), many = () => p.js('() => streams.length');
      await p.js(WATCH);
      await p.js(`() => { window.minute = []; const real = setTimeout; window.setTimeout = (f, ms, ...a) => ms === 60000 ? minute.push(f) : real(f, ms, ...a); }`);
      await p.click('#st-ask');
      await until('open before it is touched', async () => await many() === 1);
      assert.ok(!await listens(p)); await until('it shows that it is open', () => sign(p));
      const since = await p.js('() => since');
      await until('somebody speaks already', () => p.js(`() => performance.now() - ${since} > 3300`));
      await p.click(MIC);
      await until('answer', () => p.js(`() => !!document.querySelector('.aoa-a')`));
      const file = got(0), samples = new Int16Array(file.buffer.slice(file.byteOffset + 44, file.byteOffset + file.length)), loud = samples.findIndex(v => Math.abs(v) > 3000);
      assert.ok(loud >= 0 && loud < 16000, `it begins ${loud / 16} ms late`);
      assert.ok(samples.length > 6400 + 16000, `${samples.length} samples`);
      assert.equal(await many(), 1); assert.equal(await closed(p), false);              // ready for the next question
      await p.js('() => minute.at(-1)()');
      await until('closed after a minute', () => closed(p)); assert.ok(!await sign(p));
      await p.click('#st-ask'); await p.click('#st-ask');
      await until('open again', async () => await many() === 2 && !await closed(p));
      await p.click('#st-ask');
      await until('closed with the panel', () => closed(p));
      const q = await open('tr', { 'aoa-spoken': 'yes', 'aoa-speech': 'yes' });          // what the internet hears: only while one speaks
      await q.js(WATCH);
      await q.click('#st-ask'); await q.at(MIC); await sleep(300);
      assert.equal(await q.js('() => streams.length'), 0);
    });
  },
  async 'called by its name: asked first, then the answer without a touch'() {
    await stage({ sound: wav([...still(3), ...both, ...still(20)]), model: async () => assert.fail('it went out'), here: hears('Hej Agronica, miért nem kormányoz a traktor?') }, async ({ far, open, got }) => {
      const p = await open('hu'), sign = () => p.js(`() => document.querySelector('.aoa-ear')?.classList.contains('on')`), hidden = () => p.js(`() => document.querySelector('#aoa-panel').hidden`);
      await p.js(WATCH);
      assert.deepEqual(await p.js(`() => [document.querySelector('#st-ask').innerText, document.querySelectorAll('#st-ask .aoa-sign path').length, document.querySelector('#st-ask').getAttribute('aria-label')]`), ['', 4, 'Agronika']);      // its sign, no "?"
      await p.click('#st-ask'); await until('it is offered', () => p.js(`t => document.querySelector('.aoa-calls')?.innerText === t`, HU.name));
      await p.click('.aoa-calls');
      await until('what it means', async () => (await p.text()).includes(HU['name-why']));
      await p.picture('name-why-hu');
      assert.equal(await p.js('() => streams.length'), 0);
      await p.click('.aoa-no');
      await sleep(300); assert.equal(await sign(), false); assert.equal(await p.js('() => streams.length'), 0);
      await p.click('.aoa-calls'); await p.click('.aoa-main:not(.aoa-no)');
      await until('it waits', sign);
      await p.js(`() => document.querySelector('.aoa-x').click()`);
      assert.equal(await hidden(), true); assert.equal(await sign(), true);
      await p.picture('waits-hu');
      await until('it was called', () => p.js(`() => document.querySelector('#st-ask').classList.contains('aoa-hears')`));
      assert.equal(await hidden(), true);                          // nothing opens before the name was looked at
      await until('answer', () => p.js(`() => !!document.querySelector('.aoa-a')`));
      await p.picture('called-hu');
      assert.ok((await p.text()).startsWith('Miért nem kormányoz a traktor?'), await p.text());
      assert.equal(await sign(), true); assert.equal(await closed(p), false);       // it goes on waiting
      await p.click('.aoa-body .aoa-back'); await p.at('.aoa-calls');
      assert.equal(await p.js(`() => document.querySelector('.aoa-calls').innerText`), HU['name-off']);
      const long = (got(0).length - 44) / 2;
      assert.ok(long > both.length && long < both.length + 4 * 16000, `${long} samples, said ${both.length}`);
      await p.js(`() => { m.deaf = 'steering'; }`);                // the steering comes first
      await until('microphone closed', () => closed(p));
      await until('told why', () => p.js(`() => document.querySelector('.aoa-quiet').innerText`).then(t => t === HU['deaf-steering']));
      assert.equal(await sign(), false); assert.equal(await p.js(`() => document.querySelector('.aoa-mic').hidden`), true);
      await p.picture('steering-hu');
      await p.js(`() => { m.deaf = ''; }`);
      await until('it waits again', sign);
      await p.click('.aoa-calls');
      await until('no more', async () => !await sign()); assert.ok(await closed(p));
      assert.equal(far.got.length, 0);
    });
  },
  async 'called by its name: after a start of the browser, the name alone, then the question'() {
    await stage({ sound: wav([...still(3), ...NAME, ...still(2.5), ...ASKED, ...still(20)]), model: async () => assert.fail('it went out'), here: hears('Agronika.', 'Miért nem kormányoz a traktor?') }, async ({ open }) => {
      const p = await open('hu', { 'aoa-name': 'yes' });
      await until('the panel opens for the question', async () => !await p.js(`() => document.querySelector('#aoa-panel').hidden`) && listens(p));
      await until('answer', () => p.js(`() => !!document.querySelector('.aoa-a')`));
      assert.ok((await p.text()).startsWith('Miért nem kormányoz a traktor?'), await p.text());
    });
  },
  async 'something that only sounds like its name opens nothing'() {
    await stage({ sound: wav([...still(3), ...both, ...still(20)]), model: async () => assert.fail('it went out'), here: hears('A gróf mondta, hogy esni fog.') }, async ({ open, got }) => {
      const p = await open('hu', { 'aoa-name': 'yes' });
      await until('the machine looked', () => got(0));
      await until('and lets it be', async () => !await p.js(`() => document.querySelector('#st-ask').classList.contains('aoa-hears')`));
      await sleep(1500);
      assert.equal(await p.js(`() => document.querySelector('#aoa-panel').hidden`), true);
      assert.equal(await p.js(`() => document.querySelector('.aoa-ear')?.classList.contains('on')`), true);
      const q = await open('hu', { 'aoa-name': 'yes' });           // out of sight, as when the screen is locked: nobody can call it
      await until('it waits', () => q.js(`() => document.querySelector('.aoa-ear')?.classList.contains('on')`));
      const before = [0, 1, 2, 3].filter(got).length;
      await q.js(`() => { document.querySelector('#st-ask').style.display = 'none'; }`);
      await sleep(8000);
      assert.equal([0, 1, 2, 3].filter(got).length, before);
    });
  },
  async 'the dot on the "?", and what was found'() {
    await stage({ sound: NOTHING, model: async () => ({ text: '' }) }, async ({ open }) => {
      const p = await open('hu'), dot = () => p.js(`() => document.querySelector('#st-ask').classList.contains('aoa-news')`), set = code => p.js(`() => { ${code} }`);
      await sleep(3500);
      assert.equal(await dot(), false);
      await set('m.found = m.changed = m.suggests = true');
      await until('dot', dot);
      await p.picture('dot-hu');
      await p.click('#st-ask');
      await until('list', async () => (await p.text()).includes(HU.often));
      assert.equal(await dot(), false);                            // seen
      assert.equal(await p.js(`() => document.querySelector('.aoa-body .aoa-q:not(.aoa-calls)').innerText`), 'Rendben van a traktor kormányzása?');
      await p.click('.aoa-body .aoa-q:not(.aoa-calls)');
      await until('what was found', async () => (await p.text()).includes('Nagy holtjáték'));
      assert.deepEqual(await p.js(`() => [...document.querySelectorAll('.aoa-a li')].map(e => e.className)`), ['aoa-look', 'aoa-good', 'aoa-wait']);
      await p.picture('found-hu');
      await p.js(`() => { document.querySelector('.aoa-x').click(); }`);
      await sleep(3500);
      assert.equal(await dot(), false);                            // the same again makes no dot
      await set('m.found = false'); await sleep(3500);          // repaired, and wrong again
      await set('m.found = true');
      await until('dot again', dot);
      await set('m.sim = true');
      await until('no dot in the simulator', async () => !await dot());
      const q = await open('ur');
      await q.js('() => { m.changed = true; }');
      await q.click('#st-ask'); await q.at('.aoa-body .aoa-q:not(.aoa-calls)');
      const learnt = JSON.parse(readFileSync(join(TOP, 'knowledge/lang/ur.json'), 'utf-8'))['what-learnt'].ask[0];
      await q.js(`t => [...document.querySelectorAll('.aoa-q')].find(e => e.textContent === t).click()`, learnt);
      await until('changes', () => q.js(`() => document.querySelectorAll('.aoa-a li').length === 2`));
      await q.picture('learnt-ur');
      assert.equal(await q.js(`() => { const b = document.querySelector('.aoa-body'); return b.scrollWidth <= b.clientWidth; }`), true);
    });
  },
  async 'a conversation: in free words, what if that does not help, say it again, and what it does not know'() {
    await stage({ sound: NOTHING, model: async () => assert.fail('it went out') }, async ({ open }) => {
      const p = await open('hu'), took = [];
      await p.js(`() => { window.fetched = []; const real = window.fetch; window.fetch = (u, o) => { if (o?.body) fetched.push(JSON.parse(o.body)); return real(u, o); }; }`);
      await p.click('#st-ask'); await p.at(MIC); await p.at('.aoa-tile');
      const ask = async say => {
        const many = await p.js(`() => fetched.length`), start = Date.now();
        await p.js(`t => { document.querySelector('.aoa-body').replaceChildren(); document.querySelector('.aoa-ask input').value = t; }`, say); await look(p);
        await until('what it says to: ' + say, async () => (await p.text()).length > 20); took.push(Date.now() - start);
        const sent = (await p.js(`n => fetched.slice(n)`, many)).find(r => r.do === 'find');
        assert.ok(sent.sure, 'the network was not asked');
        return { sent, title: await p.js(`() => document.querySelector('.aoa-a h2, .aoa-body h2')?.innerText`), answer: await p.js(`() => document.querySelector('.aoa-a')?.innerText || null`), text: await p.text() };
      };
      await until('the network is there', async () => p.js(`() => performance.getEntriesByType('resource').some(r => r.name.endsWith('mind.js'))`));
      const one = await ask('te figyelj, bekapcsoltam a robotkormányt, de nem kormányoz a traktor, miért?');
      assert.ok(one.answer, one.text);
      const two = await ask('és ha az sem segít?');
      assert.equal(two.sent.sure[0][0], 'more'); assert.ok(two.sent.after); assert.ok(two.answer && two.answer !== one.answer, two.text);
      const again = await ask('mondd el még egyszer');
      assert.equal(again.sent.sure[0][0], 'same'); assert.equal(again.answer, two.answer);
      const strange = await ask('szerinted ki nyeri a focibajnokságot?');
      assert.equal(strange.answer, null); assert.ok(strange.text.includes(HU.none));
      await p.picture('talk-hu');
      console.log('     from the touch to the answer, ms: ' + took.join(', '));
    });
  },
  async 'how it drove: the cause, better settings at a touch, and back again'() {
    await stage({ sound: NOTHING, model: async () => ({ text: '' }) }, async ({ open }) => {
      const p = await open('hu'), ask = async () => { await p.js(`t => { const b = document.querySelector('#st-ask'); if (b.getAttribute('aria-expanded') !== 'true') b.click(); }`); await p.js(`() => { document.querySelector('.aoa-body').replaceChildren(); document.querySelector('.aoa-ask input').value = 'imbolyog a vonalon'; }`); await look(p);
        await until('questions or an answer', () => p.js(`() => !document.querySelector('.aoa-hero') && !!document.querySelector('.aoa-body .aoa-a, .aoa-body .aoa-q')`)); if (!await p.js(`() => !!document.querySelector('.aoa-a')`)) await p.click('.aoa-body .aoa-q:not(.aoa-calls)'); await p.at('.aoa-a'); };
      const has = () => p.js(`() => ({ ...set })`), item = () => p.js(`() => document.querySelector('.aoa-a li')?.className`);
      await p.js(`() => { window.fetched = []; const real = window.fetch; window.fetch = (u, o) => { if (o?.body) fetched.push(JSON.parse(o.body)); return real(u, o); }; }`);
      await ask();
      assert.equal(await item(), undefined);                        // nothing was driven yet: as before
      assert.ok(!await p.js(`() => fetched.some(r => 'drive' in r)`));
      await p.js(`() => drive()`);
      const before = await has();
      await ask();
      assert.equal(await item(), 'aoa-bad');
      assert.ok((await p.text()).includes(HU.set));
      await p.picture('drove-hu');
      assert.deepEqual(await has(), before);                        // nothing is set by itself
      const sent = await p.js(`() => fetched.at(-1).drive`);
      assert.deepEqual(Object.keys(sent), ['sums']);
      assert.ok(Object.values(sent.sums).every(v => typeof v === 'number'));      // numbers only: no place, no name
      await p.click('.aoa-a .aoa-main:not(.aoa-no)');
      await until('it was set', async () => (await p.text()).includes(HU['set-did']));
      const now = await has();
      assert.ok(now.proportionalGain < before.proportionalGain);
      await p.picture('set-hu');
      await p.js(`() => drive().then(() => Object.assign(set, ${JSON.stringify(now)}))`);        // the same drive again: it did not help
      await ask();
      assert.equal(await item(), 'aoa-look');
      await p.click('.aoa-a .aoa-main.aoa-no');
      await until('back again', async () => JSON.stringify(await has()) === JSON.stringify(before));
    });
  },
  async 'a tape: typed, worked out, set at a touch, worse, and back again'() {
    await stage({ sound: NOTHING, model: async () => ({ text: '' }) }, async ({ open }) => {
      const p = await open('hu'), items = () => p.js(`() => [...document.querySelectorAll('.aoa-a li')].map(e => e.className)`), offset = () => p.js(`() => tool.offset`);
      const button = (say, among = '.aoa-body button') => until(say, () => p.js(`(say, among) => { const b = [...document.querySelectorAll(among)].find(b => b.innerText === say); b?.click(); return !!b; }`, say, among));
      const card = async () => { await p.js(`() => { const b = document.querySelector('#st-ask'); if (b.getAttribute('aria-expanded') !== 'true') b.click(); }`); await until('the lists', () => p.js(`() => !!document.querySelector('.aoa-body .aoa-q:not(.aoa-calls)')`));
        await p.js(`t => { document.querySelector('.aoa-ask input').value = t; }`, 'Minden második csatlakozósor rossz'); await look(p); await button(HU.tape); await p.at('.aoa-passes'); };
      // The fields one after the other, with the keys on the screen; a joint that is narrower is given as a negative number.
      const type = async all => { for (const [i, cm] of all.entries()) {
        await p.click(`.aoa-body > :nth-child(${await p.js(`i => { const r = [...document.querySelectorAll('.aoa-joint-row')][i]; return [...r.parentNode.children].indexOf(r) + 1; }`, i)}) input`);
        for (const c of [...String(Math.abs(cm))]) await until('key ' + c, () => p.js(`c => { const k = [...document.querySelectorAll('#aoa-keys button')].find(b => b.innerText === c); k?.dispatchEvent(new PointerEvent('pointerdown', { cancelable: true })); return !!k; }`, c));
        if (cm) await p.js(`(i, n) => [...document.querySelectorAll('.aoa-joint-row')][i].querySelectorAll('.aoa-way')[n].click()`, i, cm < 0 ? 1 : 0);
      } };
      await p.js(`() => { window.fetched = []; const real = window.fetch; window.fetch = (u, o) => { if (o?.body) fetched.push(JSON.parse(o.body)); return real(u, o); }; }`);
      await card();
      await button(HU['tape-count']);                              // nothing was written yet: it shows where
      assert.equal(await p.js(`() => document.querySelectorAll('.aoa-missing').length`), 2);
      await type([12, -4, 10, -2, 13, -4]);
      await p.picture('tape-keys-hu');
      assert.equal(await p.js(`() => { const f = document.activeElement.getBoundingClientRect(), k = document.querySelector('#aoa-keys').getBoundingClientRect(); return f.bottom <= k.top; }`), true, 'the keys cover the field');
      await p.js(`() => document.activeElement.blur()`);
      await p.js(`() => { document.querySelector('.aoa-body').scrollTop = 0; }`); await p.picture('tape-hu');
      await button(HU['tape-count']); await p.at('.aoa-a');
      assert.deepEqual(await p.js(`() => { const { places, tool } = fetched.at(-1); return { places, tool }; }`), { places: [[12, -4], [10, -2], [13, -4]], tool: { offset: 0, overlap: 0, turns: false } });
      assert.deepEqual(await items(), ['aoa-bad', 'aoa-bad', 'aoa-look', '']);
      assert.equal(await offset(), 0);                             // nothing is set by itself
      await p.picture('tape-answer-hu');
      await button('‹ ' + HU.back);                                // what was typed still stands there
      assert.equal(await p.js(`() => document.querySelector('.aoa-joint-row input').value`), '12');
      await button(HU['tape-count']); await p.at('.aoa-a');
      await button(HU.set);
      await until('it was set', async () => (await p.text()).includes(HU['tape-did']));
      assert.equal(await offset(), 0.04);
      await card();
      assert.equal(await p.js(`() => document.querySelector('.aoa-joint-row input').value`), '');
      await type([20, -20]);                                       // left and right were mixed up: it got worse
      await button(HU['tape-count']); await p.at('.aoa-a');
      assert.equal(await p.js(`() => fetched.at(-1).before`), 4);
      assert.equal((await items())[0], 'aoa-look');
      await button(HU['set-back']);
      await until('back again', async () => await offset() === 0);
      // The way back stands on the card, too, but only as long as that value is still set: another implement must not get this one's.
      await card(); await type([12, -4, 10, -2, 13, -4]); await button(HU['tape-count']); await p.at('.aoa-a');
      await p.js(`() => { m.steer = true; }`);                     // the program would let go of the steering
      await button(HU.set); await until('not while it steers', async () => (await p.text()).includes(HU['tape-steers']));
      assert.equal(await offset(), 0);
      await p.js(`() => { m.steer = false; }`); await button(HU.set);
      await until('set', async () => await offset() === 0.04);
      await card();
      const back = () => p.js(`t => [...document.querySelectorAll('.aoa-body button')].some(b => b.innerText === t)`, HU['set-back']);
      assert.ok(await back());
      await type([5, -5]);
      await p.js(`() => { ask.close(); tool.offset = 0.5; }`);
      await card();
      assert.ok(!await back());
      assert.equal(await p.js(`() => document.querySelector('.aoa-joint-row input').value`), '');
      await type([24, -24]); await button(HU['tape-count']); await p.at('.aoa-a');
      assert.ok(!await p.js(`() => 'before' in fetched.at(-1)`));
      assert.equal((await items())[0], 'aoa-bad');
    });
  },
  async 'a tape: said, read back, and any other question is answered as ever'() {
    await stage({ sound: AGAIN, model: async () => assert.fail('it went out'), here: hears('Bal oldalt tizenkét centi hézag, jobb oldalt három centi átfedés.', 'Miért nem kormányoz a traktor?'), voices: true }, async ({ open, said }) => {
      const p = await open('hu');
      await p.click('#st-ask'); await p.at('.aoa-body .aoa-q:not(.aoa-calls)');
      await p.js(`t => { document.querySelector('.aoa-ask input').value = t; }`, 'Minden második csatlakozósor rossz'); await look(p);
      await until('the button for it', () => p.js(`t => { const b = [...document.querySelectorAll('.aoa-body button')].find(b => b.innerText === t); b?.click(); return !!b; }`, HU.tape));
      await p.at('.aoa-passes');
      await p.click(MIC);
      await until('what was said stands there', () => p.js(`() => document.querySelectorAll('.aoa-joint-row input')[1]?.value === '3'`));
      assert.deepEqual(await p.js(`() => [...document.querySelectorAll('.aoa-joint-row')].slice(0, 2).map(r => [r.querySelector('input').value, r.querySelector('[aria-pressed=true]').innerText])`), [['12', HU['tape-wider']], ['3', HU['tape-narrower']]]);
      await until('it reads it back', () => said().some(s => s.includes('12')));
      await p.picture('tape-said-hu');
      await p.click(MIC);
      await until('the other question', async () => !!await p.js(`() => document.querySelector('.aoa-a')`));
      assert.equal(await p.js(`() => document.querySelector('.aoa-heard').innerText`), 'Miért nem kormányoz a traktor?');
      const q = await open('hu');                                  // the answer stands there, not the card: what is said now is a question, with a number or without
      await q.js(`() => { window.fetched = []; const real = window.fetch; window.fetch = (u, o) => { if (o?.body) fetched.push(JSON.parse(o.body)); return real(u, o); }; }`);
      await q.click('#st-ask'); await q.at('.aoa-body .aoa-q:not(.aoa-calls)'); await q.click(MIC);
      await until('answered', () => q.js(`() => !!document.querySelector('.aoa-heard')`));
      assert.ok(!await q.js(`() => fetched.some(r => 'said' in r)`));
    });
  },
  async 'which side is lower: only when it leans, and what comes of it'() {
    await stage({ sound: NOTHING, model: async () => ({ text: '' }) }, async ({ open }) => {
      const p = await open('hu'), off = () => p.js(`() => [...document.querySelectorAll('.aoa-low')].map(b => b.disabled)`);
      const button = say => until(say, () => p.js(`say => { const b = [...document.querySelectorAll('.aoa-body button')].find(b => b.innerText === say); b?.click(); return !!b; }`, say));
      const ask = async () => { await p.js(`t => { document.querySelector('.aoa-ask input').value = t; }`, 'Lejtőn félremegy'); await look(p); await until('answer', async () => (await p.js(`() => document.querySelector('.aoa-a b')?.innerText`)) !== undefined); };
      await p.click('#st-ask'); await p.at('.aoa-body .aoa-q:not(.aoa-calls)');
      await ask();
      assert.ok(!(await p.text()).includes(HU.lean));              // the page tells no roll
      await p.js(`() => { leans = 1; }`); await sleep(500);
      await ask(); await button(HU.lean);
      assert.deepEqual(await off(), [true, true]);
      await p.js(`() => { leans = 6; }`);
      await until('it leans enough', async () => !(await off())[0]);
      await p.picture('lean-hu');
      await p.click('.aoa-low');                                   // the left is lower, the program says the right
      await p.at('.aoa-a');
      const wrong = await p.text(); assert.ok(wrong.includes('fordítva számolja'), wrong);
      await p.picture('lean-wrong-hu');
      await button('‹ ' + HU.back);
      await until('the two sides', async () => (await off())[1] === false);
      await p.js(`() => document.querySelectorAll('.aoa-low')[1].click()`);
      await until('the right way', async () => (await p.text()).includes('jó irányba számolja'));
    });
  },
  async 'every language, 1280 x 800 and 800 x 1280'() {
    const langs = JSON.parse(readFileSync(join(TOP, 'knowledge/speech.json'), 'utf-8')).far;
    await stage({ sound: NOTHING, model: async () => ({ text: 'x' }) }, async ({ open }) => {
      for (const lang of langs) {
        const p = await open(lang);
        for (const [width, height] of [[1280, 800], [800, 1280]]) {
          await p.to('Emulation.setDeviceMetricsOverride', { width, height, deviceScaleFactor: 1, mobile: false });
          await p.js(`() => { localStorage.clear(); const b = document.querySelector('#st-ask'); if (b.getAttribute('aria-expanded') === 'true') b.click(); b.click(); }`);
          await p.click(MIC); await p.at('.aoa-no');
          const wide = await p.js(`() => [...document.querySelectorAll('#aoa-panel, #aoa-panel *')].filter(e => e.scrollWidth > e.clientWidth + 1 && e.clientWidth && getComputedStyle(e).display !== 'inline' && e.tagName !== 'INPUT').map(e => e.className)`);
          assert.deepEqual(wide, [], lang);
        }
        await p.picture('consent-' + lang);
      }
    });
  },
  /* What the driver wants done (docs/PLAN-DEEDS.md). The demo's made-up program does it, and keeps what it was sent. */
  async 'a deed: said, done at once, told aloud, and back again'() {
    await stage({ sound: AGAIN, model: async () => assert.fail('it went out'), here: hears('Kapcsold be a kormányzást.', 'Öt centit jobbra.'), voices: true }, async ({ open, said }) => {
      const p = await open('hu');
      await p.js(PLAYS);
      await p.click('#st-ask'); await p.click(MIC);
      await done(p, 'steer-on');
      assert.deepEqual(await p.js('() => [sent, m.steer]'), [['autosteer.toggle'], true]);
      assert.equal(await p.js(`() => document.querySelector('.aoa-heard').innerText`), 'Kapcsold be a kormányzást.');
      await until('told aloud', async () => await plays(p) && said()[0] === DEEDS.deeds['steer-on'].did);
      await button(p, DEEDS.text.undo);                                       // a touch, and it is as before
      await done(p, 'steer-off');
      assert.deepEqual(await p.js('() => [sent.length, m.steer]'), [2, false]);
      assert.equal(await reads(p), false);                                      // touched, so not a sound
      await p.click(MIC);
      await until('shifted', async () => (await p.text()).includes(DEEDS.deeds['line-right'].did.replace('{n}', '\u20665 cm\u2069')));
      assert.deepEqual(await p.js('() => [sent.slice(2), op.nudgeOffset]'), [['track.fineNudgeRight'], 0.05]);
      await p.picture('deed-hu');
    });
  },
  async 'a deed: hardly understood, so it asks, and a spoken yes does it'() {
    await stage({ sound: AGAIN, model: async () => assert.fail('it went out'), here: hears('Kapcsol be a kormányzást.', 'Igen.'), voices: true }, async ({ open, said, got }) => {
      const p = await open('hu');
      await p.js(PLAYS);
      await p.click('#st-ask'); await p.click(MIC);
      await until('it asks', () => p.js(`() => !!document.querySelector('.aoa-shall')`));
      assert.deepEqual(await p.js('() => sent'), []);
      await p.picture('shall-hu');
      await until('it listens by itself', () => listens(p));
      assert.equal(said()[0], DEEDS.deeds['steer-on'].ask);
      assert.ok(await ended(p), 'not while it speaks itself');
      await done(p, 'steer-on');
      assert.equal(await p.js('() => m.steer'), true); assert.ok(got(1).length > 44);
    });
  },
  async 'a deed: "stop" heard as "start" while it steers: it asks whether to switch it off'() {
    await stage({ sound: AGAIN, model: async () => assert.fail('it went out'), here: hears('Start steering.', 'Yes.') }, async ({ open }) => {
      const p = await open('en');
      await p.js('() => { m.steer = true; }');
      await p.click('#st-ask'); await p.click(MIC);
      await until('it asks', () => p.js(`() => !!document.querySelector('.aoa-shall')`));
      assert.deepEqual(await p.js('() => sent'), []);
      await until('it listens by itself', () => listens(p));
      assert.equal(await p.js(`() => document.querySelector('.aoa-shall b').innerText`), EN.deeds['steer-off'].ask);
      await done(p, 'steer-off', '', EN);
      assert.equal(await p.js('() => m.steer'), false);
    });
  },
  async 'a deed: no, or nothing said, or something else, and nothing is done'() {
    await stage({ sound: AGAIN, model: async () => assert.fail('it went out'), here: hears('Kapcsol be a kormányzást.', 'Nem.', 'Kapcsol be a kormányzást.', '', 'Ega.', 'Miért nem kormányoz a traktor?') }, async ({ open, got }) => {
      const p = await open('hu'), asks = () => p.js(`() => !!document.querySelector('.aoa-shall')`);
      await p.click('#st-ask'); await p.click(MIC);
      await until('it asks', asks);
      await until('no: the menu', () => p.js(`() => !!document.querySelector('.aoa-hero')`));
      await p.click(MIC);
      await until('it asks again', asks);
      await until('nothing was understood', () => got(3));
      await until('it says so', () => p.js(`t => document.querySelector('.aoa-shall').innerText.includes(t)`, HU.nothing));
      await until('and has listened once more', () => got(4));                  // "Ega." is no answer either, and no question
      await until('done listening', async () => !await listens(p)); await sleep(400);
      assert.ok(await asks());                                                  // it still stands there, to be touched
      await p.click(MIC);
      await until('the answer to a question', () => p.js(`() => !!document.querySelector('.aoa-a:not(.aoa-shall)')`));
      assert.deepEqual(await p.js('() => [sent, m.steer]'), [[], false]);
    });
  },
  async 'a deed: the yes was not understood, so it says so aloud, listens once more, and the second yes does it'() {
    await stage({ sound: AGAIN, model: async () => assert.fail('it went out'), here: hears('Kapcsol be a kormányzást.', '', 'Igen.'), voices: true }, async ({ open, said, got }) => {
      const p = await open('hu');
      await p.js(PLAYS);
      await p.click('#st-ask'); await p.click(MIC);
      await until('it says that it did not understand', () => said()[1]);
      assert.ok(said()[0] === DEEDS.deeds['steer-on'].ask && HU.nothing.startsWith(said()[1]), said()); assert.deepEqual(await p.js('() => sent'), []);
      await done(p, 'steer-on');
      assert.ok(got(2)); assert.equal(await p.js('() => m.steer'), true);
    });
  },
  async 'a deed: called by its name'() {
    await stage({ sound: wav([...still(3), ...both, ...still(20)]), model: async () => assert.fail('it went out'), here: hears('Hej Agronika, kapcsold be a szakaszokat!') }, async ({ open }) => {
      const p = await open('hu', { 'aoa-name': 'yes' });
      await done(p, 'sections-on');
      assert.deepEqual(await p.js('() => sent'), ['section.master']);
    });
  },
  // A small computer needs seconds to write the name down, and the driver goes on speaking: the panel opens for what is said already.
  async 'called by its name: the order is said while the name is still being looked at'() {
    await stage({ sound: wav([...still(3), ...NAME, ...still(1.3), ...ASKED, ...still(20)]), model: async () => assert.fail('it went out'), here: hears([5, 'Agronika.'], 'Kapcsold be a kormányzást.') }, async ({ open }) => {
      const p = await open('hu', { 'aoa-name': 'yes' }); await p.js(ERRORS);
      await until('done', () => p.js('() => m.steer'), 30000); await done(p, 'steer-on');
      assert.deepEqual(await p.js('() => [sent, errs]'), [['autosteer.toggle'], []]);
    });
  },
  // The cab's radio seemed to call it. What the driver says meanwhile, with the button or after "Shall I ...?", is heard all the same.
  async 'a call that was none takes nothing away'() {
    await Promise.all([
      stage({ sound: AGAIN, model: async () => assert.fail('it went out'), here: hears([5, 'A gróf mondta, hogy esni fog.'], 'Kapcsold ki a kormányzást.') }, async ({ open, got }) => {
        const p = await open('hu', { 'aoa-name': 'yes' }); await p.js(FALSELY); await p.js('() => { m.steer = true; }');
        await p.click('#st-ask'); await p.at('.aoa-tile'); await until('open', () => p.js('() => window.node')); await sleep(500);
        await p.js('() => falsely(1)'); await until('looks', () => got(0)); await p.click(MIC);
        await until('done', () => p.js('() => !m.steer'), 30000); await done(p, 'steer-off'); assert.deepEqual(await p.js('() => sent'), ['autosteer.toggle']);
      }),
      stage({ sound: AGAIN, model: async () => assert.fail('it went out'), here: hears('Kapcsol be a kormányzást.', 'A gróf mondta, hogy esni fog.', 'Igen.'), voices: true }, async ({ open }) => {
        const p = await open('hu', { 'aoa-name': 'yes' }); await p.js(FALSELY);
        // Just before the question was read to its end.
        await p.js(`() => { const start = AudioBufferSourceNode.prototype.start; let once = false; AudioBufferSourceNode.prototype.start = function (at) { if (!once) setTimeout(() => falsely(1), (at - this.context.currentTime + this.buffer.duration) * 1000 - 200); once = true; return start.call(this, at); }; }`);
        await p.click('#st-ask'); await p.click(MIC); await until('asks', () => p.js(`() => !!document.querySelector('.aoa-shall')`));
        await until('yes', () => p.js('() => m.steer'), 30000); await done(p, 'steer-on');
      }),
    ]);
  },
  // "Undo" is touched on the way back: what was the driver's right lies at his left now.
  async 'a deed: a shift undone after the tractor turned round'() {
    await stage({ sound: NOTHING, model: async () => ({ text: '' }) }, async ({ open }) => {
      const p = await open('hu'), type = words => p.js(`t => { document.querySelector('.aoa-ask input').value = t; document.querySelector('.aoa-ask button').click(); }`, words), long = '\u206610 cm\u2069';
      await p.click('#st-ask'); await p.at('.aoa-tile');
      await type('Tíz centit jobbra'); await done(p, 'line-right', long);
      await p.js('() => turnRound()');
      await button(p, DEEDS.text.undo); await until('undone', () => p.js('() => sent.length === 4'));
      await done(p, 'line-right', long);                                        // and it says so as the driver sees it
      assert.deepEqual(await p.js('() => [Math.abs(op.nudgeOffset) < 1e-9, sent]'), [true, Array(4).fill('track.fineNudgeRight')]);
      await button(p, DEEDS.text.undo); await done(p, 'line-left', long);       // undone the undoing
      assert.equal(await p.js('() => Math.round(100 * op.nudgeOffset)'), -10);
      await p.js(`() => { op.contour = true; }`);                               // in contour mode the line is not followed
      await type('Tíz centit jobbra'); await until('not done', () => p.js(`() => !!document.querySelector('.aoa-not')`));
      assert.equal(await p.js('() => sent.length'), 6);
      await until('about contour', async () => (await p.text()).includes(DEEDS.text.contour));
      await p.js('() => { op.contour = false; op.executing = true; }');          // nor in the middle of a turn: there the sides are still those of the row before
      await type('Csináld vissza'); await type('Tíz centit jobbra'); await until('in a turn', async () => (await p.text()).includes(DEEDS.text.turning));
      assert.equal(await p.js('() => sent.length'), 6);
    });
  },
  // With contour on and nothing worked beside the tractor the program drops the steering at once.
  async 'a deed: the steering does not stay on, for contour has nothing to follow'() {
    await stage({ sound: NOTHING, model: async () => ({ text: '' }) }, async ({ open }) => {
      const p = await open('hu'), type = words => p.js(`t => { document.querySelector('.aoa-ask input').value = t; document.querySelector('.aoa-ask button').click(); }`, words);
      await p.js('() => { op.contour = true; }');
      await p.click('#st-ask'); await p.at('.aoa-tile');
      await type('Kapcsold be a kormányzást'); await until('not done', () => p.js(`() => !!document.querySelector('.aoa-not')`));
      const why = JSON.parse(readFileSync(join(TOP, 'knowledge/why/hu.json'), 'utf-8'))['no-strip'];
      await until('and why', async () => (await p.text()).includes(why.slice(0, 40)));
      assert.ok(!(await p.text()).includes(DEEDS.deeds['steer-on'].did));
      await p.picture('strip-hu');
    });
  },
  // The button says "on". Nobody turns the wheel when nothing is heard of the module.
  async 'a deed: the steering is on, but its module is silent'() {
    await stage({ sound: NOTHING, model: async () => ({ text: '' }) }, async ({ open }) => {
      const p = await open('hu'), type = words => p.js(`t => { document.querySelector('.aoa-ask input').value = t; document.querySelector('.aoa-ask button').click(); }`, words);
      await p.js('() => { m.steerModule = false; m.sim = false; }');
      await p.click('#st-ask'); await p.at('.aoa-tile');
      await type('Kapcsold be a kormányzást'); await done(p, 'steer-on');
      const cause = JSON.parse(readFileSync(join(TOP, 'knowledge/why/hu.json'), 'utf-8'))['module-silent'];
      await until('and why it does not steer', async () => (await p.text()).includes(String(cause).slice(0, 20)));
    });
  },
  // The panel only hides what stands there. A "yes" that is said later, to somebody else or to another question, must not switch the steering on.
  async 'a deed: a question that was closed is not answered any more'() {
    const asks = async p => {
      await p.click('#st-ask'); await p.at(MIC); await p.at('.aoa-tile');
      await p.js(`t => { document.querySelector('.aoa-ask input').value = t; document.querySelector('.aoa-ask button').click(); }`, 'Kapcsol be a kormányzást');
      await until('it asks', () => p.js(`() => !!document.querySelector('.aoa-shall')`));
    };
    const says = (text, act) => stage({ sound: wav([...still(10), ...both, ...still(20)]), model: async () => assert.fail('it went out'), here: hears(text) }, async ({ open, got }) => {
      const p = await open('hu', { 'aoa-name': 'yes' });
      await asks(p); await act(p, () => until('called', () => got(0)));
    }), nothing = async (p, ms) => { await sleep(ms); assert.deepEqual(await p.js('() => [sent, m.steer]'), [[], false]); };
    await Promise.all([
      says('Hej Agronika, igen.', async (p, called) => { await p.click('.aoa-x'); await called(); await nothing(p, 3000); }),
      says([3, 'Hej Agronika, igen.'], async (p, called) => { await called(); await p.click('.aoa-x'); await nothing(p, 6000); }),          // closed while it was looked at what was said
      says('Hej Agronika, igen.', async (p, called) => { await called(); await done(p, 'steer-on'); }),                     // and as long as it stands there, it is
      // "Yes", and a finger on "Do it" before the yes was written down: once, and it does not ask the other way round.
      says([4, 'Hej Agronika, igen.'], async (p, called) => { await called(); await sleep(500); await p.click('.aoa-shall .aoa-main'); await done(p, 'steer-on'); await sleep(5000); assert.deepEqual(await p.js(`() => [sent, m.steer, !!document.querySelector('.aoa-shall')]`), [['autosteer.toggle'], true, false]); }),
    ]);
  },
  // A cab shakes, and a finger touches twice.
  async 'the menu: a tile touched twice'() {
    await stage({ sound: NOTHING, model: async () => ({ text: '' }) }, async ({ open }) => {
      const p = await open('hu'), T = DEEDS.tiles;
      await p.click('#st-ask'); await until('menu', () => p.js(`() => !!document.querySelector('.aoa-tile')`)); await p.at(MIC); await sleep(500);
      const steer = () => p.js(`t => [...document.querySelectorAll('.aoa-tile')].find(e => e.querySelector('b').innerText === t)?.querySelector('span').innerText`, T.steer);
      // Timed in the page itself: from here 200 ms can be 400 on a busy computer.
      const touches = async gap => { await sleep(450); await p.js(`gap => new Promise(yes => { const r = document.querySelector('.aoa-tile').getBoundingClientRect(), at = { clientX: r.x + r.width / 2, clientY: r.y + r.height / 2, bubbles: true, cancelable: true };
        const touch = () => { const e = document.elementFromPoint(at.clientX, at.clientY); for (const t of ['pointerdown', 'pointerup']) e.dispatchEvent(new PointerEvent(t, at)); e.dispatchEvent(new MouseEvent('click', { ...at, detail: 1 })); };
        touch(); setTimeout(() => { touch(); yes(); }, gap); })`, gap); await sleep(700); };
      for (const gap of [40, 200, 300]) for (const is of [true, false]) {                   // before the program has told it back, and after
        const before = await p.js('() => sent.length');
        await touches(gap);
        assert.deepEqual([await steer(), await p.js('() => sent.length') - before, await p.js('() => m.steer')], [is ? T.on : T.off, 1, is], `${gap} ms, ${is ? 'on' : 'off'}`);
      }
      // On, and half a second later off: that is no slip, and it does not wait until the steering has proved to stay on.
      const before = await p.js('() => sent.length'); await touches(500);
      assert.deepEqual([await steer(), await p.js('() => sent.length') - before, await p.js('() => m.steer')], [T.off, 2, false], 'off soon after on');
      // A tile that opens two sides: the second touch meets what was not there yet.
      await button(p, T.turn, '.aoa-tile'); await p.click('.aoa-body .aoa-back'); await until('menu again', () => p.js(`() => !!document.querySelector('.aoa-tile')`)); await sleep(500);
      const twice = async (what, at) => { for (const [i, type] of ['mousePressed', 'mouseReleased', 'mousePressed', 'mouseReleased'].entries()) { if (i === 2) await sleep(150); await p.to('Input.dispatchMouseEvent', { type, x: at[0], y: at[1], button: 'left', buttons: type === 'mousePressed' ? 1 : 0, clickCount: 1 }); } };
      const where = words => p.js(`t => { const r = [...document.querySelectorAll('.aoa-body button')].find(e => e.innerText.includes(t)).getBoundingClientRect(); return [r.x + r.width / 2, r.y + r.height / 2]; }`, words), sent = await p.js('() => sent.length');
      for (const x of [0, 1]) {
        await twice('turn', await where(T.turn));
        await until('two sides', () => p.js(`() => !!document.querySelector('.aoa-sides')`)); await sleep(500);
        assert.equal(await p.js('() => sent.length'), sent);
        await p.click('.aoa-body .aoa-back'); await until('menu again', () => p.js(`() => !!document.querySelector('.aoa-tile')`)); await sleep(500);
      }
      // Touched again while the program does not answer, and the menu was drawn anew in between: it goes on waiting, and then says why.
      await p.js(`() => { m.line = false; }`); await sleep(700);
      await p.click('.aoa-tile'); await sleep(200); await p.js(`() => { op.nudgeOffset += 0.05; }`); await sleep(800); await p.click('.aoa-tile'); await sleep(300);
      assert.equal(await p.js(`() => !!document.querySelector('.aoa-tile')`), true, 'still waiting');
      await until('refused', () => p.js(`() => !!document.querySelector('.aoa-not')`));
      assert.equal(await p.js('() => sent.length'), sent + 1);
    });
  },
  // The same with the real pointer, and with what lies under the panel: the guidance program's own buttons.
  async 'a finger that touches twice: nothing under the second touch takes it'() {
    await stage({ sound: NOTHING, model: async () => assert.fail('it went out'), voices: true }, async ({ open }) => {
      const p = await open('en'), T = EN.tiles; await p.js(PLAYS);
      const mouse = (type, [x, y]) => p.to('Input.dispatchMouseEvent', { type, x, y, button: 'left', buttons: type === 'mousePressed' ? 1 : 0, clickCount: 1 });
      const twice = async (s, gap = 120) => { const at = await p.at(s); await sleep(700); const all = []; for (const i of [0, 1]) { all.push(mouse('mousePressed', at), mouse('mouseReleased', at)); if (!i) await sleep(gap); } await Promise.all(all); await sleep(700); };
      const tile = async name => { await p.js(`t => { document.querySelectorAll('[data-touch]').forEach(e => e.removeAttribute('data-touch')); [...document.querySelectorAll('.aoa-tile')].find(e => e.querySelector('b').innerText === t).setAttribute('data-touch', ''); }`, name); await twice('[data-touch]'); };
      await p.js(`() => { const b = document.createElement('button'); b.style.cssText = 'position:fixed;inset:0;z-index:3;opacity:0'; window.under = 0; for (const t of ['pointerdown', 'click']) b.addEventListener(t, () => { under++; }); document.body.append(b); document.querySelector('#st-ask').style.cssText += ';position:relative;z-index:4'; }`);
      await twice('#st-ask'); assert.equal(await p.js(`() => document.querySelector('#aoa-panel').hidden`), false, 'opened, and not closed again');
      // On, but its module is silent: two touches switch it off and not on again. The day and the night the same.
      await p.js('() => { m.steer = m.idle = true; }'); await sleep(1200); await tile(T.steer); assert.deepEqual(await p.js('() => [sent.splice(0), m.steer]'), [['autosteer.toggle'], false]);
      await p.js(`() => { m.idle = false; document.querySelector('.aoa-back')?.click(); }`); await p.at('.aoa-tile');
      await sleep(600); await tile(T.view); assert.equal((await p.js('() => sent.splice(0)')).length, 1);
      // Typed: the keys go away from over the program's buttons, and the panel slides.
      const type = async words => { await p.click('.aoa-keyed').catch(() => {}); await p.click('.aoa-ask input'); await p.at('#aoa-keys .ok'); await p.js(`t => { document.querySelector('.aoa-ask input').value = t; under = 0; }`, words); };
      await type('5 cm to the left'); await twice('.aoa-ask button'); await done(p, 'line-left', '\u20665 cm\u2069', EN);
      assert.deepEqual(await p.js('() => [sent.splice(0), under]'), [['track.fineNudgeLeft'], 0]);
      await p.click('.aoa-body .aoa-back'); await p.at('.aoa-tile'); await p.click('.aoa-ask input'); await p.at('#aoa-keys .ok'); await p.js(`() => { document.querySelector('.aoa-ask input').value = 'why does the tractor not steer'; under = 0; }`);
      await twice('#aoa-keys .ok'); assert.deepEqual(await p.js('() => [sent.splice(0), under]'), [[], 0]);
      // "Read aloud" and the ✕ count once; only letters may come as fast as they like.
      await p.at('.aoa-say'); await twice('.aoa-say'); await until('it reads', () => reads(p)); await twice('.aoa-x'); assert.deepEqual(await p.js(`() => [document.querySelector('#aoa-panel').hidden, under]`), [true, 0]);
      // But whoever goes on touching means what lies there: the program's own button for the steering may be it.
      await p.click('#st-ask'); await p.at('.aoa-tile'); await p.click('.aoa-keyed').catch(() => {}); await p.click('.aoa-ask input'); await p.at('#aoa-keys .ok'); await sleep(700);
      for (const gap of [200, 300]) { await p.js('() => { under = 0; }'); const at = await p.at('.aoa-x'); await p.click('.aoa-x'); await taps(p, at, gap, Math.ceil(1300 / gap)); assert.ok(await p.js('() => under') > 0, `each ${gap} ms`); await sleep(700); await p.click('#st-ask'); await p.at('.aoa-tile'); }
      await p.click('.aoa-x'); await sleep(600);
      await p.click('#st-ask'); await p.at('.aoa-tile'); await p.click('.aoa-keyed').catch(() => {}); await p.click('.aoa-ask input'); await twice('#aoa-keys div:nth-child(2) button'); assert.equal(await p.js(`() => document.querySelector('.aoa-ask input').value`), 'qq');
      // With the keys open one touch is enough: it goes to what it touches, and the keys go away after it.
      await p.click('.aoa-tile'); await until('on', () => p.js('() => m.steer')); await until('no keys', () => p.js(`() => document.querySelector('#aoa-keys').hidden`)); assert.deepEqual(await p.js('() => sent.splice(0)'), ['autosteer.toggle']);
    });
  },
  // The steering lets go by itself just as the driver wants to switch it off. What the tile said when the finger set out is what was meant: it must not come on again.
  async 'the steering goes off while a finger is on its way to switch it off'() {
    await stage({ sound: NOTHING, model: async () => assert.fail('it went out') }, async ({ open }) => {
      const p = await open('en'), shows = () => p.js(`() => document.querySelector('.aoa-tile span').innerText`); await p.click('#st-ask'); await p.at('.aoa-tile');
      for (const wait of [0, 150]) {
        await p.js('() => { m.steer = true; }'); await until('on', async () => await shows() === EN.tiles.on); await sleep(600);
        await p.down('.aoa-tile'); await p.js('() => { m.steer = false; }'); await sleep(wait); await p.up('.aoa-tile'); await sleep(900);
        assert.deepEqual([await p.js('() => [sent, m.steer]'), await shows()], [[[], false], EN.tiles.off]);
        await p.js('() => { m.steer = true; }'); await until('on', async () => await shows() === EN.tiles.on); await sleep(600);
        await p.js(`() => new Promise(yes => { m.steer = false; const t = document.querySelector('.aoa-tile'), look = setInterval(() => { if (t.getAttribute('aria-pressed') === 'true') return; clearInterval(look); setTimeout(() => { for (const n of ['pointerdown', 'pointerup', 'click']) t.dispatchEvent(new PointerEvent(n, { bubbles: true })); yes(); }, 100); }, 10); })`);
        await sleep(900); assert.deepEqual(await p.js('() => [sent, m.steer]'), [[], false]);
      }
      await p.click('.aoa-tile'); await until('and when it is meant, on', () => p.js('() => m.steer'));
      // Two tiles one after the other: none goes on waiting, and that the first was refused is told.
      await p.js(`() => { COMMANDS['section.master'] = () => {}; op.sectionAuto = false; }`); await button(p, EN.tiles.sections, '.aoa-tile'); await p.click('.aoa-tile'); await until('off', () => p.js('() => !m.steer'));
      await until('told', async () => (await p.text()).includes(`${EN.tiles.sections}: ${EN.text.failed}`), 15000); await sleep(700); assert.equal(await p.js(`() => document.querySelectorAll('.aoa-waits').length`), 0);
    });
  },
  /* The driver wants the steering to let go, at once. A touch that came within 0.4 s after the tile had changed was dropped, and each one made the time anew: whoever hammered on it did not get it off at all. */
  async 'the steering that is on goes off at a touch, however fast they come, and not on again'() {
    await stage({ sound: NOTHING, model: async () => assert.fail('it went out') }, async ({ open }) => {
      const p = await open('en'); await p.click('#st-ask'); await p.at('.aoa-tile'); await sleep(700);
      for (const gap of [150, 250, 330, 450, 600]) for (const first of [null, '.aoa-tile:nth-child(3)']) {           // it was just switched on by something else; or the tile below was touched
        await p.js(`on => new Promise(yes => { m.steer = true; const look = setInterval(() => { if (!document.querySelector('.aoa-tile').matches('.on')) return; clearInterval(look); setTimeout(yes, 100); }, 10); })`);
        const was = await taps(p, '.aoa-tile', gap, 9, first);
        assert.ok(was.indexOf(false) * gap <= 500 && !was.slice(Math.max(0, was.indexOf(false))).includes(true), `each ${gap} ms, before that ${first}: ${was}`);
        await sleep(1100);
      }
      // After a moment without a touch it goes on again with one.
      assert.deepEqual(await taps(p, '.aoa-tile', 300, 1), [true]);
    });
  },
  /* Whatever comes up or goes away above the tiles or in their place: a finger that is on its way must meet what it set out for. */
  async 'the tiles stand still, whatever comes and goes'() {
    await stage({ sound: NOTHING, model: async () => assert.fail('it went out'), here: hears('Igen.') }, async ({ open }) => {
      for (const deaf of ['', 'steering']) {
        const p = await open('en'); await p.js(`d => { m.deaf = d; }`, deaf); await p.click('#st-ask'); await p.at('.aoa-tile'); await sleep(3500);
        const offer = () => p.js(`() => { const c = document.querySelector('.aoa-calls'); return !c.hidden && getComputedStyle(c).visibility === 'visible'; }`), before = await tops(p); assert.equal(await offer(), !deaf);
        for (const [what, code] of [['heard or not', `() => { m.deaf = m.deaf ? '' : 'steering'; }`], ['and back', `() => { m.deaf = m.deaf ? '' : 'steering'; }`], ['the program is gone', '() => { m.app = false; }'], ['and back', '() => { m.app = true; }'],
          ['another screen', '() => { m.operator = false; }']]) { await p.js(code); await sleep(3600); const now = await tops(p); assert.deepEqual(what === 'another screen' ? now.slice(0, 9) : now, what === 'another screen' ? before.slice(0, 9) : before, what + deaf); if (what === 'heard or not') assert.equal(await offer(), !!deaf); }
      }
    });
  },
  /* The keys lie over the program's own buttons. They went away as soon as it could hear again, and the next letters touched those. */
  async 'typing: the keys stay, whatever comes meanwhile'() {
    await stage({ sound: NOTHING, model: async () => assert.fail('it went out'), here: hears([0.5, 'Agronika, háromszáz méter hosszú.']) }, async ({ open, got }) => {
      const p = await open('hu', { 'aoa-name': 'yes' }); await p.to('Emulation.setTouchEmulationEnabled', { enabled: true }); await p.js(FALSELY); await p.js(UNDER);
      const key = c => p.js(`c => { const r = [...document.querySelectorAll('#aoa-keys button')].find(b => b.innerText === c)?.getBoundingClientRect(); return r?.width ? [r.x + r.width / 2, r.y + r.height / 2] : null; }`, c), type = async words => { for (const c of words) { const at = await key(c); assert.ok(at, `${c} of ${words}`); await finger(p, at); await sleep(150); } };
      await p.js(`() => { m.steer = true; m.deaf = 'steering'; }`); await p.click('#st-ask'); await until('the row', () => p.js(`() => !document.querySelector('.aoa-ask').hidden`)); await sleep(600); await p.js('() => { under = 0; }');
      const field = await p.at('.aoa-ask input'); await finger(p, field); await p.at('#aoa-keys .ok'); await sleep(300);          // the first letter may come soon, also where the finger was
      const near = await p.js(`([x, y]) => [...document.querySelectorAll('#aoa-keys button')].map(b => [b.innerText, b.getBoundingClientRect()]).filter(([c]) => /^[a-z]$/.test(c)).sort(([, a], [, b]) => Math.hypot(a.x + a.width / 2 - x, a.y + a.height / 2 - y) - Math.hypot(b.x + b.width / 2 - x, b.y + b.height / 2 - y))[0][0]`, field);
      await type(near + 'mi'); await p.js(`() => { m.steer = false; m.deaf = ''; }`); await until('it can hear again', () => p.js(`() => !document.querySelector('.aoa-mic').hidden`), 8000); await type('ez');
      assert.deepEqual(await p.js(`() => [document.querySelector('.aoa-ask input').value, under, document.querySelector('.aoa-ask').hidden]`), [near + 'miez', 0, false]);
      // The tick, and the finger rests on it: what lies there gets nothing when it is lifted.
      await p.js(`() => { document.querySelector('.aoa-ask input').value = 'zzz'; }`); await sleep(500); await finger(p, await key('✓'), 700); await sleep(600); assert.equal(await p.js('() => under'), 0);
      // A sum: one number is said, and another typed meanwhile. The card is drawn anew under the fingers.
      await p.js(`() => { document.querySelector('.aoa-back').click(); }`); await p.at('.aoa-tile'); const ask = JSON.parse(readFileSync(join(TOP, 'knowledge/lang/hu.json'), 'utf-8'))['sum-area'].ask[0];
      await p.js(`t => [...document.querySelectorAll('.aoa-q')].find(e => e.innerText === t || e.textContent === t).click()`, ask); await until('card', () => p.js(`() => document.querySelectorAll('.aoa-add input').length === 2`)); await sleep(900);
      await p.js(`() => document.querySelectorAll('.aoa-add input')[1].focus()`); await p.js('() => { under = 0; falsely(1); }'); await sleep(300);
      for (const c of '200,5') { await type(c); await sleep(500); }
      assert.deepEqual(await p.js(`() => [[...document.querySelectorAll('.aoa-add input')].map(e => e.value), document.querySelector('#aoa-keys').hidden, under]`), [['300', '200,5'], false, 0]); assert.ok(got(0));
    });
  },
  // Called, and while the machine looks whether that was so the driver touches something: whoever touches something else has thought better of it. But the steering lets go.
  async 'called, and meanwhile something is touched'() {
    const says = (text, act) => stage({ sound: wav([...still(7), ...both, ...still(30)]), model: async () => assert.fail('it went out'), here: hears([2.6, text], '') }, async ({ open, got }) => {
      const p = await open('hu', { 'aoa-name': 'yes' }), closed_ = () => p.js(`() => document.querySelector('#aoa-panel').hidden`); await p.click('#st-ask'); await p.at('.aoa-tile'); await act(p, () => until('called', () => got(0), 30000).then(() => sleep(800)), closed_);
    });
    await Promise.all([
      says('Agronika, kapcsold be a kormányzást.', async (p, called, closed_) => { await called(); await p.click('.aoa-x'); await sleep(5000); assert.deepEqual([await p.js('() => [sent, m.steer]'), await closed_()], [[[], false], true]); }),
      says('Agronika, húsz centit jobbra.', async (p, called) => { await called(); await button(p, DEEDS.tiles.line, '.aoa-tile'); await sleep(500); await button(p, DEEDS.tiles.right); await sleep(5000); assert.equal(await p.js('() => Math.round(100 * op.nudgeOffset)'), 20, 'once, by the finger'); }),
      says('Agronika, kapcsold ki a kormányzást.', async (p, called, closed_) => { await p.js('() => { m.steer = true; }'); await called(); await p.click('.aoa-x'); await sleep(5000); assert.deepEqual([await p.js('() => [sent, m.steer]'), await closed_()], [[['autosteer.toggle'], false], true]); }),
      // Nothing was to be seen yet, so the driver touches the button to say it again: what was said first is done all the same.
      says('Agronika, kapcsold be a kormányzást.', async (p, called) => { await called(); await p.click(MIC); await done(p, 'steer-on'); assert.deepEqual([await p.js('() => sent'), await listens(p)], [['autosteer.toggle'], false]); }),
    ]);
  },
  // What was understood comes up when it is ready. Whatever lies then under a finger that was on its way, or was down already, was not meant.
  async 'what comes up by itself takes no touch that was on its way'() {
    await stage({ sound: NOTHING, model: async () => assert.fail('it went out') }, async ({ open }) => {
      const p = await open('en'), T = EN.tiles, sent = () => p.js('() => sent.splice(0)'), home = async () => { await p.click('.aoa-body .aoa-back'); await p.at('.aoa-tile'); await sleep(700); };
      const type = words => p.js(`t => { document.querySelector('.aoa-ask input').value = t; document.querySelector('.aoa-ask button').click(); }`, words);
      // Touched so many ms after it came up. Gives what was touched.
      await p.js(`() => { window.meets = (what, after) => { window.met = null; const t = setInterval(() => { if (!document.querySelector(what)) return; clearInterval(t);
        setTimeout(() => { const e = document.querySelector(what), r = e.getBoundingClientRect(), a = { clientX: r.x + r.width / 2, clientY: r.y + r.height / 2, bubbles: true, cancelable: true, pointerId: 1 };
          for (const t of ['pointerdown', 'pointerup', 'click']) document.elementFromPoint(a.clientX, a.clientY).dispatchEvent(t === 'click' ? new MouseEvent(t, { ...a, detail: 1 }) : new PointerEvent(t, a)); met = e.innerText; }, after); }, 4); }; }`);
      const meets = async (words, what, after) => { await p.js('(...all) => meets(...all)', what, after); await type(words); await until('touched', () => p.js('() => met')); await sleep(900); return [await p.js('() => met'), await sent(), await p.js('() => m.steer')]; };
      await p.click('#st-ask'); await p.at('.aoa-tile'); await sleep(700); const late = ms => p.js(`ms => { window.real ??= window.fetch; window.fetch = (u, o) => new Promise(r => setTimeout(r, ms)).then(() => real(u, o)); }`, ms); await late(300);
      for (const after of [60, 350]) { await p.js('() => { m.steer = true; }'); await sleep(700); assert.deepEqual(await meets('switch the steering off', '.aoa-did .aoa-main', after), [EN.text.undo, ['autosteer.toggle'], false], after + ' ms'); await home(); }
      assert.deepEqual(await meets('start teering', '.aoa-shall .aoa-main', 250), [EN.text.do, [], false]);
      assert.deepEqual((await meets('no', '.aoa-tile', 250)).slice(1), [[], false]); await sleep(700);
      // The finger is down before it comes up, and is lifted after it.
      await p.to('Emulation.setTouchEmulationEnabled', { enabled: true }); await p.js('() => { m.steer = true; }'); await sleep(700); const tile = await p.at('.aoa-tile');
      await type('switch the steering off'); await finger(p, [tile[0], tile[1] + 20], 1900); await sleep(900);
      assert.deepEqual([await sent(), await p.js('() => m.steer')], [['autosteer.toggle'], false]); await late(0);
      // Who has looked may touch it, and what a touch brought may be touched at once.
      await p.click('.aoa-did .aoa-main'); await done(p, 'steer-on', '', EN); await sent(); await home();
      await p.js(`() => { const wait = ms => new Promise(r => setTimeout(r, ms)), touch = (s, t) => { const e = [...document.querySelectorAll(s)].find(e => e.innerText.includes(t)), r = e.getBoundingClientRect(), a = { clientX: r.x + r.width / 2, clientY: r.y + r.height / 2, bubbles: true, cancelable: true, pointerId: 1 };
        for (const k of ['pointerdown', 'pointerup', 'click']) document.elementFromPoint(a.clientX, a.clientY).dispatchEvent(k === 'click' ? new MouseEvent(k, { ...a, detail: 1 }) : new PointerEvent(k, a)); };
        window.quick = async (...all) => { for (const [s, t, ms] of all) { touch(s, t); await wait(ms); } }; }`);
      await p.js('(...all) => quick(...all)', ['.aoa-tile', T.line, 250], ['.aoa-sides button', T.right, 900]); assert.deepEqual(await sent(), ['track.nudgeRight']);
      for (const _ of [0, 1, 2]) await p.js('(...all) => quick(...all)', ['.aoa-did button', EN.text.more, 550]); assert.deepEqual(await sent(), Array(3).fill('track.nudgeRight'));
    });
  },
  // The silence ends it, or a touch; both at nearly the same moment. And the microphone may take its time to open.
  async 'the button: touched once more, just when the silence has ended it or before it listens'() {
    const near = (ms, slow) => stage({ sound: QUESTION, model: async () => assert.fail('it went out'), here: hears([1.2, 'Kapcsold ki a kormányzást.'], [1.2, '']) }, async ({ open, got }) => {
      const p = await open('hu'); await p.js('() => { m.steer = true; }'); if (slow) await p.js(`() => { const d = navigator.mediaDevices, get = d.getUserMedia.bind(d); d.getUserMedia = async x => { await new Promise(r => setTimeout(r, 1000)); return get(x); }; }`);
      await p.click('#st-ask'); await p.at('.aoa-tile'); await sleep(700); const at = await p.at(MIC); await p.js(`([x, y]) => { const a = { clientX: x, clientY: y, bubbles: true, cancelable: true, pointerId: 1 }; window.touch = () => { for (const t of ['pointerdown', 'pointerup', 'click']) document.elementFromPoint(x, y).dispatchEvent(t === 'click' ? new MouseEvent(t, { ...a, detail: 1 }) : new PointerEvent(t, a)); }; touch(); }`, at);
      if (slow) { await sleep(ms); assert.ok((await p.js(`() => document.querySelector('.aoa-mic').innerText`)).includes(HU.wait)); await p.js('() => touch()'); await until('listening', () => listens(p)); }
      else { await until('listening', () => listens(p)); await p.js(`ms => { const t = setInterval(() => { if (document.querySelector('.aoa-mic').classList.contains('on')) return; clearInterval(t); setTimeout(touch, ms); }, 4); }`, ms); }
      await done(p, 'steer-off'); assert.deepEqual([await p.js('() => sent'), await listens(p), !!got(1)], [['autosteer.toggle'], false, false]);
    });
    await Promise.all([near(60), near(350), near(600, true)]);
  },
  // docs/PLAN-DEEDS.md: an order to let go of the steering is done in any case.
  async '"switch the steering off" is never lost, whatever is touched meanwhile'() {
    const after = (how, touch) => stage({ sound: QUESTION, model: async () => assert.fail('it went out'), here: hears([2.6, 'Kapcsold ki a kormányzást.']) }, async ({ open, got }) => {
      const p = await open('hu'); await p.js('() => { m.steer = true; }'); await p.click('#st-ask'); await p.at('.aoa-tile'); await sleep(700);
      if (how === 'said') { await p.click(MIC); await until('heard', () => got(0), 30000); await sleep(600); }
      else await p.js(`t => { const real = window.fetch; window.fetch = (u, o) => new Promise(r => setTimeout(r, 500)).then(() => real(u, o)); document.querySelector('.aoa-ask input').value = t; document.querySelector('.aoa-ask button').click(); }`, 'Kapcsold ki a kormányzást');
      await p.js('s => document.querySelector(s).click()', touch); await until('it lets go', () => p.js('() => !m.steer'), 8000); await sleep(800);
      assert.deepEqual((await p.js('() => sent')).filter(x => x === 'autosteer.toggle'), ['autosteer.toggle']); assert.equal(await p.js(`() => document.querySelector('#aoa-panel').hidden`), touch === '.aoa-x');
    });
    await Promise.all([after('said', '.aoa-x'), after('typed', '.aoa-x'), after('typed', '.aoa-tile:nth-child(2)')]);
  },
  // An order to let go of the steering, given while it asks about something else, is no answer to that: "No" takes nothing of it back. Nor does a link that is quiet just when it was understood.
  async '"switch the steering off" is none the less for a question, a quiet link or another call'() {
    const type = (p, t) => p.js(`t => { document.querySelector('.aoa-ask input').value = t; document.querySelector('.aoa-ask button').click(); }`, t), off = (p, what, most = 6000) => until(what, () => p.js('() => !m.steer'), most);
    const page = act => stage({ sound: NOTHING, model: async () => assert.fail('it went out') }, async ({ open }) => { const p = await open('en'); await p.js(HANDS); await p.js('() => { m.steer = true; }'); await p.click('#st-ask'); await p.at('.aoa-tile'); await sleep(1500); await act(p); });
    await Promise.all([
      page(async p => { await type(p, 'start sections'); await p.at('.aoa-shall'); await sleep(900); await p.js(`() => slow('find', 1200)`); await type(p, 'switch the steering off'); await sleep(400); await p.js(`() => touch(...mid('.aoa-shall .aoa-no'))`); await off(p, 'it lets go all the same'); }),
      page(async p => { await p.js(`() => slow('find', 1000)`); await type(p, 'switch the steering off'); await sleep(250); await p.js(`() => touch(...mid('.aoa-x'))`); await p.js(`() => { setTimeout(() => { m.app = false; }, 300); setTimeout(() => { m.app = true; }, 1500); }`); await off(p, 'it lets go when the link is back'); }),
      page(async p => { await p.js(`() => { const real = window.fetch; let n = 0; window.fetch = async (u, o) => { if (typeof o?.body === 'string' && JSON.parse(o.body).do === 'find' && !n++) { await wait(700); throw Error('gone'); } return real(u, o); }; }`); await type(p, 'switch the steering off'); await sleep(250); await p.js(`() => touch(...mid('.aoa-x'))`); await off(p, 'it lets go though the service failed once'); }),
      // Two calls, one right after the other, on a machine that needs three seconds for each.
      stage({ sound: wav([...still(7), ...both, ...still(1.3), ...both, ...still(30)]), model: async () => assert.fail('it went out'), here: hears([3, 'Agronika, switch the sections off.'], [3, 'Agronika, switch the steering off.'], '') }, async ({ open, got }) => {
        const p = await open('en', { 'aoa-name': 'yes' }); await p.js('() => { m.steer = true; op.sectionAuto = true; all(); }'); await until('the first', () => got(0), 40000); await until('the first is done', () => p.js(`() => sent.includes('section.master')`), 20000); await off(p, 'and the second', 15000);
      }),
    ]);
  },
  // A call came in, or the machine slept: the sound stood still while it was listening. What was said before that is old when it goes on, and a line is not shifted for it unasked.
  async 'the sound stands still in the middle of an order, and goes on later'() {
    await stage({ sound: wav([...still(2), ...ASKED, ...still(60)]), model: async () => assert.fail('it went out'), here: hears('Told a nyomot jobbra 10 centivel.') }, async ({ open }) => {
      const p = await open('hu'); await p.js(`() => { const C = AudioContext; window.ctxs = []; window.AudioContext = class extends C { constructor(...a) { super(...a); ctxs.push(this); } }; }`);
      await p.js(WATCH); await p.click('#st-ask'); await p.click(MIC); await until('listening', () => listens(p)); await until('speech', () => p.js(`() => heard.filter(h => +h.split('/')[1] > 0).length > 25`));
      await p.js(`() => ctxs.forEach(c => c.suspend())`); await sleep(10000); await p.js(`() => ctxs.forEach(c => c.resume())`);
      await until('something', () => p.js(`() => !!document.querySelector('.aoa-shall, .aoa-did')`), 20000); assert.deepEqual([await p.js(`() => !!document.querySelector('.aoa-shall')`), await p.js('() => sent')], [true, []]);
    });
  },
  // Typed with Caps Lock on: the network has never seen a word in capitals.
  async 'a question in capitals is a question'() {
    await stage({ sound: NOTHING, model: async () => assert.fail('it went out') }, async ({ open }) => {
      for (const lang of ['hu', 'de', 'tr']) {
        const p = await open(lang), all = JSON.parse(readFileSync(join(TOP, `knowledge/lang/${lang}.json`), 'utf-8')); await p.click('#st-ask'); await p.at('.aoa-tile'); await sleep(2500);
        for (const id of ['tool-offset', 'sum-area', 'no-rtk'].filter(x => all[x])) {
          const ask = all[id].ask[0]; await p.js(`t => { document.querySelector('.aoa-ask input').value = t; document.querySelector('.aoa-ask button').click(); }`, ask.toLocaleUpperCase(lang));
          await until(`${lang} ${id}`, () => p.js(`t => document.querySelector('.aoa-a b, .aoa-a h2, .aoa-a h3')?.innerText === t || document.querySelector('.aoa-body').innerText.includes(t)`, ask), 8000); await p.js(`() => document.querySelector('.aoa-back')?.click()`); await p.at('.aoa-tile'); await sleep(300);
        }
      }
    });
  },
  // "No" tapped twice, as on a slow tablet: what lies there afterwards is not meant. And "I said something else" ends the question as "No" does.
  async '"No" stays a no: tapped twice, or "I said something else"'() {
    const twice = (at, gap, n) => stage({ sound: NOTHING, model: async () => assert.fail('it went out') }, async ({ open }) => {
      const p = await open('en'); await p.js(HANDS); await p.js('() => { m.steer = true; }'); await p.click('#st-ask'); await p.at('.aoa-tile'); await sleep(1500);
      await p.js(`t => { document.querySelector('.aoa-ask input').value = t; document.querySelector('.aoa-ask button').click(); }`, 'start steering'); await p.at('.aoa-shall'); await sleep(1500);
      await p.js(`async (at, gap, n) => { const r = document.querySelector('.aoa-shall .aoa-no').getBoundingClientRect(), x = r.x + r.width * at, y = r.y + r.height / 2; for (let i = 0; i < n; i++) { touch(x, y); await wait(gap); } }`, at, gap, n); await sleep(1200);
      assert.deepEqual([await p.js('() => m.steer'), await p.js('() => sent')], [true, []], `${n} taps, ${gap} ms`);
      // Somewhat later the same place is the tile again.
      const tile = await p.at('.aoa-tile[data-is="steer"]'); await p.js(`(x, y) => touch(x, y)`, ...tile); await until('the tile', () => p.js('() => !m.steer'), 3000);
    });
    await Promise.all([twice(0.15, 450, 2), twice(0.5, 450, 2), twice(0.15, 250, 3), twice(0.15, 700, 2)]);
    await stage({ sound: AGAIN, model: async () => assert.fail('it went out'), here: hears('Start steering.', [3, 'Yes.'], ''), voices: true }, async ({ open, got }) => {
      const p = await open('en'); await p.js(HANDS); await p.js('() => { m.steer = true; }'); await p.click('#st-ask'); await p.at('.aoa-tile'); await sleep(700); await p.click(MIC);
      await until('asks', () => p.js(`() => !!document.querySelector('.aoa-shall')`), 30000); // Right when the silence has ended the "yes": that touch was lost, for the button of the microphone takes none just then, and the "yes" was done.
      await p.js(`() => when(() => asked.filter(a => a === 'hear').length > 1, () => touch(...mid([...document.querySelectorAll('.aoa-shall button')].at(-1))))`); await until('the yes', () => got(1), 30000); await sleep(4500); assert.deepEqual([await p.js('() => m.steer'), await p.js('() => sent')], [true, []]);
    });
  },
  // With real fingers: a field that is touched moves up when the keys come, and the finger is lifted from something else.
  async 'the fields of the cards: a finger opens the keys, and they stay'() {
    await stage({ sound: NOTHING, model: async () => assert.fail('it went out') }, async ({ open }) => {
      const asks = JSON.parse(readFileSync(join(TOP, 'knowledge/lang/hu.json'), 'utf-8'));
      for (const [width, height] of [[1280, 800], [800, 1280], [800, 480]]) {            // one after the other: a page that is not in front gets no fingers
        const p = await open('hu'); await p.to('Emulation.setDeviceMetricsOverride', { width, height, deviceScaleFactor: 1, mobile: false }); await p.to('Emulation.setTouchEmulationEnabled', { enabled: true }); await p.click('#st-ask'); await p.at('.aoa-tile');
        const ask = t => p.js(`t => [...document.querySelectorAll('.aoa-q')].find(e => e.textContent === t).click()`, t);
        const each = async fields => { const many = await p.js('s => document.querySelectorAll(s).length', fields); for (let n = 0; n < Math.min(many, 4); n++) {
          const at = await p.js(`([s, n]) => { const e = document.querySelectorAll(s)[n]; e.scrollIntoView({ block: 'nearest' }); const r = e.getBoundingClientRect(); return [r.x + r.width / 2, r.y + r.height / 2]; }`, [fields, n]); await finger(p, at, 70); await sleep(450);
          assert.ok(await p.js(`([s, n]) => !document.querySelector('#aoa-keys').hidden && document.activeElement === document.querySelectorAll(s)[n]`, [fields, n]), `${width}x${height}, ${fields}, field ${n + 1}`); await p.js('() => document.activeElement.blur()'); await sleep(550); } };
        await ask(asks['sum-area'].ask[0]); await p.at('.aoa-add'); await sleep(700); await each('.aoa-add input'); await p.js(`() => document.querySelector('.aoa-back').click()`); await p.at('.aoa-tile');
        await p.js(`t => { document.querySelector('.aoa-ask input').value = t; document.querySelector('.aoa-ask button').click(); }`, asks['pass-gap'].ask[0]); await button(p, HU.tape); await p.at('.aoa-joint-row'); await sleep(700); await each('.aoa-joint-row input');
      }
    });
  },
  // Who types is not interrupted: it does not begin to listen, what a call heard is not written into the row, and when a card with its keys goes the next digits meet nothing.
  async 'who types is left to type'() {
    const key = (p, c) => p.js(`c => { const r = [...document.querySelectorAll('#aoa-keys button')].find(b => b.innerText === c)?.getBoundingClientRect(); return r?.width ? [r.x + r.width / 2, r.y + r.height / 2] : null; }`, c);
    const types = async (p, words, ms = 250) => { const at = {}; for (const c of new Set(words)) at[c] = await key(p, c); await p.js('() => { under = 0; }'); for (const c of words) { await finger(p, at[c]); await sleep(ms); } };
    const scene = (here, act, more = {}) => stage({ sound: NOTHING, model: async () => assert.fail('it went out'), here, ...more }, async ({ open }) => { const p = await open('hu', more.sound ? {} : { 'aoa-name': 'yes' }); await p.to('Emulation.setTouchEmulationEnabled', { enabled: true }); await p.js(FALSELY); await p.js(UNDER); await p.click('#st-ask'); await p.at('.aoa-tile'); await sleep(900); await act(p); });
    await Promise.all([
      scene(hears('Kapcsol be a kormányzást.', ''), async p => { await p.click(MIC); await until('asks', () => p.js(`() => !!document.querySelector('.aoa-shall')`), 20000); await finger(p, await p.at('.aoa-heard')); await p.at('#aoa-keys .ok'); await sleep(500);
        await types(p, 'abcdefghabcdefgh'); assert.deepEqual(await p.js(`() => [document.querySelector('.aoa-ask input').value.endsWith('abcdefghabcdefgh'), document.querySelector('#aoa-keys').hidden, under]`), [true, false, 0]); assert.equal(await listens(p), false); }, { sound: QUESTION, voices: true }),
      scene(hears([2, 'Agronika, miért nem kormányoz a traktor?'], ''), async p => { await p.click('.aoa-keyed'); await p.at('#aoa-keys .ok'); await p.js('() => falsely(1)'); await types(p, 'mikorkellvetni'); await until('answered', () => p.js(`() => !!document.querySelector('.aoa-a')`));
        assert.deepEqual(await p.js(`() => [document.querySelector('.aoa-ask input').value, document.querySelector('#aoa-keys').hidden, under]`), ['mikorkellvetni', false, 0]); }),
      scene(hears([2.5, 'Agronika, kapcsold ki a kormányzást.'], ''), async p => { await p.js('() => { m.steer = true; }'); const ask = JSON.parse(readFileSync(join(TOP, 'knowledge/lang/hu.json'), 'utf-8'))['sum-area'].ask[0]; await p.js(`t => [...document.querySelectorAll('.aoa-q')].find(e => e.textContent === t).click()`, ask); await p.at('.aoa-add'); await sleep(700);
        await p.js(`() => document.querySelector('.aoa-add input').focus()`); await p.at('#aoa-keys .ok'); await p.js('() => falsely(1)'); await types(p, '12345678901234567890'); assert.deepEqual(await p.js(`() => [under, m.steer, document.querySelector('#aoa-keys').hidden]`), [0, false, true]); await until('and then it is gone', () => p.js(`() => document.querySelector('#aoa-shield').hidden`), 2500); }),
    ]);
  },
  // An order that was understood late is asked back, whatever was touched since; "Read aloud" waits until the machine has heard; and a tile that was refused is told, whatever was opened since.
  async 'late, busy or refused: and something was touched meanwhile'() {
    await Promise.all([
      stage({ sound: wav([...still(7), ...both, ...still(40)]), model: async () => assert.fail('it went out'), here: hears([10.5, 'Agronika, kapcsold be a kormányzást.'], '') }, async ({ open, got }) => {
        const p = await open('hu', { 'aoa-name': 'yes' }); await p.click('#st-ask'); await p.at('.aoa-tile'); await until('called', () => got(0), 30000); await sleep(8500); await p.click(MIC);
        await until('something', () => p.js(`() => !!document.querySelector('.aoa-shall, .aoa-did')`), 15000); await sleep(700); assert.deepEqual([await p.js(`() => !!document.querySelector('.aoa-shall')`), await p.js('() => sent')], [true, []]);
      }),
      stage({ sound: NOTHING, model: async () => assert.fail('it went out'), here: hears([3, 'A gróf mondta, hogy esni fog.'], ''), voices: true }, async ({ open, got }) => {
        const p = await open('hu', { 'aoa-name': 'yes' }); await p.js(FALSELY); await p.js(PLAYS); await p.click('#st-ask'); await p.at('.aoa-tile'); await sleep(900);
        await p.js(`t => { document.querySelector('.aoa-ask input').value = t; document.querySelector('.aoa-ask button').click(); }`, 'Miért nem kormányoz a traktor?'); await p.at('.aoa-say'); await sleep(700); await p.js('() => falsely(1)'); await until('it looks', () => got(0), 20000); await p.click('.aoa-say');
        await until('it reads', () => p.js('() => plays.length > 0'), 12000);
      }),
      stage({ sound: NOTHING, model: async () => assert.fail('it went out') }, async ({ open }) => {
        const p = await open('en'); await p.click('#st-ask'); await p.at('.aoa-tile'); await sleep(900); await p.js(`() => { COMMANDS['section.master'] = () => {}; }`);
        await p.click('.aoa-tile:nth-child(2)'); await sleep(450); await p.click('.aoa-tile:nth-child(1)', 0); await sleep(450); await p.js(`() => document.querySelector('.aoa-body .aoa-q:not(.aoa-calls)').click()`);
        await until('told', async () => (await p.text()).includes(EN.text.failed), 9000); assert.ok(await p.js('() => m.steer'));
      }),
    ]);
  },
  async 'called for real while the machine looks at what was no call'() {
    await stage({ sound: wav([...still(8), ...both, ...still(20)]), model: async () => assert.fail('it went out'), here: hears([3, 'A gróf mondta, hogy esni fog.'], 'Agronika, kapcsold ki a kormányzást.') }, async ({ open, got }) => {
      const p = await open('hu', { 'aoa-name': 'yes' }); await p.js(FALSELY); await p.js('() => { m.steer = true; }'); await p.click('#st-ask');
      await until('the microphone', () => p.js('() => !!window.node?.port.onmessage'), 15000); await sleep(5500); await p.js('() => falsely(1)');
      await done(p, 'steer-off'); assert.deepEqual([await p.js('() => sent'), !!got(1)], [['autosteer.toggle'], true]);
    });
  },
  // "Agronika." What stands there stays, for the next word may be about it; and who waited for a slow machine has the full time to speak.
  // On a busy computer the microphone opens after ten seconds or more, loses the first five, and the recogniser needs as long once again: the waits are long for that.
  async 'the name alone: the question stays, and there is time to say something'() {
    const says = (took, sound, kept, act, ...more) => stage({ sound, model: async () => assert.fail('it went out'), here: hears([took, 'Agronika.'], ...more) }, async ({ open, got }) => { const p = await open('hu', { 'aoa-name': 'yes' }); await act(p, got); });
    const typed = (p, words) => p.js(`t => { document.querySelector('.aoa-ask input').value = t; document.querySelector('.aoa-ask button').click(); }`, words), open_ = async p => { await p.click('#st-ask'); await p.at('.aoa-tile'); };
    await Promise.all([
      says(0, wav([...still(12), ...NAME, ...still(3.5), ...ASKED, ...still(20)]), {}, async p => { await open_(p); await typed(p, 'Kapcsol be a kormányzást'); await until('asks', () => p.js(`() => !!document.querySelector('.aoa-shall')`)); await until('done', () => p.js(`t => document.querySelector('.aoa-did:not(.aoa-not) b')?.innerText === t`, DEEDS.deeds['steer-on'].did), 50000); }, 'Igen.'),
      says(0, wav([...still(14), ...NAME, ...still(3.5), ...ASKED, ...still(20)]), {}, async p => { await open_(p); await typed(p, 'Miért nem kormányoz a traktor?'); await until('an answer', () => p.js(`() => !!document.querySelector('.aoa-a')`)); await until('more of it', async () => (await p.text()).includes('És ha az sem segít?') && p.js(`() => !!document.querySelector('.aoa-a')`), 50000); }, 'És ha az sem segít?'),
      // The light comes on after 2.6 s, in which nobody spoke: it stays on for the full six.
      says(2.6, wav([...still(9), ...NAME, ...still(30)]), {}, async p => {
        await p.js(`() => { window.on = []; setInterval(() => { const b = document.querySelector('.aoa-mic').classList.contains('on'); if (!on.length ? b : on.at(-1)[1] !== b) on.push([performance.now(), b]); }, 20); }`);
        await until('on, and off again', () => p.js('() => on.length === 4'), 60000); const [, , [a], [b]] = await p.js('() => on'); assert.ok(b - a > 5000, `${Math.round(b - a)} ms`); }),
      // The microphone is pulled out just then: it does not say that it listens while it can not.
      stage({ sound: wav([...still(9), ...NAME, ...still(30)]), model: async () => assert.fail('it went out'), here: hears([2, 'Agronika.'], 'Igen.') }, async ({ open, got }) => {
        const p = await open('hu', { 'aoa-name': 'yes' }); await p.js(`() => { const real = navigator.mediaDevices.getUserMedia.bind(navigator.mediaDevices), list = navigator.mediaDevices.enumerateDevices.bind(navigator.mediaDevices), N = MediaStreamAudioSourceNode; window.gone = false;
          const make = AudioContext.prototype.createMediaStreamSource; AudioContext.prototype.createMediaStreamSource = function (s) { window.stream = s; return make.call(this, s); };
          navigator.mediaDevices.enumerateDevices = async () => gone ? [] : list(); navigator.mediaDevices.getUserMedia = async c => { if (gone) throw new DOMException('none', 'NotFoundError'); return real(c); }; }`);
        await p.js(`() => { m.deaf = 'steering'; }`); await sleep(3600); await p.js(`() => { m.deaf = ''; }`);           // opened anew, so that the page's stream is known here
        await until('called', () => got(0), 60000); await p.js(`() => { window.gone = true; const t = stream.getTracks()[0]; t.stop(); t.dispatchEvent(new Event('ended')); navigator.mediaDevices.dispatchEvent(new Event('devicechange')); }`);
        await until('it says so', async () => (await p.text()).includes(HU.nomic), 15000); assert.equal(await listens(p), false);
        await p.js(`() => { window.gone = false; navigator.mediaDevices.dispatchEvent(new Event('devicechange')); }`); await p.click(MIC); await until('it listens again', () => listens(p));
      }),
    ]);
  },
  // "Set it": the program may take some seconds.
  async '"Set it" shows that it is under way, counts once, and lets one go on'() {
    await stage({ sound: NOTHING, model: async () => assert.fail('it went out') }, async ({ open }) => {
      for (const refuses of [null, false, true]) {
        const p = await open('hu');
        await p.js(`r => { window.applied = 0; window.applies = () => { applied++; return new Promise((yes, no) => setTimeout(() => r ? no(Error('no')) : yes(), 2000)); }; }`, refuses);
        await p.click('#st-ask'); await p.at('.aoa-tile'); await p.js(`async t => { await drive(); document.querySelector('.aoa-ask input').value = t; document.querySelector('.aoa-ask button').click(); }`, 'Miért imbolyog a traktor a vonalon?');
        await button(p, HU.set); await sleep(500);
        assert.deepEqual(await p.js(`() => { const b = document.querySelector('.aoa-main.aoa-waits'); return [!!b, b?.disabled, applied]; }`), [true, true, 1]);
        if (refuses === null) { await until('set', async () => (await p.text()).includes(HU['set-did'])); await button(p, HU['set-back']); await until('back', () => p.js(`() => !!document.querySelector('.aoa-tile') && applied === 2`)); continue; }
        // Another question meanwhile: its answer stays, and only what did not work is told, below it.
        await p.js(`() => document.querySelector('.aoa-back').click()`); await p.at('.aoa-tile'); await p.js(`() => document.querySelector('.aoa-q:not(.aoa-calls)').click()`); await until('its answer', () => p.js(`() => !!document.querySelector('.aoa-a')`));
        const was = await p.text(); await sleep(2600); assert.equal((await p.text()).replace(/\s+/g, ' '), (refuses ? was + ' ' + HU.failed : was).replace(/\s+/g, ' '));
      }
    });
  },
  // It begins to listen by itself for the yes, and the finger was on its way to the button to make it listen: it goes on listening.
  async 'the button touched just as it begins to listen by itself'() {
    await stage({ sound: AGAIN, model: async () => assert.fail('it went out'), here: hears('Kapcsol be a kormányzást.', 'Igen.'), voices: true }, async ({ open }) => {
      const p = await open('hu'); await p.click('#st-ask'); await p.click(MIC); await until('asks', () => p.js(`() => !!document.querySelector('.aoa-shall')`));
      await p.js(`() => new Promise(yes => { const mic = document.querySelector('.aoa-mic'), t = setInterval(() => { if (!mic.classList.contains('on')) return; clearInterval(t); setTimeout(() => { mic.click(); yes(); }, 150); }, 5); })`);
      assert.equal(await listens(p), true); await done(p, 'steer-on');
    });
  },
  async 'the menu: how it is now, and a touch does it'() {
    await stage({ sound: NOTHING, model: async () => ({ text: '' }) }, async ({ open }) => {
      const p = await open('hu'), T = DEEDS.tiles;
      const shows = () => p.js(`() => Object.fromEntries([...document.querySelectorAll('.aoa-tile')].map(e => [e.querySelector('b').innerText, e.querySelector('span').innerText]))`);
      const tile = name => button(p, T[name], '.aoa-tile');
      await p.click('#st-ask');
      await until('menu', async () => T.steer in await shows());
      assert.deepEqual(await shows(), { [T.steer]: T.off, [T.sections]: T.off, [T.turns]: T.off, [T.turn]: `${T.left} / ${T.right}`, [T.line]: 'AB 1', [T.contour]: T.off, [T.headland]: T.off, [T.view]: T.day, [T.flag]: '' });
      await p.picture('menu-hu');
      for (const [name, on, command] of [['steer', T.on, 'autosteer.toggle'], ['sections', T.on, 'section.master'], ['turns', T.on, 'youturn.toggle'], ['view', T.night, 'display.toggleTheme']]) {
        await tile(name);
        await until(name, async () => (await shows())[T[name]] === on);
        assert.equal(await p.js('() => sent.at(-1)'), command);
      }
      await p.js(`() => { m.steer = false; }`);                               // the program let go by itself: the menu says so
      await until('off by itself', async () => (await shows())[T.steer] === T.off);
      await tile('line'); await p.picture('line-hu');
      await button(p, T.left);
      await done(p, 'line-left', '\u206620 cm\u2069');
      await button(p, DEEDS.text.more); await until('twice', () => p.js('() => Math.abs(op.nudgeOffset + 0.4) < 1e-9'));
      await until('told', () => p.js(`() => !!document.querySelector('.aoa-did')`));
      await button(p, DEEDS.text.undo); await done(p, 'line-right', '\u206620 cm\u2069');
      await p.click('.aoa-body .aoa-back');
      await until('where the line is', async () => (await shows())[T.line].replace(/[\u2066\u2069]/g, '') === 'AB 1, ◄ 20 cm');
      await p.js(`() => { m.steer = true; }`); await tile('turn'); await button(p, T.right); await done(p, 'turn-right'); assert.equal(await p.js('() => sent.at(-1)'), 'youturn.manualRight');
      await p.click('.aoa-body .aoa-back'); await tile('flag'); await done(p, 'flag');
      await p.click('.aoa-body .aoa-back');
      await p.js(`() => { m.operator = false; }`);                            // another screen has the control: seen, not touched
      await until('not here', () => p.js(`() => [...document.querySelectorAll('.aoa-tile')].every(e => e.disabled)`));
      assert.ok((await p.text()).includes(DEEDS.text.control));
      await p.js(`() => { m.app = false; }`);
      // Without the program they stay in their places, and say nothing of what nobody knows.
      await until('no program', () => p.js(`() => [...document.querySelectorAll('.aoa-tile')].length === 9 && document.querySelector('.aoa-tile span').innerText === ''`));
      assert.ok(await p.js(`() => [...document.querySelectorAll('.aoa-tile')].every(e => e.disabled && !e.matches('.on'))`));
    });
  },
  // Before anything is mounted: what is on the tractor is touched or told, and from then on the answers are for this tractor.
  async 'fitting: what is on the tractor, told and touched'() {
    await stage({ sound: NOTHING, model: async () => ({ text: '' }) }, async ({ open }) => {
      const p = await open('hu'), F = JSON.parse(readFileSync(join(TOP, 'knowledge/fit/hu.json'), 'utf-8')), T = F.talk;
      const type = words => p.js(`t => { document.querySelector('.aoa-ask input').value = t; document.querySelector('.aoa-ask button').click(); }`, words), ask = id => p.js(`async t => { [...document.querySelectorAll('.aoa-q')].find(e => e.innerText === t).click(); }`, JSON.parse(readFileSync(join(TOP, 'knowledge/lang/hu.json'), 'utf-8'))[id].ask[0]);
      const pressed = () => p.js(`() => [...document.querySelectorAll('.aoa-choice [aria-pressed=true]')].map(e => e.innerText)`), has = async (...all) => { const s = await p.text(); for (const [code, is] of all) assert.equal(s.includes(F.points[code]), is, code); };
      await p.click('#st-ask'); await until('topics', () => p.js(`() => document.querySelectorAll('.aoa-q').length > 5`));
      await ask('fit-plan'); await until('the talk', async () => (await p.text()).includes(T.how)); assert.deepEqual(await pressed(), []);
      await type('Csuklós traktorom van, Keya motorral és egy antennával.'); await until('marked', async () => (await pressed()).length === 3); assert.deepEqual(await pressed(), [T.joint, T.keya, T.one]); await p.picture('fit-talk-hu');
      await button(p, T.v4, '.aoa-way'); await until('touched', async () => (await pressed()).length === 4);
      await button(p, T.go); await until('the plan', async () => (await p.text()).includes(T.plan)); await p.picture('fit-plan-hu');
      await has(['sensor-joint', true], ['sensor-axle', false], ['drive-keya', true], ['drive-valve', false], ['antenna-sizes-joint', true], ['grab-valve', false], ['power-pins', true]);
      await ask('fit-sensor'); await until('the sensor', async () => (await p.text()).includes(F.points['sensor-middle'])); await has(['sensor-joint', true], ['sensor-axle', false]); assert.ok((await p.text()).includes(T.mine));
      // It is still known when the page is loaded again, and can be changed.
      const q = await p.js(`() => localStorage.getItem('aoa-fit')`); assert.deepEqual(JSON.parse(q), { frame: 'joint', drive: 'keya', roof: 'one', board: 'v4' });
    });
  },
  // A wrong pin burns the electronics: nothing is said before it is known which board it is, and what was asked for is shown.
  async 'fitting: the plug of the box, pin by pin'() {
    await stage({ sound: NOTHING, model: async () => ({ text: '' }) }, async ({ open }) => {
      const p = await open('hu'), F = JSON.parse(readFileSync(join(TOP, 'knowledge/fit/hu.json'), 'utf-8')), P = F.plug, T = F.talk, says = () => p.js(`() => document.querySelector('.aoa-a')?.innerText || ''`);
      const pin = n => p.js(`n => [...document.querySelectorAll('.aoa-pin')].find(e => e.innerText === String(n)).click()`, n), title = JSON.parse(readFileSync(join(TOP, 'knowledge/lang/hu.json'), 'utf-8'))['fit-plug'].ask[0];
      await p.click('#st-ask'); await until('topics', () => p.js(`() => document.querySelectorAll('.aoa-q').length > 5`));
      await p.js(`t => [...document.querySelectorAll('.aoa-q')].find(e => e.innerText === t).click()`, title); await until('the card', async () => (await p.text()).includes(P.which));
      assert.equal(await p.js(`() => document.querySelectorAll('.aoa-pin').length`), 0); await p.picture('fit-plug-0-hu');
      await button(p, T.v4, '.aoa-way'); await until('the pins', () => p.js(`() => document.querySelectorAll('.aoa-pin').length === 23`));
      assert.deepEqual(await p.js(`() => [...document.querySelectorAll('.aoa-plug div')].map(d => [...d.children].map(e => +e.innerText))`), [[1, 2, 3, 4, 5, 6, 7, 8], [9, 10, 11, 12, 13, 14, 15], [16, 17, 18, 19, 20, 21, 22, 23]]);
      await pin(18); assert.ok((await says()).includes(P['motor-power'])); await p.picture('fit-plug-hu'); assert.ok(await p.js(`() => { const r = document.querySelector('.aoa-pin').getBoundingClientRect(); return r.width >= 44 && r.height >= 48; }`));
      // The board that is named in a question is the one that is shown, whatever was touched before; touched, it stays.
      await p.js(`t => { document.querySelector('.aoa-ask input').value = t; document.querySelector('.aoa-ask button').click(); }`, 'Ampseal csatlakozó kiosztása a 18-as, 2.4-es panel?');
      await until('the board that was named', async () => (await says()).includes(P['can2-high'])); assert.ok(!(await p.text()).includes(P['motor-power']));
      await button(p, T.v2, '.aoa-way'); await until('the other board', async () => (await says()).includes(P['can2-high'])); assert.ok(!(await says()).includes(P['motor-power']));
      // Of a board that is not known nothing is said: no pin, and not where 12 volts go.
      await p.js(`t => { document.querySelector('.aoa-ask input').value = t; document.querySelector('.aoa-ask button').click(); }`, 'Ampseal csatlakozó kiosztása, 5-ös verziójú panel, 18-as láb?');
      await until('another board', async () => (await p.text()).includes(P.unknown)); assert.ok(!(await p.text()).includes(P.sure));
      await button(p, T.v4, '.aoa-way'); await until('the known one again', () => p.js(`() => document.querySelectorAll('.aoa-pin').length === 23`));
      await button(p, T.else, '.aoa-way'); await until('unknown', async () => (await p.text()).includes(P.unknown)); assert.equal(await p.js(`() => document.querySelectorAll('.aoa-pin').length`), 0);
      await p.click('.aoa-body .aoa-back'); await until('menu', () => p.js(`() => !!document.querySelector('.aoa-tile')`));
    });
  },
  // Read from right to left, too: the words turn round, the plug does not.
  async 'fitting: the plug does not turn round, in any language'() {
    await stage({ sound: NOTHING, model: async () => ({ text: '' }) }, async ({ open }) => {
      for (const lang of ['ur', 'ta', 'de']) {
        const p = await open(lang), F = JSON.parse(readFileSync(join(TOP, `knowledge/fit/${lang}.json`), 'utf-8')), all = JSON.parse(readFileSync(join(TOP, `knowledge/lang/${lang}.json`), 'utf-8'));
        const fits = async what => assert.deepEqual(await p.js(`() => [...document.querySelectorAll('#aoa-panel, #aoa-panel *')].filter(e => e.scrollWidth > e.clientWidth + 1 && e.clientWidth && getComputedStyle(e).overflowX !== 'visible').map(e => e.className + ': ' + e.innerText.slice(0, 40))`), [], lang + ' ' + what);
        const ask = id => p.js(`t => [...document.querySelectorAll('.aoa-q')].find(e => e.innerText === t).click()`, all[id].ask[0]);
        await p.click('#st-ask'); await until('topics', () => p.js(`() => document.querySelectorAll('.aoa-q').length > 5`));
        await ask('fit-plug'); await until('the card', async () => (await p.text()).includes(F.plug.which)); await fits('which');
        await button(p, F.talk.v4, '.aoa-way'); await until('the pins', () => p.js(`() => document.querySelectorAll('.aoa-pin').length === 23`)); await fits('plug'); await p.picture('fit-plug-' + lang);
        assert.ok(await p.js(`() => { const x = n => [...document.querySelectorAll('.aoa-pin')].find(e => e.innerText === String(n)).getBoundingClientRect().left; return x(1) < x(2) && x(2) < x(8) && x(9) < x(15) && x(16) < x(23); }`), lang);
        await p.click('.aoa-body .aoa-back'); await until('menu', () => p.js(`() => !!document.querySelector('.aoa-tile')`));
        await ask('fit-plan'); await until('the talk', async () => (await p.text()).includes(F.talk.how)); await fits('talk'); await p.picture('fit-talk-' + lang);
        await button(p, F.talk.joint, '.aoa-way'); await button(p, F.talk.go); await until('the plan', async () => (await p.text()).includes(F.talk.plan)); await fits('plan'); await p.picture('fit-plan-' + lang); await p.js(`() => localStorage.removeItem('aoa-fit')`);
      }
    });
  },
  async 'fitting: what the box says now follows the wheel'() {
    await stage({ sound: NOTHING, model: async () => ({ text: '' }) }, async ({ open }) => {
      const p = await open('hu'), B = JSON.parse(readFileSync(join(TOP, 'knowledge/fit/hu.json'), 'utf-8')).box, title = JSON.parse(readFileSync(join(TOP, 'knowledge/lang/hu.json'), 'utf-8'))['box-data'].ask[0], bare = async () => (await p.text()).replace(/[\u2066\u2069]/g, '');
      await p.click('#st-ask'); await until('topics', () => p.js(`() => document.querySelectorAll('.aoa-q').length > 5`));
      await p.js(`t => [...document.querySelectorAll('.aoa-q')].find(e => e.innerText === t).click()`, title); await until('the values', async () => (await bare()).includes(B.angle.replace('{n}', '◄ 3.4°'))); await p.picture('box-hu');
      await p.js(`() => { m.box.angle = 12.6; m.box.pwm = -51; }`); await until('it follows', async () => (await bare()).includes(B.angle.replace('{n}', '12.6° ►')) && (await bare()).includes(B.pwm.replace('{n}', '20 %')));
      await p.js(`() => { m.steerModule = false; }`); await until('silent', async () => (await p.text()).includes(B.silent)); assert.ok(!(await bare()).includes('12.6'));
    });
  },
  // The numbers of the program's own card, for as long as the answer stands there. The voice says what stands there then, hours and minutes in words.
  async 'how much of the field is done follows the work, and is read as it stands'() {
    await stage({ sound: NOTHING, voices: true, model: async () => ({ text: '' }) }, async ({ open, said }) => {
      for (const [lang, shown, aloud, closed] of [['hu', ['Megművelt: 15.50 ha (78 %)', 'Hátralévő: 4.50 ha (22 %)', 'Hátralévő idő: 1 h 40 min'], ['Megművelt: 15,5 hektár, 78 százalék', '1 óra 40 perc'], 'Nincs nyitott tábla'], ['fr', ['Travaillé: 15.50 ha (78 %)', 'Restant: 4.50 ha (22 %)', 'Temps restant: 1 h 40 min'], ['15,5 hectares', '1 heure 40 minutes'], 'Aucun champ ouvert']]) {
        const p = await open(lang), title = JSON.parse(readFileSync(join(TOP, `knowledge/lang/${lang}.json`), 'utf-8'))['area-done'].ask[0], bare = async () => (await p.text()).replace(/[\u2066\u2069]/g, ''), has = (...all) => until(all.join(', '), async () => { const t = await bare(); return all.every(a => t.includes(a)); });
        const reads_ = async (...all) => { const from = said(lang).length; await p.click('.aoa-say'); await until(all.join(', '), async () => { const t = said(lang).slice(from).join(' '); return all.every(a => t.includes(a)); }); await p.js(`() => document.querySelector('.aoa-say.on')?.click()`); await until('quiet', async () => !await reads(p)); };          // looked and touched in one: it may just have come to its end
        await p.js(PLAYS); await p.click('#st-ask'); await until('topics', () => p.js(`() => document.querySelectorAll('.aoa-q').length > 5`));
        await p.js(`t => [...document.querySelectorAll('.aoa-q')].find(e => e.innerText === t).click()`, title); await has(...shown); await p.picture('area-' + lang); await reads_(...aloud);
        await p.js(`() => { m.field.worked = 200000; m.field.covered = 199000; }`); await has('20.00 ha (100 %)', '0.00 ha (0 %)'); assert.ok(!(await bare()).includes('40 min')); await reads_(': 20 ');
        await p.js(`() => { m.field = false; }`); await has(closed);
      }
    });
  },
  // The driver sees every number that it was worked out with, and can say, touch or type another one.
  async 'a sum: said, typed, another unit, begun again'() {
    await stage({ sound: NOTHING, model: async () => ({ text: '' }) }, async ({ open }) => {
      const p = await open('hu'), S = JSON.parse(readFileSync(join(TOP, 'knowledge/sums/hu.json'), 'utf-8')), L = JSON.parse(readFileSync(join(TOP, 'knowledge/lang/hu.json'), 'utf-8'));
      const out = () => p.js(`() => { const e = document.querySelector('.aoa-out'); return e && !e.hidden ? e.innerText.replace(/[\u2066-\u2069]/g, '') : ''; }`), odd = () => p.js(`() => !document.querySelector('.aoa-odd').hidden`);
      const rows = () => p.js(`() => [...document.querySelectorAll('.aoa-add')].map(r => [r.querySelector('input').value, r.querySelector('button')?.innerText])`);
      const type = words => p.js(`t => { document.querySelector('.aoa-ask input').value = t; document.querySelector('.aoa-ask button').click(); }`, words), put = (n, v) => p.js(`(a) => { const e = document.querySelectorAll('.aoa-add input')[a[0]]; e.value = a[1]; e.dispatchEvent(new Event('input')); }`, [n, v]);
      const ask = async id => { await p.js(`t => [...document.querySelectorAll('.aoa-q')].find(e => e.innerText === t).click()`, L[id].ask[0]); await until('the card', async () => (await p.text()).includes(S.how)); };
      const home = async () => { await p.click('.aoa-body .aoa-back'); await until('menu', () => p.js(`() => !!document.querySelector('.aoa-tile')`)); };
      await p.click('#st-ask'); await until('topics', () => p.js(`() => document.querySelectorAll('.aoa-q').length > 5`));
      await ask('sum-area'); assert.equal(await out(), ''); assert.deepEqual(await rows(), [['', 'm'], ['', 'm']]);
      await type('Háromszáz méter hosszú és kétszáz széles'); await until('reckoned', async () => await out() === 'Ez 6 ha.'); assert.deepEqual(await rows(), [['300', 'm'], ['200', 'm']]); await p.picture('sum-area-hu');
      await put(1, '250,5'); await until('typed', async () => await out() === 'Ez 7,52 ha.');
      await p.js(`() => document.querySelectorAll('.aoa-add button')[0].click()`); await until('300 km can not be', async () => (await rows())[0][1] === 'km' && await odd() && !await out());
      await put(0, '0,3'); await until('kilometres', async () => await out() === 'Ez 7,52 ha.' && !await odd());
      await button(p, S.anew); await until('empty', async () => (await rows()).every(r => r[0] === '') && !await out() && !await odd());
      // A big number as one writes it there; one more goes where none is yet.
      await put(0, '1.200'); await put(1, '300'); await until('twelve hundred', async () => await out() === 'Ez 36 ha.');
      await button(p, S.anew); await until('empty again', async () => (await rows()).every(r => r[0] === ''));
      await type('300 méter'); await until('the first', async () => (await rows())[0][0] === '300'); await type('200 méter'); await until('the second', async () => await out() === 'Ez 6 ha.'); assert.deepEqual(await rows(), [['300', 'm'], ['200', 'm']]);
      // Asked for again: what stands there stays.
      for (const words of ['Mondd még egyszer', L['sum-area'].ask[0]]) { await type(words); await sleep(1500); assert.deepEqual(await rows().catch(() => null), [['300', 'm'], ['200', 'm']], words); assert.equal(await out(), 'Ez 6 ha.', words); }
      // The service is gone for a moment: no result of other numbers stays. And what is typed while a spoken number is worked out is not lost.
      await p.js(`() => { window.real = window.fetch; window.fetch = (u, o) => o?.body?.includes('"sum"') ? Promise.reject(Error('gone')) : real(u, o); }`); await put(1, '100'); await until('no old result', async () => !await out());
      await p.js(`() => { window.fetch = (u, o) => new Promise(r => setTimeout(r, o?.body?.includes('"said"') ? 900 : 0)).then(() => real(u, o)); }`); await put(1, '200'); await until('there again', async () => await out() === 'Ez 6 ha.');
      await type('A hossza 400 méter'); await new Promise(r => setTimeout(r, 400)); await put(1, '250'); await until('both of them', async () => await out() === 'Ez 10 ha.'); await p.js(`() => { window.fetch = real; }`);
      // A number in a question, and one in an order, is none for the card.
      await home(); await ask('sum-seed'); await type('Mire való a 18-as láb azon a nagy csatlakozón?'); await until('a question with a number', async () => !await p.js(`() => !!document.querySelector('.aoa-add')`));
      await home(); await ask('sum-seed'); await type('350 szem, 48 gramm, 95 százalék'); await until('the seed', async () => await out() === 'Ez 177 kg/ha.');
      assert.ok(await p.js(`() => [...document.querySelectorAll('.aoa-add input, .aoa-unit:not(:disabled)')].every(e => e.getBoundingClientRect().height >= 48) && document.querySelector('.aoa-body').scrollWidth <= document.querySelector('.aoa-body').clientWidth`)); await p.picture('sum-seed-hu');
      // Anything else that is said there is a question as ever.
      await type(L['roll-zero'].ask[0]); await until('a question', async () => (await p.text()).includes(L['roll-zero'].ask[0]) && !await p.js(`() => !!document.querySelector('.aoa-add')`));
    });
  },
  // Small talk is answered, but it is no subject of the menu; the time is the page's own.
  async 'small talk: in turn, and what time it is'() {
    await stage({ sound: NOTHING, model: async () => ({ text: '' }) }, async ({ open }) => {
      const p = await open('hu'), L = JSON.parse(readFileSync(join(TOP, 'knowledge/lang/hu.json'), 'utf-8'));
      await p.click('#st-ask'); await until('topics', () => p.js(`() => document.querySelectorAll('.aoa-q').length > 5`));
      const titles = await p.js(`() => [...document.querySelectorAll('.aoa-q')].map(e => e.innerText)`); assert.ok(titles.includes(L['sum-area'].ask[0])); assert.ok(!titles.includes(L['chat-hello'].ask[0]));
      const type = words => p.js(`t => { document.querySelector('.aoa-ask input').value = t; document.querySelector('.aoa-ask button').click(); }`, words), body = () => p.js(`() => document.querySelector('.aoa-body').innerText`);
      const said = new Set(), all = [L['chat-hello'].answer, ...L['chat-hello'].also];
      for (let n = 0; n < 3; n++) { await p.js(`() => { document.querySelector('.aoa-body').innerHTML = ''; }`); await type(L['chat-hello'].ask[1]); let now; await until('hello', async () => { now = await body(); return all.some(t => now.includes(t)); }); said.add(all.find(t => now.includes(t))); }
      assert.deepEqual([...said].sort(), [...all].sort());
      await type(L['chat-time'].ask[0]); await until('the clock', async () => /\d\d?:\d\d/.test(await body())); assert.ok(!(await body()).includes('{clock}')); await p.picture('chat-time-hu');
    });
  },
  // Practising at the kitchen table: the simulator by a word and at a touch, and an answer that fits it. Its tile is there only while it is on.
  async 'the simulator: off, on, off you go and stop'() {
    await stage({ sound: NOTHING, model: async () => ({ text: '' }) }, async ({ open }) => {
      const p = await open('hu'), T = DEEDS.tiles, WHYS = JSON.parse(readFileSync(join(TOP, 'knowledge/why/hu.json'), 'utf-8')), sent = () => p.js('() => sent.splice(0)');
      const type = words => p.js(`t => { document.querySelector('.aoa-ask input').value = t; document.querySelector('.aoa-ask button').click(); }`, words);
      const names = () => p.js(`() => [...document.querySelectorAll('.aoa-tile b')].map(e => e.innerText)`), home = async () => { await p.click('.aoa-body .aoa-back'); await until('menu', async () => (await names()).length); };
      await p.click('#st-ask'); await until('menu', async () => (await names()).includes(T.steer)); assert.ok(!(await names()).includes(T.sim));
      await type('Állj meg!'); await until('an answer', () => p.js(`() => !document.querySelector('.aoa-waits') && !document.querySelector('.aoa-tile')`)); assert.deepEqual(await sent(), [], 'no word stops a real tractor');
      await type('Kapcsold be a szimulátort'); await done(p, 'sim-on'); assert.deepEqual(await sent(), ['sim.toggleEnable']);
      await p.js('() => { m.steer = true; }'); await type('Nem kormányoz a traktor'); await until('why', async () => (await p.text()).includes(WHYS['sim-stands'].slice(0, 60)));
      await type('Indulj el!'); await done(p, 'sim-go'); assert.deepEqual(await sent(), Array(16).fill('sim.speedUp'));
      await type('Nem kormányoz a traktor'); await until('why', async () => (await p.text()).includes(WHYS.simulator.slice(0, 60)));
      await p.click('.aoa-body .aoa-back'); await until('its tile', async () => (await names()).includes(T.sim)); await p.picture('menu-sim-hu');
      assert.equal(await p.js(`t => [...document.querySelectorAll('.aoa-tile')].find(e => e.querySelector('b').innerText === t).querySelector('span').innerText.replace(/[\u2066\u2069]/g, '')`, T.sim), '8 km/h');
      await button(p, T.sim, '.aoa-tile'); await p.picture('sim-hu'); await button(p, T.stop); await done(p, 'sim-stop'); assert.deepEqual(await sent(), ['sim.stop']);
      await home(); await button(p, T.sim, '.aoa-tile'); await button(p, T.out); await done(p, 'sim-off'); assert.deepEqual(await sent(), ['sim.toggleEnable']);
      await until('and that the steering ended with it', async () => (await p.text()).includes(DEEDS.text.stopped));
      await home(); await until('no tile', async () => !(await names()).includes(T.sim));
      // An older AgOpenOS does not tell of the simulator: then she explains where its switch is.
      const old = await open('hu&sim=0'); await old.click('#st-ask'); await until('menu', () => old.js(`() => !!document.querySelector('.aoa-tile')`));
      await old.js(`t => { m.sim = true; document.querySelector('.aoa-ask input').value = t; document.querySelector('.aoa-ask button').click(); }`, 'Kapcsold ki a szimulátort');
      await until('where it is', async () => (await old.text()).includes('„SZIM”')); assert.deepEqual(await old.js('() => sent'), []);
    });
  },
  // While it listens for a "yes", a finger says it, or says no: what the microphone hears after that counts no more.
  async 'a touch ends the listening: no yes after No, and none twice'() {
    await stage({ sound: AGAIN, model: async () => assert.fail('out'), here: hears('Start steering.', 'five centimetres line left please now', 'Yes.'), voices: true }, async ({ open, got }) => {
      const p = await open('en'), sent = () => p.js('() => sent.splice(0)'), asks = () => until('asks', () => p.js(`() => !!document.querySelector('.aoa-shall')`)).then(() => until('listens', () => listens(p)));
      await p.click('#st-ask'); await p.click(MIC); await asks(); await p.click('.aoa-shall .aoa-no'); assert.equal(await listens(p), false);
      await new Promise(r => setTimeout(r, 3500)); assert.deepEqual([await sent(), !!got(1)], [[], false]); assert.ok(await p.js(`() => !!document.querySelector('.aoa-tile')`));
      await p.click(MIC); await asks(); await p.click('.aoa-shall .aoa-main'); await until('shifted', () => p.js(`() => !!document.querySelector('.aoa-did')`));
      await new Promise(r => setTimeout(r, 3500)); assert.deepEqual([await sent(), !!got(2)], [['track.fineNudgeLeft'], false]); assert.ok(await p.js(`() => !!document.querySelector('.aoa-did')`));
    });
  },
  // From afar "ab" is written down as "an", and the recogniser is sure of it. Who says "off" has it on: then "on" changes nothing, and that is how it shows.
  async 'heard "on", and it is on already: it says so, and offers to switch it off'() {
    const scene = (says, go, lang = 'en') => stage({ sound: AGAIN, model: async () => assert.fail('it went out'), here: hears(...says), voices: true }, async ({ open, said, got }) => {
      const p = await open(lang); await p.js(PLAYS); await p.click('#st-ask'); await p.at('.aoa-tile'); await go(p, said, got);
    });
    const asks = p => p.js(`() => document.querySelector('.aoa-shall b')?.innerText ?? null`), told = p => until('told', () => p.js(`() => document.querySelector('.aoa-did b')?.innerText`)), sent = p => p.js('() => sent');
    await Promise.all([
      scene(['Kapcsold be a kormányzást.', 'Igen.'], async (p, said) => {
        const D = DEEDS.deeds; await p.js('() => { m.steer = true; }'); await p.click(MIC);
        await until('asks', async () => await asks(p) === D['steer-off'].ask); assert.ok((await p.text()).includes(D['steer-on'].is)); assert.deepEqual(await sent(p), []);
        await p.picture('already-hu'); await until('listens', () => listens(p)); assert.equal(said().slice(0, 2).join(' '), `${D['steer-on'].is} ${D['steer-off'].ask}`);
        await done(p, 'steer-off'); assert.equal(await p.js('() => m.steer'), false);
      }, 'hu'),
      // No answer, or a no: it stays as it is.
      ...['', 'No.'].map(answer => scene(['Switch the steering on.', answer], async (p, said, got) => {
        await p.js('() => { m.steer = true; }'); await p.click(MIC); await until('asks', () => asks(p)); await until('the answer', () => got(1), 30000); await sleep(1500);
        assert.deepEqual([await sent(p), await p.js('() => m.steer')], [[], true], answer);
      })),
      // One section is off: "on" is to be done.
      scene(['Switch the sections on.', ''], async p => {
        await p.js('() => { op.sectionAuto = true; for (let i = 0; i < 6; i++) sections[i] = i === 2 ? 0 : 5; }'); await p.click(MIC); await told(p); assert.equal(await asks(p), null); assert.equal((await sent(p)).length, 1);
      }),
      // The other way it only says so: a yes that was not meant would start something.
      scene(['Switch the steering off.', ''], async p => { await p.click(MIC); assert.equal(await told(p), EN.deeds['steer-off'].is); await sleep(1500); assert.equal(await asks(p), null); assert.deepEqual(await sent(p), []); }),
      // On, but the module does not steer: then it tells why, as before.
      scene(['Switch the steering on.', ''], async p => { await p.js('() => { m.steer = m.idle = true; }'); await p.click(MIC); await told(p); await sleep(1500); assert.equal(await asks(p), null); }),
      // Typed, nothing was heard wrong.
      scene([''], async p => {
        await p.js(`() => { m.steer = true; document.querySelector('.aoa-ask input').value = 'Switch the steering on'; document.querySelector('.aoa-ask button').click(); }`); assert.equal(await told(p), EN.deeds['steer-on'].is); await sleep(800); assert.equal(await asks(p), null);
      }),
      // "Shall I switch it on?" The driver did it with the button, and says yes: that was no order heard wrong.
      scene(['Start steering.', [2, 'Yes.'], ''], async (p, said, got) => {
        await p.click(MIC); await until('asks', async () => await asks(p) === EN.deeds['steer-on'].ask); await until('the yes', () => got(1), 30000); await p.js('() => { m.steer = true; }');
        assert.equal(await told(p), EN.deeds['steer-on'].is); await sleep(1500); assert.equal(await asks(p), null);
      }),
    ]);
  },
  async '"Stop!" is no "no" when it is asked about switching off'() {
    await stage({ sound: AGAIN, model: async () => assert.fail('out'), here: hears('Start steering.', 'Stop!', 'Start steering.', 'Switch off.'), voices: true }, async ({ open }) => {
      const p = await open('en');
      await p.click('#st-ask');
      for (const word of ['Stop!', 'Switch off.']) {                  // it steers already, so "start" is asked about the other way
        await p.js('() => { m.steer = true; }'); await p.click(MIC); await until('asks', () => p.js(`() => !!document.querySelector('.aoa-shall')`));
        await until(word, () => p.js('() => !m.steer')); await until('told', () => p.js(`() => !!document.querySelector('.aoa-did')`));
        await p.click('.aoa-body .aoa-back'); await p.at('.aoa-tile');
      }
    });
  },
  async 'what was done last counts: a yes or an order that is understood late'() {
    const quiet = { sound: AGAIN, model: async () => assert.fail('it went out') };
    // "Shall I switch the steering off?" A yes was heard and is being looked at, and the finger says something else. Closed without an answer it still counts: that only lets go.
    await Promise.all([['No', true], ['Yes and Undo', true], ['closed', false]].map(([how, on]) => stage({ ...quiet, here: hears('Kapcsol be a kormányzást.', [3, 'Igen.'], ''), voices: true }, async ({ open, got }) => {
      const p = await open('hu'); await p.js(HANDS); await p.js('() => { m.steer = true; }'); await p.click('#st-ask'); await p.at('.aoa-tile'); await sleep(700); await p.click(MIC);
      await until('asks', () => p.js(`() => document.querySelector('.aoa-shall b')?.innerText === ${JSON.stringify(DEEDS.deeds['steer-off'].ask)}`), 30000); await until('the yes', () => got(1), 30000); await sleep(300);
      if (how === 'No') await p.js(`() => touch(...mid('.aoa-shall .aoa-no'))`);
      else if (how === 'closed') await p.js(`() => touch(...mid('.aoa-x'))`);
      else { await p.js(`() => touch(...mid('.aoa-shall .aoa-main'))`); await done(p, 'steer-off'); await sleep(900); await p.js(`() => touch(...mid('.aoa-did .aoa-main'))`); await done(p, 'steer-on'); }
      await sleep(5000); assert.equal(await p.js('() => m.steer'), on, how + ' ' + await p.js('() => JSON.stringify(sent)'));
    })));
    // "Steering off", and until that is understood the driver had it off and on again: with the tile, or with the program's own button and the panel closed. When nothing was switched it goes off, as late as it may be.
    await Promise.all([['tile', 3, true], ['program', 6, true], ['nothing', 6, false]].map(([how, takes, on]) => stage({ ...quiet, sound: QUESTION, here: hears([takes, 'Kapcsold ki a kormányzást.'], '') }, async ({ open, got }) => {
      const p = await open('hu'); await p.js(HANDS); await p.js('() => { m.steer = true; }'); await p.click('#st-ask'); await p.at('.aoa-tile'); await sleep(700); await p.click(MIC); await until('heard', () => got(0), 30000); await sleep(400); await p.click('.aoa-x');
      if (how === 'tile') { await p.click('#st-ask'); await p.at('.aoa-tile'); await sleep(300); await p.js(`() => touch(...mid('.aoa-tile'))`); await sleep(1400); await p.js(`() => touch(...mid('.aoa-tile'))`); }
      if (how === 'program') { await p.js(`() => COMMANDS['autosteer.toggle']()`); await sleep(1500); await p.js(`() => COMMANDS['autosteer.toggle']()`); }
      await sleep(takes * 1000 + 1500); assert.equal(await p.js('() => m.steer'), on, how + ' ' + await p.js('() => JSON.stringify(sent)'));
    })));
  },
  async '"No" takes a quick touch, and nobody can say yes after it'() {
    await stage({ sound: AGAIN, model: async () => assert.fail('it went out'), here: hears('Kapcsol be a kormányzást.', 'Igen.', ''), voices: true }, async ({ open }) => {
      const p = await open('hu'); await p.js(HANDS); await p.click('#st-ask'); await p.at('.aoa-tile'); await sleep(700); await p.click(MIC);
      await p.js(`() => when(() => document.querySelector('.aoa-shall'), () => setTimeout(() => { window.hit = touch(...mid('.aoa-shall .aoa-no')); }, 300))`);
      await until('touched', () => p.js('() => window.hit'), 30000); await sleep(300); assert.ok(await p.js(`() => !document.querySelector('.aoa-shall') && !!document.querySelector('.aoa-tiles')`), 'the menu is there'); await sleep(7000);
      assert.deepEqual(await p.js('() => [m.steer, sent.length]'), [false, 0]);
    });
  },
  async 'called with the panel closed: the finger on its way to the sign does not close it, and what was ordered is done'() {
    // A question: the sign is touched just after the panel has opened by itself.
    for (const [after, what] of [[300, '#st-ask'], [500, '.aoa-mic']]) await stage({ sound: NOTHING, model: async () => assert.fail('it went out'), here: hears([1, 'Agronika, miért nem kormányoz a traktor?'], '') }, async ({ open }) => {
      const p = await open('hu', { 'aoa-name': 'yes', 'aoa-spoken': 'yes' }); await p.js(HANDS); await p.js(FALSELY); await until('open', () => p.js('() => !!window.node?.port.onmessage'), 20000); await sleep(1500);
      await p.js(`([after, what]) => { when(() => !document.querySelector('#aoa-panel').hidden, () => setTimeout(() => { window.hit = touch(...mid(what)); }, after)); falsely(1); }`, [after, what]);
      await until('touched', () => p.js('() => window.hit'), 20000); await sleep(3000);
      assert.deepEqual(await p.js(`() => [document.querySelector('#aoa-panel').hidden, !!document.querySelector('.aoa-body .aoa-a'), document.querySelector('.aoa-mic').classList.contains('on')]`), [false, true, false], what);
      await p.click('#st-ask'); assert.ok(await p.js(`() => document.querySelector('#aoa-panel').hidden`), 'and a moment later it closes');
    });
    // "Steering off" on a small computer: the panel is closed again before it was ready.
    await stage({ sound: NOTHING, model: async () => assert.fail('it went out'), here: hears([1, 'Agronika, kapcsold ki a kormányzást.'], '') }, async ({ open }) => {
      const p = await open('hu', { 'aoa-name': 'yes' }); await p.js(HANDS); await p.js(FALSELY); await p.js('() => { m.steer = true; }'); await until('open', () => p.js('() => !!window.node?.port.onmessage'), 20000); await sleep(1500);
      await p.js(`() => { slow('open', 1500); when(() => !document.querySelector('#aoa-panel').hidden, () => setTimeout(() => { window.hit = touch(...mid('.aoa-x')); }, 900)); falsely(1); }`);
      await until('touched', () => p.js('() => window.hit'), 20000); await sleep(2500);
      assert.deepEqual(await p.js(`() => [document.querySelector('#aoa-panel').hidden, m.steer]`), [true, false]);
    });
    // And when the finger opened it just before that was understood, "Undo" does not lie under the next touch.
    await stage({ sound: NOTHING, model: async () => assert.fail('it went out'), here: hears([1, 'Agronika, kapcsold ki a kormányzást.'], '') }, async ({ open }) => {
      const p = await open('hu', { 'aoa-name': 'yes' }); await p.js(HANDS); await p.js(FALSELY); await p.js('() => { m.steer = true; }'); await until('open', () => p.js('() => !!window.node?.port.onmessage'), 20000); await sleep(1500);
      await p.js(`() => { slow('open', 300); slow('hear', 100, () => touch(...mid('#st-ask'))); when(() => document.querySelector('.aoa-did .aoa-main'), () => setTimeout(() => { window.hit = touch(...mid('.aoa-did .aoa-main')); }, 300)); falsely(1); }`);
      await until('touched', () => p.js('() => window.hit'), 20000); await sleep(1500);
      assert.equal(await p.js('() => m.steer'), false);
    });
  },
  async 'whoever taps to make the steering let go is not kept waiting'() {
    await stage({ sound: NOTHING, model: async () => assert.fail('it went out') }, async ({ open }) => {
      // "Undo" at once; "Yes" to switching it off when one could have read it. Nothing switches it on again.
      for (const [say, steer, button_, most] of [['switch the steering on', false, '.aoa-did .aoa-main', 700], ['start teering', true, '.aoa-shall .aoa-main', 1150]]) {
        const p = await open('en'); await p.js(HANDS); await p.click('#st-ask'); await p.at('.aoa-tile'); await sleep(2000); await p.js(`on => { m.steer = on; }`, steer); await sleep(900);
        const [off, on] = await p.js(`async ([say, button]) => { slow('find', 300); document.querySelector('.aoa-ask input').value = say; document.querySelector('.aoa-ask button').click();
          return when(() => document.querySelector(button), async () => { const t0 = performance.now(), at = mid(button); let off = 0; when(() => !m.steer, () => { off = performance.now() - t0; }); await wait(350); for (let i = 0; i < 7; i++) { touch(...at); await wait(250); } await wait(500); return [off, m.steer]; }); }`, [say, button_]);
        assert.ok(off > 0 && off < most && !on, `${say}: off after ${off} ms, ${on ? 'on again' : 'stays off'}`);
      }
    });
  },
  async 'what a touch brought takes the next touch at once, when the program needs a moment for it, too'() {
    await stage({ sound: NOTHING, model: async () => assert.fail('it went out') }, async ({ open }) => {
      let p = await open('en'); await p.js(HANDS);
      await p.js(`() => { const real = COMMANDS['track.nudgeRight']; COMMANDS['track.nudgeRight'] = () => setTimeout(real, 280); }`); await p.click('#st-ask'); await p.at('.aoa-tile'); await sleep(1000);
      await p.click('.aoa-tile[data-is="line"]'); await sleep(600);
      // "Right", and "once more" four times, each half a second.
      await p.js(`async () => { touch(...mid(document.querySelectorAll('.aoa-sides button')[1])); const t0 = performance.now(); await when(() => document.querySelector('[data-again]')); const at = mid('[data-again]'); for (let i = 1; i < 5; i++) { await wait(t0 + i * 500 - performance.now()); touch(...at); } await wait(1200); }`);
      assert.equal(await p.js('() => sent.length'), 5, await p.js('() => JSON.stringify(sent)'));
      p = await open('en'); await p.js(HANDS); await p.js(`() => { m.steer = true; const real = COMMANDS['youturn.manualLeft']; COMMANDS['youturn.manualLeft'] = () => setTimeout(real, 250); }`); await p.click('#st-ask'); await p.at('.aoa-tile'); await sleep(1000);
      await p.click('.aoa-tile[data-is="turn"]'); await sleep(600);
      await p.js(`async () => { touch(...mid('.aoa-sides button')); await when(() => document.querySelector('.aoa-did')); await wait(250); touch(...mid('.aoa-body .aoa-back')); await wait(600); }`);
      assert.ok(await p.js(`() => !!document.querySelector('.aoa-tiles')`), 'back to the menu: ' + await p.text());
    });
  },
  async '"steering off" typed on the card of a sum is not lost, and nobody is left without an answer'() {
    await stage({ sound: NOTHING, model: async () => assert.fail('it went out') }, async ({ open }) => {
      const ask = JSON.parse(readFileSync(join(TOP, 'knowledge/lang/hu.json'), 'utf-8'))['sum-area'].ask[0], p = await open('hu'); await p.js(HANDS); await p.js('() => { m.steer = true; }'); await p.click('#st-ask'); await p.at('.aoa-tile'); await sleep(2000);
      await p.js(`t => [...document.querySelectorAll('.aoa-q')].find(e => e.textContent === t).click()`, ask); await p.at('.aoa-add'); await sleep(900);
      await p.js(`() => { slow('sum', 500); document.querySelector('.aoa-ask input').value = 'Kapcsold ki a kormányzást'; document.querySelector('.aoa-ask button').click(); when(() => asked.includes('sum'), () => setTimeout(() => touch(...mid('.aoa-x')), 150)); }`);
      await until('off', () => p.js('() => !m.steer'), 6000); assert.ok(await p.js(`() => document.querySelector('#aoa-panel').hidden`));
    });
    // It can not be done, and the panel is closed: it opens and says so.
    await stage({ sound: QUESTION, model: async () => assert.fail('it went out'), here: hears([3, 'Kapcsold ki a kormányzást.'], '') }, async ({ open, got }) => {
      const p = await open('hu'); await p.js(HANDS); await p.js('() => { m.steer = true; }'); await p.click('#st-ask'); await p.at('.aoa-tile'); await sleep(700); await p.click(MIC); await until('heard', () => got(0), 30000); await sleep(300); await p.click('.aoa-x');
      await p.js('() => { m.operator = false; }'); await until('told', () => p.js(`() => !document.querySelector('#aoa-panel').hidden && !!document.querySelector('.aoa-no-go')?.innerText`), 10000);
      assert.match(await p.js(`() => document.querySelector('.aoa-no-go').innerText`), new RegExp(DEEDS.text.control.slice(0, 12)));
    });
    // A microphone that never opens, or gives nothing.
    for (const how of ['never opens', 'no sound']) await stage({ sound: NOTHING, model: async () => assert.fail('it went out'), here: hears('') }, async ({ open }) => {
      const p = await open('hu'); await p.js(`how => { navigator.permissions.query = async () => ({ state: 'granted' }); if (how === 'never opens') navigator.mediaDevices.getUserMedia = () => new Promise(() => {}); else AudioContext.prototype.createMediaStreamSource = () => ({ connect() {} }); }`, how);
      await p.click('#st-ask'); await p.at('.aoa-tile'); await sleep(700); await p.click(MIC); await until('told', async () => (await p.text()).includes(HU.nomic), 12000);
    });
  },
  async 'the tiles stay under the finger while the numbers in them change'() {
    await stage({ sound: NOTHING, model: async () => assert.fail('out') }, async ({ open }) => {
      const p = await open('en');
      await p.js('() => { m.steer = false; m.sim = true; m.simSpeed = 8; }'); await p.click('#st-ask'); await p.at('.aoa-tile');
      await until('the simulator', () => p.js(`() => document.querySelector('.aoa-tiles').innerText.includes('8 km/h')`));
      await p.js(`() => { window.was = [...document.querySelectorAll('.aoa-tile')]; was.at(-1).focus(); m.simSpeed = 9.5; }`);
      await until('the new speed', () => p.js(`() => document.querySelector('.aoa-tiles').innerText.includes('9.5 km/h')`));
      assert.ok(await p.js(`() => was.every((e, i) => e === document.querySelectorAll('.aoa-tile')[i]) && document.activeElement === was.at(-1)`));
      await p.js(`() => { m.simSpeed = 11; }`); await p.down('.aoa-tile');
      await until('another speed', () => p.js(`() => document.querySelector('.aoa-tiles').innerText.includes('11 km/h')`)); await p.up('.aoa-tile');
      await until('it steers', () => p.js('() => m.steer')); await until('the tile says so', () => p.js(`() => was[0].classList.contains('on') && was[0].getAttribute('aria-pressed') === 'true' && !was[0].classList.contains('aoa-waits')`));
    });
  },
  // What goes wrong on the way: the service is gone, or slow, or two things are touched one right after the other.
  async 'nothing is lost: back to a sum, an order that comes late, two tiles, and no service'() {
    await stage({ sound: NOTHING, model: async () => ({ text: '' }) }, async ({ open }) => {
      const p = await open('en'), T = JSON.parse(readFileSync(join(TOP, 'knowledge/deeds/en.json'), 'utf-8')), L = JSON.parse(readFileSync(join(TOP, 'knowledge/lang/en.json'), 'utf-8')), sent = () => p.js('() => sent.splice(0)');
      const type = words => p.js(`t => { document.querySelector('.aoa-ask input').value = t; document.querySelector('.aoa-ask button').click(); }`, words), says = what => until(what, async () => (await p.text()).includes(what));
      const slow = (what, ms) => p.js(`([w, ms]) => { window.real ??= window.fetch; window.fetch = (u, o) => !w || !o?.body?.includes(w) ? real(u, o) : ms < 0 ? Promise.reject(Error('gone')) : new Promise(r => setTimeout(r, ms)).then(() => real(u, o)); }`, [what, ms]);
      const values = () => p.js(`() => [...document.querySelectorAll('.aoa-add input')].map(e => e.value)`), home = async () => { await p.click('.aoa-body .aoa-back'); await p.at('.aoa-tile'); };
      await p.click('#st-ask'); await until('topics', () => p.js(`() => document.querySelectorAll('.aoa-q').length > 5`));
      await p.js(`t => [...document.querySelectorAll('.aoa-q')].find(e => e.innerText === t).click()`, L['sum-area'].ask[0]); await p.at('.aoa-add');
      await p.js(`() => document.querySelectorAll('.aoa-add input').forEach((e, i) => { e.value = ['300', '200'][i]; e.dispatchEvent(new Event('input')); })`); await says('6 ha');
      await slow('"do":"', -1); await type('why does the tractor not steer'); await until('gone', async () => !(await values()).length); await slow();
      await p.click('.aoa-body .aoa-back'); await until('the card again', async () => String(await values()) === '300,200'); await says('6 ha'); await type('400 m long'); await says('8 ha'); await home();
      // Typed, and answered when nobody thinks of it any more.
      await slow('"find"', 8500); await type('switch the steering on'); await until('it is at it', () => p.js(`() => !!document.querySelector('.aoa-body > .aoa-waits')`));
      await until('asks', () => p.js(`() => !!document.querySelector('.aoa-shall')`), 15000); assert.deepEqual(await sent(), []); await slow(); await p.click('.aoa-shall .aoa-no'); await p.at('.aoa-tile');
      // The steering can not come on without a line; the sections are touched before it is told.
      await p.js('() => { m.line = false; }'); await says(T.tiles.none); await button(p, T.tiles.steer, '.aoa-tile'); await new Promise(r => setTimeout(r, 450)); await button(p, T.tiles.sections, '.aoa-tile');
      await says(T.deeds['sections-on'].did); await says(`${T.tiles.steer}: ${T.text.failed}`); assert.deepEqual(await sent(), ['autosteer.toggle', 'section.master']); await home();
      // Refused, and nothing more is to be had: that it was refused stays.
      await slow('"answer"', -1); await type('switch the steering on'); await says(T.text.failed); await new Promise(r => setTimeout(r, 1200)); assert.ok((await p.text()).includes(T.text.failed));
    });
  },
  // Why an order did not go is what the program says, where it says something; and what it switched off beside it is told, too.
  async 'a deed: the program says why not, and what went off with it'() {
    await stage({ sound: NOTHING, model: async () => ({ text: '' }) }, async ({ open }) => {
      const p = await open('hu'), T = DEEDS.text, type = words => p.js(`t => { document.querySelector('.aoa-ask input').value = t; document.querySelector('.aoa-ask button').click(); }`, words);
      const says = (what, t) => until(what, async () => (await p.text()).includes(t)), room = JSON.parse(readFileSync(join(TOP, 'knowledge/lang/hu.json'), 'utf-8'))['no-turn'].ask[0];
      await p.click('#st-ask'); await p.at('.aoa-tile');
      await type('Fordulj balra'); await says('the steering is off', 'Enable autosteer first'); await sleep(600); assert.ok(!(await p.text()).includes(room), 'and nothing about the room for a turn');
      await p.js('() => { m.steer = op.youturn = true; }');
      await type('Következő vonal'); await says('the steering went off', T.stopped); await says('the turns, too', DEEDS.deeds['turns-off'].did);
      await p.js('() => { op.contour = true; }'); await type('Kapcsold be az automata fordulást'); await says('not in contour', T.contour); assert.equal(await p.js('() => op.youturn'), false);
      await p.js('() => { op.contour = false; op.sectionAuto = true; for (let i = 0; i < 6; i++) sections[i] = i === 2 ? 0 : 5; }');
      await type('Kapcsold be a szakaszokat'); await done(p, 'sections-on'); await button(p, T.undo); await says('the third is off again', T.before);
      assert.deepEqual(await p.js('() => sections.map(s => !!s)'), [true, true, false, true, true, true]);
      await button(p, T.undo); await done(p, 'sections-on');
    });
  },
  // The rest of the map at a word: one section, the rows of the turn, nearer and farther, and what there is none of.
  async 'the map at a word: a section by its number, rows, nearer and tilted'() {
    await stage({ sound: NOTHING, model: async () => ({ text: '' }) }, async ({ open }) => {
      const p = await open('hu'), T = DEEDS.text, sent = () => p.js('() => sent.splice(0)'), v = () => p.js('() => ({ ...view })');
      const type = words => p.js(`t => { document.querySelector('.aoa-ask input').value = t; document.querySelector('.aoa-ask button').click(); }`, words), says = what => until(what, async () => (await p.text()).replace(/[\u2068\u2069]/g, '').includes(what));
      const did = (id, n) => says(DEEDS.deeds[id].did.replace('{n}', n));
      await p.click('#st-ask'); await until('menu', () => p.js(`() => !!document.querySelector('.aoa-tile')`));
      await type('Kapcsold be a szakaszokat'); await did('sections-on'); assert.deepEqual(await sent(), ['section.master']);
      await type('Kapcsold ki a harmadik szakaszt!'); await did('section-off', 3); assert.deepEqual(await sent(), ['section.toggle|2', 'section.toggle|2']); await p.picture('section-hu');
      await button(p, T.undo); await did('section-on', 3); assert.deepEqual(await sent(), ['section.toggle|2']);
      // All of them off, when one was switched on by itself and the button for all of them is off.
      await type('Kapcsold ki a szakaszokat'); await did('sections-off'); assert.deepEqual(await sent(), ['section.master']);
      await type('Kapcsold be a második szakaszt'); await did('section-on', 2); await sent(); await type('Kapcsold ki a szakaszokat'); await until('all off', () => p.js('() => sections.every(s => s === 0)')); await did('sections-off'); await sent();
      await type('Kapcsold be a szakaszokat'); await did('sections-on'); await sent();
      await type('Kapcsold ki a kilencedik szakaszt'); await says(T.few.replace('{n}', 6)); assert.deepEqual(await sent(), []);
      await type('Hagyj ki két sort'); await did('skip', 2); assert.equal((await sent()).length, 2); await type('Ne hagyj ki sort'); await did('skip-off'); assert.equal((await sent()).length, 8);
      await type('Kapcsol ki a harmadik szakaszt'); await says(DEEDS.deeds['section-off'].ask.replace('{n}', 3)); await button(p, T.do); await did('section-off', 3); await sent();
      await type('Nagyíts!'); await did('zoom-in'); await button(p, T.more); await until('nearer still', async () => (await v()).scale > 11); await button(p, T.undo); await did('zoom-out');
      await type('Térnézet'); await did('deep'); assert.equal((await v()).tilt, 1.1); await type('Felülnézet'); await did('flat'); assert.equal((await v()).tilt, 0); assert.deepEqual(await sent(), []);
      await type('Mutasd a művelőutakat'); await did('tram-on'); await type('Tedd vissza a vonalat a helyére'); await says(DEEDS.deeds['line-zero'].is);
    });
  },
  // It takes a moment until it is known whether there is a microphone, and longer until it is open. A finger may be on its way to the steering then: nothing may move under it.
  async 'the menu stands still from the first moment'() {
    await stage({ sound: NOTHING, model: async () => ({ text: '' }), here: hears('x') }, async ({ open }) => {
      for (const [lang, kept] of [['hu', {}], ['hu', { 'aoa-spoken': 'yes' }], ['hu', { 'aoa-name': 'yes' }], ['tr', { 'aoa-speech': 'yes' }], ['ta', {}]]) {
        const p = await open(lang, kept);
        await p.js(`() => { const d = navigator.mediaDevices, all = d.enumerateDevices.bind(d), get = d.getUserMedia.bind(d); d.enumerateDevices = async () => { await new Promise(r => setTimeout(r, 400)); return all(); };
          d.getUserMedia = async x => { await new Promise(r => setTimeout(r, 1500)); return get(x); }; }`);
        await p.js(`() => { document.querySelector('#st-ask').click(); }`);
        await until('menu', () => p.js(`() => !!document.querySelector('.aoa-tile')`));
        const how = () => p.js(`() => { window.was ||= [...document.querySelectorAll('.aoa-tile, .aoa-body .aoa-q:not(.aoa-calls):not(.aoa-stop)')]; return [was.every(e => e.isConnected), was.map(e => Math.round(e.getBoundingClientRect().top)).join(), document.querySelector('.aoa-body').clientHeight]; }`);
        const before = await how(), shown = () => p.js(`() => ['.aoa-mic', '.aoa-ask'].some(s => !document.querySelector(s).hidden)`);
        assert.equal(await shown(), false, 'too late to see anything');
        await until('known', shown, 1200);                                      // and not only when the microphone is open
        await sleep(2000);
        const after = await how(), what = `${lang} ${JSON.stringify(kept)}`;
        assert.deepEqual(after.slice(0, 2), before.slice(0, 2), what);
        assert.ok(after[2] >= before[2] - 2, `${what}, covered: ${before[2]} -> ${after[2]}`);
      }
    });
  },
  async 'a deed that does not work: it says so, and why'() {
    await stage({ sound: NOTHING, model: async () => ({ text: '' }) }, async ({ open }) => {
      const p = await open('hu');
      const type = async words => { await p.js(`t => { document.querySelector('.aoa-ask input').value = t; document.querySelector('.aoa-ask button').click(); }`, words); };
      const why = JSON.parse(readFileSync(join(TOP, 'knowledge/why/hu.json'), 'utf-8'));
      await p.js(`() => { m.line = false; }`);
      await p.click('#st-ask'); await p.at(MIC); await p.at('.aoa-tile');
      await type('Kapcsold be a kormányzást');
      await until('refused', () => p.js(`() => !!document.querySelector('.aoa-not')`));
      await until('and why', async () => (await p.text()).includes(why['no-line'].slice(0, 20)));
      assert.ok((await p.text()).startsWith(DEEDS.text.failed));
      await p.picture('refused-hu');
      await p.js(`() => { m.operator = false; }`); await type('Kapcsold be a szakaszokat');
      await until('another screen', async () => (await p.text()).startsWith(DEEDS.text.control));
      await p.js(`() => { m.operator = true; m.app = false; }`); await type('Kapcsold be a szakaszokat');
      await until('no program', async () => (await p.text()).startsWith(DEEDS.text.link));
      assert.deepEqual(await p.js('() => [sent, op.sectionAuto]'), [['autosteer.toggle'], false]);
      // It drops the steering when the line is changed: said, too.
      await p.js(`() => { m.app = m.line = m.steer = true; }`); await type('Következő vonal');
      await until('the next line', async () => (await p.text()).includes('AB 2') && (await p.text()).includes(DEEDS.text.stopped));
    });
  },
  async 'a page that can do nothing answers as before'() {
    await stage({ sound: NOTHING, model: async () => ({ text: '' }) }, async ({ open, url }) => {
      const p = await open('hu&act=0');
      await p.click('#st-ask');
      await until('list', async () => (await p.text()).includes(HU.often));
      assert.equal(await p.js(`() => document.querySelectorAll('.aoa-tiles, .aoa-tile').length`), 0);
      await p.js(`t => { document.querySelector('.aoa-ask input').value = t; document.querySelector('.aoa-ask button').click(); }`, 'Kapcsold be a kormányzást');
      await until('an answer', () => p.js(`() => !document.querySelector('.aoa-hero') && !document.querySelector('.aoa-waits') && document.querySelector('.aoa-body').innerText.length > 20`));
      assert.deepEqual(await p.js(`() => [sent, !!document.querySelector('.aoa-shall, .aoa-did')]`), [[], false]);
    });
  },
  async 'the menu, a question and what was done, in every language'() {
    await stage({ sound: NOTHING, model: async () => ({ text: '' }) }, async ({ open }) => {
      const p = await open('en');
      for (const lang of await p.js('() => Object.keys(LANGS)')) {
        const d = JSON.parse(readFileSync(join(TOP, `knowledge/deeds/${lang}.json`), 'utf-8'));
        const fits = async what => assert.deepEqual(await p.js(`() => [...document.querySelectorAll('#aoa-panel, #aoa-panel *')].filter(e => e.scrollWidth > e.clientWidth + 1 && e.clientWidth && getComputedStyle(e).display !== 'inline' && e.tagName !== 'INPUT').map(e => e.className)`), [], `${lang} ${what}`);
        for (const [width, height] of [[1280, 800], [1024, 600]]) {
          await p.to('Emulation.setDeviceMetricsOverride', { width, height, deviceScaleFactor: 1, mobile: false });
          await p.js(`l => { if (!document.querySelector('#aoa-panel').hidden) document.querySelector('#st-ask').click(); lang = l; draw(); document.querySelector('#st-ask').click(); }`, lang);
          await until('menu ' + lang, async () => (await p.text()).includes(d.tiles.steer) && (await p.text()).includes(d.text['ask-me']));
          await fits('menu');
          if (height === 800) await p.picture('menu-' + lang);
        }
        await p.js(`t => { const i = document.querySelector('.aoa-ask input'); i.value = t; document.querySelector('.aoa-ask button').click(); }`, d.text['try-b']);
        await done(p, 'line-right', '\u20665 cm\u2069', d); await fits('done');
      }
    });
  },
  // The card, what comes of it, and which side is lower, in every language on the narrow and the wide screen: nothing may be cut off, and no English may stand there.
  async 'a tape in every language'() {
    await stage({ sound: NOTHING, model: async () => ({ text: '' }) }, async ({ open }) => {
      const p = await open('en'), cut = () => p.js(`() => [...document.querySelectorAll('#aoa-panel, #aoa-panel *')].filter(e => e.clientWidth && getComputedStyle(e).display !== 'inline' && (e.scrollWidth > e.clientWidth + 1 || e.tagName === 'BUTTON' && e.scrollHeight > e.clientHeight + 1)).map(e => e.className + ': ' + e.innerText)`);
      const touch = say => until(say, () => p.js(`say => { const b = [...document.querySelectorAll('.aoa-body button')].find(b => b.innerText === say); b?.click(); return !!b; }`, say));
      await p.js(`() => { leans = 5; }`);
      for (const lang of await p.js('() => Object.keys(LANGS)')) {
        const T = JSON.parse(readFileSync(join(TOP, `knowledge/panel/${lang}.json`), 'utf-8'));
        await p.js(`l => { ask.close(); lang = l; draw(); }`, lang);
        for (const [width, height] of [[1280, 800], [800, 1280]]) {
          await p.to('Emulation.setDeviceMetricsOverride', { width, height, deviceScaleFactor: 1, mobile: false });
          if (width === 1280) { await p.click('#st-ask'); await until('list ' + lang, () => p.js(`() => !!document.querySelector('.aoa-body h2')`));
            // The answer that the card belongs to is behind its topic.
            await p.js(`async l => { const { topics } = await (await fetch('/api/ask', { method: 'POST', body: JSON.stringify({ do: 'open', lang: l, state: state() }) })).json(); window.gap = topics.flatMap(t => t.all).find(q => q.id === 'pass-gap').ask; }`, lang);
            await p.js(`() => [...document.querySelectorAll('.aoa-body button')].find(b => b.innerText === gap || b.textContent === gap).click()`);
            await touch(T.tape); }
          assert.deepEqual(await cut(), [], lang + ' card');
          if (width === 800) await p.picture('tape-' + lang);
        }
        await p.js(`() => [24, 4].forEach((cm, i) => { const r = document.querySelectorAll('.aoa-joint-row')[i], f = r.querySelector('input'); f.value = cm; f.dispatchEvent(new Event('input')); r.querySelectorAll('.aoa-way')[i].click(); })`);
        await touch(T['tape-count']); await p.at('.aoa-a');
        assert.equal(await p.js(`() => document.querySelectorAll('.aoa-a li').length`), 5, lang);
        assert.deepEqual(await cut(), [], lang + ' answer');
        await p.picture('tape-answer-' + lang);
        await touch(T.lean); await p.at('.aoa-low');
        assert.deepEqual(await cut(), [], lang + ' lean');
      }
    });
  },
  async 'the figure goes to the button that an answer names, points at it, and goes on to the next'() {
    await stage({ sound: NOTHING, model: async () => ({ text: '' }) }, async ({ open }) => {
      const p = await open('en'), pose = () => p.js(`() => document.querySelector('.aoa-pet[data-kind]')?.dataset.pose`), box = s => p.js(`s => { const r = document.querySelector(s).getBoundingClientRect(); return [r.left, r.top, r.right, r.bottom]; }`, s);
      await until('it sleeps beside the button', async () => await pose() === 'sleep');
      assert.equal(await p.js(`() => document.querySelector('.aoa-pet[data-kind]').dataset.kind`), 'bird');
      await p.click('#st-ask');
      await p.js(`() => { window.stand = (name, x, y) => { const b = document.createElement('button'); b.textContent = name; b.className = 'stood'; b.style.cssText = 'position:fixed;width:160px;height:60px;left:' + x + 'px;top:' + y + 'px'; b.onclick = () => { window.pressed = name; }; document.querySelector('#demo').append(b); }; }`);
      await until('the panel has its texts', () => p.js(`() => document.querySelectorAll('.aoa-body .aoa-q').length > 3`));
      await p.js(`q => { document.querySelector('.aoa-ask input').value = q; }`, 'How do I record the field boundary?'); await look(p);
      await p.click('.aoa-a .aoa-main');
      const said = await until('the answer at the top', () => p.js(`() => { const all = [...document.querySelectorAll('#aoa-note:not([hidden]) em')].map(e => e.innerText); return all.length > 1 && all; }`));
      const beside = async name => {
        await until('it points at ' + name, async () => await pose() === 'point' && p.js(`n => { const b = [...document.querySelectorAll('.stood')].find(e => e.innerText === n).getBoundingClientRect(), r = document.querySelector('.aoa-ring').getBoundingClientRect(); return !document.querySelector('.aoa-ring').hidden && r.left < b.left && r.right > b.right && r.top < b.top && r.bottom > b.bottom && r.width < b.width + 20; }`, name));
        const b = await p.js(`n => { const r = [...document.querySelectorAll('.stood')].find(e => e.innerText === n).getBoundingClientRect(); return [r.left, r.top, r.right, r.bottom]; }`, name), it = await box('.aoa-pet[data-kind]');
        assert.ok(it[2] <= b[0] || it[0] >= b[2] || it[3] <= b[1] || it[1] >= b[3], `it stands on ${name}: ${it} ${b}`);
        assert.ok(it[2] - it[0] >= 72, `it is too small to be seen: ${it[2] - it[0]}`); assert.ok(Math.min(Math.abs(it[2] - b[0]), Math.abs(it[0] - b[2])) < 30, `it stands far from ${name}: ${it} ${b}`);
        // Neither it nor the frame takes the touch away.
        await p.js(`() => { window.pressed = null; }`); await p.to('Input.dispatchMouseEvent', { type: 'mousePressed', x: (b[0] + b[2]) / 2, y: (b[1] + b[3]) / 2, button: 'left', buttons: 1, clickCount: 1 }); await p.to('Input.dispatchMouseEvent', { type: 'mouseReleased', x: (b[0] + b[2]) / 2, y: (b[1] + b[3]) / 2, button: 'left', clickCount: 1 });
        await until('the button got the touch', () => p.js(`n => window.pressed === n`, name));
      };
      // A button of the same name on AgOpenOS's own page is another one.
      await p.js(`n => { const b = document.createElement('button'); b.textContent = n; b.id = 'trap'; b.style.cssText = 'position:fixed;width:160px;height:60px;left:620px;top:200px'; document.body.append(b); }`, said[0]); await sleep(1600);
      assert.ok(await p.js(`() => document.querySelector('.aoa-ring').hidden`), 'it points at the button of another page'); await p.js(`() => document.querySelector('#trap').remove()`);
      await p.js(`n => stand(n, 1000, 420)`, said[0]); await beside(said[0]); await p.picture('figure-points');
      const second = said.find(n => n !== said[0]);
      await p.js(`n => stand(n, 300, 600)`, second); await beside(second);
      await p.click('#aoa-note .aoa-x');
      await until('the frame is gone', () => p.js(`() => document.querySelector('.aoa-ring').hidden`));
      await until('it sleeps again', async () => await pose() === 'sleep');
      const [l, t, r, b] = await box('.aoa-pet[data-kind]'), sign = await box('#st-ask'); await p.picture('figure-sleeps');
      assert.ok(r - l >= 48 && b - t >= 48 && Math.abs(l - sign[2]) < 20 && b <= 800, `asleep it is too small, or not beside its button: ${[l, t, r, b]} ${sign}`);
    });
  },
  async 'the driver chooses the figure, or none, in every language'() {
    await stage({ sound: NOTHING, model: async () => ({ text: '' }) }, async ({ open }) => {
      const p = await open('en'), is = () => p.js(`() => { const e = document.querySelector('.aoa-pet:not(.aoa-ring)'); return [localStorage.getItem('aoa-figure'), e.hidden ? null : e.dataset.kind]; }`);
      await until('it is there', async () => (await is())[1] === 'bird');
      for (const lang of await p.js('() => Object.keys(LANGS)')) {
        await p.js(`l => { if (!document.querySelector('#aoa-panel').hidden) document.querySelector('#st-ask').click(); lang = l; draw(); document.querySelector('#st-ask').click(); }`, lang);
        await until('figures ' + lang, () => p.js(`() => document.querySelectorAll('.aoa-figures button').length === 4`));
        const text = JSON.parse(readFileSync(join(TOP, `knowledge/panel/${lang}.json`), 'utf-8'));
        assert.deepEqual(await p.js(`() => [...document.querySelectorAll('.aoa-figures button')].map(b => [b.innerText.trim(), b.scrollWidth <= b.clientWidth + 1, b.getAttribute('aria-pressed')])`),
          ['bird', 'sign', 'ear', 'none'].map(k => [text['figure-' + k], true, String(k === 'bird')]), lang);
      }
      for (const which of ['sign', 'ear', 'none', 'ear']) {
        await p.click(`.aoa-figures [data-figure=${which}]`);
        await until('it is ' + which, async () => { const [kept, seen] = await is(); return kept === which && seen === (which === 'none' ? null : which); });
        assert.equal(await p.js(`() => document.querySelector('.aoa-figures .on').dataset.figure`), which);
      }
      await p.js(`() => document.querySelector('.aoa-figures').scrollIntoView()`); await p.picture('figure-chosen');
      await p.to('Page.reload');
      await until('the same one after the next start', async () => (await is().catch(() => [])).join() === 'ear,ear');
      // The button itself as the figure: asleep it is the button, and nothing stands beside it.
      await p.js(`() => localStorage.setItem('aoa-figure', 'sign')`); await p.to('Page.reload');
      await until('nothing beside the button', async () => (await is().catch(() => [1, 1])).join() === 'sign,' && p.js(`() => document.querySelector('.aoa-pet[data-kind=sign]') !== null`));
    });
  },
  async 'the figure costs nothing while it sleeps, walks only while the tractor stands, and comes back when it drives'() {
    await stage({ sound: NOTHING, model: async () => ({ text: '' }) }, async ({ open }) => {
      const p = await open('en'), pose = () => p.js(`() => document.querySelector('.aoa-pet[data-kind]')?.dataset.pose`);
      await until('it sleeps', async () => await pose() === 'sleep');
      await p.js(`() => { const real = requestAnimationFrame; window.frames_ = 0; window.requestAnimationFrame = f => { frames_++; return real(f); }; window.speed = 2; window.steers = false; window.clock = 0; setInterval(() => ask.drive({ t: clock += 0.2, engaged: steers, line: 0, speed, pwm: 0 }), 200);
        let n = 0; Math.random = () => n++ ? 0.5 : -0.69; }`);               // the first walk begins after a second instead of half a minute
      await sleep(18000);
      assert.equal(await pose(), 'sleep', 'it walked while the tractor drove'); assert.equal(await p.js('() => frames_'), 0, 'it was drawn while it slept');
      await p.js('() => { speed = 0; }');
      await until('it takes a walk', async () => ['walk', 'fly'].includes(await pose()));
      await sleep(1200); await p.js('() => { steers = true; }');
      const left = () => p.js(`() => document.querySelector('.aoa-pet[data-kind]').getBoundingClientRect().left - document.querySelector('#st-ask').getBoundingClientRect().right`);
      await until('it is back and sleeps', async () => await pose() === 'sleep' && await left() < 12, 9000);
      await p.js('() => { frames_ = 0; }'); await sleep(1500); assert.equal(await p.js('() => frames_'), 0);
    });
  },
};

/* The recordings of the trial, spoken into the browser's microphone, and heard by the model that Cloudflare has too. */
async function whisper(lang, name, tablet) {
  const exe = globSync(join(WORK, 'whisper/**/whisper-cli.exe'))[0], bin = globSync(join(WORK, 'model/*.bin'))[0];
  const folder = mkdtempSync(join(tmpdir(), 'aoa-w-'));
  let page, at = 0;
  const model = async (_, input) => {
    const samples = await page.js(`async b => { const c = new OfflineAudioContext(1, 1, 16000), a = await c.decodeAudioData(Uint8Array.from(atob(b), x => x.charCodeAt(0)).buffer); return Array.from(a.getChannelData(0), x => Math.round(x * 1e4) / 1e4); }`, input.audio);
    const file = join(folder, `${at++}.wav`);
    writeFileSync(file, wav(samples));
    await run(exe, ['-m', bin, '-l', input.language, '-nt', '-np', '-oj', file]);
    return { text: JSON.parse(readFileSync(file + '.json', 'utf-8')).transcription.map(t => t.text.trim()).join(' ') };
  };
  try {
    const spoken = readFileSync(join(WORK, 'sound', lang, name + '.wav')), long = (spoken.length - 44) / 32;
    const sound = wav([...Array.from({ length: (spoken.length - 44) / 2 }, (_, i) => spoken.readInt16LE(44 + 2 * i) / 32768), ...still(10)]);
    const here = tablet ? { program: globSync(join(WORK, 'whisper/**/parakeet-cli.exe'))[0], model: globSync(join(WORK, 'tablet/*.bin'))[0] } : {};
    await stage({ sound, model, here }, async ({ far, open, chrome }) => {
      page = await open(lang);
      const p = await open(lang);
      await p.js(`() => localStorage.setItem('aoa-speech', 'yes')`);
      await p.click('#st-ask');
      await p.click(MIC);
      const start = Date.now();
      await until('heard', () => p.js(`() => !!document.querySelector('.aoa-heard')`), 60000);
      assert.equal(far.got.length, tablet ? 0 : 1);
      console.log(`${lang} ${name}: ${(long / 1000).toFixed(1)} s, ${tablet ? 'nothing went out' : far.got[0].body.length + ' bytes'}, answer after ${Date.now() - start} ms\n   ${(await p.text()).split('\n').filter(Boolean).slice(0, 4).join('\n   ')}`);
      await p.picture('spoken-' + lang);
    });
  } finally { rmSync(folder, { recursive: true, force: true }); }
}

// Bits a second, as in ui/ask.js; RATE=... tries another.
const RATE = Number(process.env.RATE || /audioBitsPerSecond: (\d+)/.exec(readFileSync(join(TOP, 'ui/ask.js'), 'utf-8'))[1]);
async function sent(langs) {
  await stage({ sound: NOTHING, model: null }, async ({ open }) => {
    await Promise.all(langs.map(async lang => {
      const p = await open('en'), folder = join(WORK, 'sound', lang);
      for (const name of globSync('*.cab.wav', { cwd: folder })) {
        const samples = await p.js(`async b => {
          const raw = Uint8Array.from(atob(b), x => x.charCodeAt(0)).buffer, up = await new OfflineAudioContext(1, 1, 48000).decodeAudioData(raw), pcm = up.getChannelData(0), out = [], chunks = [];
          const fail = e => { throw e; }, coded = { codec: 'opus', sampleRate: 48000, numberOfChannels: 1 };
          const enc = new AudioEncoder({ output: c => chunks.push(c), error: fail }); enc.configure({ ...coded, bitrate: ${RATE} });
          for (let i = 0; i < pcm.length; i += 4800) { const part = pcm.slice(i, i + 4800); enc.encode(new AudioData({ format: 'f32-planar', sampleRate: 48000, numberOfChannels: 1, numberOfFrames: part.length, timestamp: i / 0.048, data: part })); }
          await enc.flush();
          const dec = new AudioDecoder({ output: d => { const a = new Float32Array(d.numberOfFrames); d.copyTo(a, { planeIndex: 0, format: 'f32-planar' }); out.push(a); d.close(); }, error: fail }); dec.configure(coded);
          chunks.forEach(c => dec.decode(c)); await dec.flush();
          const all = new Float32Array(await new Blob(out).arrayBuffer()), c = new OfflineAudioContext(1, Math.ceil(all.length / 3), 16000), s = c.createBufferSource(), a = c.createBuffer(1, all.length, 48000);
          a.copyToChannel(all, 0); s.buffer = a; s.connect(c.destination); s.start();
          return Array.from((await c.startRendering()).getChannelData(0), x => Math.round(x * 1e4) / 1e4); }`, readFileSync(join(folder, name)).toString('base64'));
        writeFileSync(join(folder, name.replace('.cab.wav', `.sent${process.env.RATE || ''}.wav`)), wav(samples));
      }
      console.log(lang, 'made');
    }));
  });
}

/* Does the helper disturb the steering? The guidance program's own steering code (steer/RIG.md) keeps to the clock, two hundred rounds a second: first alone, then beside the page with nobody
   asking, then while the helper is asked without a pause, with the listener on, and the recogniser writes something down every ten seconds, and at last while an answer is read aloud without
   a pause (the voices in trial/work/voices-aloud, trial/voices.py; AOA_RUNTIME, AOA_ESPEAK and AOA_DATA as in tests/test_voice.py). As on the terminal the steering goes before the
   others when the processor is busy (CPUWeight there), and the recogniser behind them (Nice). Told: how late the rounds began, and how long an answer took.
   On few cores (Windows):  start /affinity 3 /wait node tests/panel.mjs --steering <rig> [seconds] [read: only the reading aloud]   */
async function steering(rig, seconds = 60, only = '') {
  const folder = mkdtempSync(join(tmpdir(), 'aoa-s-')), program = globSync(join(WORK, 'whisper/**/parakeet-cli.exe'))[0], model = globSync(join(WORK, 'tablet/*.bin'))[0];
  writeFileSync(join(folder, 'cases.json'), JSON.stringify([{ name: 'clock', seconds: Number(seconds) }]));
  writeFileSync(join(folder, 'asked.wav'), wav(ASKED));
  const at = (going, much) => { setPriority(going.child.pid, much); return going; }, { PRIORITY_ABOVE_NORMAL: BEFORE, PRIORITY_BELOW_NORMAL: BEHIND } = constants.priority;
  const drives = async name => { await at(run(rig, [join(folder, 'cases.json'), join(folder, name)], { env: { ...process.env, RIG_CLOCK: '1' } }), BEFORE); return JSON.parse(readFileSync(join(folder, name, 'clock.json'), 'utf-8')).keptTime; };
  const say = (name, k) => console.log(`${name}: ${k.steps} rounds, late (ms) half ${k.late[0]}, 99 % ${k.late[1]}, 99.9 % ${k.late[2]}, most ${k.late[3]}; more than 10 ms late ${k.over10}, more than 50 ms ${k.over50}`);
  if (!only) say('alone                       ', await drives('alone'));
  await stage({ sound: wav([...still(3), ...still(20)]), model: async () => assert.fail('it went out'), here: { program, model } }, async ({ open }) => {
    const p = await open('hu', { 'aoa-name': 'yes' }), took = [], heard = [];
    await p.click('#st-ask'); await p.js(`() => drive()`);
    if (only) return reading(async () => say('reading aloud without pause ', await drives('read')), BEHIND);
    say('beside the page, not asked  ', await drives('beside'));
    let on = true;
    const words = ['imbolyog a vonalon', 'miért nem kormányoz a traktor, pedig bekapcsoltam?', 'és ha az sem segít?', 'hogyan töltöm be a régi tábláimat?', 'ki nyeri a bajnokságot?', 'mondd el még egyszer'];
    const asks = (async () => { for (let n = 0; on; n++) {
      took.push(await p.js(`async t => { const b = document.querySelector('.aoa-body'), i = document.querySelector('.aoa-ask input'); b.replaceChildren(); i.value = t; const s = performance.now(); document.querySelector('.aoa-ask button').click();
        while (b.innerText.length < 20) { if (performance.now() - s > 20000) return 20000; await new Promise(r => setTimeout(r, 10)); } return performance.now() - s; }`, words[n % words.length]));
      await sleep(300); } })();
    const hearing = (async () => { while (on) { const s = Date.now(); await at(run(program, ['-np', '-ng', '-t', '2', '-m', model, join(folder, 'asked.wav')]), BEHIND); heard.push(Date.now() - s); await sleep(Math.max(0, 10000 - (Date.now() - s))); } })();
    say('asked without a pause       ', await drives('helped'));
    on = false; await Promise.all([asks, hearing]);
    await reading(async () => say('reading aloud without pause ', await drives('read')), BEHIND);
    const of = (all, share) => Math.round(all.sort((a, b) => a - b)[Math.min(all.length - 1, Math.floor(share * all.length))]);
    console.log(`${took.length} answers: half within ${of(took, 0.5)} ms, 95 % within ${of(took, 0.95)}, all within ${of(took, 1)}; ${heard.length} times written down what was said: half within ${of(heard, 0.5)} ms, all within ${of(heard, 1)}`);
  });
  rmSync(folder, { recursive: true, force: true });
}

/* The voice's own process, as the service starts it. Told: how long it took for the length of what it said. */
async function reading(act, much) {
  const E = process.env, voice = VOICE[E.AOA_SAY || 'hu'];
  const about = { folder: join(WORK, 'voices-aloud', voice.voice), say: voice.say, who: voice.who, letters: voice.letters ?? [], threads: 2, ...(E.AOA_RUNTIME ? { runtime: E.AOA_RUNTIME, espeak: E.AOA_ESPEAK, data: E.AOA_DATA } : {}) };
  const p = spawn(PYTHON, ['-m', 'aoa.voice', JSON.stringify(about)], { cwd: join(TOP, 'service'), stdio: ['pipe', 'pipe', 'inherit'] }); setPriority(p.pid, much);
  const lines = ['A fordulóhoz határ és kiválasztott vonal kell.', 'Utána a térkép jobb szélén kapcsold be ezt: Automata forduló, bekapcsolt kormányzás mellett.'];
  let on = true, got = Buffer.alloc(0), n = 0, took = 0, long = 0, start = 0; const each = [];
  const next = () => { start = Date.now(); if (on) p.stdin.write(lines[n++ % 2] + '\n'); };
  p.stdout.on('data', d => { got = Buffer.concat([got, d]); if (got.length < 4 || got.length < 4 + got.readUInt32LE(0)) return;
    each.push(Date.now() - start); if (n > 1) { took += Date.now() - start; long += (got.readUInt32LE(0) - 44) / 44.1; } got = Buffer.alloc(0); next(); });
  next();
  await act(); on = false; p.kill();
  // Without this the line above tells nothing: a voice that says nothing disturbs nobody.
  console.log(`${each.length} sentences read, each in ${(took / long).toFixed(2)} of the time that it lasts; ms: ${each.join(' ')}`);
  assert.ok(each.length > 5, 'too few sentences: this is not beside a voice that reads aloud');
}

const [, , how, ...rest] = process.argv;
if (['--whisper', '--tablet'].includes(how)) for (const lang of rest) await whisper(...lang.split(':').concat('no-steer.0.cab').slice(0, 2), how === '--tablet');
else if (how === '--sent') await sent(rest);
else if (how === '--steering') await steering(...rest);
else {
  // Each case has a browser of its own. Too many at once, and the computer is so slow that a case misses what it waits for (AT_ONCE=2 for a busy one).
  // 2/3: the second of three shares, for three machines.
  const [, which, of] = /^(\d+)\/(\d+)$/.exec(how || '') || [], todo = Object.entries(CASES).filter(([name], n) => of ? n % of === which - 1 : !how || name.includes(how)), results = [];
  const one = async ([name, act]) => { try { await act(); console.log('ok   ' + name); return true; } catch (e) { console.log(`FAIL ${name}\n${e.stack}`); return false; } };
  await Promise.all(Array.from({ length: Number(process.env.AT_ONCE) || Math.max(3, Math.floor(availableParallelism() / 3)) }, async () => { while (todo.length) results.push(await one(todo.shift())); }));
  if (!results.length || results.includes(false)) process.exitCode = 1;
}
