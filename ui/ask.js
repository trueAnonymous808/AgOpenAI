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
   });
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
  const LONGEST = 15000, SHORTEST = 500, REST = 300;      // ms; the last word often ends after the finger has left
  const KIND = 'audio/webm;codecs=opus', KEPT = 'aoa-speech';
  const kept = { may() { try { return { yes: true, no: false }[localStorage.getItem(KEPT)] ?? null; } catch { return null; } },
    allow(yes) { try { localStorage.setItem(KEPT, yes ? 'yes' : 'no'); } catch { /* asked again next time */ } } };

  function mount({ box, button, call, lang, rtl, state, page, may = kept.may, allow = kept.allow }) {
    let text = {}, first = null, turn = 0;       // turn: an answer that comes after the next question is dropped
    const title = h('b'), body = h('div.aoa-body'), close = h('button.aoa-x', { onclick: shut }, '✕');
    const input = h('input', { type: 'search', maxlength: 300, autocomplete: 'off', spellcheck: 'false' });
    const go = h('button', { onclick: find }, drawn(LENS)), row = h('div.aoa-ask', null, input, go);
    const label = h('span'), mic = h('button.aoa-mic', { hidden: '', onpointerdown: press, onpointerup: () => release(true), onpointercancel: () => release(false),
      oncontextmenu: e => e.preventDefault() }, drawn(MIC), label);
    let talk = null;                             // the recording that is being made
    let ears = null;                             // who hears it: 'here' the machine itself, 'far' the internet
    const panel = h('section', { id: 'aoa-panel', hidden: '' }, h('div.aoa-head', null, title, close), mic, row, body);
    const note = h('div', { id: 'aoa-note', hidden: '', role: 'status' }), keys = h('div', { id: 'aoa-keys', hidden: '', dir: 'ltr' });
    box.append(panel, note); document.body.append(keys);

    async function get(request, show) {
      const mine = ++turn;
      let answer = null;
      try { answer = await call({ ...request, lang: lang(), state: state() || {} }); if (!answer || answer.error) throw answer; }
      catch { if (mine === turn) body.replaceChildren(h('p', null, text.failed || 'The helper does not answer now.'), first ? back() : ''); return; }
      if (mine === turn) { show(answer); body.scrollTop = 0; }
    }
    const tell = (code, ...more) => { turn++; body.replaceChildren(h('p', { role: 'status' }, text[code]), ...more, back()); body.scrollTop = 0; };

    /* Speaking: the microphone is open only while the button is held, and nothing goes to the internet before the driver has agreed.
       Where the machine hears by itself nothing goes out at all, and nothing is asked. */
    async function hasMic() {
      try { return MediaRecorder.isTypeSupported(KIND) && (await navigator.mediaDevices.enumerateDevices()).some(d => d.kind === 'audioinput'); } catch { return false; }
    }
    // Plugged in or pulled out while the panel is open, or found only now by a browser that has just started.
    async function look() { const a = first, is = !!ears && await hasMic(); if (first && first === a && !talk) mic.hidden = !is; }
    navigator.mediaDevices?.addEventListener('devicechange', look);
    function light(on) { mic.classList.toggle('on', on); label.textContent = text[on ? 'listen' : 'say']; }
    function consent() {
      tell('consent', h('button.aoa-main', { onclick: () => { allow(true); tell('hold'); } }, text.yes), h('button.aoa-main.aoa-no', { onclick: () => { allow(false); start(); } }, text.no));
    }
    async function press(e) {
      if (e.button || talk) return;
      e.preventDefault();
      input.blur();
      if (ears === 'far' && may() !== true) return consent();
      try { mic.setPointerCapture(e.pointerId); } catch { /* the finger has left already */ }
      const mine = talk = { parts: [], since: 0, wanted: false };
      turn++;                                    // an answer on its way is not wanted any more
      try { mine.stream = await navigator.mediaDevices.getUserMedia({ audio: { channelCount: 1, echoCancellation: false } }); }
      catch { if (talk === mine) { talk = null; tell('nomic'); } return; }
      if (talk !== mine) return silence(mine);   // let go before the microphone was ready
      try {
        mine.rec = new MediaRecorder(mine.stream, { mimeType: KIND, audioBitsPerSecond: 32000 });
        mine.rec.ondataavailable = d => mine.parts.push(d.data);
        mine.rec.onstop = () => send(mine);
        mine.rec.start();
      } catch { talk = null; silence(mine); return tell('nomic'); }
      mine.since = performance.now();
      mine.end = setTimeout(() => release(true), LONGEST);
      light(true);
    }
    const silence = t => t.stream?.getTracks().forEach(track => track.stop());
    function release(wanted) {
      const mine = talk;
      if (!mine) return;
      talk = null;
      clearTimeout(mine.end);
      light(false);
      const long = mine.rec && performance.now() - mine.since >= SHORTEST;
      mine.wanted = wanted && long;
      if (mine.wanted) body.replaceChildren(h('p', { role: 'status' }, text.wait));
      else if (wanted) tell('hold');
      if (mine.rec) setTimeout(() => { if (mine.rec.state !== 'inactive') mine.rec.stop(); silence(mine); }, mine.wanted ? REST : 0);
    }
    function send(mine) {
      silence(mine);
      if (talk === mine) release(true);          // the microphone was pulled out: what there is counts
      if (!mine.wanted || panel.hidden || talk) return;
      const sound = new Blob(mine.parts, { type: 'audio/webm' }), asked = turn;
      (ears === 'here' ? wav(sound) : Promise.resolve(sound)).then(coded).then(
        text64 => { if (asked === turn && !panel.hidden && !talk) get({ do: 'hear', sound: text64 }, heard); }, () => { if (asked === turn) tell('nothing'); });
    }
    const coded = blob => new Promise((yes, no) => { const r = new FileReader(); r.onload = () => yes(r.result.split(',')[1]); r.onerror = no; r.readAsDataURL(blob); });
    // The machine's own recogniser reads plain WAV: 16 kHz, 16 bit.
    async function wav(blob) {
      const all = (await new OfflineAudioContext(1, 1, 16000).decodeAudioData(await blob.arrayBuffer())).getChannelData(0).subarray(0, 16 * 16000);
      const out = new DataView(new ArrayBuffer(44 + all.length * 2)), put = (at, word) => [...word].forEach((c, i) => out.setUint8(at + i, c.charCodeAt(0)));
      put(0, 'RIFF'); out.setUint32(4, 36 + all.length * 2, true); put(8, 'WAVEfmt '); out.setUint32(16, 16, true); out.setUint16(20, 1, true); out.setUint16(22, 1, true);
      out.setUint32(24, 16000, true); out.setUint32(28, 32000, true); out.setUint16(32, 2, true); out.setUint16(34, 16, true); put(36, 'data'); out.setUint32(40, all.length * 2, true);
      all.forEach((x, i) => out.setInt16(44 + i * 2, Math.max(-1, Math.min(1, x)) * 32767, true));
      return new Blob([out]);
    }
    function heard(a) {
      // Without the internet the ready questions are still there.
      if (a.sorry) return tell(text[a.sorry] ? a.sorry : 'failed', ...(['offline', 'used-up'].includes(a.sorry) ? first.now.map(question) : []));
      input.value = a.heard;                     // to put right what was heard wrong
      found(a);
      body.prepend(h('p.aoa-heard', { dir: 'auto' }, a.heard));
    }

    const question = q => h('button.aoa-q', { ...way(q), onclick: () => get({ do: 'answer', id: q.id }, a => answer(a.answer, [])) }, q.ask);
    const back = () => h('button.aoa-q', { onclick: start }, '‹ ' + (text.back || ''));

    function start() { turn++; if (first) draw(); body.scrollTop = 0; }
    function draw() {
      body.replaceChildren(h('h2', null, text.often), ...first.now.map(question), h('h2', null, text.all),
        ...first.topics.map(({ topic, all }) => {
          const list = h('div', { hidden: '' }, all.map(question));
          return [h('button.aoa-q', { 'aria-expanded': 'false', onclick: e => { list.hidden = !list.hidden; e.currentTarget.classList.toggle('on', !list.hidden); e.currentTarget.setAttribute('aria-expanded', !list.hidden); } }, text[topic]), list];
        }).flat(), ...(!mic.hidden && ears === 'far' && may() ? [h('button.aoa-q.aoa-stop', { onclick: () => { allow(false); start(); } }, text.stop)] : []));
    }
    function answer(a, others) {
      const lead = a.lead?.length ? [h('p', null, words(a.lead)), h('ul', null, a.list.map(([mark, line]) => h('li' + (mark ? '.aoa-' + mark : ''), { dir: 'auto' }, line)))] : [];
      body.replaceChildren(h('div.aoa-a', { role: 'status' }, h('b', way(a), a.ask), lead, h('p' + (lead.length ? '.aoa-where' : ''), way(a), words(a.parts)),
        h('button.aoa-main', { onclick: () => follow(a) }, text.show)),
        ...(others.length ? [h('h2', null, text.other), ...others.map(question)] : []), back());
    }
    function find() {
      const asked = input.value.trim();
      input.blur(); keys.hidden = true;
      // Not opened yet, or that failed: first its texts and lists, then the question.
      if (!first) return load(asked ? find : null);
      if (!asked) return start();
      get({ do: 'find', text: asked }, found);
    }
    function found(a) {
      if (a.answer) return answer(a.answer, a.hits);
      body.replaceChildren(...(a.hits.length ? [h('h2', null, text.meant), ...a.hits.map(question)] : [h('p', null, text.none)]), back());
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

    function open() {
      note.hidden = true; panel.hidden = false; button.setAttribute('aria-expanded', 'true'); dot();
      panel.dir = note.dir = rtl() ? 'rtl' : 'ltr';
      input.value = ''; row.hidden = NO_KEYS.includes(lang()); mic.hidden = true;
      first = null; body.replaceChildren(); load();
    }
    function load(then) {
      get({ do: 'open' }, async a => {
        const mine = turn;
        first = a; text = a.panel; ears = a.speak || null; light(false); title.textContent = text.title; input.placeholder = text.type;
        go.setAttribute('aria-label', text.go); close.setAttribute('aria-label', text.close); button.setAttribute('aria-label', text.title);
        then ? then() : draw();
        mic.hidden = !(ears && await hasMic()) || first !== a;
        if (!mic.hidden && mine === turn && !then) draw();
      });
    }
    function shut() { turn++; release(false); input.blur(); keys.hidden = true; panel.hidden = true; button.setAttribute('aria-expanded', 'false'); }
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
    // A busy machine's browser may find its microphone late, and does not always tell: looked for again while the panel is open without it.
    setInterval(() => { dot(); if (!panel.hidden && ears && mic.hidden) look(); }, 3000);
    button.classList.add('aoa-button');
    button.addEventListener('click', () => panel.hidden ? open() : shut());
    return { open, close() { shut(); note.hidden = true; } };
  }
  return { mount };
})();
