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
     tuned: () => ({gain, minPwm, maxPwm, hold, integral, wheelbase, offset, dead, rate, centre, method}),       // what is set and learnt now, see drive.js
     apply: async all => {},   // sets {proportionalGain: 24, ...}; called only when the driver touches the button for it
     // With this, too, the driver can measure the joints of three passes with a tape, and it works out how far beside the implement runs; apply then gets {'tool.offset': 0.04} (m):
     tool: () => ({offset, overlap, turns}),       // what is set for the implement (m, + to the right, + overlap), and whether it is a reversible plough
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
  const SOUND = 'M4 9.5v5h3.5L12 18.5v-13L7.5 9.5zM15.5 9a4 4 0 0 1 0 6M18 6.5a8 8 0 0 1 0 11', QUIET = 'M7 7h10v10H7z';
  const MIC = 'M12 3a3 3 0 0 0-3 3v5a3 3 0 0 0 6 0V6a3 3 0 0 0-3-3zM6 11a6 6 0 0 0 12 0M12 17v4M9 21h6';
  const STALE = 2 * 3600e3;                      // ms: older numbers of a tape are not this field's any more
  const LEANS = 3;                               // degrees: from there on anybody can say which side is lower (service/aoa/helper.py)
  const RATE = 16000, LONGEST = 15 * RATE, DONE = 28, UNSURE = 95, PATIENT = 190, SPOKE = 5, PLAIN = 3, LATER = 12;     // numbers of 32 ms: silent after the question, after what may have been the cab's noise, before it; a word, and how plain it has to be; how sure it is of the name still grows
  const CLEAR = 0;                               // so sure it has to be of the name while it reads aloud: its own voice is in the microphone, too (docs/PLAN-VOICE.md)
  const PAUSE = 0.25, SOFT = 0.15;                // s between two sentences; how loud it reads on while it is not sure whether it was called
  const PATIENCE = 4000, KEEP = 600000;           // ms for working out what is meant; how long that stays ready with the panel closed
  const KIND = 'audio/webm;codecs=opus', HERE = document.currentScript?.src || location.href;       // listen.js and agronika.json lie beside this file
  // What the driver has agreed to: 'speech', the internet may hear the question; 'name', the microphone may stay open for the name.
  const kept = { may(what = 'speech') { try { return { yes: true, no: false }[localStorage.getItem('aoa-' + what)] ?? null; } catch { return null; } },
    allow(yes, what = 'speech') { try { localStorage.setItem('aoa-' + what, yes ? 'yes' : 'no'); } catch { /* asked again next time */ } } };

  function mount({ box, button, call, lang, rtl, state, page, may = kept.may, allow = kept.allow, tuned = () => ({}), apply, tool = null }) {
    let text = {}, first = null, turn = 0;       // turn: an answer that comes after the next question is dropped
    const title = h('b'), body = h('div.aoa-body'), close = h('button.aoa-x', { onclick: shut }, '✕');
    const input = h('input', { type: 'search', maxlength: 300, autocomplete: 'off', spellcheck: 'false' });
    const go = h('button', { onclick: find }, drawn(LENS)), row = h('div.aoa-ask', null, input, go);
    const label = h('span'), mic = h('button.aoa-mic', { hidden: '', onclick: press }, drawn(MIC), label);
    const calls = h('button.aoa-q.aoa-calls', { hidden: '', onclick: byName }), quiet = h('p.aoa-quiet', { hidden: '' }), sign = drawn(MIC);
    sign.classList.add('aoa-ear');
    let talk = null, asking = null;              // the question that is being spoken; the call by name that the machine is looking at
    let ears = null, earsIn = null, short = null;      // who hears it: 'here' the machine itself, 'far' the internet; in which language; why nobody does now
    let aloud = false, reading = null;           // the machine has a voice for this language; what is being read aloud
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
      silent();
      let answer = null;
      try { answer = await call({ ...request, ...(['find', 'answer', 'tape'].includes(request.do) ? sums() : {}), lang: lang(), state: state() || {} }); if (!answer || answer.error) throw answer; }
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
    /* Reading aloud. A question that was spoken is answered aloud, any other when the button at the answer is touched. Another touch ends it, and so do the next question
       and closing the panel. Nothing else ever makes a sound. The service says one sentence after the other, so the first one is heard while the next is being made. */
    async function read(said) {
      silent();
      if (!aloud || !said) return;
      const mine = reading = { on: null };
      sayer();
      try {
        const out = mine.on = new AudioContext(), loud = mine.loud = out.createGain(), even = out.createDynamicsCompressor();
        loud.connect(even).connect(out.destination);
        // A browser that lets no page make a sound before it was touched does not say so: it only never begins.
        await Promise.race([out.resume(), new Promise((_, no) => setTimeout(no, 1500))]);
        let next = 0, ended = null;
        for (let at = 0, left = 1; left > 0; at++) {
          const a = await call({ do: 'say', text: said, at, lang: lang() });
          if (reading !== mine) return;
          if (!a?.sound && asking) {             // somebody may have called: the machine listens to that first, and reads on when it was nothing
            while (asking) await new Promise(r => setTimeout(r, 100));
            if (reading !== mine) return;
            at--; continue;
          }
          if (!a?.sound) break;
          const part = out.createBufferSource();
          part.buffer = await out.decodeAudioData(Uint8Array.from(atob(a.sound), c => c.charCodeAt(0)).buffer);
          if (reading !== mine) return;
          part.connect(loud); ended = new Promise(done => { part.onended = done; });
          next = Math.max(next, out.currentTime + 0.05);
          part.start(next);
          next += part.buffer.duration + PAUSE;
          left = a.left;
        }
        await ended;
      } catch { /* the answer stands there to be read */ }
      if (reading === mine) silent();
    }
    function silent() { reading?.on?.close().catch(() => {}); reading = null; sayer(); }
    const softly = yes => reading?.loud?.gain.setTargetAtTime(yes ? SOFT : 1, reading.on.currentTime, 0.03);
    function sayer() { const b = body.querySelector('.aoa-say'); if (b) { b.classList.toggle('on', !!reading); b.firstChild.replaceWith(drawn(reading ? QUIET : SOUND)); } }
    // What there is to be read of an answer, a line for each piece.
    const sided = s => String(s).replace(/^◄ (.*)|^(.*) ►$/, (_, left, right) => `${left || right}, ${text[left ? 'tape-left' : 'tape-right'].toLocaleLowerCase(lang())}`);
    const spelt = a => [...(a.lead?.length ? [a.lead.map(p => p[0]).join(''), ...a.list.map(l => l[1])] : []), ...(a.set ? [a.set.say, ...a.set.all.map(([, name, , is, , shown]) => `${name}: ${shown ? sided(shown) : is}`)] : []), a.parts.map(p => p[0]).join('')].filter(Boolean).join('\n');
    const offered = a => [a.hits.length ? text.meant : text.none, ...(a.hits.length ? a.hits : []).map(q => q.ask)].join('\n');
    const tell = (code, ...more) => { turn++; silent(); body.replaceChildren(h('p', { role: 'status' }, text[code]), ...more, back()); body.scrollTop = 0; };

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
    /* Opening a microphone takes a machine up to a second, and whoever spoke as soon as it was touched lost the first word. So for those who have spoken before it is open
       already when the panel opens, and for a minute after that and after each question. What it hears stays in the listener, two seconds of it, until it is touched. */
    const WARM = 60000, JUST = 400;              // ms; how much of what was said just before the touch counts
    let warm = null;
    const near = () => !!warm && !panel.hidden && ears === 'here' && !deaf() && may('spoken') === true;
    function ready() { clearTimeout(warm); warm = setTimeout(() => { warm = null; rest(); }, WARM); }
    let ear = null, opening = null, net = null;
    function listen() {
      return ear ? Promise.resolve(ear) : opening ||= (async () => {
        const e = {};
        try {
          e.stream = await navigator.mediaDevices.getUserMedia({ audio: { channelCount: 1, echoCancellation: false, noiseSuppression: false } });
          net ||= Uint8Array.from(atob((await (await fetch(new URL('agronika.json', HERE))).json()).net), c => c.charCodeAt(0)).buffer;
          e.sound = new AudioContext({ sampleRate: RATE, latencyHint: 'playback' });
          await e.sound.audioWorklet.addModule(new URL('listen.js', HERE));
          e.node = new AudioWorkletNode(e.sound, 'aoa-listen', { numberOfOutputs: 0, processorOptions: { net, asked: !!talk || !waits() } });
          e.node.port.onmessage = m => { if (ear === e) hears(m.data); };
          e.stream.getTracks()[0].onended = () => { if (ear !== e) return; release(true); hush(e); ear = null; look(); };     // pulled out: what there is counts
          e.sound.createMediaStreamSource(e.stream).connect(e.node);
          return ear = e;
        } catch (why) { hush(e); throw why; } finally { opening = null; }
      })();
    }
    function hush(e) { e.node?.port.postMessage({ over: true }); e.stream?.getTracks().forEach(t => t.stop()); e.sound?.close().catch(() => {}); }
    const record = (on, back = 0) => ear?.node.port.postMessage({ record: on, back });
    // Closes the microphone when nobody needs it, and opens it when it waits for the name.
    function rest() {
      if (ear && !talk && !asking && !waits() && !near()) { hush(ear); ear = null; }
      if (sign.parentNode !== button) button.append(sign);
      sign.classList.toggle('on', !!ear && (waits() || near()));       // whoever looks sees that the microphone is open
    }
    async function look() {
      const a = first, has = await hasMic(), is = !!ears && has;
      if ((waits() || near()) && is && !ear && !talk) await listen().catch(() => {});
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
      if (talk?.faint) { talk = null; record(false); }
      if (talk) return release(true);
      const back = reading ? 0 : JUST;           // not its own voice
      silent(); input.blur();
      if (ears === 'far' && may() !== true) return choice('consent', () => { allow(true); start(); press(); }, () => { allow(false); start(); });
      const mine = talk = { parts: [], count: 0, still: 0, spoke: 0, plain: 0 };
      turn++;                                    // an answer on its way is not wanted any more
      try {
        await listen();
        if (talk !== mine) return rest();        // closed before the microphone was ready
        if (ears === 'far') { mine.rec = new MediaRecorder(ear.stream, { mimeType: KIND, audioBitsPerSecond: 32000 }); mine.rec.ondataavailable = d => { mine.sent = d.data; }; mine.rec.start(); }
      } catch { if (talk === mine) { talk = null; tell('nomic'); } return rest(); }
      if (ears === 'here') { allow(true, 'spoken'); ready(); }
      record(true, back);                        // the light comes with the first sound: from then on nothing is lost
    }
    function hears(m) {
      if ('heard' in m) {
        if (talk) return;
        // Not while the button is out of sight: then the screen is locked, or shows something else.
        if (asking || !waits() || !inSight()) return record(false);
        talk = { name: true, sure: m.heard, parts: [m.sound], count: m.sound.length, still: 0, spoke: SPOKE, plain: SPOKE, faint: !!reading };
        if (!talk.faint) called();
      } else if (talk) {
        if (!talk.parts.length && !talk.faint) light(true);
        talk.parts.push(m.sound); talk.count += m.sound.length;
        if (talk.name && talk.parts.length <= LATER) talk.sure = Math.max(talk.sure, m.sure);
        if (talk.faint) {
          if (talk.sure > CLEAR) called(); else if (talk.parts.length > LATER) { talk = null; return record(false); }
        }
        if (m.voice > 0) { talk.still = 0; talk.spoke++; if (m.voice > PLAIN) talk.plain++; } else talk.still++;
        if (talk.count >= LONGEST || talk.still >= (talk.plain >= SPOKE ? DONE : talk.spoke >= SPOKE ? UNSURE : PATIENT)) release(true);
      } else asking?.more.push(m);
    }
    function called() { talk.faint = false; button.classList.add('aoa-hears'); light(true); softly(true); }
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
      if (!a?.called || !waits() || !inSight()) { softly(false); record(false); return rest(); }
      silent();
      if (a.heard) { record(false); rest(); return panel.hidden ? open(() => heard(a)) : (turn++, heard(a)); }
      talk = { parts: [], count: 0, still: 0, spoke: 0, plain: 0 };        // the name alone: now the question
      if (panel.hidden) open(); else { if (!card) start(); light(true); }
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
      if (a.sorry) { const code = text[a.sorry] ? a.sorry : 'failed'; tell(code, ...(['offline', 'used-up'].includes(a.sorry) ? first.now.map(question) : [])); return read(text[code]); }
      // What was measured may be said, too: it goes to its place on the card. Anything else is a question.
      if (filling && !a.asked) {
        const mine = turn, on = b => { if (mine === turn) b?.joints ? into(b.joints, b.place) : heard({ ...a, asked: true }); };
        return void call({ do: 'tape', said: a.heard, lang: lang(), state: state() || {} }).then(on, () => on(null));
      }
      input.value = a.heard;                     // to put right what was heard wrong
      if (warm) ready();
      const mine = turn, put = b => { found(b); body.prepend(h('p.aoa-heard', { dir: 'auto' }, a.heard)); read(b.answer ? spelt(b.answer) : offered(b)); };
      if (!mind) return put(a);
      // The words are there: now what they mean. If that fails, what the service found by the words stays.
      (a.sure ? Promise.resolve(a.sure) : means(a.heard)).then(sure => { if (mine === turn) sure ? get({ do: 'find', text: a.heard, sure, ...(last ? { after: last.id, shown: last.shown } : {}) }, put) : put(a); });
    }

    const question = q => h('button.aoa-q', { ...way(q), onclick: () => get({ do: 'answer', id: q.id }, a => answer(a.answer, [])) }, q.ask);
    const back = (to = card || start) => h('button.aoa-q', { onclick: () => to() }, '‹ ' + (text.back || ''));

    /* What no screen shows is measured outside, with a tape: the joints on both sides of the middle one of three passes. The driver types the numbers or says them. */
    let card = null;                             // tape or lean, as long as it, or what came of it, stands there
    let filling = false;                         // the card itself stands there, not what came of it: then numbers that are said belong onto it
    let taped = null;                            // what was set because of it: {before: cm to the side, old: {name: value}, now: value}
    // Only as long as it is still what was set: with another implement, or when it was changed by hand, the old value is no use any more.
    const again = () => { if (taped && !(Math.abs((tool() || {}).offset - taped.now) < 0.0005)) taped = null; return taped; };
    const blank = () => [1, 2, 3].map(() => ({ left: { far: '', way: 0 }, right: { far: '', way: 0 } }));       // way: 1 wider, -1 narrower, 0 not said
    let places = blank(), wrote = 0, set0 = '';      // when the last number was written, and what was set for the implement then
    const inches = () => !!(state() || {}).inches, size = j => j.far.trim() === '' ? NaN : +j.far.replace(',', '.') * (inches() ? 2.54 : 1);
    const right = j => { const cm = size(j); return cm >= 0 && cm <= 100 && (cm === 0 || j.way !== 0); };
    const begun = p => !!(p.left.far || p.right.far), whole = p => right(p.left) && right(p.right);
    const PASSES = 'M8 6h84v88H8zM108 6h84v88h-84zM208 6h84v88h-84z', ARROWS = 'M50 28v44M40 62l10 12 10-12M150 72V28M140 38l10-12 10 12M250 28v44M240 62l10 12 10-12';
    function picture() {
      const s = drawn(PASSES), a = drawn(ARROWS).firstChild, joints = drawn('M100 2v96M200 2v96').firstChild;
      s.setAttribute('viewBox', '0 0 300 100'); s.setAttribute('class', 'aoa-passes'); s.setAttribute('aria-hidden', 'true'); joints.setAttribute('class', 'aoa-joint'); s.append(a, joints);
      return s;
    }
    function tape(missing) {
      turn++; silent(); card = tape; filling = true;
      // Another implement, or another day: nothing old may stand there.
      const now = JSON.stringify(tool() || {});
      if (now !== set0 || Date.now() - wrote > STALE) places = blank();
      set0 = now; wrote = Date.now();
      const joint = (p, side) => {
        const j = p[side], ways = [[1, 'wider'], [-1, 'narrower']].map(([way, name]) => h('button.aoa-way', { 'aria-pressed': String(j.way === way), onclick: () => { j.way = way; mark(); } }, text['tape-' + name]));
        const far = h('input', { type: 'text', inputmode: 'decimal', maxlength: 5, autocomplete: 'off', 'aria-label': text['tape-' + side] });
        far.value = j.far;
        const line = h('div.aoa-joint-row', null, h('span', null, text['tape-' + side]), h('div', null, far, h('span', { dir: 'ltr' }, inches() ? 'in' : 'cm'), ...ways));
        const mark = () => { ways.forEach((b, i) => b.setAttribute('aria-pressed', String(j.way === [1, -1][i]))); if (right(j)) line.classList.remove('aoa-missing'); };
        far.addEventListener('input', () => { j.far = far.value = far.value.replace(/[^\d.,]/g, ''); wrote = Date.now(); mark(); });
        far.addEventListener('focus', () => { typing = far; board(true); far.scrollIntoView({ block: 'nearest' }); });
        far.addEventListener('blur', unboard);
        far.addEventListener('keydown', e => { if (e.key === 'Enter') far.blur(); });
        line.classList.toggle('aoa-missing', !!missing && !right(j) && (begun(p) || p === places[0]));
        return line;
      };
      body.replaceChildren(h('b.aoa-card', null, text.tape), picture(), h('p', null, text['tape-how']),
        ...places.flatMap((p, i) => [h('h2', null, text['tape-place'].replace('{n}', i + 1)), joint(p, 'left'), joint(p, 'right')]),
        h('button.aoa-main', { onclick: count }, text['tape-count']), ...(places.some(begun) ? [h('button.aoa-main.aoa-no', { onclick: () => { places = blank(); tape(); } }, text['tape-anew'])] : []), ...(again() && apply ? [undo(taped)] : []), back(start), h('div.aoa-room'));      // room for the keys, there all the time: nothing may move under a finger
      body.scrollTop = 0;
      body.querySelector('.aoa-missing')?.scrollIntoView({ block: 'center' });
    }
    function count() {
      const some = places.filter(begun);
      if (!some.length || !some.every(whole)) return tape(true);
      const cm = j => Math.round(10 * size(j)) / 10 * (j.way || 1);
      get({ do: 'tape', places: some.map(p => [cm(p.left), cm(p.right)]), tool: tool(), ...(again() ? { before: taped.before } : {}) }, a => answer(a.answer, []));
    }
    // Said: {left: [12, 1], right: [3, -1]}. It goes to the place that was named, or to the first that is not whole, and is read back. All whole and none named: it is not known what for, so nothing changes.
    function into(joints, place) {
      const at = place ? place - 1 : places.findIndex(p => !whole(p)), p = places[at];
      if (!p) return tape();
      for (const side in joints) p[side] = { far: String(joints[side][0]), way: joints[side][1] };
      tape(true);
      const said = side => { const j = p[side]; return j.far && `${text['tape-' + side]}: ${j.far} ${inches() ? 'in' : 'cm'} ${j.way ? text[j.way > 0 ? 'tape-wider' : 'tape-narrower'] : ''}`; };
      read([text['tape-place'].replace('{n}', at + 1), said('left'), said('right')].filter(Boolean).join('\n'));
    }
    /* Whether the roll is counted the right way round no drive tells: on an even slope every pass lies beside by the same. But whoever sits on a tractor that leans sees which side is lower. */
    let roll = null, rolled = -1e9;              // degrees, + to the right, over about a second; when it came
    const leans = () => performance.now() - rolled < 3000 && Math.abs(roll) >= LEANS;
    function lean() {
      turn++; silent(); card = lean; filling = false;
      const side = low => h('button.aoa-main.aoa-low', { onclick: () => { if (leans()) get({ do: 'tape', roll: Math.round(10 * roll) / 10, low }, a => answer(a.answer, [])); } }, text['lean-' + low]);
      body.replaceChildren(h('b.aoa-card', null, text.lean), h('p', null, text['lean-how']), h('p.aoa-little', { role: 'status' }, text['lean-little']), h('div.aoa-sides', { dir: 'ltr' }, side('left'), side('right')), back(start));
      body.scrollTop = 0; tilt();
    }
    function tilt() {
      const ok = leans(), little = body.querySelector('.aoa-little');
      if (!little) return;
      little.style.visibility = ok ? 'hidden' : ''; body.querySelectorAll('.aoa-low').forEach(b => { b.disabled = !ok; });
    }
    const measures = a => [...(tool && text.tape && a.id === 'pass-gap' && a.code !== 'tape' ? [h('button.aoa-q', { onclick: () => tape() }, text.tape)] : []),
      ...(tool && text.lean && roll !== null && ['pass-gap', 'beside-line', 'roll-zero'].includes(a.id) && !/^lean/.test(a.code) ? [h('button.aoa-q', { onclick: lean }, text.lean)] : [])];

    function start() { turn++; silent(); last = card = null; filling = false; if (first) draw(); body.scrollTop = 0; }
    function draw() {
      body.replaceChildren(h('h2', null, text.often), ...first.now.map(question), h('h2', null, text.all),
        ...first.topics.map(({ topic, all }) => {
          const list = h('div', { hidden: '' }, all.map(question));
          return [h('button.aoa-q', { 'aria-expanded': 'false', onclick: e => { list.hidden = !list.hidden; e.currentTarget.classList.toggle('on', !list.hidden); e.currentTarget.setAttribute('aria-expanded', !list.hidden); } }, text[topic]), list];
        }).flat(), ...(!mic.hidden && ears === 'far' && may() ? [h('button.aoa-q.aoa-stop', { onclick: () => { allow(false); start(); } }, text.stop)] : []));
    }
    function answer(a, others, more) {
      if (!/^(tape|lean)/.test(a.code)) card = null;
      filling = false;
      last = { id: a.id, ask: a.ask, shown: more && last ? [...last.shown, a.id] : [a.id] };
      const lead = a.lead?.length ? [h('p', null, words(a.lead)), h('ul', null, a.list.map(([mark, line]) => h('li' + (mark ? '.aoa-' + mark : ''), { dir: 'auto' }, line)))] : [];
      const arrow = ([, name, was, is, from = was, to = is]) => h('li', null, name + ': ', h('bdi', { dir: 'ltr' }, `${sided(from)} → ${sided(to)}`));
      const old = a.code === 'tape' ? again() : changed;
      const set = a.set ? [h('p', null, a.set.say), h('ul', null, a.set.all.map(arrow)), ...(apply ? [h('button.aoa-main', { onclick: () => put(a.set) }, text.set)] : [])] : [];
      const where = a.parts.length ? h('p' + (lead.length ? '.aoa-where' : ''), way(a), words(a.parts)) : null;       // with the tape: what has to be right first
      const undone = a.back && old && apply ? undo(old) : null;
      body.replaceChildren(h('div.aoa-a', { role: 'status' }, h('b', way(a), card ? text[card === tape ? 'tape' : 'lean'] : a.ask), lead,
        ...(card === tape ? [where, set, undone] : [set, undone, where]), ...(a.parts.length || !card ? [h('button.aoa-main' + (set.length ? '.aoa-no' : ''), { onclick: () => follow(a) }, text.show)] : []),
        ...(aloud ? [h('button.aoa-main.aoa-no.aoa-say', { onclick: () => reading ? silent() : read(spelt(a)) }, drawn(SOUND), text.read)] : [])), ...measures(a),
        ...(others.length ? [h('h2', null, text.other), ...others.map(question)] : []), back());
    }
    const steers = () => !!(state() || {}).steer;
    // The driver touched it: now, and only now, something is set.
    async function put(set) {
      const all = Object.fromEntries(set.all.map(([n, , , is]) => [n, is])), old = Object.fromEntries(set.all.map(([n, , was]) => [n, was]));
      // The program lets go of the steering when the implement is changed. That must not happen by surprise.
      if ('tape' in set && steers()) return tell('tape-steers', h('button.aoa-main', { onclick: () => put(set) }, text.set));
      try { await apply(all); } catch { return tell('failed'); }
      if ('tape' in set) { taped = { before: set.tape, old, now: all['tool.offset'] }; places = blank(); card = null; filling = false; return tell('tape-did', undo(taped)); }      // the new passes are measured anew
      changed = { before: set.off, old: { ...old, ...changed?.old } }; drove = new Drive(); at = -1e9;
      tell('set-did', undo(changed));
    }
    const undo = was => h('button.aoa-main.aoa-no', { onclick: async () => {
      if (was === taped && steers()) return tell('tape-steers', undo(was));
      try { await apply(was.old); } catch { return tell('failed', undo(was)); }
      if (was === taped) { taped = null; places = blank(); } else { changed = null; drove = new Drive(); at = -1e9; }
      start();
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
      card = null; filling = false;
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

    let typing = input;                          // where the keys write
    function type(c) {
      const a = typing.selectionStart, b = typing.selectionEnd;
      if (c === null) typing.setRangeText('', a === b ? Math.max(0, a - 1) : a, b, 'end');
      else if (typing.value.length < typing.maxLength) typing.setRangeText(c, a, b, 'end');
      typing.dispatchEvent(new Event('input'));
    }
    function board(digits) {
      const rows = digits ? ['12345', '67890'] : LETTERS[lang()] || LATIN, key = (label, act, cls) => h('button' + (cls || ''), { onpointerdown: e => { e.preventDefault(); act(); } }, label);
      const split = r => r.includes(' ') ? r.split(' ') : [...r];
      keys.className = rows.length > 4 ? 'many' : '';
      // A vowel sign alone needs something to sit on.
      keys.replaceChildren(...rows.map(r => h('div', null, split(r).map(c => key(/^\p{M}$/u.test(c) ? '◌' + c : c, () => type(c))))),
        digits ? h('div', null, key('⌫', () => type(null), '.wide'), key(',', () => type(',')), key('✓', () => typing.blur(), '.wide.ok')) : h('div', null, key('⌫', () => type(null), '.wide'), key(' ', () => type(' '), '.space'), key('?', () => type('?')), key('✓', find, '.wide.ok')));
      keys.hidden = false;
    }
    const unboard = () => { keys.hidden = true; };
    input.addEventListener('focus', () => { typing = input; board(); });
    input.addEventListener('blur', unboard);
    input.addEventListener('keydown', e => { if (e.key === 'Enter' && !e.isComposing) find(); });

    function open(then) {
      note.hidden = true; panel.hidden = false; button.setAttribute('aria-expanded', 'true'); dot(); wake(); last = card = null; filling = false;
      panel.dir = note.dir = rtl() ? 'rtl' : 'ltr';
      input.value = ''; row.hidden = NO_KEYS.includes(lang()); mic.hidden = calls.hidden = quiet.hidden = true;
      first = null; body.replaceChildren(); ready(); load(then);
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
    function knows(a) { text = a.panel; ears = a.speak || null; short = a.deaf || null; aloud = !!a.aloud; earsIn = lang(); }
    function shut() { turn++; silent(); clearTimeout(warm); warm = null; release(false); input.blur(); keys.hidden = true; panel.hidden = true; button.setAttribute('aria-expanded', 'false'); rest(); clearTimeout(leave); leave = setTimeout(sleep, KEEP); }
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
    return { open: () => open(), drive(sample) {
      drove?.add(sample);
      if (!Number.isFinite(sample.roll)) return;
      const now = performance.now();
      roll = roll === null || now - rolled > 1000 ? sample.roll : roll + (sample.roll - roll) * 0.1; rolled = now;
      if (card === lean) tilt();
    }, close() { shut(); note.hidden = true; } };
  }
  return { mount };
})();
