'use strict';
/* The panel behind the "?". It knows nothing of AgOpenOS: whoever puts it on a page says how.

   const ask = AgOpenAI.mount({
     box,                      // the element it lies over, such as AgOpenOS's <main>
     button,                   // the "?"
     call: async request => answer,    // to the service; throws when there is no answer
     lang: () => 'hu', rtl: () => false,
     state: () => ({...}),     // see service/aoa/rules.py and findings.py; also looked at every few seconds, for the dot on the "?"
     page: name => {},         // opens a page: 'program', 'wifi', ...
     may: () => true, allow: yes => {},   // whether speech may go over the internet (null: not asked yet), and to keep the answer.
                               // Without them the browser keeps it.
     // With drive.js on the page, too, it can say what is wrong with the steering, and what would serve it better:
     tuned: () => ({gain, minPwm, maxPwm, hold, integral, wheelbase, offset, dead, rate, centre}),       // what is set and learnt now, see drive.js
     apply: async all => {},   // sets {proportionalGain: 24, ...}; called only when the driver touches the button for it
   });
   ask.drive(sample);          // what the program draws, ten times a second: see add() in drive.js
   ask.close();                // for example when the machine shuts down

   Text goes in as text everywhere, never as markup. */
const AgOpenAI = (() => {
  // The terminal's keyboard has a to z. The search does not mind missing accents, but other alphabets need letters of their own.
  const LATIN = ['1234567890', 'qwertyuiop', 'asdfghjkl', 'zxcvbnm'];
  const LETTERS = {
    ru: ['1234567890', 'йцукенгшщзхъ', 'фывапролджэ', 'ячсмитьбюё'],
    uk: ['1234567890', 'йцукенгшщзхї', 'фівапролджє', 'ячсмитьбюґ'],
    bg: ['1234567890', 'явертъуиопш', 'асдфгхйклщ', 'зьцжбнмчю'],
    ur: ['ا آ ب پ ت ٹ ث ج چ ح خ', 'د ڈ ذ ر ڑ ز ژ س ش ص ض', 'ط ظ ع غ ف ق ک گ ل م ن', 'ں و ؤ ہ ھ ء ئ ی ے'],
    ta: ['அ ஆ இ ஈ உ ஊ எ ஏ ஐ ஒ ஓ ஔ', 'க ங ச ஞ ட ண த ந ப ம ய ர', 'ல வ ழ ள ற ன ஜ ஷ ஸ ஹ ஃ', 'ா ி ீ ு ூ ெ ே ை ொ ோ ௌ ்'],
    gu: ['અ આ ઇ ઈ ઉ ઊ ઋ એ ઐ ઓ ઔ', 'ક ખ ગ ઘ ચ છ જ ઝ ટ ઠ ડ ઢ', 'ણ ત થ દ ધ ન પ ફ બ ભ મ', 'ય ર લ વ શ ષ સ હ ળ ઃ ઁ', 'ા િ ી ુ ૂ ૃ ે ૈ ો ૌ ં ્'],
  };
  // These need more than keys: one touches a question there.
  const NO_KEYS = ['ja', 'zh-Hans'];

  function h(tag, attrs, ...kids) {
    const [name, ...classes] = tag.split('.'), el = document.createElement(name);
    if (classes.length) el.className = classes.join(' ');
    if (name === 'button') el.type = 'button';
    for (const k in attrs || {}) k.startsWith('on') ? el.addEventListener(k.slice(2), attrs[k]) : el.setAttribute(k, attrs[k]);
    el.append(...kids.flat().filter(k => k !== null && k !== undefined));
    return el;
  }
  const words = parts => parts.map(([text, name]) => name ? h('em', { dir: 'auto' }, text) : text);
  const way = q => q.en ? { dir: 'auto' } : {};      // the language's own way, except for a text that is there only in English
  const drawn = d => { const s = document.createElementNS('http://www.w3.org/2000/svg', 'svg'), p = document.createElementNS(s.namespaceURI, 'path');
    s.setAttribute('viewBox', '0 0 24 24'); p.setAttribute('d', d); s.append(p); return s; };
  const LENS = 'M10.5 17a6.5 6.5 0 1 0 0-13 6.5 6.5 0 0 0 0 13zM15.5 15.5 21 21';
  const MIC = 'M12 3a3 3 0 0 0-3 3v5a3 3 0 0 0 6 0V6a3 3 0 0 0-3-3zM6 11a6 6 0 0 0 12 0M12 17v4M9 21h6';
  const RATE = 16000, LONGEST = 15 * RATE, DONE = 28, PATIENT = 190, SPOKE = 5, LATER = 12;     // numbers of 32 ms: silent after the question, silent before it, a word; how sure it is of the name still grows
  const PATIENCE = 4000, KEEP = 600000;           // ms for working out what is meant; how long that stays ready with the panel closed
  const KIND = 'audio/webm;codecs=opus', HERE = document.currentScript?.src || location.href;       // listen.js and agronika.json lie beside this file
  // What the driver has agreed to: 'speech', the internet may hear the question; 'name', the microphone may stay open for the name.
  const kept = { may(what = 'speech') { try { return { yes: true, no: false }[localStorage.getItem('aoa-' + what)] ?? null; } catch { return null; } },
    allow(yes, what = 'speech') { try { localStorage.setItem('aoa-' + what, yes ? 'yes' : 'no'); } catch { /* asked again next time */ } } };

  function mount({ box, button, call, lang, rtl, state, page, may = kept.may, allow = kept.allow, tuned = () => ({}), apply }) {
    let text = {}, first = null, turn = 0;       // turn: an answer that comes after the next question is dropped
    const title = h('b'), body = h('div.aoa-body'), close = h('button.aoa-x', { onclick: shut }, '✕');
    const input = h('input', { type: 'search', maxlength: 300, autocomplete: 'off', spellcheck: 'false' });
    const go = h('button', { onclick: find }, drawn(LENS)), row = h('div.aoa-ask', null, input, go);
    const label = h('span'), mic = h('button.aoa-mic', { hidden: '', onclick: press }, drawn(MIC), label);
    const calls = h('button.aoa-q.aoa-calls', { hidden: '', onclick: byName }), quiet = h('p.aoa-quiet', { hidden: '' }), sign = drawn(MIC);
    sign.classList.add('aoa-ear');
    let talk = null, asking = null;              // the question that is being spoken; the call by name that the machine is looking at
    let ears = null, earsIn = null, short = null;      // who hears it: 'here' the machine itself, 'far' the internet; in which language; why nobody does now
    const panel = h('section', { id: 'aoa-panel', hidden: '' }, h('div.aoa-head', null, title, close), mic, calls, quiet, row, body);
    const note = h('div', { id: 'aoa-note', hidden: '', role: 'status' }), keys = h('div', { id: 'aoa-keys', hidden: '', dir: 'ltr' });
    box.append(panel, note); document.body.append(keys);

    /* How it drove: only the sums of it go to the service on this machine, and only with a question. After a change of the settings it is looked at anew. */
    let drove = typeof Drive === 'function' ? new Drive() : null, changed = null;      // changed: {before: cm off the line, old: {name: value}}
    let summed = null, at = -1e9;
    function sums() {
      if (!drove || drove.at === null) return {};      // the page tells nothing of the drive
      if (performance.now() - at > 3000) {
        try { summed = drove.sums(tuned() || {}, String((state() || {}).said || '')); } catch { summed = null; }
        for (const n in summed) summed[n] = +summed[n].toPrecision(6);
        at = performance.now();
      }
      return { drive: { sums: summed, ...(changed ? { before: changed.before } : {}) } };
    }
    async function get(request, show) {
      const mine = ++turn;
      let answer = null;
      try { answer = await call({ ...request, ...(['find', 'answer'].includes(request.do) ? sums() : {}), lang: lang(), state: state() || {} }); if (!answer || answer.error) throw answer; }
      catch { if (mine === turn) body.replaceChildren(h('p', null, text.failed || 'The helper does not answer now.'), first ? back() : ''); return; }
      if (mine === turn) { show(answer); body.scrollTop = 0; }
    }
    /* What the driver means is worked out in this page by mind.js, in a thread of its own. It is loaded with the panel, and let go when the panel was closed for a
       while. Without it, or when it takes too long, the service looks for the words of the question as before. */
    let mind = null, thought = 0, leave = 0;
    let last = null;                             // the answer that stands there: what a short second question leans on
    function wake() {
      clearTimeout(leave);
      if (mind || !window.Worker) return;
      try { mind = new Worker(new URL('mind.js', HERE)); } catch { return; }
      const m = mind;
      m.waits = new Map();
      m.onerror = () => { if (mind === m) sleep(); };
      m.onmessage = ({ data }) => { if (data.ready === false) return m.onerror(); const w = m.waits.get(data.id); if (w) { m.waits.delete(data.id); w(data.sure || null); } };
    }
    function sleep() { mind?.waits.forEach(w => w(null)); mind?.terminate(); mind = null; }
    const means = say => new Promise(done => {
      if (!mind) return done(null);
      const id = ++thought;
      mind.waits.set(id, done);
      setTimeout(() => { if (mind?.waits.delete(id)) done(null); }, PATIENCE);
      mind.postMessage({ id, say, before: last?.ask || '' });
    });
    // A question in the driver's own words.
    async function wants(say, show) {
      const mine = ++turn, sure = await means(say);
      if (mine === turn) get({ do: 'find', text: say, ...(sure ? { sure } : {}), ...(last ? { after: last.id, shown: last.shown } : {}) }, show);
    }
    const tell = (code, ...more) => { turn++; body.replaceChildren(h('p', { role: 'status' }, text[code]), ...more, back()); body.scrollTop = 0; };

    /* Speaking. One touch, or the helper's name, starts it; silence ends it, or another touch. The microphone is open only that long. For the name it is open
       all the time, but only after the driver has said yes, and only where the machine hears by itself: then nothing that is said goes anywhere.
       To the internet nothing goes before the driver has agreed. */
    async function hasMic() {
      try { return !!window.AudioWorkletNode && MediaRecorder.isTypeSupported(KIND) && (await navigator.mediaDevices.enumerateDevices()).some(d => d.kind === 'audioinput'); } catch { return false; }
    }
    // The steering comes first: where hearing would disturb it, or there is no memory for it, the terminal says so ("steering", "memory"), or "locked".
    const deaf = () => ears === 'here' ? (state() || {}).deaf || null : ears ? null : short;
    const inSight = () => button.getClientRects().length > 0;
    const waits = () => may('name') === true && ears === 'here' && !deaf();
    let ear = null, opening = null, net = null;
    function listen() {
      return ear ? Promise.resolve(ear) : opening ||= (async () => {
        const e = {};
        try {
          e.stream = await navigator.mediaDevices.getUserMedia({ audio: { channelCount: 1, echoCancellation: false, noiseSuppression: false } });
          net ||= Uint8Array.from(atob((await (await fetch(new URL('agronika.json', HERE))).json()).net), c => c.charCodeAt(0)).buffer;
          e.sound = new AudioContext({ sampleRate: RATE, latencyHint: 'playback' });
          await e.sound.audioWorklet.addModule(new URL('listen.js', HERE));
          e.node = new AudioWorkletNode(e.sound, 'aoa-listen', { numberOfOutputs: 0, processorOptions: { net } });
          e.node.port.onmessage = m => { if (ear === e) hears(m.data); };
          e.stream.getTracks()[0].onended = () => { if (ear !== e) return; release(true); hush(e); ear = null; look(); };     // pulled out: what there is counts
          e.sound.createMediaStreamSource(e.stream).connect(e.node);
          return ear = e;
        } catch (why) { hush(e); throw why; } finally { opening = null; }
      })();
    }
    function hush(e) { e.node?.port.postMessage({ over: true }); e.stream?.getTracks().forEach(t => t.stop()); e.sound?.close().catch(() => {}); }
    const record = on => ear?.node.port.postMessage({ record: on });
    // Closes the microphone when nobody needs it, and opens it when it waits for the name.
    function rest() {
      if (ear && !talk && !asking && !waits()) { hush(ear); ear = null; }
      if (sign.parentNode !== button) button.append(sign);
      sign.classList.toggle('on', !!ear && waits());
    }
    async function look() {
      const a = first, has = await hasMic(), is = !!ears && has;
      if (waits() && is && !ear && !talk) await listen().catch(() => {});
      rest();
      if (first !== a || !first) return;
      const why = deaf();
      if (!talk) mic.hidden = !is || !!why;
      quiet.hidden = !text['deaf-' + why]; quiet.textContent = text['deaf-' + why] || '';
      calls.hidden = !(is && ears === 'here' && (!why || may('name'))); calls.textContent = text[may('name') ? 'name-off' : 'name']; calls.classList.toggle('on', !!may('name'));
    }
    navigator.mediaDevices?.addEventListener('devicechange', look);
    function light(on) { mic.classList.toggle('on', on); label.textContent = text[on ? 'listen' : 'say']; }
    const choice = (code, yes, no) => tell(code, h('button.aoa-main', { onclick: yes }, text.yes), h('button.aoa-main.aoa-no', { onclick: no }, text.no));
    function byName() {
      if (may('name')) { allow(false, 'name'); return look(); }
      choice('name-why', () => { allow(true, 'name'); start(); look(); }, start);
    }
    async function press() {
      if (talk) return release(true);
      input.blur();
      if (ears === 'far' && may() !== true) return choice('consent', () => { allow(true); start(); press(); }, () => { allow(false); start(); });
      const mine = talk = { parts: [], count: 0, still: 0, spoke: 0 };
      turn++;                                    // an answer on its way is not wanted any more
      try {
        await listen();
        if (talk !== mine) return rest();        // closed before the microphone was ready
        if (ears === 'far') { mine.rec = new MediaRecorder(ear.stream, { mimeType: KIND, audioBitsPerSecond: 32000 }); mine.rec.ondataavailable = d => { mine.sent = d.data; }; mine.rec.start(); }
      } catch { if (talk === mine) { talk = null; tell('nomic'); } return rest(); }
      record(true);                              // the light comes with the first sound: from then on nothing is lost
    }
    function hears(m) {
      if ('heard' in m) {
        if (talk) return;
        // Not while the button is out of sight: then the screen is locked, or shows something else.
        if (asking || !waits() || !inSight()) return record(false);
        talk = { name: true, sure: m.heard, parts: [m.sound], count: m.sound.length, still: 0, spoke: SPOKE };
        button.classList.add('aoa-hears'); light(true);
      } else if (talk) {
        if (!talk.parts.length) light(true);
        talk.parts.push(m.sound); talk.count += m.sound.length;
        if (talk.name && talk.parts.length <= LATER) talk.sure = Math.max(talk.sure, m.sure);
        if (m.voice > 0) { talk.still = 0; talk.spoke++; } else talk.still++;
        if (talk.count >= LONGEST || talk.still >= (talk.spoke >= SPOKE ? DONE : PATIENT)) release(true);
      } else asking?.more.push(m);
    }
    function release(wanted) {
      const mine = talk;
      if (!mine) return;
      talk = null;
      light(false); button.classList.remove('aoa-hears');
      if (mine.name && wanted) return named(mine);
      record(false);
      if (mine.rec) { mine.rec.onstop = () => { if (mine.go) ask(mine, new Blob([mine.sent], { type: 'audio/webm' })); rest(); }; }
      mine.go = wanted && mine.spoke >= SPOKE;
      if (mine.go) body.replaceChildren(h('p', { role: 'status' }, text.wait));
      else if (wanted) tell('nothing');
      if (mine.rec) mine.rec.stop();
      else { if (mine.go) ask(mine, wav(mine.parts)); rest(); }
    }
    function ask(mine, sound) {
      const asked = turn;
      coded(sound).then(text64 => { if (asked === turn && !panel.hidden && !talk) get({ do: 'hear', sound: text64 }, heard); }, () => { if (asked === turn) tell('nothing'); });
    }
    /* The listener thinks that it was called. The machine's recogniser looks whether that is so; if not, nothing is shown at all. */
    // The name was hardly to be heard: then only a question that the helper knows opens it, not what somebody says to somebody else.
    async function known(a) {
      wake(); clearTimeout(leave); if (panel.hidden) leave = setTimeout(sleep, KEEP);
      a.sure = await means(a.heard);
      return !!a.sure && a.need <= Math.max(0, ...a.sure.filter(([what]) => !['unknown', 'more', 'same'].includes(what)).map(([, share]) => share));
    }
    async function named(mine) {
      asking = mine; mine.more = [];             // what is said meanwhile is not lost
      let a = null;
      try { a = await call({ do: 'hear', called: true, sure: mine.sure, sound: await coded(wav(mine.parts)), lang: lang(), state: state() || {} }); if (a?.need && !await known(a)) a = null; } catch { a = null; /* not sure, so nothing */ }
      asking = null;
      if (talk) return;                          // the button was touched in between
      if (!a?.called || !waits() || !inSight()) { record(false); return rest(); }
      if (a.heard) { record(false); rest(); return panel.hidden ? open(() => heard(a)) : (turn++, heard(a)); }
      talk = { parts: [], count: 0, still: 0, spoke: 0 };        // the name alone: now the question
      if (panel.hidden) open(); else { start(); light(true); }
      mine.more.forEach(m => { if (talk) hears(m); });
    }
    const coded = blob => new Promise((yes, no) => { const r = new FileReader(); r.onload = () => yes(r.result.split(',')[1]); r.onerror = no; r.readAsDataURL(blob); });
    // The machine's own recogniser reads plain WAV: 16 kHz, 16 bit.
    function wav(parts) {
      const all = parts.flatMap(p => [...p]);
      const out = new DataView(new ArrayBuffer(44 + all.length * 2)), put = (at, word) => [...word].forEach((c, i) => out.setUint8(at + i, c.charCodeAt(0)));
      put(0, 'RIFF'); out.setUint32(4, 36 + all.length * 2, true); put(8, 'WAVEfmt '); out.setUint32(16, 16, true); out.setUint16(20, 1, true); out.setUint16(22, 1, true);
      out.setUint32(24, RATE, true); out.setUint32(28, 2 * RATE, true); out.setUint16(32, 2, true); out.setUint16(34, 16, true); put(36, 'data'); out.setUint32(40, all.length * 2, true);
      all.forEach((x, i) => out.setInt16(44 + i * 2, Math.max(-1, Math.min(1, x)) * 32767, true));
      return new Blob([out]);
    }
    function heard(a) {
      // Without the internet the ready questions are still there.
      if (a.sorry) return tell(text[a.sorry] ? a.sorry : 'failed', ...(['offline', 'used-up'].includes(a.sorry) ? first.now.map(question) : []));
      input.value = a.heard;                     // to put right what was heard wrong
      const mine = turn, put = b => { found(b); body.prepend(h('p.aoa-heard', { dir: 'auto' }, a.heard)); };
      if (!mind) return put(a);
      // The words are there: now what they mean. If that fails, what the service found by the words stays.
      (a.sure ? Promise.resolve(a.sure) : means(a.heard)).then(sure => { if (mine === turn) sure ? get({ do: 'find', text: a.heard, sure, ...(last ? { after: last.id, shown: last.shown } : {}) }, put) : put(a); });
    }

    const question = q => h('button.aoa-q', { ...way(q), onclick: () => get({ do: 'answer', id: q.id }, a => answer(a.answer, [])) }, q.ask);
    const back = () => h('button.aoa-q', { onclick: start }, '‹ ' + (text.back || ''));

    function start() { turn++; last = null; if (first) draw(); body.scrollTop = 0; }
    function draw() {
      body.replaceChildren(h('h2', null, text.often), ...first.now.map(question), h('h2', null, text.all),
        ...first.topics.map(({ topic, all }) => {
          const list = h('div', { hidden: '' }, all.map(question));
          return [h('button.aoa-q', { 'aria-expanded': 'false', onclick: e => { list.hidden = !list.hidden; e.currentTarget.classList.toggle('on', !list.hidden); e.currentTarget.setAttribute('aria-expanded', !list.hidden); } }, text[topic]), list];
        }).flat(), ...(!mic.hidden && ears === 'far' && may() ? [h('button.aoa-q.aoa-stop', { onclick: () => { allow(false); start(); } }, text.stop)] : []));
    }
    function answer(a, others, more) {
      last = { id: a.id, ask: a.ask, shown: more && last ? [...last.shown, a.id] : [a.id] };
      const lead = a.lead?.length ? [h('p', null, words(a.lead)), h('ul', null, a.list.map(([mark, line]) => h('li' + (mark ? '.aoa-' + mark : ''), { dir: 'auto' }, line)))] : [];
      const arrow = ([, name, was, is]) => h('li', null, name + ': ', h('bdi', { dir: 'ltr' }, `${was} → ${is}`));
      const set = a.set ? [h('p', null, a.set.say), h('ul', null, a.set.all.map(arrow)), ...(apply ? [h('button.aoa-main', { onclick: () => put(a.set) }, text.set)] : [])] : [];
      body.replaceChildren(h('div.aoa-a', { role: 'status' }, h('b', way(a), a.ask), lead, set, ...(a.back && changed && apply ? [undo()] : []),
        ...(a.parts.length ? [h('p' + (lead.length ? '.aoa-where' : ''), way(a), words(a.parts))] : []), h('button.aoa-main' + (set.length ? '.aoa-no' : ''), { onclick: () => follow(a) }, text.show)),
        ...(others.length ? [h('h2', null, text.other), ...others.map(question)] : []), back());
    }
    // The driver touched it: now, and only now, something is set.
    async function put(set) {
      const all = Object.fromEntries(set.all.map(([n, , , is]) => [n, is])), old = Object.fromEntries(set.all.map(([n, , was]) => [n, was]));
      try { await apply(all); } catch { return tell('failed'); }
      changed = { before: set.off, old: { ...old, ...changed?.old } }; drove = new Drive(); at = -1e9;
      tell('set-did', undo());
    }
    const undo = () => h('button.aoa-main.aoa-no', { onclick: async () => {
      try { await apply(changed.old); } catch { return tell('failed'); }
      changed = null; drove = new Drive(); at = -1e9; start();
    } }, text['set-back']);
    function find() {
      const asked = input.value.trim();
      input.blur(); keys.hidden = true;
      // Not opened yet, or that failed: first its texts and lists, then the question.
      if (!first) return load(asked ? find : null);
      if (!asked) return start();
      wants(asked, found);
    }
    function found(a) {
      if (a.answer) return answer(a.answer, a.hits, a.more);
      const near = a.hits.length ? a.hits : a.near || [];
      body.replaceChildren(...(a.hits.length ? [] : [h('p', { role: 'status' }, text.none)]), ...(near.length ? [h('h2', null, a.hits.length ? text.meant : text.other), ...near.map(question)] : []), back());
    }
    // The page that helps, with the answer still to be read, and its buttons not covered.
    function follow(a) {
      shut();
      note.replaceChildren(h('p', way(a), words(a.parts)), h('button.aoa-x', { onclick: () => { note.hidden = true; }, 'aria-label': text.close }, '✕'));
      note.hidden = false;
      page(a.page);
    }

    function type(c) {
      const a = input.selectionStart, b = input.selectionEnd;
      if (c === null) input.setRangeText('', a === b ? Math.max(0, a - 1) : a, b, 'end');
      else if (input.value.length < 300) input.setRangeText(c, a, b, 'end');
    }
    function board() {
      const rows = LETTERS[lang()] || LATIN, key = (label, act, cls) => h('button' + (cls || ''), { onpointerdown: e => { e.preventDefault(); act(); } }, label);
      const split = r => r.includes(' ') ? r.split(' ') : [...r];
      keys.className = rows.length > 4 ? 'many' : '';
      // A vowel sign alone needs something to sit on.
      keys.replaceChildren(...rows.map(r => h('div', null, split(r).map(c => key(/^\p{M}$/u.test(c) ? '◌' + c : c, () => type(c))))),
        h('div', null, key('⌫', () => type(null), '.wide'), key(' ', () => type(' '), '.space'), key('?', () => type('?')), key('✓', find, '.wide.ok')));
      keys.hidden = false;
    }
    input.addEventListener('focus', board);
    input.addEventListener('blur', () => { keys.hidden = true; });
    input.addEventListener('keydown', e => { if (e.key === 'Enter' && !e.isComposing) find(); });

    function open(then) {
      note.hidden = true; panel.hidden = false; button.setAttribute('aria-expanded', 'true'); dot(); wake(); last = null;
      panel.dir = note.dir = rtl() ? 'rtl' : 'ltr';
      input.value = ''; row.hidden = NO_KEYS.includes(lang()); mic.hidden = calls.hidden = quiet.hidden = true;
      first = null; body.replaceChildren(); load(then);
    }
    function load(then) {
      get({ do: 'open' }, async a => {
        const mine = turn;
        first = a; knows(a); light(!!talk); title.textContent = text.title; input.placeholder = text.type;
        go.setAttribute('aria-label', text.go); close.setAttribute('aria-label', text.close); button.setAttribute('aria-label', text.title);
        then ? then() : draw();
        await look();
        if (first !== a) return;
        if (talk) mic.hidden = false;
        if (!mic.hidden && mine === turn && !then) draw();
      });
    }
    function knows(a) { text = a.panel; ears = a.speak || null; short = a.deaf || null; earsIn = lang(); }
    function shut() { turn++; release(false); input.blur(); keys.hidden = true; panel.hidden = true; button.setAttribute('aria-expanded', 'false'); rest(); clearTimeout(leave); leave = setTimeout(sleep, KEEP); }
    /* The dot on the "?": the program found something on the tractor, or leaves something to be set, and the panel was not opened since.
       No sound and nothing over the map. What was measured good in between makes a dot again. */
    const seen = new Set();
    function news() {
      const s = state() || {}, now = [];
      if (s.sim) return [];
      for (const line of String(s.checks || '').split('\n')) {
        const [is, name] = line.split('\t');
        if (is === '2' || is === '3') now.push(name);
        else if (is === '1') seen.delete(name);
      }
      for (const line of String(s.held || '').split('\n')) if (line.includes('\x1fnew=')) now.push('set ' + line.split('\x1e')[0]);
      return now;
    }
    function dot() {
      const now = news();
      if (!panel.hidden) now.forEach(n => seen.add(n));
      button.classList.toggle('aoa-news', now.some(n => !seen.has(n)));
    }
    /* A busy machine's browser may find its microphone late, and does not always tell; the language, the memory and the steering change, too. So it is looked again
       and again whether it may and can listen. With the panel closed, the service is asked only where the driver wants to call by name, and once a minute at most. */
    let next = 0;
    async function keep() {
      dot();
      if (panel.hidden && may('name') === true && (earsIn !== lang() || !ears) && Date.now() >= next) {
        next = Date.now() + 60000;
        try { const a = await call({ do: 'open', lang: lang(), state: state() || {} }); if (a?.panel && panel.hidden) knows(a); } catch { next = 0; }
      }
      if (!panel.hidden || ear || may('name') === true) look();
    }
    setInterval(keep, 3000); keep();
    // A browser that lets no page listen before it was touched.
    addEventListener('pointerdown', () => { if (ear?.sound.state === 'suspended') ear.sound.resume(); });
    button.classList.add('aoa-button');
    button.addEventListener('click', () => panel.hidden ? open() : shut());
    return { open: () => open(), drive(sample) { drove?.add(sample); }, close() { shut(); note.hidden = true; } };
  }
  return { mount };
})();
