/* Speaking, the whole way: a real browser with a file as its microphone, the panel, the service, and the Worker's own code.

     node tests/panel.mjs                    what is said is not recognised: the "model" gives back a set text
     node tests/panel.mjs --whisper hu de    recognised by whisper.cpp, with recordings of the trial (trial/run.py first)
     node tests/panel.mjs --tablet hu de     recognised by the program and model for the tablet (docs/TRIAL.md)
     node tests/panel.mjs --sent hu de       only makes, of the trial's recordings in cab noise, what is left of them after the browser's compression;
                                             trial/run.py --sent then measures with them

   Needs Chrome or Chromium (CHROME=...) and Python (PYTHON=...), and AgOpenOS and AgOpenWeb beside this folder. No account, no internet. */
import assert from 'node:assert/strict';
import { execFile, spawn } from 'node:child_process';
import { existsSync, globSync, mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import http from 'node:http';
import { tmpdir } from 'node:os';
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
  const ws = new WebSocket(address), waiting = new Map(); let n = 0;
  await new Promise((yes, no) => { ws.onopen = yes; ws.onerror = no; });
  ws.onmessage = e => { const m = JSON.parse(e.data), w = waiting.get(m.id); if (w) { waiting.delete(m.id); m.error ? w[1](Error(m.error.message)) : w[0](m.result); } };
  const send = (method, params = {}, sessionId) => new Promise((...w) => { waiting.set(++n, w); ws.send(JSON.stringify({ id: n, method, params, sessionId })); });
  return {
    async page(url) {
      const { targetId } = await send('Target.createTarget', { url: 'about:blank' }), { sessionId } = await send('Target.attachToTarget', { targetId, flatten: true });
      const to = (method, params) => send(method, params, sessionId);
      const js = async (code, ...values) => { const r = await to('Runtime.evaluate', { expression: `(${code})(${values.map(v => JSON.stringify(v)).join(',')})`, awaitPromise: true, returnByValue: true });
        if (r.exceptionDetails) throw Error(r.exceptionDetails.exception?.description || r.exceptionDetails.text); return r.result.value; };
      await to('Page.enable');
      await to('Page.navigate', { url });
      await until('page', () => js(`() => document.readyState === 'complete' && location.href !== 'about:blank'`));
      // A page without its panel is told as what it is, with the files that came.
      await until('panel', () => js(`() => !!document.querySelector('#aoa-panel')`), 10000).catch(async e => { throw Error(e.message + ' ' + await js(`() => JSON.stringify({ at: location.href, ready: document.readyState,
        got: performance.getEntriesByType('resource').map(r => [r.name.split('/').pop(), r.responseStatus, r.decodedBodySize]), names: [typeof LANGS, typeof AgOpenAI, typeof ask] })`)); });
      const mouse = async (type, [x, y]) => to('Input.dispatchMouseEvent', { type, x, y, button: 'left', buttons: type === 'mouseReleased' ? 0 : 1, clickCount: 1 });
      const at = selector => until(selector, () => js(`s => { const e = document.querySelector(s); if (!e) return null; e.scrollIntoView({block: 'nearest'}); const r = e.getBoundingClientRect(); return r.width ? [r.x + r.width / 2, r.y + r.height / 2] : null; }`, selector)).catch(async e => { throw Error(e.message + ' ' + await js(`async () => JSON.stringify({ panel: !document.querySelector('#aoa-panel')?.hidden, says: document.querySelector('.aoa-body')?.innerText.slice(0, 90), devices: (await navigator.mediaDevices.enumerateDevices()).map(d => d.kind) })`)); });
      const down = async s => mouse('mousePressed', await at(s)), up = async s => mouse('mouseReleased', await at(s));
      return { js, to, at, down, up, async click(s) { await down(s); await up(s); }, text: () => js(`() => document.querySelector('.aoa-body').innerText`),
        async picture(name) { const { data } = await to('Page.captureScreenshot', {}); mkdirSync(join(WORK, 'pictures'), { recursive: true }); writeFileSync(join(WORK, 'pictures', name + '.png'), Buffer.from(data, 'base64')); } };
    },
    async end() { const gone = new Promise(r => p.on('exit', r)); send('Browser.close').catch(() => {}); await Promise.race([gone, sleep(5000)]); p.kill(); },
  };
}

const HU = JSON.parse(readFileSync(join(TOP, 'knowledge/panel/hu.json'), 'utf-8'));

/* One browser with one recording, one demo, one cloud. */
async function stage({ sound, model, here = {} }, act) {
  const folder = mkdtempSync(join(tmpdir(), 'aoa-')), mic = join(folder, 'mic.wav'), where = join(folder, 'speech.json');
  writeFileSync(mic, sound);
  const far = await serve(model);
  writeFileSync(where, JSON.stringify({ address: `http://127.0.0.1:${far.port}`, ...(typeof here === 'function' ? here(folder) : here) }));
  const demo = spawn(PYTHON, ['-X', 'utf8', join(TOP, 'demo/demo.py'), '0', where], { stdio: ['ignore', 'pipe', 'inherit'] });
  let chrome;
  try {
    const url = await new Promise((yes, no) => { let all = ''; demo.stdout.on('data', d => { all += d; const m = /http:\/\/localhost:(\d+)/.exec(all); if (m) yes(`http://127.0.0.1:${m[1]}/`); }); demo.on('exit', () => no(Error('no demo'))); demo.on('error', no); });
    chrome = await browser(join(folder, 'profile'), mic);
    await act({ far, where, open: lang => chrome.page(url + '?lang=' + lang), chrome });
  } finally {
    await chrome?.end(); demo.kill(); await far.end().catch(() => {});
    rmSync(folder, { recursive: true, force: true, maxRetries: 10, retryDelay: 200 });
  }
}

const TONE = wav(Array.from({ length: 16000 * 20 }, (_, i) => 0.3 * Math.sin(i / 6) * Math.sin(i / 2000)));
const MIC = '.aoa-mic';
// Gives back how long it was held: a busy computer takes longer than it was told.
const hold = async (p, ms) => { const start = Date.now(); await p.down(MIC); await until('listening', () => p.js(`() => document.querySelector('.aoa-mic').classList.contains('on')`)); await sleep(ms); await p.up(MIC); return Date.now() - start; };
// Every stream that the page opens is remembered, so that one can see whether it was closed.
const WATCH = `() => { window.streams = []; const real = navigator.mediaDevices.getUserMedia.bind(navigator.mediaDevices);
  navigator.mediaDevices.getUserMedia = async c => { if (window.late) await new Promise(r => setTimeout(r, window.late)); if (window.forbidden) throw new DOMException('no', 'NotAllowedError'); const s = await real(c); streams.push(s); return s; }; }`;
const closed = p => p.js(`() => streams.every(s => s.getTracks().every(t => t.readyState === 'ended'))`);

const CASES = {
  async 'consent, hold, answer, and no more'() {
    await stage({ sound: TONE, model: async () => ({ text: 'Miért nem kormányoz a traktor?' }) }, async ({ far, open }) => {
      const p = await open('hu');
      await p.js(WATCH);
      await p.click('#st-ask');
      await p.at(MIC);
      assert.equal(await p.js(`() => document.querySelector('.aoa-mic').innerText`), HU.say);
      await p.down(MIC); await p.up(MIC);
      await until('consent', async () => (await p.text()).includes(HU.consent));
      await p.picture('consent-hu');
      assert.equal(await p.js('() => streams.length'), 0);        // not even the microphone before Yes
      await p.click('.aoa-no');
      assert.ok(!(await p.text()).includes(HU.stop));
      await p.click(MIC); await p.click('.aoa-main:not(.aoa-no)');
      await until('hint', async () => (await p.text()).includes(HU.hold));
      const held = await hold(p, 1500);
      await until('answer', async () => (await p.text()).includes('Miért nem kormányoz a traktor?') && p.js(`() => !!document.querySelector('.aoa-a')`));
      await p.picture('answer-hu');
      assert.ok(await closed(p));
      assert.equal(far.got.length, 1);
      const { headers, url, body } = far.got[0];
      assert.equal(url, '/v1/hear');
      assert.ok(body.length > 1500 && body.length < 12000 + (held - 1500) * 6, `${body.length} bytes, held ${held} ms`);
      // What goes out: the sound, the language, a number. Nothing of the machine, its state or its page.
      assert.deepEqual(Object.keys(headers).sort(), ['accept-encoding', 'connection', 'content-length', 'content-type', 'host', 'user-agent', 'x-day', 'x-lang']);
      assert.equal(headers['x-lang'] + headers['user-agent'] + headers['content-type'], 'huAgOpenAIaudio/webm');
      assert.equal(await p.js(`() => document.querySelector('.aoa-ask input').value`), 'Miért nem kormányoz a traktor?');
      await p.click('.aoa-ask button');                           // what was heard can be looked up again by typing
      await until('typed', async () => !(await p.js(`() => !!document.querySelector('.aoa-heard')`)) && p.js(`() => !!document.querySelector('.aoa-a')`));
      await p.click('.aoa-body .aoa-q:last-child');
      await p.click('.aoa-stop');
      await until('gone', async () => !(await p.text()).includes(HU.stop));
      await p.down(MIC); await p.up(MIC);
      await until('asked again', async () => (await p.text()).includes(HU.consent));
      assert.equal(far.got.length, 1);
    });
  },
  async 'a microphone that comes later'() {
    await stage({ sound: TONE, model: async () => ({ text: '' }) }, async ({ open }) => {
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
    let say = 'árvíztűrő';
    await stage({ sound: TONE, model: async () => { if (say instanceof Error) throw say; return { text: say }; } }, async ({ far, where, open }) => {
      const p = await open('hu');
      await p.js(WATCH);
      await p.js(`() => localStorage.setItem('aoa-speech', 'yes')`);
      await p.click('#st-ask');
      const shows = (what, text) => until(what, async () => (await p.text()).includes(text));
      await hold(p, 100);
      await shows('a touch', HU.hold);
      await p.js('() => { window.late = 600; }');
      await p.down(MIC); await sleep(150); await p.up(MIC);       // let go before the microphone is ready
      await shows('too early', HU.hold);
      await sleep(900);
      assert.ok(await closed(p)); assert.ok(!(await p.js(`() => document.querySelector('.aoa-mic').classList.contains('on')`)));
      await p.js('() => { window.late = 0; window.forbidden = true; }');
      await p.down(MIC); await p.up(MIC);
      await shows('forbidden', HU.nomic);
      await p.js('() => { window.forbidden = false; }');
      await p.down(MIC); await sleep(900);                         // the panel goes while one speaks
      await p.js(`() => document.querySelector('#st-ask').click()`);
      await sleep(700);
      assert.ok(await closed(p));
      await p.up('#st-ask');
      assert.equal(far.got.length, 0);
      await p.click('#st-ask'); await p.at(MIC);
      await hold(p, 800);
      await shows('nothing found', HU.none); await shows('what was heard', 'árvíztűrő');
      say = '  ';
      await hold(p, 800); await shows('no words', HU.nothing);
      say = Error('3036: You have used up your daily free allocation');
      await hold(p, 800); await shows('used up', HU['used-up']);
      say = Error('3040: Capacity temporarily exceeded');
      await hold(p, 800); await shows('broken', HU.failed);
      await far.end();
      await hold(p, 800); await shows('no internet', HU.offline);
      await p.picture('offline-hu');
      assert.ok(await p.js(`() => document.querySelectorAll('.aoa-body .aoa-q').length`) >= 4);
      assert.ok(await closed(p));
      writeFileSync(where, '{"address": ""}');                      // no address: no button, everything else as before
      await p.click('#st-ask'); await p.click('#st-ask');
      await until('list', async () => (await p.text()).includes(HU.often)); await sleep(300);
      assert.ok(await p.js(`() => document.querySelector('.aoa-mic').hidden`));
    });
  },
  async 'fifteen seconds at most, and only in languages that are heard well'() {
    await stage({ sound: TONE, model: async () => ({ text: 'RTK' }) }, async ({ far, open }) => {
      const p = await open('de');
      await p.js(`() => localStorage.setItem('aoa-speech', 'yes')`);
      await p.click('#st-ask');
      const on = () => p.js(`() => document.querySelector('.aoa-mic').classList.contains('on')`);
      await p.down(MIC); await until('listening', on);
      const start = Date.now();                                    // from here on: a busy computer opens its microphone slowly
      await until('the end by itself', async () => !await on(), 25000);
      const took = Date.now() - start;
      assert.ok(took > 14000 && took < 18500, `${took} ms`);
      await until('sent', () => far.got.length);
      assert.ok(far.got[0].body.length < 70000, `${far.got[0].body.length} bytes`);
      const q = await open('ta');
      await q.click('#st-ask');
      await until('list', async () => (await q.text()).length > 20); await sleep(300);
      assert.ok(await q.js(`() => document.querySelector('.aoa-mic').hidden`));
    });
  },
  async 'the machine hears by itself'() {
    // A stand-in for the program: keeps what it was given, and says always the same.
    const here = folder => {
      const windows = process.platform === 'win32', script = join(folder, 'hear.py'), program = join(folder, windows ? 'hear.cmd' : 'hear'), python = windows ? PYTHON.replace(/^\/(\w)\//, '$1:/') : PYTHON;
      writeFileSync(script, `import shutil, sys\nshutil.copy(sys.argv[-1], ${JSON.stringify(join(folder, 'got.wav'))})\nprint("Miért nem kormányoz a traktor?")\n`);
      writeFileSync(program, windows ? `@"${python}" -X utf8 "${script}" %*\r\n` : `#!/bin/sh\nexec "${python}" -X utf8 "${script}" "$@"\n`, { mode: 0o755 });
      writeFileSync(join(folder, 'model.bin'), 'x');
      return { program, model: join(folder, 'model.bin') };
    };
    await stage({ sound: TONE, model: async () => assert.fail('it went out'), here }, async ({ far, where, open }) => {
      const p = await open('hu');
      await p.js(WATCH);
      await p.click('#st-ask');
      const held = await hold(p, 2000);                            // at once: nothing leaves, so nothing is asked
      await until('answer', () => p.js(`() => !!document.querySelector('.aoa-a')`));
      assert.ok((await p.text()).startsWith('Miért nem kormányoz a traktor?'));
      assert.equal(far.got.length, 0); assert.ok(await closed(p));
      const got = readFileSync(join(where, '..', 'got.wav')), samples = new Int16Array(got.buffer.slice(got.byteOffset + 44, got.byteOffset + got.length));
      assert.equal(got.toString('latin1', 0, 4) + got.toString('latin1', 8, 16), 'RIFFWAVEfmt ');
      assert.deepEqual([got.readUInt16LE(20), got.readUInt16LE(22), got.readUInt32LE(24), got.readUInt16LE(34), got.readUInt32LE(40), got.readUInt32LE(4)], [1, 1, 16000, 16, got.length - 44, got.length - 8]);
      assert.ok(samples.length > 1.8 * 16000 && samples.length < (held + 1200) * 16, `${samples.length} samples, held ${held} ms`);
      assert.ok(samples.reduce((most, x) => Math.max(most, Math.abs(x)), 0) > 3000);
      await p.click('.aoa-body .aoa-q:last-child');
      await until('list', async () => (await p.text()).includes(HU.often));
      assert.ok(!(await p.text()).includes(HU.stop));
      const q = await open('tr');                                  // a language that only the internet hears: there it is asked
      await q.click('#st-ask');
      await q.down(MIC); await q.up(MIC);
      await until('consent', async () => (await q.text()).includes('Cloudflare'));
    });
  },
  async 'the dot on the "?", and what was found'() {
    await stage({ sound: TONE, model: async () => ({ text: '' }) }, async ({ open }) => {
      const p = await open('hu'), dot = () => p.js(`() => document.querySelector('#st-ask').classList.contains('aoa-news')`), set = code => p.js(`() => { ${code} }`);
      await sleep(3500);
      assert.equal(await dot(), false);
      await set('m.found = m.changed = m.suggests = true');
      await until('dot', dot);
      await p.picture('dot-hu');
      await p.click('#st-ask');
      await until('list', async () => (await p.text()).includes(HU.often));
      assert.equal(await dot(), false);                            // seen
      assert.equal(await p.js(`() => document.querySelector('.aoa-q').innerText`), 'Rendben van a traktor kormányzása?');
      await p.click('.aoa-q');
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
      await q.click('#st-ask'); await q.at('.aoa-q');
      const learnt = JSON.parse(readFileSync(join(TOP, 'knowledge/lang/ur.json'), 'utf-8'))['what-learnt'].ask[0];
      await q.js(`t => [...document.querySelectorAll('.aoa-q')].find(e => e.textContent === t).click()`, learnt);
      await until('changes', () => q.js(`() => document.querySelectorAll('.aoa-a li').length === 2`));
      await q.picture('learnt-ur');
      assert.equal(await q.js(`() => { const b = document.querySelector('.aoa-body'); return b.scrollWidth <= b.clientWidth; }`), true);
    });
  },
  async 'every language, 1280 x 800 and 800 x 1280'() {
    const langs = JSON.parse(readFileSync(join(TOP, 'knowledge/speech.json'), 'utf-8')).far;
    await stage({ sound: TONE, model: async () => ({ text: 'x' }) }, async ({ open }) => {
      for (const lang of langs) {
        const p = await open(lang);
        for (const [width, height] of [[1280, 800], [800, 1280]]) {
          await p.to('Emulation.setDeviceMetricsOverride', { width, height, deviceScaleFactor: 1, mobile: false });
          await p.js(`() => { localStorage.clear(); const b = document.querySelector('#st-ask'); if (b.getAttribute('aria-expanded') === 'true') b.click(); b.click(); }`);
          await p.down(MIC); await p.up(MIC); await p.at('.aoa-no');
          const wide = await p.js(`() => [...document.querySelectorAll('#aoa-panel, #aoa-panel *')].filter(e => e.scrollWidth > e.clientWidth + 1 && e.clientWidth && getComputedStyle(e).display !== 'inline' && e.tagName !== 'INPUT').map(e => e.className)`);
          assert.deepEqual(wide, [], lang);
        }
        await p.picture('consent-' + lang);
      }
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
    const sound = readFileSync(join(WORK, 'sound', lang, name + '.wav')), long = (sound.length - 44) / 32;
    const here = tablet ? { program: globSync(join(WORK, 'whisper/**/parakeet-cli.exe'))[0], model: globSync(join(WORK, 'tablet/*.bin'))[0] } : {};
    await stage({ sound, model, here }, async ({ far, open, chrome }) => {
      page = await open(lang);
      const p = await open(lang);
      await p.js(`() => localStorage.setItem('aoa-speech', 'yes')`);
      await p.click('#st-ask');
      await hold(p, long);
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
  await stage({ sound: TONE, model: null }, async ({ open }) => {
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

const [, , how, ...rest] = process.argv;
if (['--whisper', '--tablet'].includes(how)) for (const lang of rest) await whisper(...lang.split(':').concat('no-steer.0.cab').slice(0, 2), how === '--tablet');
else if (how === '--sent') await sent(rest);
else {
  const results = await Promise.all(Object.entries(CASES).filter(([name]) => !how || name.includes(how)).map(async ([name, act]) => { try { await act(); console.log('ok   ' + name); return true; } catch (e) { console.log(`FAIL ${name}\n${e.stack}`); return false; } }));
  if (!results.length || results.includes(false)) process.exitCode = 1;
}
