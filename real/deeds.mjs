/* The orders in the page of the real program: AgOpenWeb's own code, page and simulator, with a field, two lines and a headland. Nothing reaches the network (real/Program.cs).

     bash real/take.sh && dotnet build real/real.csproj -c Release && node real/deeds.mjs ["part of a case's name"]

   Each case runs in this order and leaves the tractor standing with everything off. */
import assert from 'node:assert/strict';
import { spawn } from 'node:child_process';
import { createServer } from 'node:net';
import { existsSync, mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { createInterface } from 'node:readline';
import { fileURLToPath } from 'node:url';

const TOP = fileURLToPath(new URL('..', import.meta.url)), HOST = join(TOP, 'trial/work/real/host');
const CHROME = process.env.CHROME || ['/usr/bin/google-chrome', '/usr/bin/chromium', 'C:/Program Files/Google/Chrome/Application/chrome.exe'].find(existsSync);
const sleep = ms => new Promise(r => setTimeout(r, ms));
const until = async (what, look, most = 15000) => { const end = Date.now() + most; let got; while (!(got = await look())) { if (Date.now() > end) throw Error('waited in vain: ' + what); await sleep(50); } return got; };

async function program(folder) {
  const free = await new Promise(yes => { const s = createServer().listen(0, '127.0.0.1', () => { const { port } = s.address(); s.close(() => yes(port)); }); });
  const p = spawn('dotnet', [join(HOST, 'real.dll'), folder], { stdio: ['pipe', 'pipe', 'inherit'], env: { ...process.env, REAL_PORT: String(free) } }), lines = createInterface({ input: p.stdout }), waiting = [];
  const first = new Promise((yes, no) => { waiting.push(yes); p.on('exit', c => no(Error('the program ended: ' + c))); });
  lines.on('line', l => waiting.shift()?.(l));
  const say = line => new Promise(yes => { waiting.push(yes); p.stdin.write(line + '\n'); });
  const url = (await first).replace(/^ready /, '');
  return { url, how: async () => JSON.parse(await say('= how')), end: () => { p.stdin.end(); setTimeout(() => p.kill(), 3000).unref(); },
    async do(...all) { for (const line of all) { const a = await say(line); if (a !== 'ok') throw Error(`${line}: ${a}`); } } };
}

async function browser(folder) {
  const p = spawn(CHROME, ['--headless=new', '--no-first-run', '--remote-debugging-port=0', '--user-data-dir=' + folder, '--window-size=1280,800', ...(process.env.CI ? ['--no-sandbox'] : []), 'about:blank'], { stdio: ['ignore', 'ignore', 'pipe'] });
  const address = await new Promise((yes, no) => { let all = ''; p.stderr.on('data', d => { all += d; const m = /DevTools listening on (\S+)/.exec(all); if (m) yes(m[1]); }); p.on('exit', () => no(Error('no browser: ' + all))); });
  const ws = new WebSocket(address), waiting = new Map(); let n = 0;
  await new Promise((yes, no) => { ws.onopen = yes; ws.onerror = no; });
  ws.onmessage = e => { const m = JSON.parse(e.data), w = waiting.get(m.id); if (w) { waiting.delete(m.id); m.error ? w[1](Error(m.error.message)) : w[0](m.result); } };
  const send = (method, params = {}, sessionId) => new Promise((...w) => { waiting.set(++n, w); ws.send(JSON.stringify({ id: n, method, params, sessionId })); });
  return {
    async page(url, apart = false) {                  // apart: as another computer, with nothing kept from this one
      const { targetId } = await send('Target.createTarget', { url: 'about:blank', ...(apart ? await send('Target.createBrowserContext') : {}) }), { sessionId } = await send('Target.attachToTarget', { targetId, flatten: true });
      const run = async expression => { const r = await send('Runtime.evaluate', { expression, awaitPromise: true, returnByValue: true }, sessionId); if (r.exceptionDetails) throw Error(r.exceptionDetails.exception?.description || r.exceptionDetails.text); return r.result.value; };
      await Promise.all([send('Page.enable', {}, sessionId), send('Runtime.enable', {}, sessionId)]);
      // hold(ms): nothing comes or goes for so long, as when the radio is away for a moment.
      await send('Page.addScriptToEvaluateOnNewDocument', { source: `{ let still = 0; const wait = [], W = WebSocket, give = () => { while (wait.length && performance.now() >= still) wait.shift()(); };
        window.hold = ms => { still = performance.now() + ms; setTimeout(give, ms + 1); }; const later = f => { if (wait.length || performance.now() < still) wait.push(f); else f(); };
        window.WebSocket = class extends W { set onmessage(f) { super.onmessage = e => later(() => f(e)); } send(d) { later(() => super.send(d)); } }; }` }, sessionId);
      await send('Page.navigate', { url }, sessionId);
      await until('the page', () => run(`document.readyState === 'complete' && location.href !== 'about:blank'`));
      return { run, js: (code, ...values) => run(`(${code})(${values.map(v => JSON.stringify(v)).join(',')})`),
        async picture(name) { const { data } = await send('Page.captureScreenshot', {}, sessionId); mkdirSync(join(TOP, 'trial/work/pictures'), { recursive: true }); writeFileSync(join(TOP, 'trial/work/pictures', name + '.png'), Buffer.from(data, 'base64')); } };
    },
    async end() { const gone = new Promise(r => p.on('exit', r)); send('Browser.close').catch(() => {}); await Promise.race([gone, sleep(5000)]); p.kill(); },
  };
}

// A made-up field of 200 x 600 m, two lines from south to north, an eight metres wide boom.
const LAT = 41.512, LON = -5.493, R = 6371000 * Math.PI / 180, at = (e, n) => [(LAT + n / R).toFixed(9), (LON + e / (R * Math.cos(LAT * Math.PI / 180))).toFixed(9)];
async function field(prog, folder) {
  const ring = [[0, 0], [200, 0], [200, 600], [0, 600], [0, 0]].map(([e, n]) => at(e, n).reverse().join(',') + ',0').join(' ');
  mkdirSync(join(folder, 'AgOpenWeb/Import'), { recursive: true });
  writeFileSync(join(folder, 'AgOpenWeb/Import/Trial.kml'), `<?xml version="1.0" encoding="UTF-8"?>\n<kml xmlns="http://www.opengis.net/kml/2.2"><Document><name>Trial</name><Placemark><name>Trial</name><Polygon><outerBoundaryIs><LinearRing><coordinates>${ring}</coordinates></LinearRing></outerBoundaryIs></Polygon></Placemark></Document></kml>\n`);
  await prog.do('config.set|display.autoDayNight:0', 'config.set|tool.numSections:8', ...Array.from({ length: 8 }, (_, i) => `config.set|tool.sectionWidth:${i},100`), 'profile.save');
  await prog.do('sim.setCoords|' + at(40, 30).join(','), 'import.scan', 'field.fromKml|Trial.kml\tTrial');
  await until('the field', async () => (await prog.how()).field === 'Trial');
  for (const e of [80, 40]) await prog.do('track.latLonAB|' + [...at(e, 10), ...at(e, 590)].join(','));
  await prog.do('headland.wholeBoundary|16', 'field.startJob|Trial\tSpraying\ttrial\tSpraying');
}

const only = process.argv[2] || '', folder = mkdtempSync(join(tmpdir(), 'aoa-real-'));
let prog, chrome, p, failed = 0, east = 40;
// An order as the panel gives it: what came of it, and what was sent for it.
const act = (id, cm = null) => p.js(`async (id, cm) => { sent.length = 0; const r = await deeds.act(id, { cm }); return { ...r, sent: sent.join(' ') }; }`, id, cm);
const now = () => p.js(`() => ({ ...deeds.now(), xte: 100 * tick.crossTrackError, heading: tick.pose.heading, turning: !!tick.op.executing })`);
const is = async want => { const got = await now(), how = await prog.how(); assert.deepEqual(Object.fromEntries(Object.keys(want).map(k => [k, got[k]])), want); assert.deepEqual([how.steer, how.contour], [got.steer, got.contour], 'the page and the program do not say the same'); };
const done = async (id, cm, more = {}) => { const { sent, ...r } = await act(id, cm); assert.deepEqual(r, { done: true, was: false, ...more }, id + ' ' + JSON.stringify(r)); return sent; };
async function rest() {
  await until('the control', async () => (await now())?.mine);                    // on a busy computer the link may just have been quiet, and the control comes a moment after it
  await prog.do('= speed 0', '= switch 0', '= module 1');
  // Who touches every button that an answer names may leave the simulator off, and with that it moves the steering no more. The program itself is asked: the page knows it up to a second later.
  const { simulator, driving } = await prog.how();
  if (!simulator || !driving) { await prog.do('= sim'); if (!simulator) await sleep(1200); await until('the simulator', async () => (await now())?.sim); }
  for (const id of ['contour-off', 'steer-off', 'sections-off', 'turns-off', 'headland-on', 'day']) await until(id, async () => (await act(id)).done);       // the same here: only what a case itself orders has to go at once.
  if (Math.cos((await now()).heading) < 0) await prog.do('sim.reverseDir');
  await prog.do('sim.steerReset', 'sim.reset', 'sim.setCoords|' + at(40, 60).join(','), 'track.resetNudge');
  await until('on its line again', async () => { const n = await now(); return !n.off && Math.cos(n.heading) > .9; }); await sleep(500);
  // 15 cm beside a pass. Half way between two of them the program takes now this one, now that one.
  let near = 0; east = 40;
  await until('beside its pass', async () => { const { xte } = await now(); if (Math.abs(xte - 15) < 3) return ++near > 2; near = 0; east -= (xte - 15) / 100; await prog.do('sim.setCoords|' + at(east, 60).join(',')); return sleep(600); });
}

// As docs/AGOPENOS.md says it.
async function inject(p) {
  await p.run(readFileSync(join(TOP, 'ui/deeds.js'), 'utf-8'));
  await p.run(`var heard = null, sent = [], deeds = AgronikaDeeds.make({
    send: c => { sent.push(c); transport.send(c); }, tick: () => tick, config: () => config, flags: () => scene?.flags?.length ?? null,
    linked: () => connState === 'connected', mine: () => iHoldControl, said: () => heard,
    bounded: () => !!scene?.boundaries?.length,
    sim: () => statusBar && { on: !!statusBar.simEnabled, speed: statusBar.simSpeedKph || 0, ten: !!statusBar.sim10x },
    view: { get: () => ({ scale: pxPerM, tilt: pitch, steep: MAX_PITCH }), set: v => { pxPerM = v.scale; pitch = v.tilt; } } });
    { const words = hostText; hostText = msg => { const text = words(msg); heard = { text, at: performance.now() }; return text; }; } 0`);
}

const cases = {
  async 'the buttons that the answers name are found on the real screen, one after the other, in two languages'() {
    await p.run(readFileSync(join(TOP, 'ui/spot.js'), 'utf-8'));
    const read = f => JSON.parse(readFileSync(f, 'utf-8')), told = [];
    for (const lang of ['en', 'hu']) {
      const words = read(join(TOP, `trial/work/real/Shared/AgOpenWeb.RemoteServer/wwwroot/i18n/${lang}.json`)), all = read(join(TOP, `knowledge/lang/${lang}.json`));
      await p.js(`l => I18n.setLanguage(l)`, lang); await sleep(300);
      const ways = Object.entries(all.entries || all).map(([id, { answer = '' }]) => [id, [...String(answer).matchAll(/\{(app:([^}]*))\}/g)].map(m => [(words[m[2]] || m[2]).replace(/[…:]+$/, ''), m[1]])]).filter(([id, names]) => names.length && !/^close-field$/.test(id));
      // Each answer from the map on: what is shown is touched, until nothing more of it is to be seen. Not the one that would close the field: the map has no buttons then.
      const all_ = await p.js(`async ways => { const out = [], wait = ms => new Promise(r => setTimeout(r, ms)), shown = e => e.getBoundingClientRect().width > 0 && e.checkVisibility({ visibilityProperty: true }),
          touch = e => { for (const [Kind, type] of [[PointerEvent, 'pointerdown'], [PointerEvent, 'pointerup'], [MouseEvent, 'click']]) e.dispatchEvent(new Kind(type, { bubbles: true, cancelable: true, pointerId: 1, isPrimary: true, button: 0 })); };
        for (const [id, names] of ways) { let at = -1, ms = 0, was = ''; const on = [];
          while (at < names.length - 1 && on.length < 9) { const t = performance.now(), f = AgronikaSpot.find(names); ms = Math.max(ms, performance.now() - t); if (!f || f.n < at || was === (was = [f.n, f.x, f.y].join())) break; if (f.n > at) on.push(names[f.n][1]); at = f.n; if (at === names.length - 1) break; touch(document.elementFromPoint(f.x + f.w / 2, f.y + f.h / 2)); await wait(120); }
          closeDialog();
          for (let i = 0; i < 4; i++) { const open = [...document.querySelectorAll('[id$="-x"],[id$="-back"],[id$="-close"]:not(#fo-close)')].filter(shown); if (!open.length) break; touch(open.at(-1)); await wait(30); }
          const left = [...document.querySelectorAll('#leftnav .active,#leftnav .on,#leftnav .open')]; for (const b of left) touch(b);
          const over = document.elementFromPoint(20, innerHeight / 2); if (!over.closest('#leftnav')) throw Error('after ' + id + ' this stays open: ' + (over.closest('[id]')?.id || over.className));
          out.push([id, names.map(n => n[1]), on, ms]); } return out; }`, ways);
      const first = all_.filter(([, , on]) => on.length).length, later = all_.filter(([, names]) => names.length > 1), on = later.filter(([, , on]) => on.length > 1).length;
      console.log(`     ${lang}: ${first} of ${all_.length} answers begin at a button that is found; ${on} of ${later.length} go on to a second one; ${Math.max(...all_.map(a => a[3])).toFixed(0)} ms at most to look`);
      told.push([first / all_.length, on / later.length]);
      if (process.env.LOST) for (const [id, names, on] of all_) if (on.length < Math.min(2, names.length)) console.log('      ', id, names.join(' > '), '|', on.join(' > '));
    }
    // The rest explain a setting deep in a window, or a button that this field does not show now.
    assert.ok(told.every(([first, next]) => first > 0.6 && next > 0.5) && Math.abs(told[0][0] - told[1][0]) < 0.03, 'too few are found, or not the same in both languages: ' + JSON.stringify(told));
  },
  async 'each order, standing: done, and the program says the same'() {
    assert.equal(await done('steer-on'), 'autosteer.toggle'); await is({ steer: true, idle: false });
    assert.deepEqual(await act('steer-on'), { done: true, was: true, sent: '' });
    await done('steer-off'); await is({ steer: false });
    for (const [on, off, what] of [['sections-on', 'sections-off', 'sections'], ['turns-on', 'turns-off', 'turns'], ['contour-on', 'contour-off', 'contour'], ['headland-off', 'headland-on', 'headland'], ['night', 'day', 'day']]) {
      const first = (await now())[what];
      await done(on); await is({ [what]: !first }); await done(off); await is({ [what]: first });
    }
    const { name } = await now(), other = await act('line-next');
    assert.ok(other.done && other.name && other.name !== name); await is({ name: other.name });
    assert.equal((await act('line-before')).name, name);
    await done('flag'); await done('flag');
  },
  async 'the simulator: off you go, stop, off and on again'() {
    const { sim, simSpeed } = await now(); assert.deepEqual([sim, simSpeed], [true, 0]);
    assert.deepEqual(await act('sim-on'), { done: true, was: true, sent: '' }); assert.deepEqual(await act('sim-stop'), { done: true, was: true, sent: '' });
    await done('sim-go'); assert.equal((await now()).simSpeed, 8); assert.equal((await prog.how()).speed, 8); assert.deepEqual(await act('sim-go'), { done: true, was: true, sent: '' });
    await done('steer-on'); await done('sim-stop'); assert.equal((await prog.how()).speed, 0);
    assert.equal(await done('sim-off', null, { stopped: true }), 'sim.toggleEnable'); assert.equal((await prog.how()).simulator, false);
    for (const id of ['sim-go', 'sim-stop']) assert.equal((await act(id)).done, false, id);
    assert.deepEqual(await act('sim-off'), { done: true, was: true, sent: '' });
    await done('sim-on'); assert.equal((await prog.how()).simulator, true);
  },
  // As docs/AGOPENOS.md takes them from the page, for "How much is left?": the same numbers as on the program's own card, at the same moment.
  async 'what is done and left of the field is in the page, as on its own card'() {
    const both = () => p.js(`() => {
      const { field } = scene && statusBar ? { field: scene.hasField ? { worked: statusBar.workedAreaSqM, total: statusBar.fieldData?.boundaryAreaSqM, covered: statusBar.fieldData?.actualAreaSqM, rate: lastTick?.speed * 3.6 > 2 ? workRateHa(lastTick.speed) : 0 } : false } : {};
      FC.card.style.display = 'block'; renderFieldCard(); const card = Object.fromEntries(['worked', 'remain', 'actRemain', 'time'].map(k => [k, FC[k].textContent])); FC.card.style.display = 'none'; return { field, card }; }`);
    const same = ({ field: f, card }) => {
      const ha = m2 => (m2 / 1e4).toFixed(2) + ' ha', left = Math.max(0, f.total - f.worked), mins = f.rate ? Math.round(left / 1e4 / f.rate * 60) : 0;
      assert.deepEqual(card, { worked: ha(f.worked), remain: `${ha(left)}  (${(left * 100 / f.total).toFixed(1)}%)`, actRemain: ha(Math.max(0, f.total - Math.min(f.covered, f.worked))), time: f.rate ? `${Math.floor(mins / 60)}:${String(mins % 60).padStart(2, '0')}` : '∞' });
    };
    const was = await both(); same(was); assert.ok(Math.abs(was.field.total - 120000) < 1200, was.field.total); assert.equal(was.field.rate, 0);
    await done('sections-on'); await done('sim-go'); await until('it paints', async () => (await both()).field.worked > was.field.worked + 100);
    const is = await both(); same(is); assert.ok(is.field.rate > 0 && is.field.covered > was.field.covered, JSON.stringify(is)); await done('sim-stop'); await done('sections-off');
  },
  // As docs/AGOPENOS.md takes them from the page, for "What does the box say now?".
  async 'the values of the box are in the page'() {
    const box = () => p.js(`() => statusBar && tick ? { angle: statusBar.actualSteerAngle, roll: tick.roll, pwm: tick.chartPwm, load: statusBar.sensorPercent } : null`);
    await done('steer-on'); await done('sim-go'); await sleep(1500); const b = await box();
    for (const [k, most] of [['angle', 90], ['roll', 90], ['pwm', 255], ['load', 100]]) assert.ok(typeof b[k] === 'number' && Math.abs(b[k]) <= most, k + JSON.stringify(b));
    assert.notEqual(b.angle, 0); await done('sim-stop');
  },
  // One section of eight by its number, then the same in zones. The program tells how each of them is.
  async 'one section, and one zone'() {
    const how = () => p.js(`() => tick.sections.map(c => c ? 1 : 0).join('')`);
    const all = async on => { for (let n = 1; n <= 8; n++) await act(on ? 'section-on' : 'section-off', n); };
    await done('sections-on'); await all(true); assert.equal(await how(), '11111111');
    await done('section-off', 3, { cm: 3 }); assert.equal(await how(), '11011111'); assert.deepEqual(await act('section-off', 3), { done: true, was: true, cm: 3, sent: '' });
    await done('section-off', 8, { cm: 8 }); assert.equal(await how(), '11011110'); await done('section-on', 3, { cm: 3 }); assert.equal(await how(), '11111110'); await sleep(500); assert.equal(await how(), '11111110');
    const none = await act('section-off', 9); assert.deepEqual([none.done, none.few, none.sent], [false, 8, '']);
    await all(true); await done('sections-off'); assert.equal((await prog.how()).master, false);
  },
  async 'the rows that are skipped, the nearest line, tram lines, and the line back to its place'() {
    const t = () => p.js(`() => ({ rows: tick.tools.skipRows || 0, mode: tick.tools.skipMode || 0, pick: !!tick.tools.autoTrack, tram: tick.tools.tramMode || 0 })`), from = await t();
    await act('skip-off'); await done('skip', 3, { cm: 3 }); assert.equal((await t()).rows, 3); assert.equal((await act('skip', 3)).was, true); await done('skip', 1, { cm: 1 }); assert.equal((await t()).rows, 1);
    for (const mode of [1, 2]) { for (let i = 0; i < mode; i++) await prog.do('youturn.skipToggle'); await until('the mode', async () => (await t()).mode === mode); await done('skip-off'); assert.deepEqual([(await t()).rows, (await t()).mode], [0, 0]); await done('skip', 2, { cm: 2 }); }
    await done('skip-off');
    await act('pick-off'); await done('pick-on'); assert.equal((await t()).pick, true); assert.equal((await act('pick-on')).was, true); await done('pick-off'); assert.equal((await t()).pick, false);
    await act('tram-off'); await done('tram-on'); assert.ok((await t()).tram > 0); await done('tram-off'); assert.equal((await t()).tram, 0);
    await done('line-right', 25, { cm: 25 }); assert.equal(await done('line-zero'), 'track.resetNudge'); await is({ off: 0 }); assert.equal((await act('line-zero')).was, true);
    if (from.pick) await act('pick-on');
  },
  async 'the map: nearer, farther, from above and tilted'() {
    const v = () => p.js(`() => [pxPerM, pitch, MAX_PITCH]`), [scale] = await v();
    assert.equal(await done('zoom-in'), ''); assert.ok(Math.abs((await v())[0] / scale - 1.7) < 0.01); await done('zoom-out'); assert.ok(Math.abs((await v())[0] / scale - 1) < 0.01);
    await act('flat'); assert.equal((await v())[1], 0); await done('deep'); const [, tilt, steep] = await v(); assert.equal(tilt, steep); await done('flat'); assert.equal((await v())[1], 0);
    for (let i = 0; i < 20; i++) await act('zoom-in'); assert.equal((await v())[0], 200); assert.equal((await act('zoom-in')).was, true); for (let i = 0; i < 7; i++) await act('zoom-out');
  },
  async 'the sections, switched on by hand'() {
    await prog.do('section.manual'); await until('by hand', async () => (await now()).sections);
    await done('sections-off'); assert.equal((await prog.how()).manual, false);
    await done('sections-on'); await prog.do('section.manual'); await sleep(300); await done('sections-off');
    const { master, manual } = await prog.how(); assert.deepEqual([master, manual], [false, false]);
  },
  async 'the line, to the right as the driver sees it, both ways along the field'() {
    for (const turned of [false, true]) {
      if (turned) { await prog.do('sim.reverseDir'); await sleep(800); }
      const from = (await now()).xte;
      await done('line-right', 5, { cm: 5 }); let n = await now();
      assert.ok(Math.abs(n.xte - from + 5) < 0.5 && n.off === 5, JSON.stringify(n));         // the line lies further right, so the tractor less far right of it
      assert.equal((await done('line-left', 45, { cm: 45 })).split(' ').length, 3); n = await now();
      assert.ok(Math.abs(n.xte - from - 40) < 0.5 && n.off === -40, JSON.stringify(n));
      await done('line-right', 40, { cm: 40 });
      await done('line-right', 200, { cm: 200 }); await done('line-left', 200, { cm: 200 });
      await done('line-right', 2, { cm: 5 }); await done('line-left', null, { cm: 20 });
      await prog.do('sim.setCoords|' + at(east + 0.3, 60).join(',')); await sleep(600);
      await done('line-here'); assert.ok(Math.abs((await now()).xte) < 0.5);
      assert.deepEqual(await act('line-here'), { done: true, was: true, sent: '' });
      await prog.do('track.resetNudge'); await sleep(300);
    }
  },
  // The program shifts to the driver's right. After the turn at the end of the field that is the other side of the line.
  async 'undo a shift, before and after the tractor turned round'() {
    for (const turned of [false, true]) {
      await done('line-right', 10, { cm: 10 });
      if (turned) await prog.do('sim.reverseDir');
      await sleep(400);
      const r = await act('line-back');
      assert.deepEqual([r.done, r.id, r.cm, (await now()).off + 0], [true, turned ? 'line-right' : 'line-left', 10, 0], JSON.stringify(r));
      const again = await act('line-back');                                                  // and the undoing can be undone
      assert.deepEqual([again.done, again.cm, Math.abs((await now()).off)], [true, 10, 10]);
      await prog.do('track.resetNudge'); await sleep(300);
      if (turned) await prog.do('sim.reverseDir');
    }
    await done('line-right', 10, { cm: 10 }); await act('line-next');
    const r = await act('line-back'); assert.deepEqual([r.done, r.sent], [false, ''], 'it shifted another line');
    await act('line-before');
  },
  async 'a line that is not followed is not shifted: contour, and no line at all'() {
    await done('contour-on');
    for (const [id, cm] of [['line-right', 5], ['line-left', null], ['line-here'], ['line-next'], ['line-before'], ['turns-on'], ['turn-left'], ['pick-on']]) { const r = await act(id, cm); assert.deepEqual([r.done, r.sent, r.contour], [false, '', true], id + JSON.stringify(r)); }
    await is({ off: 0, contour: true }); await done('contour-off');
  },
  // A line along two sides of the field round its corner, and circles round a pivot: neither has one heading.
  async 'a curved line and a pivot: shifted, undone, and undone after turning round'() {
    const lines = [['track.boundaryCurveSeg|60,-30,160,270,160,-30', 190, 200], ['track.latLonPivot|' + at(100, 300).join(','), 160, 300]];
    for (const [make, e, n] of lines) {
      const before = (await now()).name;
      await prog.do(make); await until('the new line', async () => (await now()).name !== before);
      await prog.do('sim.setCoords|' + at(e, n).join(',')); await sleep(800);
      let last = NaN; await until('it stands there', async () => { const { xte } = await now(), same = Math.abs(xte - last) < .1; last = xte; return same || sleep(400).then(() => false); });
      const own = (await now()).name;
      for (const turned of [false, true]) {
        const from = (await now()).xte;
        await done('line-right', 10, { cm: 10 });
        let x = await now(); assert.ok(Math.abs(x.xte - from + 10) < 0.7, `${own}: ${from} ${x.xte}`);
        if (turned) { await prog.do('sim.reverseDir'); await sleep(600); }
        const r = await act('line-back'); x = await now();
        assert.deepEqual([r.done, Math.abs(x.off)], [true, 0], own + JSON.stringify(r));
        assert.ok(Math.abs(Math.abs(x.xte) - Math.abs(from)) < 0.7, `${own}, undone: ${from} ${x.xte}`);
      }
      await prog.do('sim.reverseDir', '= speed 6'); await done('steer-on'); await sleep(500); await done('line-left', 5, { cm: 5 }); await done('steer-off'); await prog.do('= speed 0');
    }
    for (let i = 0; i < 4 && !(await now()).name.startsWith('AB'); i++) assert.ok((await act('line-next')).done);
    assert.ok((await now()).name.startsWith('AB'));
  },
  async 'while it steers: another line, contour and the switch at the wheel'() {
    await prog.do('= speed 8'); await done('steer-on'); await sleep(500);
    await done('line-right', 5, { cm: 5 }); await done('sections-on'); await is({ steer: true, sections: true });
    const r = await act('line-next'); assert.deepEqual([r.done, r.stopped], [true, true]); await is({ steer: false }); await act('line-before');
    for (const ms of [0, 30, 60, 90]) {
      await act('steer-on'); await sleep(300 + ms); const c = await act('contour-on');
      await sleep(500); assert.equal((await now()).steer, !c.stopped, 'the steering went off, and it was not told'); await done('contour-off'); await act('steer-off');
    }
    await prog.do('= switch 1'); await sleep(300);
    await done('steer-on', null, { idle: true }); await is({ steer: true, idle: true });
    await prog.do('= switch 0'); await until('it steers', async () => !(await now()).idle); await done('steer-off');
  },
  async 'a turn: refused without the steering, done with it, and "off" goes past it'() {
    const no = await act('turn-left'); assert.deepEqual([no.done, no.why, !!no.said], [false, 'failed', true], JSON.stringify(no));
    await prog.do('= speed 8'); await done('steer-on'); await sleep(800);
    await done('turn-right'); await is({ turning: true });
    for (const id of ['turn-left', 'line-left', 'line-here']) { const r = await act(id); assert.deepEqual([r.done, r.turning, r.sent], [false, true, ''], id + JSON.stringify(r)); }
    await done('steer-off'); await sleep(500); await is({ steer: false, turning: false });
    await done('steer-on'); await sleep(500);
    const both = await p.js(`() => Promise.all([deeds.act('turn-left'), new Promise(r => setTimeout(r, 30)).then(() => deeds.act('steer-off'))])`);
    assert.equal(both[1].done, true); await sleep(1500); await is({ steer: false, turning: false });
  },
  // The program ends the automatic turns with the line, and a section that was off is off again after the undoing.
  async 'another line ends the turns, and the sections go back to what they were'() {
    await prog.do('= speed 0'); await done('turns-on'); const r = await act('line-next'); assert.deepEqual([r.done, r.ended], [true, ['turns-off']], JSON.stringify(r)); await is({ turns: false }); await act('line-before');
    assert.equal((await act('turns-on')).bare, undefined, 'the field has a boundary'); await done('turns-off');
    const all = () => p.js(`() => Array.from(tick.sections, s => +!!s).join('')`);
    await act('sections-on'); await done('section-off', 3, { cm: 3 }); const was = await all(); assert.ok(was.startsWith('110'), was);
    for (const id of ['sections-on', 'sections-off']) { await done(id); const b = await act('sections-back'); assert.deepEqual([b.done, b.before, await all()], [true, true, was], id + JSON.stringify(b)); }
    await act('sections-off');
  },
  // The whole way: a shift, the program's own turn at the end of the field, and the shift undone on the way back.
  async 'a shift undone after the turn that the program made itself'() {
    await prog.do('sim.setCoords|' + at(east, 520).join(','), '= speed 14'); await sleep(500); await done('line-here');
    await done('steer-on'); await done('turns-on'); await done('line-right', 10, { cm: 10 }); const { off } = await now();
    await until('it turns by itself', async () => (await now()).turning, 40000);
    await is({ steer: true, turns: true });
    await until('and is on its way back', async () => { const n = await now(); return !n.turning && Math.cos(n.heading) < -.9; }, 40000); await sleep(500);
    const n = await now(); assert.ok(n.steer && Math.abs(n.off + off) < 0.6, JSON.stringify([off, n]));
    const r = await act('line-back'), then = await now();
    assert.deepEqual([r.done, r.id, r.cm], [true, 'line-right', 10], JSON.stringify(r)); assert.ok(Math.abs(Math.abs(then.off) - Math.abs(off - 10)) < 0.6, JSON.stringify([off, then]));
    await is({ steer: true }); await done('steer-off');
  },
  async 'a screen without the control: nothing is sent'() {
    const q = await chrome.page(prog.url, true); await until('it looks on', () => q.run(`connState === 'connected' && !iHoldControl && !!tick && !!config`)); await inject(q);
    for (const id of ['steer-on', 'steer-off', 'sections-on', 'line-right', 'line-back', 'flag', 'turn-left']) assert.deepEqual(await q.js(`async id => [await deeds.act(id, { cm: null }), sent.length]`, id), [{ done: false, why: 'control' }, 0], id);
    await done('steer-on'); await until('it sees it, too', () => q.run('deeds.now().steer')); await done('steer-off');
    await q.run('location.href = "about:blank"');
  },
  // 0.8 s without a word, and the page calls its link quiet; after 1.5 s the program itself lets go of the steering.
  async 'the link is quiet for a moment: the order waits, and "off" never becomes "on"'() {
    for (const ms of [1300, 1800, 2300]) {
      const still = async () => { await p.js('ms => hold(ms)', ms); await until('quiet', () => p.run(`connState === 'quiet'`), ms); };
      await until('the control', async () => (await now()).mine); await done('sections-on');
      await still();
      const r = await act('sections-off'); assert.ok(r.done || r.why === 'control' || r.why === 'link' && ms > 2000, JSON.stringify([ms, r])); await sleep(300);
      await until('its own answer', async () => (await now()).mine); await is({ sections: !r.done && (await prog.how()).master });
      await act('sections-off'); await prog.do('= speed 8'); await done('steer-on');
      await still(); const o = await act('steer-off'); await sleep(900); await until('it hears again', () => p.run(`connState === 'connected'`));
      assert.equal((await prog.how()).steer && o.done, false, JSON.stringify([ms, o])); await until('the control', async () => (await now()).mine); await act('steer-off'); await is({ steer: false }); await prog.do('= speed 0');
    }
  },
  async 'on and off at once, again and again: it always ends off'() {
    await prog.do('= speed 8');
    for (const late of [0, 5, 20, 40, 60, 90, 130, 200]) {
      const r = await p.js(`ms => { sent.length = 0; return Promise.all([deeds.act('steer-on'), new Promise(r => setTimeout(r, ms)).then(() => deeds.act('steer-off'))]).then(r => [...r.map(x => x.done), sent.length]); }`, late);
      await sleep(400); assert.deepEqual(r, [true, true, 2], late + ' ms'); await is({ steer: false });
      await done('steer-on');
      const two = await p.js(`ms => { sent.length = 0; return Promise.all([deeds.act('steer-off'), new Promise(r => setTimeout(r, ms)).then(() => deeds.act('steer-off'))]).then(r => r.map(x => x.done)); }`, late);
      await sleep(400); assert.deepEqual(two, [true, true], late + ' ms'); await is({ steer: false });
      await done('steer-on');
      await p.js(`ms => Promise.all([deeds.act('line-next'), new Promise(r => setTimeout(r, ms)).then(() => deeds.act('steer-off'))])`, late);
      await sleep(400); await is({ steer: false });
    }
  },
  /* Whatever is asked for in whatever order, at any speed: what is told is so, half a second later, too. SEED and STEPS say which orders and how many. */
  async 'orders at random: what is told is what is'() {
    let seed = +(process.env.SEED || 1); const chance = () => { seed = (seed * 48271) % 2147483647; return seed / 2147483647; }, one = list => list[Math.floor(chance() * list.length)];
    const ids = ['steer-on', 'steer-on', 'steer-on', 'steer-off', 'sections-on', 'sections-off', 'turns-on', 'turns-off', 'contour-on', 'contour-off', 'headland-on', 'headland-off', 'turn-left', 'turn-right', 'line-left', 'line-right', 'line-here', 'line-next', 'line-before', 'line-back', 'flag', 'night', 'day'];
    const wrong = [], trail = [];
    for (let i = 0; i < +(process.env.STEPS || 60); i++) {
      const what = chance();
      if (what < 0.08) { const line = one(['= speed 0', '= speed 5', '= speed 12', '= switch 1', '= switch 0', 'section.manual']); await prog.do(line); trail.push(line); continue; }
      if (what < 0.11) { const n = await now(); if (n.steer) continue; await prog.do('sim.reverseDir'); trail.push('turned round'); await sleep(500); continue; }
      if (what < 0.2) {                         // two at once, the second is "off"
        const first = one(ids), late = Math.floor(200 * chance()), was = await now(), r = await p.js(`(id, ms) => Promise.all([deeds.act(id), new Promise(r => setTimeout(r, ms)).then(() => deeds.act('steer-off'))])`, first, late);
        await sleep(600); const then = await now(); trail.push(`${first} and ${late} ms later steer-off -> ${JSON.stringify(r)} | ${was.steer ? 'S' : '-'}${then.steer ? 'S' : '-'}`);
        if (then.steer || !r[1].done) wrong.push('it still steers\n' + trail.slice(-4).map(l => '      ' + l).join('\n'));
        continue;
      }
      const id = one(ids), cm = /^line-(left|right)$/.test(id) ? one([null, 5, 10, 25]) : null, was = await now(), r = await act(id, cm), at = await now(); await sleep(400); const then = await now(), how = await prog.how();
      trail.push(`${id}${cm ? ' ' + cm : ''} -> ${JSON.stringify(r)} | ${was.steer ? 'S' : '-'}${at.steer ? 'S' : '-'}${then.steer ? 'S' : '-'} ${was.name} ${was.off} -> ${then.name} ${then.off}${then.turning ? ' turning' : ''}`);
      const [thing, way] = id.split(/-(?=[a-z]+$)/), told = [];
      if (r.done && /^(on|off)$/.test(way) && then[thing] !== (way === 'on')) told.push(`${thing} is not ${way}`);
      if (r.done && /night|day/.test(id) && then.day !== (id === 'day')) told.push('the other light');
      if (id !== 'steer-off' && was.steer && !then.steer && !r.stopped) told.push('the steering went off, not told');
      if (r.stopped && then.steer) told.push('told that the steering went off, and it steers');
      if (!r.done && r.sent && !r.said && !/^turn-/.test(id)) told.push('told that it did not work, and not why');
      if (!r.done && !r.sent && !r.contour && !/^turn-|^line-back/.test(id)) told.push('not even tried');
      if (r.done && r.name && then.name !== r.name) told.push('another line than told');
      if (r.done && r.cm && Math.abs(Math.abs(then.off) - Math.abs(was.off)) > r.cm + 0.6) told.push('shifted by something else');
      if (then.steer !== how.steer) told.push('the page and the program do not agree');
      if (told.length) wrong.push(told.join(', ') + '\n' + trail.slice(-4).map(l => '      ' + l).join('\n') + '\n      the program: ' + JSON.stringify(how.told));
    }
    await prog.do('= switch 0');
    assert.equal(wrong.length, 0, wrong.length + ' wrong\n' + wrong.join('\n'));
  },
};

// All of them: four programs side by side, each with its share. The long cases stand last, so that no share has two of them.
const [share, shares] = (process.env.SHARE || '').split('/').map(Number);
if (!only && !shares && !process.env.LOOK) {
  const ends = await Promise.all([0, 1, 2, 3].map(i => new Promise(yes => { let text = ''; const p = spawn(process.execPath, [fileURLToPath(import.meta.url)], { env: { ...process.env, SHARE: i + '/4' }, stdio: ['ignore', 'pipe', 'pipe'] });
    for (const s of [p.stdout, p.stderr]) s.on('data', d => { text += d; }); p.on('close', code => { process.stdout.write(text); yes(code); }); })));
  rmSync(folder, { recursive: true, force: true });
  process.exit(ends.some(Boolean) ? 1 : 0);
}

try {
  prog = await program(join(folder, 'data'));
  if (!process.env.BARE) await field(prog, join(folder, 'data'));
  chrome = await browser(join(folder, 'profile'));
  p = await chrome.page(prog.url);
  await until('the control', () => p.run(`connState === 'connected' && iHoldControl && !!tick && !!config`), 60000);
  await inject(p);
  if (process.env.LOOK) {
    // name:cm, name+name at once, "= speed 8", "!command of the page", "~ms to wait"
    const brief = `(() => { const n = deeds.now(); return [n.steer ? 'STEER' + (n.idle ? ' idle' : '') : '-', n.sections && 'sections', n.turns && 'turns', n.contour && 'contour', n.headland && 'headland', op.executing && 'TURNING'].filter(Boolean).join(' ') + ' off ' + n.off + ' xte ' + (100 * tick.crossTrackError).toFixed(1) + ' head ' + tick.pose.heading.toFixed(2) + ' ' + n.name; })()`.replace('op.executing', 'tick.op.executing');
    for (const id of process.env.LOOK.split(',')) {
      if (id[0] === '=') { await prog.do(id); await sleep(1200); continue; }
      if (id[0] === '~') { await sleep(+id.slice(1)); console.log(id, await p.run(brief)); continue; }
      if (id[0] === '!') { await prog.do(id.slice(1)); await sleep(500); console.log(id, await p.run(brief)); continue; }
      const t = Date.now(), all = id.split('+').map(x => x.split(':'));
      console.log(id, await p.js(`async all => JSON.stringify([await Promise.all(all.map(([id, cm, late]) => new Promise(r => setTimeout(r, +late || 0)).then(() => deeds.act(id, { cm: +cm || null })))), sent.splice(0).join(' ')])`, all), Date.now() - t, 'ms |', await p.run(brief), '|', JSON.stringify((({ steer, idle, told }) => [steer, idle, told])(await prog.how())));
    }
  }
  else for (const [i, [name, one]] of Object.entries(cases).entries()) if (name.includes(only) && (!shares || i % shares === share)) {
    try { await rest(); await one(); console.log('ok   ' + name); } catch (e) { failed++; console.log('FAIL ' + name + '\n' + e.stack.split('\n').slice(0, 60).join('\n') + '\n   the program said: ' + JSON.stringify((await prog.how()).told)); }
  }
} finally { await chrome?.end(); prog?.end(); await sleep(500); try { rmSync(folder, { recursive: true, force: true, maxRetries: 10, retryDelay: 200 }); } catch (e) { console.log('left behind: ' + e.message); } }
process.exit(failed ? 1 : 0);
