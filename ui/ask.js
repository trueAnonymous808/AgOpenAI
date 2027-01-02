'use strict';
/* The panel behind Agronika's button. It knows nothing of AgOpenOS: whoever puts it on a page says how.

   const ask = AgOpenAI.mount({
     box,                      // the element it lies over, such as AgOpenOS's <main>
     button,                   // gets Agronika's sign, whatever stands on it before
     call: async request => answer,    // to the service; throws when there is no answer
     lang: () => 'hu', rtl: () => false,
     state: () => ({...}),     // see service/aoa/rules.py and findings.py; also looked at every few seconds, for the dot on the button
     page: name => {},         // opens a page: 'program', 'wifi', ...
     may: () => true, allow: yes => {},   // whether speech may go over the internet (null: not asked yet), and to keep the answer.
                               // Without them the browser keeps it.
     // With drive.js on the page, too, it can say what is wrong with the steering, and what would serve it better:
     tuned: () => ({gain, minPwm, maxPwm, hold, integral, wheelbase, offset, dead, rate, centre, method}),       // what is set and learnt now, see drive.js
     apply: async all => {},   // sets {proportionalGain: 24, ...}; called only when the driver touches the button for it
     // With this, too, the driver can measure the joints of three passes with a tape, and it works out how far beside the implement runs; apply then gets {'tool.offset': 0.04} (m):
     tool: () => ({offset, overlap, turns}),       // what is set for the implement (m, + to the right, + overlap), and whether it is a reversible plough
     // With these two the driver can have things done, by a word, by typing or at a touch (deeds.js in the program's page, docs/PLAN-DEEDS.md):
     act: async (id, {cm, until}) => ({done, was, why, said, name, cm, id, few, stopped, idle, ended, contour, turning, bare, before}),
     now: () => ({steer: true, sections: false, ...}),       // how it is this moment, null when the program does not say; asked twice a second while the panel shows it
   });
   ask.drive(sample);          // what the program draws, ten times a second: see add() in drive.js
   ask.close();                // for example when the machine shuts down

   Text goes in as text everywhere, never as markup. */
const AgOpenAI = (() => {
  // The terminal's keyboard has a to z. The search does not mind missing accents, but other alphabets need letters of their own.
  // Serbian is written in two ways; what the understanding was taught is in Latin letters.
  const SERBIAN = Object.fromEntries([...'абвгдђежзијклљмнњопрстћуфхцчџш'].map((c, i) => [c, 'a b v g d đ e ž z i j k l lj m n nj o p r s t ć u f h c č dž š'.split(' ')[i]]));
  const latin = text => text.replace(/[а-џ]/gi, c => { const to = SERBIAN[c.toLowerCase()] ?? c; return c === c.toLowerCase() ? to : to[0].toUpperCase() + to.slice(1); });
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
  const KEYS = 'M3.5 6.5h17a1 1 0 0 1 1 1v9a1 1 0 0 1-1 1h-17a1 1 0 0 1-1-1v-9a1 1 0 0 1 1-1zM6.5 10h.01M10 10h.01M14 10h.01M17.5 10h.01M8 14h8';
  // What takes a deed back, where something does; and the question that says why it may have been refused.
  const BACK = Object.fromEntries([['steer-on', 'steer-off'], ['sections-on', 'sections-off'], ['turns-on', 'turns-off'], ['contour-on', 'contour-off'], ['headland-on', 'headland-off'], ['line-left', 'line-right'],
    ['line-next', 'line-before'], ['night', 'day'], ['sim-on', 'sim-off'], ['sim-go', 'sim-stop'],
    ['section-on', 'section-off'], ['pick-on', 'pick-off'], ['tram-on', 'tram-off'], ['zoom-in', 'zoom-out'], ['flat', 'deep']].flatMap(([a, b]) => [[a, b], [b, a]]));
  const WHY = { 'steer-on': 'no-steer', 'sections-on': 'sections', 'turns-on': 'no-turn', 'turn-left': 'no-turn', 'turn-right': 'no-turn', 'line-left': 'choose-line', 'line-right': 'choose-line', 'line-here': 'choose-line',
    'line-next': 'choose-line', 'line-before': 'choose-line', 'contour-on': 'contour', 'headland-on': 'headland', 'line-zero': 'choose-line' };
  const LOOKS = ['steer-on', 'sections-on'];           // why these do not go is looked for on the tractor
  const COUNTED = /^(section-(on|off)|skip)$/;         // the number says which one, or how many: no centimetres
  const AWAKE = 250, LATE = 8000, SOON = 1500, SLOW = 800, FRESH = 500, TWICE = 400, CAME = 600, BROUGHT = 1000, DUMB = 8000, NEAR = 90;    // ms, and pixels: what was understood later than that after it was said is asked back; the page of the program has to begin with it by then; an answer that takes longer is waited for with a word; between two looks at how it is; two touches that are one; what came up by itself takes no touch for so long; how near two touches are to each other
  // Agronika's sign: an A whose sides are two rows that run to the horizon, and between them the bars of a voice.
  const SIGN = ['M7 40 21.3 9.7a3 3 0 0 1 5.4 0L41 40', 'M17.5 40v-6', 'M24 40V22', 'M30.5 40v-6'];
  const LENS = 'M10.5 17a6.5 6.5 0 1 0 0-13 6.5 6.5 0 0 0 0 13zM15.5 15.5 21 21';
  const SOUND = 'M4 9.5v5h3.5L12 18.5v-13L7.5 9.5zM15.5 9a4 4 0 0 1 0 6M18 6.5a8 8 0 0 1 0 11', QUIET = 'M7 7h10v10H7z';
  const MIC = 'M12 3a3 3 0 0 0-3 3v5a3 3 0 0 0 6 0V6a3 3 0 0 0-3-3zM6 11a6 6 0 0 0 12 0M12 17v4M9 21h6';
  const ROWS = [8, 7, 8], PINS = 'aoa-fit';     // the big plug of the box as one sees it; where it stays what the driver has on the tractor
  const STALE = 2 * 3600e3;                      // ms: older numbers of a tape are not this field's any more
  const LEANS = 3;                               // degrees: from there on anybody can say which side is lower (service/aoa/helper.py)
  const RATE = 16000, LONGEST = 15 * RATE, DONE = 28, UNSURE = 95, PATIENT = 190, SPOKE = 5, PLAIN = 3, LATER = 12, BEFORE = 62;     // numbers of 32 ms: silent after the question, after what may have been the cab's noise, before it; a word, and how plain it has to be; how sure it is of the name still grows
  const CLEAR = 0;                               // so sure it has to be of the name while it reads aloud: its own voice is in the microphone, too (docs/PLAN-VOICE.md)
  const PAUSE = 0.25, SOFT = 0.15;                // s between two sentences; how loud it reads on while it is not sure whether it was called
  const PATIENCE = 4000, KEEP = 600000;           // ms for working out what is meant; how long that stays ready with the panel closed
  const KIND = 'audio/webm;codecs=opus', HERE = document.currentScript?.src || location.href;       // listen.js and agronika.json lie beside this file
  // What the driver has agreed to: 'speech', the internet may hear the question; 'name', the microphone may stay open for the name.
  const kept = { may(what = 'speech') { try { return { yes: true, no: false }[localStorage.getItem('aoa-' + what)] ?? null; } catch { return null; } },
    allow(yes, what = 'speech') { try { localStorage.setItem('aoa-' + what, yes ? 'yes' : 'no'); } catch { /* asked again next time */ } } };
  // Her figure on the screen (pet.js): which one, or 'none'. Whoever never chose has the bird.
  const FIGURE = { which() { try { return localStorage.getItem('aoa-figure') || 'bird'; } catch { return 'bird'; } }, keep(which) { try { localStorage.setItem('aoa-figure', which); } catch { /* until the page is opened anew */ } } };
  const script = name => new Promise((yes, no) => { const s = h('script', { src: new URL(name, HERE) }); s.onload = yes; s.onerror = no; document.head.append(s); });

  function mount({ box, button, call, lang, rtl, state, page, may = kept.may, allow = kept.allow, tuned = () => ({}), apply, tool = null, act = null, now = () => null, where = async () => null }) {
    let text = {}, first = null, turn = 0;       // turn: an answer that comes after the next question is dropped
    const title = h('b'), body = h('div.aoa-body'), close = h('button.aoa-x', { onclick: shut }, '✕');
    const input = h('input', { type: 'search', maxlength: 300, autocomplete: 'off', spellcheck: 'false' });
    const go = h('button', { onclick: find }, drawn(LENS)), row = h('div.aoa-ask', null, input, go);
    const label = h('span'), mic = h('button.aoa-mic', { hidden: '', onclick: press }, drawn(MIC), label);
    // The service hears one thing at a time, and says nothing while it does.
    let hearing = 0;
    const plain = call;
    call = async q => { if (q.do !== 'hear') return plain(q); hearing++; try { return await plain(q); } finally { hearing--; } };
    const calls = h('button.aoa-q.aoa-calls', { hidden: '', onclick: byName }), quiet = h('p.aoa-quiet', { hidden: '' }), sign = drawn(MIC);
    sign.classList.add('aoa-ear');
    let talk = null, asking = null;              // the question that is being spoken; the call by name that the machine is looking at
    let ears = null, earsIn = null, short = null;      // who hears it: 'here' the machine itself, 'far' the internet; in which language; why nobody does now
    let aloud = false, reading = null;           // the machine has a voice for this language; what is being read aloud
    // Talking comes first: the row for typing is a touch away, or stands there when nobody can hear.
    let typed = false;
    const type_ = h('button.aoa-keyed', { hidden: '', onclick: () => { typed = !typed; arrange(); if (typed) input.focus(); } }, drawn(KEYS)), foot = h('div.aoa-foot', null, mic, type_);
    const field = h('canvas.aoa-field', { width: 880, height: 300, 'aria-hidden': 'true' });
    const panel = h('section', { id: 'aoa-panel', hidden: '' }, field, h('div.aoa-head', null, title, close), body, quiet, row, foot);
    const note = h('div', { id: 'aoa-note', hidden: '', role: 'status' }), keys = h('div', { id: 'aoa-keys', hidden: '', dir: 'ltr' });
    function arrange() { const can = !NO_KEYS.includes(lang()); type_.hidden = !can || mic.hidden; row.hidden = !can || !(typed || mic.hidden); type_.classList.toggle('on', typed); panel.classList.remove('aoa-unsure'); }
    box.append(panel, note); document.body.append(keys);
    let pet = null;                              // comes a moment later; without it everything else is the same
    Promise.all([script('spot.js'), script('pet.js')]).then(() => {
      pet = AgronikaPet.live({ button, panel, floor: () => keys.hidden ? innerHeight : keys.getBoundingClientRect().top, where: async names => { const of = page => names.filter(([, is]) => is.startsWith(page)); return AgronikaSpot.find(of('os:')) || (of('app:').length ? await where(of('app:')) : null); }, calm: () => calm.matches });
      pet.take(FIGURE.which());
    }, () => {});
    // The buttons that an answer names, in the order in which they are touched: as they are written on the screen, and which ones they are ("app:Field Tools").
    const onScreen = a => [...(a.lead || []), ...a.parts].filter(([, name]) => name);

    /* Its sign: the rows of a field, seen from the cab. They lie still, and bend with the voice while somebody speaks, a little while it thinks or reads aloud.
       Drawn only while something moves: the machine has more to do. */
    let bend = 0, loud = 0, moves = 0;
    const calm = matchMedia('(prefers-reduced-motion: reduce)');
    const busy = () => talk && !talk.faint ? 0.12 + loud : reading ? 0.3 : body.querySelector('.aoa-waits') ? 0.16 : 0;
    function rows(time) {
      const g = field.getContext('2d'), n = 17;
      g.clearRect(0, 0, 880, 300); g.strokeStyle = '#efdfb0'; g.lineJoin = 'round';
      for (let i = 0; i < n; i++) {
        const u = 2 * i / (n - 1) - 1;
        g.globalAlpha = 0.14 + 0.6 * (1 - Math.abs(u)) * (bend > 0.05 ? 1 : 0.65); g.lineWidth = 3.4; g.beginPath();
        for (let k = 0; k <= 36; k++) {
          const s = k / 36, far = s ** 1.7;
          g.lineTo(440 + u * (120 + far * 1080) + bend * Math.sin(Math.PI * s) * (1 - 0.6 * u * u) * (46 * Math.sin(11 * s + 2.2 * u + time * 5) + 20 * Math.sin(23 * s - 3 * u - time * 8)), 34 + far * 262);
        }
        g.stroke();
      }
    }
    function move() {
      if (moves) return;
      const step = () => {
        const to = panel.hidden ? 0 : busy();
        loud *= 0.8; bend += (to - bend) * 0.3;
        if (!to && bend < 0.01) bend = 0;
        rows(calm.matches ? 0 : performance.now() / 1000);
        moves = bend || to ? setTimeout(() => requestAnimationFrame(step), 60) : 0;
      };
      moves = 1; step();
    }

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
    // It takes long: it says so. What stood there goes, so that nothing moves under a finger.
    const slowly = mine => setTimeout(() => { if (mine === turn && text.wait) { body.replaceChildren(h('p.aoa-waits', { role: 'status' }, text.wait)); body.scrollTop = 0; } }, SLOW);
    async function get(request, show, keep, given = performance.now(), asked = null) {
      const mine = ++turn, slow = keep || request.do === 'hear' ? 0 : slowly(mine);
      silent();
      let answer = null;
      try { answer = await call({ ...request, ...(['find', 'answer', 'tape'].includes(request.do) ? sums() : {}), ...(act && request.do === 'open' ? { act: true } : {}), ...kit(), lang: lang(), state: asItIs() }); if (!answer || answer.error) throw answer; }
      catch { if (mine === turn && !keep) body.replaceChildren(h('p', null, text.failed || 'The helper does not answer now.'), first ? back() : ''); if (mine !== turn && ['hear', 'find'].includes(request.do)) still(request, given, asked); arrange(); return; } finally { clearTimeout(slow); }
      if (mine === turn) { if (['hear', 'find'].includes(request.do)) hand = false; show(answer); body.scrollTop = 0; } else owed(answer, given, asked);
    }
    /* The driver touched something else before it was understood. But an order to let go of the steering is never thrown away, however it was given and however long it took: unless the steering was off since then and somebody
       switched it on again, or it was the answer to "Shall I switch the steering off?" and "Yes" or "No" was touched there. What was done last is what is meant. A link that is quiet just then is waited for. */
    let helm = null;                             // whether it steers, and since when without a break
    function steered() { const is = act && now(); if (is && helm?.on !== !!is.steer) helm = { on: !!is.steer, since: helm ? performance.now() : -1e9 }; }
    if (act) { steered(); setInterval(steered, AWAKE); }
    // Since the order was given it had been the way that was wanted, and is not any more.
    const undone = (id, given) => { steered(); return /^steer-o/.test(id) && !!helm && helm.on !== (id === 'steer-on') && helm.since - 1.2 * AWAKE > given; };
    const atHelm = () => { const is = now(); return is ? !!is.steer : !!helm?.on; };            // as far as is known
    const owed = (a, given, asked) => void (act && a?.deed?.sure && a.deed.id === 'steer-off' && atHelm() && !(asked?.id === 'steer-off' && asked === settled) && !undone('steer-off', given) && letGo());
    const still = (request, given, asked, once = false) => { if (act && atHelm()) call({ ...request, act: true, ...kit(), lang: lang(), state: asItIs() }).then(a => owed(a, given, asked), () => { if (!once) setTimeout(still, SLOW, request, given, asked, true); }); };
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
    // Typed with Caps Lock on. One word of capitals is a name, and stays: "RTK?"
    const small = say => /\p{Lu}.*\s.*\p{Lu}/su.test(say) && !/\p{Ll}/u.test(say) ? say.toLocaleLowerCase(lang()) : say;
    const means = say => new Promise(done => {
      if (!mind) return done(null);
      const id = ++thought;
      mind.waits.set(id, done);
      setTimeout(() => { if (mind?.waits.delete(id)) done(null); }, PATIENCE);
      mind.postMessage({ id, say: small(lang() === 'sr' ? latin(say) : say), before: last?.ask || '' });
    });
    // A question in the driver's own words.
    async function wants(say, show) {
      const mine = ++turn, given = performance.now(), was = waiting(), asked = able(was), slow = card === reckons ? 0 : slowly(mine), sure = await means(say);
      clearTimeout(slow);
      if (mine !== turn) return still({ do: 'find', text: say }, given, was);
      if (card === reckons && await adding(say, true, sure)) return mine === turn ? undefined : still({ do: 'find', text: say }, given, was);
      if (mine === turn) get({ do: 'find', text: say, ...asked, ...(sure ? { sure } : {}), ...(last ? { after: last.id, shown: last.shown } : {}) }, show, false, given, was);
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
          if (!a?.sound && hearing) {            // somebody may have called: the machine listens to that first, and reads on when it was nothing
            while (hearing) await new Promise(r => setTimeout(r, 100));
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
    const live = () => { button.classList.toggle('aoa-live', !!reading || mic.classList.contains('on')); pet?.says(!!reading); };        // the bars of its sign move
    function sayer() { move(); live(); const b = body.querySelector('.aoa-say'); if (b) { b.classList.toggle('on', !!reading); b.firstChild.replaceWith(drawn(reading ? QUIET : SOUND)); } }
    // What there is to be read of an answer, a line for each piece.
    const sided = s => String(s).replace(/^◄ (.*)|^(.*) ►$/, (_, left, right) => `${left || right}, ${text[left ? 'tape-left' : 'tape-right'].toLocaleLowerCase(lang())}`);
    // What was measured stands between two signs, "1 h 40 min" or 15.50: written for the eye. The voice gets hours and minutes in words, in the right form, and the comma of the language.
    const number = (n, how) => new Intl.NumberFormat({ sr: 'sr-Latn' }[lang()] || lang(), { useGrouping: false, numberingSystem: 'latn', ...how }).format(n);
    const lasting = (n, unit) => lang() === 'ta' && unit === 'hour' ? n + ' மணி நேரம்' : number(n, { style: 'unit', unit, unitDisplay: 'long' });
    const voiced = s => s.replace(/\u2066([^\u2069]*)\u2069/g, (_, v) => v.replace(/(?<![\d.])\d+\.\d+(?![\d.])/g, n => number(n)).replace(/(\d+) (h|min)(?!\w)/g, (_, n, u) => lasting(n, u === 'h' ? 'hour' : 'minute')));
    const spelt = a => [...(a.sum?.say ? [a.sum.say] : a.lead?.length ? [clocked(a.lead).map(p => p[0]).join(''), ...a.list.map(l => l[1])].map(voiced) : []), ...(a.set ? [a.set.say, ...a.set.all.map(([, name, , is, , shown]) => `${name}: ${shown ? sided(shown) : is}`)] : []), a.parts.map(p => p[0]).join('')].filter(Boolean).join('\n');
    // The time and the day, as they are said here.
    const clocked = parts => parts.map(([t, n]) => [t.replace('{clock}', () => new Intl.DateTimeFormat(lang(), { weekday: 'long', month: 'long', day: 'numeric', hour: 'numeric', minute: '2-digit' }).format(new Date())), n]);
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
          e.stream.getTracks()[0].onended = () => pulled(e);
          net ||= Uint8Array.from(atob((await (await fetch(new URL('agronika.json', HERE))).json()).net), c => c.charCodeAt(0)).buffer;
          e.sound = new AudioContext({ sampleRate: RATE, latencyHint: 'playback' });
          await e.sound.audioWorklet.addModule(new URL('listen.js', HERE));
          e.node = new AudioWorkletNode(e.sound, 'aoa-listen', { numberOfOutputs: 0, processorOptions: { net, asked: !!talk || !waits() } });
          e.node.port.onmessage = m => { if (ear === e) hears(m.data); };
          e.sound.createMediaStreamSource(e.stream).connect(e.node);
          if (out(e)) throw Error('pulled out');
          return ear = e;
        } catch (why) { hush(e); throw why; } finally { opening = null; }
      })();
    }
    const out = e => e.stream.getTracks()[0].readyState === 'ended';
    function pulled(e) { if (ear !== e) return; release(true); hush(e); ear = null; look(); }         // what there is counts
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
      had = has;
      if (first && first === a) shown(is);           // before the microphone opens: that takes long
      if ((waits() || near()) && is && !ear && !talk) await listen().catch(() => {});
      rest();
    }
    let had = true;                              // whether there was a microphone the last time
    // By its name: it is offered where it can be, or can be ended.
    let callable = false, above = false;         // whether it can be; it stands above the tiles
    function offer(is) {
      callable = !!(is && ears === 'here' && (!deaf() || may('name')));
      // The tiles must not move under a finger: what stands above them keeps its place when it can not be for a while, and what was not there comes at the end.
      calls.hidden = !callable && !(above && calls.isConnected); calls.style.visibility = callable ? '' : 'hidden'; calls.textContent = text[may('name') ? 'name-off' : 'name']; calls.classList.toggle('on', !!may('name'));
    }
    function shown(is) {
      const why = deaf();
      if (!talk) mic.hidden = !is || !!why;
      arrange();
      quiet.hidden = !text['deaf-' + why]; quiet.textContent = text['deaf-' + why] || '';
      offer(is);
    }
    navigator.mediaDevices?.addEventListener('devicechange', look);
    function light(on) { mic.classList.toggle('on', on); label.textContent = text[on ? 'listen' : 'say']; live(); }
    const choice = (code, yes, no) => tell(code, h('button.aoa-main', { onclick: yes }, text.yes), h('button.aoa-main.aoa-no', { onclick: no }, text.no));
    function byName() {
      if (may('name')) { allow(false, 'name'); return look(); }
      choice('name-why', () => { allow(true, 'name'); start(); look(); }, start);
    }
    let ended = 0, over = -1e9;                  // when it was said, or typed; when the silence ended it
    async function press(after) {
      if (talk?.faint) { talk = null; record(false); }
      // It does not listen yet, for the microphone takes its time, or has just begun to: the finger was on its way to make it listen.
      if (talk && !(performance.now() - talk.lit > TWICE)) return;
      // And the silence has just ended it, when the finger was on its way to do that.
      if (!talk && after !== true && performance.now() - over < CAME) return;
      if (talk) return release(true);
      later = null;
      const back = reading || after === true ? 0 : JUST;           // not its own voice
      const asked = waiting();
      silent(); input.blur();
      if (ears === 'far' && may() !== true) return choice('consent', () => { allow(true); start(); press(); }, () => { allow(false); start(); });
      const mine = talk = { parts: [], count: 0, still: 0, spoke: 0, plain: 0, asked, auto: after === true, touched: after !== true };
      turn++;                                    // an answer on its way is not wanted any more
      const dumb = () => talk === mine && !mine.lit;
      setTimeout(() => { if (dumb()) label.textContent = text.wait; }, TWICE);
      // It never opens, or gives nothing: it says so. Unless the browser asks the driver just then whether it may.
      setTimeout(async () => {
        if (!dumb() || (await navigator.permissions?.query({ name: 'microphone' }).catch(() => null))?.state === 'prompt' || !dumb()) return;
        talk = null; light(false); if (ear) { hush(ear); ear = null; } tell('nomic');
      }, DUMB);
      try {
        await listen();
        if (talk !== mine) return rest();        // closed before the microphone was ready
        if (ears === 'far') { mine.rec = new MediaRecorder(ear.stream, { mimeType: KIND, audioBitsPerSecond: 32000 }); mine.rec.ondataavailable = d => { mine.sent = d.data; }; mine.rec.start(); }
      } catch { if (talk === mine) { talk = null; light(false); tell('nomic'); } return rest(); }
      if (ears === 'here') { allow(true, 'spoken'); ready(); }
      record(true, back);                        // the light comes with the first sound: from then on nothing is lost
    }
    function hears(m) {
      if ('heard' in m) {
        if (talk) return;
        // Not while the button is out of sight: then the screen is locked, or shows something else.
        if (asking || !waits() || !inSight()) return record(false);
        talk = { name: true, sure: m.heard, parts: [m.sound], count: m.sound.length, still: 0, spoke: SPOKE, plain: SPOKE, faint: !!reading, asked: waiting() };
        if (!talk.faint) called();
      } else if (talk) {
        // The sound stood still, for a call or for sleep: what was said before is as old as it is.
        const at = performance.now(); if (at - talk.came > SOON) talk.old ||= talk.came; talk.came = at;
        if (!talk.parts.length && !talk.faint) { light(true); talk.lit = at; }
        talk.parts.push(m.sound); talk.count += m.sound.length;
        loud = Math.max(loud, Math.min(1, 7 * Math.sqrt(m.sound.reduce((sum, x) => sum + x * x, 0) / m.sound.length))); move();
        if (talk.name && talk.parts.length <= LATER) talk.sure = Math.max(talk.sure, m.sure);
        if (talk.faint) {
          if (talk.sure > CLEAR) called(); else if (talk.parts.length > LATER) { talk = null; record(false); return resume(); }
        }
        if (m.voice > 0) { talk.still = 0; talk.spoke++; if (m.voice > PLAIN) talk.plain++; } else talk.still++;
        if (talk.count >= LONGEST || talk.still >= (talk.plain >= SPOKE ? DONE : talk.past ? Infinity : talk.spoke >= SPOKE ? UNSURE : PATIENT)) release(true, true);
      } else asking?.more.push(m);
    }
    function called() { talk.faint = false; talk.lit = performance.now(); button.classList.add('aoa-hears'); light(true); softly(true); }
    function release(wanted, silence) {
      const mine = talk;
      if (!mine) return;
      talk = null; ended = mine.ended = mine.old || performance.now();
      if (silence && !mine.name && mine.spoke >= SPOKE) over = performance.now();
      if (!mine.name && mine.asked !== waiting()) mine.asked = null;              // the question that it would have answered is gone
      light(false); button.classList.remove('aoa-hears');
      if (mine.name && wanted) return named(mine);
      if (mine.name) softly(false);
      record(false);
      if (mine.rec) { mine.rec.onstop = () => { if (mine.go) ask(mine, new Blob([mine.sent], { type: 'audio/webm' })); rest(); }; }
      mine.go = wanted && mine.spoke >= SPOKE;
      if (mine.go && mine.touched) drop();       // said once more, with the button
      // "Shall I ...?" stays until it is known what was said, and when nothing was.
      if (mine.asked && waiting()) body.querySelector('.aoa-shall').classList.toggle('aoa-waits', mine.go);
      else if (mine.go) body.replaceChildren(h('p.aoa-waits', { role: 'status' }, text.wait));
      else if (wanted) tell('nothing');
      move();
      if (mine.rec) mine.rec.stop();
      else { if (mine.go) ask(mine, wav(mine.parts)); rest(); }
    }
    function ask(mine, sound) {
      const asked = turn;
      Promise.all([coded(sound), first ? null : coming]).then(([text64]) => {
        if (asked !== turn || panel.hidden || talk || !first) return still({ do: 'hear', sound: text64 }, mine.ended, mine.asked);
        if (!body.querySelector('.aoa-shall')) body.replaceChildren(h('p.aoa-waits', { role: 'status' }, text.wait));           // the menu was drawn meanwhile
        get({ do: 'hear', sound: text64, ...able(mine.asked) }, a => { ended = mine.ended; over = -1e9; heard(a); }, false, mine.ended, mine.asked);             // what is touched now was not for the end of it
      }, () => { if (asked === turn) tell('nothing'); });
    }
    /* The listener thinks that it was called. The machine's recogniser looks whether that is so; if not, nothing is shown at all. */
    // The name was hardly to be heard: then only a question that the helper knows opens it, not what somebody says to somebody else.
    async function known(a) {
      wake(); clearTimeout(leave); if (panel.hidden) leave = setTimeout(sleep, KEEP);
      a.sure = await means(a.heard);
      return !!a.sure && a.need <= Math.max(0, ...a.sure.filter(([what]) => !['unknown', 'more', 'same'].includes(what)).map(([, share]) => share));
    }
    /* The driver touched something else: what was taken for a call is not wanted any more. */
    function drop() { if (!asking) return; asking.dropped = true; asking = null; if (!talk) { record(false); rest(); } softly(false); }
    async function letGo() {
      let r = null;
      try { r = await act('steer-off', { cm: null, until: Date.now() + SOON }); } catch { /* the program's page is gone */ }
      if (first) tiles();
      if (r?.done) return;
      const no = () => { if (first) below(`${first.deeds.tiles.steer}: ${first.deeds.text[r?.why] || first.deeds.text.failed}`); };
      if (panel.hidden) risen(() => { draw(); no(); }); else if (first) no(); else coming.then(no);
    }
    async function named(mine) {
      asking = mine; mine.more = [];             // what is said meanwhile is not lost
      let a = null;
      try { a = await call({ do: 'hear', called: true, sure: mine.sure, sound: await coded(wav(mine.parts)), ...able(mine.asked), ...kit(), lang: lang(), state: asItIs() }); if (a?.need && !await known(a)) a = null; } catch { a = null; /* not sure, so nothing */ }
      if (asking === mine) asking = null;
      if (mine.dropped) return a?.called ? owed(a, mine.ended, mine.asked) : undefined;
      // The button was touched in between, or it was listening for the answer to "Shall I ...?" anyway. What was said before that counts, as long as nothing was said since.
      if (talk && !(a?.called && a.heard && (talk.auto || talk.spoke < SPOKE))) return;
      if (mine.asked && waiting() !== mine.asked) { if (a?.yes || a?.no) a = null; else if (a?.deed) a.deed.sure = false; }        // the question is closed by now: no answer to it does anything
      const ok = waits() && inSight(), rang = a?.called || !ok ? -1 : mine.more.findIndex(m => m.rang);
      if (rang >= 0) return anew(mine.more, rang);
      if (!a?.called || !ok) { softly(false); if (talk) return; record(false); rest(); return resume(); }
      if (talk) release(false);
      ended = mine.ended;                        // the order was given then, and not when the button was touched
      silent();
      if (a.heard) {
        const next = mine.more.findIndex(m => m.rang);           // called once more, while this was looked at: that is done after it
        if (next < 0) { record(false); rest(); }
        hand = false;
        const does = panel.hidden || !first ? risen(() => heard(a), () => owed(a, mine.ended, mine.asked)) : (turn++, heard(a));
        if (next >= 0 && !talk) anew(mine.more, next);
        return does;
      }
      // The name alone: now the question. What stands there stays, for it may be about that. The microphone may have been pulled out meanwhile.
      if (!ear) return panel.hidden ? risen(() => { draw(); press(true); }) : press(true);
      talk = { parts: [], count: 0, still: 0, spoke: 0, plain: 0, asked: waiting(), past: true, lit: performance.now() };
      if (panel.hidden) risen(); else { turn++; light(true); }
      // The silence until now was spent waiting: it has the full time from now on.
      const voice = mine.more.findIndex(m => m.voice > 0);
      if (voice >= 0) mine.more.slice(Math.max(0, voice - LATER)).forEach(m => { if (talk) hears(m); });
      if (talk) { talk.past = false; patient(); }
    }
    function patient() { if (talk && talk.plain < SPOKE) talk.still = 0; }
    // That was no call, but while it was being looked at somebody did call: from there on it goes as if that had been the first time.
    function anew(more, at) {
      const before = more.slice(Math.max(0, at - BEFORE + 1), at + 1).map(m => m.sound), sound = new Float32Array(before.reduce((n, s) => n + s.length, 0));
      before.reduce((n, s) => (sound.set(s, n), n + s.length), 0);
      talk = { name: true, sure: more[at].sure, parts: [sound], count: sound.length, still: 0, spoke: SPOKE, plain: SPOKE, faint: false, asked: waiting() };
      called();
      more.slice(at + 1).forEach(hears);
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
    // The answer to "Shall I ...?" was not understood: it says so and listens once more. After that the question only stands there, to be touched.
    // After "Shall I ...?" was read it listens for the answer. When somebody seemed to call it just then, it does so when that turned out to be nothing.
    let later = null;
    function resume() { const go = later; later = null; go?.(); }
    function expect(mine, box) {
      if (mine !== turn || !box.isConnected || panel.hidden || !keys.hidden) return;             // nor does it listen to somebody who types
      if (talk) later = () => expect(mine, box); else press(true);
    }
    async function pardon() {
      const mine = turn, box = body.querySelector('.aoa-shall');
      box.classList.remove('aoa-waits');
      if (pending.pardon) return;
      pending.pardon = true;
      hand = false; box.firstChild.after(h('p', null, text.nothing)); rises();
      await read(text.nothing);
      expect(mine, box);
    }
    function heard(a) {
      // One short word that is neither yes nor no nor an order is no question either (\P{Lo}: in writings without small and capital letters a whole question may be as short).
      if (waiting() && (a.sorry === 'nothing' || !a.sorry && !a.no && !a.deed && /^\P{Lo}{0,8}$/u.test(a.heard) && !/\s/.test(a.heard))) return void pardon();
      // Without the internet the ready questions are still there.
      if (a.sorry) { const code = text[a.sorry] ? a.sorry : 'failed'; tell(code, ...(['offline', 'used-up'].includes(a.sorry) ? first.now.map(question) : [])); return read(text[code]); }
      // What was measured may be said, too: it goes to its place on the card. Anything else is a question.
      if (card === reckons && !a.asked && !a.deed && !a.no) {
        const mine = turn;
        return void adding(a.heard).then(done => { if (!done && mine === turn) heard({ ...a, asked: true }); });
      }
      if (filling && !a.asked) {
        const mine = turn, on = b => { if (mine === turn) b?.joints ? into(b.joints, b.place) : heard({ ...a, asked: true }); };
        return void call({ do: 'tape', said: a.heard, lang: lang(), state: asItIs() }).then(on, () => on(null));
      }
      if (document.activeElement !== input) input.value = a.heard;             // to put right what was heard wrong
      if (warm) ready();
      if (a.no) return start();
      if (a.deed) return order(a.yes ? { ...a.deed, yes: true } : a.deed, a.heard, true);
      if (a.fit) { told(a); return read(a.say); }
      // Heard badly: that comes first, and what was only half understood is not read out.
      const mine = turn, put = b => { found(b); if (b.fit) return read(b.say); body.prepend(said(a.heard), ...(a.dim ? [h('p.aoa-dim', { role: 'status' }, text.dim)] : [])); read(a.dim ? [text.dim, ...(b.answer ? [spelt(b.answer)] : [])].join('\n') : b.answer ? spelt(b.answer) : offered(b)); };
      if (!mind) return put(a);
      // The words are there: now what they mean. If that fails, what the service found by the words stays.
      (a.sure ? Promise.resolve(a.sure) : means(a.heard)).then(sure => { if (mine === turn) sure ? get({ do: 'find', text: a.heard, ...able(null), sure, ...(last ? { after: last.id, shown: last.shown } : {}) }, put) : put(a); });
    }

    // What was heard, to be put right with the keys when it was heard wrong.
    const said = heard => h('p.aoa-heard', { dir: 'auto', onclick: () => { if (NO_KEYS.includes(lang())) return; typed = true; arrange(); input.value = heard; input.focus(); } }, heard);

    /* What the driver wants done. The service only says what it was; it is done by the program's page (deeds.js), and what is told here is what the program tells back. */
    let pending = null, settled = null;          // "Shall I ...?": as long as that stands there; the one whose "Yes" or "No" was touched
    const waiting = () => !panel.hidden && body.querySelector('.aoa-shall') ? pending : null;
    const asItIs = () => { const at = act && now(); return { ...(state() || {}), ...(at ? { contour: !!at.contour } : {}), ...(at && 'simSpeed' in at ? { sim: !!at.sim, simSpeed: at.simSpeed } : {}), ...(at?.view ? { view: true } : {}) }; };      // with what the tiles know, too
    // With the card of a sum that stands there: "say that again" is not to empty it.
    const able = asked => ({ ...(act ? { act: true, ...(asked ? { asked } : {}) } : {}), ...(card === reckons && adds ? { stood: { id: adds.id, values: adds.values } } : {}) });
    const long = cm => `\u2066${inches() ? +(cm / 2.54).toFixed(1) + ' in' : +cm.toFixed(1) + ' cm'}\u2069`;
    const filled = (what, id, cm) => cm > 0 ? what.replace('{n}', COUNTED.test(id) ? `\u2068${cm}\u2069` : long(cm)) : what.replace(/[\s:：]*\{n\}/, '');
    const withName = (what, name) => what.replace('{name}', `\u2068${name || ''}\u2069`);
    function order(d, heard = '', spoken = false) { return d.sure && performance.now() - ended <= LATE && !undone(d.id, ended) ? doing(d, heard, spoken) : shall(d, heard, spoken); }
    async function shall(d, heard, spoken, before = []) {
      // Not sure, and it is on already: what was said is more likely the opposite, "stop" and not "start".
      const what = /^(\w+)-on$/.exec(d.id)?.[1], at = now();
      if (!d.sure && what && at?.[what] && !(what === 'steer' && at.idle)) d = { id: BACK[d.id], cm: null };
      const mine = ++turn, say = filled(first.deeds[d.id].ask, d.id, d.cm ?? now()?.step), w = first.deeds.text;
      silent(); last = card = null; filling = false; pending = { id: d.id, cm: d.cm };
      const mine_ = pending, box = h('div.aoa-a.aoa-shall', { role: 'status' }, h('b', null, say), h('button.aoa-main', { onclick: () => { settled = mine_; if (d.id === 'steer-off') letAt = performance.now(); doing(d, heard); }, ...(d.id === 'steer-off' ? { 'data-lets': 'yes' } : {}) }, w.do),
        h('button.aoa-main.aoa-no', { onclick: () => { settled = mine_; refused = performance.now(); start(); }, 'data-lets': 'no' }, text.no),
        ...(mic.hidden ? [] : [h('button.aoa-main.aoa-no', { onclick: () => { settled = mine_; pending = null; turn++; over = -1e9; press(); } }, w.wrong)]));
      body.replaceChildren(...(heard ? [said(heard)] : []), ...before.map(l => h('p.aoa-dim', { role: 'status' }, l)), box); body.scrollTop = 0;
      if (!spoken) return;
      await read([...before, say].join('\n'));                           // and the answer may be said, too
      expect(mine, box);
    }
    // Below what stands there: nothing may move under a finger.
    function below(no) {
      const there = body.querySelector('.aoa-did, .aoa-tiles');
      if (there?.matches('.aoa-did')) return there.append(h('p', null, no));
      const line = h('p.aoa-no-go', { role: 'status' }, no);
      there ? there.after(line) : body.append(line);
    }
    let under = 0, untold = [];                  // how many are under way; what did not work, and the next thing was touched before it could be told
    async function doing(d, heard = '', spoken = false, tile = null) {
      const mine = ++turn;
      silent();
      if (tile) tile.classList.add('aoa-waits'); else { last = card = null; filling = false; body.replaceChildren(...(heard ? [said(heard)] : []), h('p.aoa-waits', { role: 'status' }, text.wait)); }
      move();
      let r = null;
      if (!under++) untold = [];
      try { r = await act(d.back ? (/^sections-/.test(d.id) ? 'sections-back' : 'line-back') : d.id, { cm: d.cm ?? null, until: Date.now() + SOON }); } catch { /* the program's page is gone */ } finally { under--; }
      if (!first) return;
      // What else came of it, or why it does not go.
      const w = first.deeds.text, also = [r?.stopped && w.stopped, ...(r?.ended || []).map(e => first.deeds[e].did), ...['contour', 'turning', 'bare'].map(x => r?.[x] && w[x])].filter(Boolean);
      if (mine !== turn) {
        const no = [...(r?.done ? [] : [`${first.deeds.tiles[d.id.split('-')[0]] || first.deeds[d.id].ask}: ${w[r?.why] || w.failed}`]), ...also].join(' ');
        if (no) untold.push(no);
        if (!under && untold.length) below(untold.splice(0).join(' '));             // else the one that is still under way tells it
        return;
      }
      if (tile && r?.done && !also.length && !r.idle && !untold.length) { tile.classList.remove('aoa-waits'); return tiles(); }
      if (r?.why === 'late' && !d.back) { hand = false; return shall(d, heard, spoken); }
      if (r?.id && first.deeds[r.id]) d = { id: r.id, cm: r.cm };         // undone after the tractor turned round: that was the other side
      // "On" is what the button says. When nothing is heard of the module, nobody turns the wheel.
      const s = state() || {};
      if (d.id === 'steer-on' && r?.done && !s.sim && s.modules?.steer === false) r.idle = true;
      const is = first.deeds[d.id];
      const lines = r?.done ? [r.before ? w.before : withName(filled(r.was && is.is || is.did, d.id, r.cm ?? d.cm), r.name)] : [r?.few ? w.few.replace('{n}', `\u2068${r.few}\u2069`) : w[r?.why] || (r ? w.failed : w.link)];
      // The program's own words say why; a question is answered only where it looks at the tractor itself, or where there are none.
      const own = r?.said && !r.done && !LOOKS.includes(d.id);
      if (own) lines.push(r.said);
      lines.push(...also);
      lines.push(...untold.splice(0));
      // "On", and it is on already: from afar "ab" is written down as "an", and the recogniser is sure of it. So the other way is offered. Not where that starts something: a yes that was not meant would do it.
      if (spoken && !d.yes && r?.was && !r.idle && /-(on|go)$/.test(d.id)) return shall({ id: BACK[d.id], cm: d.cm }, heard, true, lines);
      const tell = (...more) => {
        const other = r?.done ? !r.was && BACK[d.id] : d.back && r?.turning && d.id, cm = r?.cm ?? d.cm, shift = /^line-(left|right)$/.test(d.id) && r?.done;
        body.replaceChildren(...(heard ? [said(heard)] : []), h('div.aoa-a.aoa-did' + (r?.done ? '' : '.aoa-not'), { role: 'status' }, h('b', null, lines[0]), ...lines.slice(1).map(l => h('p', null, l)), ...(shift && cm ? [shifted(d.id, cm)] : []),
          ...(other ? [h('button.aoa-main.aoa-no', { ...(other === 'steer-off' ? { 'data-lets': 'undo' } : {}), ...(other === 'steer-on' ? { 'data-starts': '' } : {}),
            onclick: () => { if (other === 'steer-off') letAt = performance.now(); if (other !== 'steer-on' || !stops()) doing({ id: other, cm, ...(shift || d.back || /^sections-/.test(d.id) ? { back: true } : {}) }); } }, w.undo)] : []), ...(shift || /^zoom-/.test(d.id) && !r.was ? [h('button.aoa-main.aoa-no', { 'data-again': d.id, onclick: () => doing({ id: d.id, cm }) }, w.more)] : [])), ...more);
        body.scrollTop = 0;
      };
      tell(back());
      // Refused: the question that looks for the cause is answered with it.
      const why = !own && !r?.contour && !r?.turning && WHY[d.id];
      if (r && (r.idle || !r.done && r.why === 'failed') && why) {
        const is = turn + 1;
        let why_ = null;
        await get({ do: 'answer', id: why }, a => { answer(why_ = a.answer, []); tell(...body.childNodes); }, true);
        if (spoken && turn === is) read([...lines, ...(why_ ? [spelt(why_)] : [])].join('\n'));
        return;
      }
      if (spoken) read(lines.join('\n'));
    }
    // The line before and now, as seen from the cab.
    function shifted(id, cm) {
      const right = id === 'line-right', s = drawn('M40 0v96M260 0v96'), at = right ? 1 : -1, path = (d, name) => { const p = drawn(d).firstChild; p.setAttribute('class', name); return p; };
      s.setAttribute('viewBox', '0 0 300 96'); s.setAttribute('class', 'aoa-shift'); s.setAttribute('aria-hidden', 'true');
      s.append(path(`M${150 - 22 * at} 0v96`, 'aoa-was'), path(`M${150 + 22 * at} 0v96`, 'aoa-is'), path(`M${150 - 15 * at} 48h${28 * at}m${-8 * at} -7l${8 * at} 7l${-8 * at} 7`, 'aoa-to'));
      return h('div', { dir: 'ltr' }, s);
    }
    /* A cab shakes, and a finger touches twice. Whatever lies under the second touch was not meant: a button that was drawn between the two, the other way of the same tile, the same order once more, or
       the guidance program's own button after the keys went away from over it. So for a moment after each touch there is a shield where the finger was. Only the letters may come as fast as they like. */
    /* What was understood comes up when it is ready, and a finger may be on its way to what stood there until then: "Undo" lies where the steering's tile was, and "Yes" where that of the sections was. So what comes up
       by itself takes no touch for a moment, nor one that began before (a key has no finger: detail 0). What a touch brings is there at once: nobody is surprised by it. And when a call by name has opened the panel, nothing of it takes
       one for a moment, its sign neither: the finger came to open it.
       But what only refuses, or makes the steering let go (data-lets), takes it sooner: "No" and "Undo" at once, the "Yes" to switching it off like everything else, but the shield is not in its way. */
    let drew = -1e9, rose = -1e9, self = -1e9, touched = -1e9;             // when something else was drawn; when that came by itself; when the panel did; the last touch of a button, or Infinity: it opened the panel, and that takes as long as it takes
    let hand = true;                             // what comes next was brought by a touch, and not by something that was understood
    let once = null;                             // the last touch was for "once more": the next one may be, too
    function rises() { drew = performance.now(); if (!hand || drew - touched > BROUGHT) rose = drew; if (touched === Infinity && body.firstChild) touched = drew; }
    const watch = new MutationObserver(all => { if (all.some(r => r.removedNodes.length || r.addedNodes.length && !r.previousSibling)) rises(); });
    watch.observe(body, { childList: true });
    const letting = el => { const b = el?.closest('.aoa-tile[data-is="steer"], [data-lets]'); return b && (b.dataset.lets === 'no' || now()?.steer) ? b : null; };
    function early(e, hit) {
      const lets = letting(e.target);
      if (lets && lets.dataset.lets !== 'yes' && !(lets.dataset.lets === 'no' && hit.at < drew)) return false;
      if (hit.at - self < CAME) return true;
      return (hit.at < drew || hit.at - rose < CAME) && body.contains(e.target) && !e.target.closest('input, .aoa-heard') && !(once && e.target.closest('[data-again]')?.dataset.again === once);
    }
    // The panel opens by itself, for it was called. lost: it was closed again before it was ready.
    function risen(then, lost) { self = performance.now(); hand = false; open(then, lost); }
    const shield = h('div', { id: 'aoa-shield', hidden: '', 'aria-hidden': 'true' });
    let finger = null, covers = 0, met = null, wide = false, rests = false;             // met: the touch that it came for; wide: it lies where the keys were; rests: the finger is still down
    const down = new Set(), TYPES = 200, TYPED = 1500, CALM = 900;
    // Who touches again and again to make the steering let go must not switch it on with one of these touches: that takes a moment without any.
    let letAt = -1e9;
    // "No" is touched twice by many, and the tiles come up below it: for a moment they are not meant.
    let refused = -1e9;
    const nos = () => performance.now() - refused < CALM;
    const stops = () => performance.now() - letAt < CALM && !!(letAt = performance.now());
    document.body.append(shield);
    const keyed = () => !keys.hidden && !!finger && finger.y + NEAR > keys.getBoundingClientRect().top;
    const gone = () => { shield.hidden = true; wide = false; };
    /* From when the page is done with the touch: a small computer may need a while, and a finger may rest. The letters that came up where the finger was may be touched soon.
       A touch on the shield makes it stay, but not for long: whoever goes on touching means what lies there, and that may be the program's own button for the steering. */
    function lifted() {
      clearTimeout(covers);
      covers = setTimeout(() => {
        if (!met.again) met.end = performance.now() + (nos() ? CALM : 2 * TWICE);
        covers = setTimeout(gone, Math.min(keyed() ? TYPES : nos() ? CALM : wide ? 2 * TWICE : TWICE, met.end - performance.now()));
      });
    }
    function guard(all = null, again = false) {
      if (!finger) return;
      if (all) wide = all;
      const r = wide || { left: finger.x - NEAR, top: finger.y - NEAR, width: 2 * NEAR, height: 2 * NEAR };
      for (const side of ['left', 'top', 'width', 'height']) shield.style[side] = r[side] + 'px';
      shield.style.borderRadius = wide ? '0' : '';
      // Where the keys were somebody may still be typing, and does not look: then each touch is somewhere else.
      if (shield.hidden || !again || wide && Math.hypot(finger.x - met.x, finger.y - met.y) > NEAR / 3) met = { x: finger.x, y: finger.y, at: performance.now() }; else met.again = true;
      shield.hidden = false; clearTimeout(covers);
      rests = !!down.size;
      if (rests) covers = setTimeout(gone, 10000); else lifted();
    }
    addEventListener('pointerdown', e => down.add(e.pointerId), true);
    for (const what of ['pointerup', 'pointercancel']) addEventListener(what, e => { down.delete(e.pointerId); if (rests) { rests = false; lifted(); } }, true);
    const beneath = e => document.elementsFromPoint(e.clientX, e.clientY).find(x => x !== shield);
    /* The steering that is on can be switched off at any moment. So its tile takes the touch through the shield, and so does every button that does the same, when that is surely not the first one over again. */
    function lets(e) {
      const under = beneath(e), is = letting(under);
      if (!now()?.steer && under?.closest('.aoa-tile[data-is="steer"], [data-starts]')) stops();
      if (!is || (performance.now() - met.at <= TWICE || nos()) && Math.hypot(e.clientX - met.x, e.clientY - met.y) <= NEAR / 2 || is.dataset.lets === 'yes' && performance.now() - rose < CAME) return false;
      shield.hidden = true; is.click();
      return true;
    }
    for (const el of [panel, note, keys, button, shield]) {
      el.addEventListener('pointerdown', e => { finger = { x: e.clientX, y: e.clientY, keys: el === keys, field: !!e.target.closest('input'), at: performance.now(), ok: !!e.target.closest('.ok') }; aimed = aim(e.target.closest('.aoa-tile')); }, true);
      if (el !== keys && el !== shield) el.addEventListener('click', e => {
        const hit = finger;
        guard(); finger = null;
        if (e.detail && hit && early(e, hit)) { e.stopImmediatePropagation(); e.preventDefault(); return; }
        field_ = !!hit?.field; once = e.target.closest('[data-again]')?.dataset.again || null;
        if (e.target.closest('button')) { hand = true; touched = performance.now(); }
      }, true);
    }
    let field_ = false;                          // the last touch came down on a field: its card moves up when the keys come, and the finger is lifted from something else
    // With the keys open a touch is for what it touches. They go away after it, for the panel slides then, and the finger would have met something else, or nothing. They stay for the side of a number: the next number follows.
    panel.addEventListener('mousedown', e => { if (!e.target.closest('input')) e.preventDefault(); });
    panel.addEventListener('click', e => {
      const at = document.activeElement;
      if (at?.matches('input') && !field_ && !e.target.closest('input, .aoa-heard, .aoa-way')) setTimeout(() => { if (document.activeElement === at) at.blur(); });
    }, true);
    for (const what of ['pointerdown', 'pointerup', 'mousedown', 'mouseup', 'touchstart', 'touchend', 'click', 'contextmenu']) shield.addEventListener(what, e => { e.stopPropagation(); if (what === 'pointerdown' && !lets(e) && !keyed()) guard(null, true); if (e.cancelable) e.preventDefault(); });
    body.addEventListener('click', e => {
      // A touch is an answer, too. What it was listening for then is not wanted any more: no "yes" after "No" was touched, and none twice.
      if (!e.target.closest('button, .aoa-heard')) return;
      if (talk) release(false);
      drop();
    }, true);
    /* The menu: a tile for each thing that can be done, with how it is now. A touch does the same as the word. */
    const SWITCHES = ['steer', 'sections', 'turns', 'contour', 'headland'];
    let shows = '';
    const going = new Map();                     // the tiles that wait for the program, and since when
    const says = new WeakMap();                  // what a tile says now, what it said before, and since when
    // A finger is on its way for a while: what the tile said then is what was meant. The steering may have let go by itself in between, and the touch would have switched it on again.
    const aim = tile => tile && says.has(tile) ? { tile, was: performance.now() - says.get(tile).since < TWICE ? says.get(tile).before : says.get(tile).now } : null;
    let aimed = null, before = null;             // before: how it was when the program answered last
    function tiles() {
      const box = body.querySelector('.aoa-tiles');
      if (!box || !act || !first?.deeds) return;
      // Without the program they stay where they are, and can not be touched: nothing comes up under a finger when it is back.
      const is_ = now(), s = is_ || { ...before, lost: true }, t = first.deeds.tiles, as = JSON.stringify([s, inches(), [...going.keys()]]), says_ = n => s.lost ? '' : t[s[n] ? 'on' : 'off'];
      if (is_) before = is_;
      if (as === shows && box.childNodes.length) return;
      shows = as;
      const hand = body.querySelector('.aoa-hand');
      hand.textContent = !s.lost && s.mine === false ? first.deeds.text.control : ''; hand.hidden = !hand.textContent;
      const tile = (name, is, on, onclick, half) => h('button.aoa-tile' + (on ? '.on' : half ? '.aoa-half' : ''), { onclick, 'data-is': name, ...(s.lost || s.mine === false ? { disabled: '' } : {}), ...(on === null ? {} : { 'aria-pressed': String(!!on) }) }, h('b', null, t[name]), h('span', null, h('bdi', null, is)));
      const flip = name => async e => {
        const at = now(), tile = e.currentTarget, is = name === 'view' ? 'day' : name, anyway = name === 'steer' && at?.steer && !(performance.now() - going.get(name) <= TWICE);      // the steering that is on can be switched off at any moment, whatever the tile said before
        if (!at || going.has(name) && !anyway) return;
        const was = anyway || (aimed?.tile === tile ? aimed : aim(tile) ?? { was: !!at[is] }).was;
        aimed = null;
        if (name === 'steer' && !was && stops()) return tiles();
        if (was && name === 'steer') letAt = performance.now();
        if (was !== !!at[is]) return tiles();       // it is so already
        going.set(name, performance.now());
        try { await doing({ id: name === 'view' ? (was ? 'night' : 'day') : name + (was ? '-off' : '-on') }, '', false, tile); } finally { going.delete(name); tiles(); }
      };
      const beside = s.off ? `${s.off < 0 ? '◄ ' : ''}${long(Math.abs(s.off))}${s.off > 0 ? ' ►' : ''}` : '';
      const made = h('div', null, ...SWITCHES.slice(0, 3).map(n => tile(n, says_(n), !s.lost && s[n] && (n !== 'steer' || !s.idle), flip(n), !s.lost && n === 'steer' && s.idle)),
        tile('turn', `${t.left} / ${t.right}`, null, () => pick('turn')), tile('line', [s.name || t.none, beside].filter(Boolean).join(', '), null, () => pick('line')),
        ...SWITCHES.slice(3).map(n => tile(n, says_(n), !s.lost && !!s[n], flip(n))), tile('view', t[s.day ? 'day' : 'night'], null, flip('view')), tile('flag', '', null, e => doing({ id: 'flag' })),
        ...(s.sim && 'simSpeed' in s ? [tile('sim', pace(s.simSpeed), null, () => pick('sim'))] : []));
      // The same tiles with other words in them stay where they are: a finger may be down on one, and the keyboard on another.
      const old = [...box.children], fresh = [...made.children], same = (a, b) => a.tagName === b.tagName && a.querySelector('b')?.textContent === b.querySelector('b')?.textContent;
      const told = (tile, was) => { const name = tile.dataset.is, is = s.lost ? null : !!s[name === 'view' ? 'day' : name]; if (!was || was.now !== is) says.set(tile, { now: is, before: was ? was.now : is, since: was ? performance.now() : -TWICE }); };
      if (old.length !== fresh.length || !old.every((a, i) => same(a, fresh[i]))) { fresh.forEach(b => told(b, says.get(old.find(a => a.dataset.is && a.dataset.is === b.dataset.is)))); return box.replaceChildren(...fresh); }
      for (const [i, a] of old.entries()) {
        const b = fresh[i], waits = going.has(a.dataset.is);
        told(a, says.get(a));
        for (const name of ['class', 'aria-pressed', 'disabled']) if (a.getAttribute(name) !== b.getAttribute(name)) b.hasAttribute(name) ? a.setAttribute(name, b.getAttribute(name)) : a.removeAttribute(name);
        a.classList.toggle('aoa-waits', !!waits);
        const is = a.querySelector('bdi'), to = b.querySelector('bdi');
        if (is && is.textContent !== to.textContent) is.textContent = to.textContent;
      }
    }
    const pace = kmh => `\u2066${inches() ? +(kmh / 1.609344).toFixed(1) + ' mph' : +kmh.toFixed(1) + ' km/h'}\u2069`;
    // Two sides to choose from, and with the line what else can be done with it.
    function pick(what) {
      turn++; silent(); last = card = null; filling = false;
      if (what === 'sim') {
        const t = first.deeds.tiles, one = (id, name, more = '') => h('button.aoa-main' + more, { onclick: () => doing({ id }) }, name);
        body.replaceChildren(h('b.aoa-card', null, t.sim), h('div.aoa-sides', null, one('sim-go', t.go), one('sim-stop', t.stop)), one('sim-off', t.out, '.aoa-no'), back(start));
        body.scrollTop = 0;
        return;
      }
      const t = first.deeds.tiles, s = now() || {}, side = way => h('button.aoa-main', { onclick: () => doing({ id: `${what}-${way}` }) }, `${way === 'left' ? '◄ ' : ''}${t[way]}${way === 'right' ? ' ►' : ''}`, ...(what === 'line' && s.step > 0 ? [h('small', null, long(s.step))] : []));
      body.replaceChildren(h('b.aoa-card', null, t[what]), ...(what === 'line' ? [h('p', { dir: 'auto' }, s.name || t.none)] : []), h('div.aoa-sides', { dir: 'ltr' }, side('left'), side('right')),
        ...(what === 'line' ? [h('button.aoa-main.aoa-no', { onclick: () => doing({ id: 'line-here' }) }, t.here), h('button.aoa-main.aoa-no', { onclick: () => doing({ id: 'line-next' }) }, t.next)] : []), back(start));
      body.scrollTop = 0;
    }
    setInterval(() => { if (!panel.hidden) tiles(); }, FRESH);

    const question = q => h('button.aoa-q', { ...way(q), onclick: () => get({ do: 'answer', id: q.id }, a => answer(a.answer, [])) }, q.ask);
    const back = (to = card || start) => h('button.aoa-q.aoa-back', { onclick: () => to() }, '‹ ' + (text.back || ''));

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
        h('button.aoa-main', { onclick: count }, text['tape-count']), ...(places.some(begun) ? [h('button.aoa-main.aoa-no', { onclick: () => { places = blank(); tape(); } }, text['tape-anew'])] : []), ...(again() && apply ? [undo(taped)] : []), back(start));      // room for the keys, there all the time: nothing may move under a finger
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
      again_(() => tape(true));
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
    /* What is on the tractor: touched here, or told in words. It stays on this machine, and from then on every answer about fitting is for this tractor. */
    let have = (() => { try { return JSON.parse(localStorage.getItem(PINS)) || {}; } catch { return {}; } })(), asks = null, awake = null;
    const has = more => { have = { ...have, ...more }; for (const k in have) if (have[k] === null) delete have[k]; try { localStorage.setItem(PINS, JSON.stringify(have)); } catch { /* known until the page is loaded again */ } };
    const kit = () => ({ ...(Object.keys(have).length ? { fit: have } : {}), ...(card === talks && !panel.hidden ? { talk: true } : {}) });
    const either = (k, all, name, then, is = have[k]) => h('div.aoa-choice', { role: 'group' }, all.map(v => h('button.aoa-way', { 'aria-pressed': String(is === v), onclick: () => { has({ [k]: is === v && have[k] === v ? null : v }); then(); } }, name(v))));
    function talks(a) {
      if (a) asks = a;
      const [all, t] = asks.talk, at = body.scrollTop, again = card === talks;
      turn++; silent(); card = talks; filling = false;
      body.replaceChildren(h('b.aoa-card', null, asks.ask), h('p', null, words(asks.lead)), h('p.aoa-where', null, t.how),
        ...Object.keys(all).flatMap(k => [h('h2', null, t[k]), either(k, all[k], v => t[v], () => talks())]),
        h('button.aoa-main.aoa-go', { onclick: plan }, t.go), back(start));
      body.scrollTop = again ? at : 0;
    }
    const plan = () => get({ do: 'fit' }, b => answer(b.answer, b.hits));
    // Told while the card stands there: it is marked, and read back.
    function told(b) { has(b.fit); talks(); body.prepend(h('p.aoa-told', { role: 'status', dir: 'auto' }, b.say)); body.scrollTop = 0; }
    /* The plug of the box, as one sees it. A pin that is touched tells what it is for; the wrong one burns the electronics, so nothing is said of a board that is not known. */
    function plug(a, others) {
      // A board that was named in the question ("on my 2.4 board") is the one that is drawn, whatever is known of the tractor.
      const p = a.plug, t = p.text; let on = p.pin || null, named = p.board || null;
      const draw = () => {
        const mine = named || have.board, board = p.pins[mine] ? mine : null, name = n => t.pin.replace('{n}', n), pins = board && p.pins[board], keep = body.scrollTop;
        const pin = n => h('button.aoa-pin', { 'aria-pressed': String(on === n), 'aria-label': name(n), 'data-for': pins[n - 1][0], onclick: () => { on = n; draw(); if (reading) silent(); } }, String(n));
        const rows = !pins ? [] : ROWS.map((n, i) => { const from = ROWS.slice(0, i).reduce((x, y) => x + y, 1); return h('div', null, Array.from({ length: n }, (_, k) => pin(from + k))); });
        // The same words side by side are one line: "4, 21".
        const groups = pins ? [...pins.reduce((m, [g, what], i) => m.set(what, [...(m.get(what) || [g]), i + 1]), new Map())] : [];
        const which = [h('p', null, t.which), either('board', [...Object.keys(p.pins), 'else'], b => p.names[b], () => { named = null; draw(); }, mine)];
        body.replaceChildren(h('b.aoa-card', null, a.ask), ...(pins ? [] : which),
          ...(pins ? [h('div.aoa-plug', { dir: 'ltr' }, rows), h('div.aoa-a', { role: 'status' }, ...(on ? [h('b', null, name(on)), h('p', null, pins[on - 1][1])] : [h('p', null, words(a.lead))]))]
            : mine === 'else' ? [h('div.aoa-a', null, h('ul', null, h('li.aoa-look', null, t.unknown)))] : on ? [h('div.aoa-a', { role: 'status' }, h('p', null, words(a.lead)))] : []),
          ...(mine === 'else' ? [] : [h('div.aoa-a', null, h('ul', null, h('li.aoa-look', null, t.sure)))]), ...(pins ? [h('p.aoa-where', null, t.side), ...which] : []),
          ...(pins ? [h('div.aoa-pins', null, groups.map(([what, [g, ...all]]) => h('button.aoa-q', { 'data-for': g, onclick: () => { on = all[0]; draw(); body.scrollTop = 0; } }, h('i', { dir: 'ltr' }, all.join(', ')), what)))] : []),
          ...(others.length ? [h('h2', null, text.other), ...others.map(question)] : []), back(start));
        body.scrollTop = keep;
      };
      last = { id: a.id, ask: a.ask, shown: [a.id] }; card = null; filling = false; draw(); body.scrollTop = 0;
    }
    /* A sum: what was said stands in the fields, and the driver sees every number that it was worked out with. */
    let adds = null;
    function reckons(a, others = []) {
      // Back to it: with the numbers that stood there.
      a ||= { ...adds, sum: { ...adds.sum, fields: adds.sum.fields.map(f => ({ ...f, value: adds.values[f.key][0], unit: adds.values[f.key][1] })) } };
      turn++; silent(); card = reckons; filling = false; adds = a;
      last = { id: a.id, ask: a.ask, shown: [a.id] };
      const s = a.sum, values = Object.fromEntries(s.fields.map(f => [f.key, [f.value, f.unit]])), out = h('b.aoa-out', { role: 'status' }), odd = h('p.aoa-odd', { hidden: '' }, s.odd);
      const anew = h('button.aoa-main.aoa-no', { onclick: () => get({ do: 'answer', id: a.id }, b => reckons(b.answer, others)) }, s.anew);
      const show = b => { anew.hidden = Object.values(values).every(v => v[0] === null); out.replaceChildren(b.out || ''); out.hidden = !b.out; odd.hidden = !(b.wrong || b.fields.some(f => f.wrong)); s.out = b.out; s.say = b.say; rows.forEach((r, i) => r.classList.toggle('aoa-missing', !!b.fields[i].wrong)); };
      let asked = 0;
      const count = async () => {
        const n = ++asked; let b = null; try { b = await call({ do: 'sum', id: a.id, values, lang: lang(), state: asItIs() }); } catch { /* the numbers stay, and no result of others beside them */ }
        if (n === asked && out.isConnected) b?.sum ? show(b.sum) : show({ fields: s.fields.map(() => ({})) });
      };
      const rows = s.fields.map(f => {
        const v = values[f.key], far = h('input', { type: 'text', inputmode: 'decimal', maxlength: 9, autocomplete: 'off', 'aria-label': f.name });
        const unit = h('button.aoa-way.aoa-unit', { dir: 'ltr', ...(f.units.length < 2 ? { disabled: '' } : {}), onclick: () => { v[1] = f.units[(f.units.indexOf(v[1]) + 1) % f.units.length]; unit.textContent = v[1]; count(); } }, f.unit);
        far.value = v[0] === null ? '' : comma(v[0]);
        far.addEventListener('input', () => { far.value = far.value.replace(/[^\d.,]/g, ''); v[0] = figure(far.value); count(); });
        far.addEventListener('focus', () => { typing = far; board(true); far.scrollIntoView({ block: 'nearest' }); });
        far.addEventListener('blur', unboard);
        far.addEventListener('keydown', e => { if (e.key === 'Enter') far.blur(); });
        return h('div.aoa-joint-row.aoa-add', null, h('span', null, f.name), h('div', null, far, ...(f.unit ? [unit] : [])));
      });
      adds.values = values;
      body.replaceChildren(h('b.aoa-card', null, a.ask), out, odd, ...rows, h('p.aoa-where', null, s.how), h('p', null, words(a.lead)),
        anew,
        ...(others.length ? [h('h2', null, text.other), ...others.map(question)] : []), back(start));
      show(s); body.scrollTop = 0;
    }
    const dotted = () => ['en', 'ja', 'zh-Hans', 'ta', 'gu', 'ur'].includes(lang()), comma = n => dotted() ? String(n) : String(n).replace('.', ',');
    // 1,200 is twelve hundred where one writes 1.5, and 1.200 where one writes 1,5; 0.125 is less than one everywhere.
    const figure = s => {
      const n = parseFloat((dotted() ? /^[1-9]\d{0,2}(,\d{3})+(\.\d*)?$/ : /^[1-9]\d{0,2}(\.\d{3})+(,\d*)?$/).test(s) ? s.replaceAll(dotted() ? ',' : '.', '').replace(',', '.') : s.replace(',', '.'));
      return Number.isFinite(n) ? n : null;
    };
    // Another number, said while the card stands there. When none of it fits, it was a question.
    async function adding(heard, typed = false, sure) {
      const mine = turn, now = () => Object.fromEntries(Object.entries(adds.values).map(([f, v]) => [f, [...v]])), ask = more => call({ do: 'sum', id: adds.id, lang: lang(), state: asItIs(), ...more });
      if (sure === undefined) sure = await means(heard);
      const before = now();
      let b = null; try { b = await ask({ values: before, said: heard, ...(act ? { act: true } : {}), ...(sure ? { sure } : {}) }); } catch { /* asked as a question */ }
      if (mine !== turn) return true;
      hand = false;
      if (!b?.sum) return false;
      // What was typed meanwhile into another field stays.
      const typed_ = now(), moved = b.sum.fields.filter(f => String(typed_[f.key]) !== String(before[f.key]) && f.value === before[f.key][0]);
      if (moved.length) {
        try { b = await ask({ values: { ...Object.fromEntries(b.sum.fields.map(f => [f.key, [f.value, f.unit]])), ...Object.fromEntries(moved.map(f => [f.key, typed_[f.key]])) } }); } catch { b = null; }
        if (mine !== turn || !b?.sum) return true;
      }
      again_(() => reckons({ ...adds, sum: { ...adds.sum, ...b.sum, out: b.sum.out, say: b.sum.say, wrong: b.sum.wrong } }, []));
      if (!typed) read(b.sum.say || adds.sum.how);
      return true;
    }
    // What the box says now, or how much of the field is done, for as long as it stands there: the driver turns the wheel and looks.
    function lives(a, [lead, list]) {
      clearInterval(awake);
      awake = setInterval(async () => {
        if (!lead.isConnected || panel.hidden) return clearInterval(awake);
        let b = null; try { b = await call({ do: 'answer', id: a.id, lang: lang(), state: asItIs() }); } catch { /* it is asked again */ }
        if (!lead.isConnected || b?.answer?.code !== a.code) return;
        if (b.answer.lead.map(p => p[0]).join('') !== a.lead.map(p => p[0]).join('')) lead.replaceChildren(...words(clocked(b.answer.lead)));
        ({ lead: a.lead, list: a.list } = b.answer);            // what is read aloud then is what stands there
        list?.replaceChildren(...lines(a.list));
      }, 1000);
    }
    const lines = all => all.map(([mark, line]) => h('li' + (mark ? '.aoa-' + mark : ''), { dir: 'auto' }, line));

    const measures = a => [...(tool && text.tape && a.id === 'pass-gap' && a.code !== 'tape' ? [h('button.aoa-q', { onclick: () => tape() }, text.tape)] : []),
      ...(tool && text.lean && roll !== null && ['pass-gap', 'beside-line', 'roll-zero'].includes(a.id) && !/^lean/.test(a.code) ? [h('button.aoa-q', { onclick: lean }, text.lean)] : [])];

    function start() { turn++; silent(); last = card = pending = null; filling = false; if (first) draw(); body.scrollTop = 0; }
    const stop = () => !mic.hidden && ears === 'far' && may() ? [h('button.aoa-q.aoa-stop', { onclick: () => { allow(false); start(); } }, text.stop)] : [];
    function draw() {
      const d = act && first.deeds, w = d && d.text;
      above = callable && !may('name'); calls.hidden = !callable; calls.style.visibility = '';
      shows = '';
      body.replaceChildren(h('div.aoa-hero', null, h('b', null, d ? w['ask-me'] : text.title), ...(d ? [h('p', null, w.try.replace('{a}', w['try-a']).replace('{b}', w['try-b']))] : [])), ...(above ? [calls] : []),
        ...(d ? [h('div.aoa-tiles'), h('p.aoa-hand', { hidden: '' })] : []), h('h2', null, text.often), ...first.now.map(question), h('h2', null, text.all),
        ...first.topics.map(({ topic, all }) => {
          const list = h('div', { hidden: '' }, all.map(question));
          return [h('button.aoa-q', { 'aria-expanded': 'false', onclick: e => { list.hidden = !list.hidden; e.currentTarget.classList.toggle('on', !list.hidden); e.currentTarget.setAttribute('aria-expanded', !list.hidden); } }, text[topic]), list];
        }).flat(), ...stop(), ...(above ? [] : [calls]), ...figures());
      tiles();
    }
    function figures() {
      if (!pet) return [];
      const choose = which => () => { FIGURE.keep(which); pet.take(which, true); for (const b of body.querySelectorAll('[data-figure]')) { const is = b.dataset.figure === which; b.classList.toggle('on', is); b.setAttribute('aria-pressed', is); } };
      return [h('h2', null, text.figure), h('div.aoa-figures', null, [...AgronikaPet.KINDS, 'none'].map(which => {
        const is = which === FIGURE.which(), drawing = which === 'none' ? null : AgronikaPet.figure(which, 72);
        drawing?.pose('stand');
        return h('button' + (is ? '.on' : ''), { 'data-figure': which, 'aria-pressed': is, onclick: choose(which) }, drawing ? drawing.el : h('i'), h('span', null, text['figure-' + which]));
      }))];
    }
    function answer(a, others, more) {
      if (a.talk) { last = { id: a.id, ask: a.ask, shown: [a.id] }; return talks(a); }
      if (a.plug) return plug(a, others);
      if (a.sum) return reckons(a, others);
      if (!/^(tape|lean)/.test(a.code)) card = null;
      filling = false;
      last = { id: a.id, ask: a.ask, shown: more && last ? [...last.shown, a.id] : [a.id] };
      const lead = a.lead?.length ? [h('p', null, words(clocked(a.lead))), ...(a.list.length ? [h('ul', null, lines(a.list))] : [])] : [];
      if (a.live) lives(a, lead);
      const arrow = ([, name, was, is, from = was, to = is]) => h('li', null, name + ': ', h('bdi', { dir: 'ltr' }, `${sided(from)} → ${sided(to)}`));
      const old = a.code === 'tape' ? again() : changed;
      const set = a.set ? [h('p', null, a.set.say), h('ul', null, a.set.all.map(arrow)), ...(apply ? [h('button.aoa-main', { onclick: e => put(a.set, e.currentTarget) }, text.set)] : [])] : [];
      const where = a.parts.length ? h('p' + (lead.length ? '.aoa-where' : ''), way(a), words(a.parts)) : null;       // with the tape: what has to be right first
      const undone = a.back && old && apply ? undo(old) : null;
      body.replaceChildren(h('div.aoa-a', { role: 'status' }, h('b', way(a), card ? text[card === tape ? 'tape' : 'lean'] : a.ask), lead,
        ...(card === tape ? [where, set, undone] : [set, undone, where]), ...(a.parts.length || !card && !(a.code && [a.id, 'plan', 'sum'].includes(a.code)) ? [h('button.aoa-main' + (set.length ? '.aoa-no' : ''), { onclick: () => follow(a) }, text.show)] : []),
        ...(aloud ? [h('button.aoa-main.aoa-no.aoa-say', { onclick: () => reading ? silent() : read(spelt(a)) }, drawn(SOUND), text.read)] : [])), ...measures(a),
        ...(others.length ? [h('h2', null, a.code === 'plan' ? asks?.talk[1].more || text.other : text.other), ...others.map(question)] : []), back(a.code === 'plan' && asks ? () => talks() : undefined));
    }
    const steers = () => !!(state() || {}).steer;
    // The driver touched it: now, and only now, something is set.
    const sets = b => { b.classList.add('aoa-waits'); b.disabled = true; move(); return ++turn; };            // it takes up to some seconds
    async function put(set, b) {
      const all = Object.fromEntries(set.all.map(([n, , , is]) => [n, is])), old = Object.fromEntries(set.all.map(([n, , was]) => [n, was]));
      // The program lets go of the steering when the implement is changed. That must not happen by surprise.
      if ('tape' in set && steers()) return tell('tape-steers', h('button.aoa-main', { onclick: e => put(set, e.currentTarget) }, text.set));
      const mine = sets(b);
      try { await apply(all); } catch { return mine === turn ? tell('failed') : below(text.failed); }
      if ('tape' in set) { taped = { before: set.tape, old, now: all['tool.offset'] }; places = blank(); }      // the new passes are measured anew
      else { changed = { before: set.off, old: { ...old, ...changed?.old } }; drove = new Drive(); at = -1e9; }
      if (mine !== turn) return;                 // something else was touched meanwhile
      if ('tape' in set) { card = null; filling = false; }
      tell(...('tape' in set ? ['tape-did', undo(taped)] : ['set-did', undo(changed)]));
    }
    const undo = was => h('button.aoa-main.aoa-no', { onclick: async e => {
      if (was === taped && steers()) return tell('tape-steers', undo(was));
      const mine = sets(e.currentTarget);
      try { await apply(was.old); } catch { return mine === turn ? tell('failed', undo(was)) : below(text.failed); }
      if (was === taped) { taped = null; places = blank(); } else { changed = null; drove = new Drive(); at = -1e9; }
      if (mine === turn) start();
    } }, text['set-back']);
    function find(at) {
      const asked = input.value.trim();
      if (typeof at !== 'number') at = performance.now();
      input.blur(); unboard();
      // Not opened yet, or that failed: first its texts and lists, then the question.
      if (!first) return load(asked ? () => find(at) : null);
      if (!asked) return start();
      release(false); ended = at;
      wants(asked, found);
    }
    function found(a) {
      if (a.no) return start();
      if (a.deed) return order(a.deed);
      if (a.fit) return told(a);
      if (a.answer) return answer(a.answer, a.hits, a.more);
      card = null; filling = false;
      const near = a.hits.length ? a.hits : a.near || [];
      body.replaceChildren(...(a.hits.length ? [] : [h('p', { role: 'status' }, text.none)]), ...(near.length ? [h('h2', null, a.hits.length ? text.meant : text.other), ...near.map(question)] : []), back());
    }
    // The page that helps, with the answer still to be read, and its buttons not covered.
    function follow(a) {
      shut();
      note.replaceChildren(h('p', way(a), words(a.parts)), h('button.aoa-x', { onclick: () => { note.hidden = true; pet?.rest(); }, 'aria-label': text.close }, '✕'));
      note.hidden = false;
      page(a.page);
      pet?.show(onScreen(a));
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
        digits ? h('div', null, key('⌫', () => type(null), '.wide'), key(dotted() ? '.' : ',', () => type(dotted() ? '.' : ',')), key('✓', () => typing.blur(), '.wide.ok')) : h('div', null, key('⌫', () => type(null), '.wide'), key(' ', () => type(' '), '.space'), key('?', () => type('?')), key('✓', find, '.wide.ok')));
      keys.hidden = false; panel.classList.add('aoa-typing');
      // What is written into stays in sight above the keys.
      panel.style.paddingBottom = Math.max(0, panel.getBoundingClientRect().bottom - keys.getBoundingClientRect().top) + 'px';
    }
    /* A card that is drawn anew while somebody types into it keeps the field and its keys: the next digit would touch the program that lies under them. */
    let stays = false;
    function again_(draws) {
      const was = document.activeElement, all = () => [...body.querySelectorAll('input')], at = all().indexOf(was);
      if (at < 0) { draws(); return void watch.takeRecords(); }              // it is the same card in the same place
      const { value, selectionStart, selectionEnd } = was, name = was.getAttribute('aria-label');
      stays = true;
      try { draws(); } finally { stays = false; watch.takeRecords(); }
      const to = all()[at];
      if (to?.getAttribute('aria-label') !== name) return unboard();
      const same = figure(to.value) === figure(value);
      if (same) to.value = value;                // "2," is on its way to 2,5
      to.focus();
      if (same) to.setSelectionRange(selectionStart, selectionEnd); else to.select();
    }
    function unboard() {
      if (stays) return;
      // They went away by themselves while somebody was typing: the next letter must not touch what lay under them.
      if (!keys.hidden && finger?.keys) guard(!finger.ok && performance.now() - finger.at < TYPED ? keys.getBoundingClientRect() : null);
      keys.hidden = true; panel.classList.remove('aoa-typing'); panel.style.paddingBottom = '';
    }
    input.addEventListener('focus', () => { typed = true; type_.classList.add('on'); typing = input; board(); });          // from now on the row stays, whatever can be heard
    input.addEventListener('blur', unboard);
    input.addEventListener('keydown', e => { if (e.key === 'Enter' && !e.isComposing && !e.repeat) find(); });

    function open(then, lost) {
      note.hidden = true; panel.hidden = false; pet?.rest(); pet?.settle(); button.setAttribute('aria-expanded', 'true'); dot(); wake(); last = card = null; filling = false;
      panel.dir = note.dir = rtl() ? 'rtl' : 'ltr';
      input.value = ''; typed = false; mic.hidden = calls.hidden = quiet.hidden = row.hidden = type_.hidden = true; panel.classList.add('aoa-unsure'); rows(0);
      first = null; body.replaceChildren(); ready(); coming = new Promise(done => { came = done; }); load(then, lost);
    }
    let coming = null, came = () => {};          // what was said before the panel has its texts waits for them
    function load(then, lost) {
      get({ do: 'open' }, async a => {
        const mine = turn;
        lost = null;
        first = a; knows(a); light(!!talk); patient(); title.textContent = 'Agronika'; input.placeholder = text.type;
        go.setAttribute('aria-label', text.go); close.setAttribute('aria-label', text.close); type_.setAttribute('aria-label', text.type); button.setAttribute('aria-label', text.title);
        offer(had);
        then ? then() : draw();
        came();
        await look();
        if (first !== a) return;
        if (talk) mic.hidden = false;
        // Only what comes last may still be added: a finger may be on its way, and nothing may move under it.
        if (mine === turn && !then && !body.querySelector('.aoa-stop')) body.append(...stop());
      }).then(() => { came(); lost?.(); });
    }
    function knows(a) { text = a.panel; ears = a.speak || null; short = a.deaf || null; aloud = !!a.aloud; earsIn = lang(); }
    function shut() { turn++; silent(); pending = null; clearTimeout(warm); warm = null; release(false); drop(); input.blur(); unboard(); panel.hidden = true; pet?.settle(); button.setAttribute('aria-expanded', 'false'); rest(); clearTimeout(leave); leave = setTimeout(sleep, KEEP); }
    /* The dot on the button: the program found something on the tractor, or leaves something to be set, and the panel was not opened since.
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
      if (ear && out(ear)) pulled(ear);          // not every browser tells it
      if (panel.hidden && may('name') === true && (earsIn !== lang() || !ears) && Date.now() >= next) {
        next = Date.now() + 60000;
        try { const a = await call({ do: 'open', lang: lang(), state: asItIs() }); if (a?.panel && panel.hidden) knows(a); } catch { next = 0; }
      }
      if (!panel.hidden || ear || may('name') === true) look();
    }
    setInterval(keep, 3000); keep();
    // A browser that lets no page listen before it was touched.
    addEventListener('pointerdown', () => { if (ear?.sound.state === 'suspended') ear.sound.resume(); });
    const own = drawn(SIGN[0]); own.setAttribute('viewBox', '0 0 48 48'); own.classList.add('aoa-sign');
    for (const bar of SIGN.slice(1)) own.append(drawn(bar).firstChild);
    button.classList.add('aoa-button'); if (!button.hasAttribute('aria-label')) button.setAttribute('aria-label', 'Agronika');
    if (sign.parentNode === button) button.replaceChildren(own, sign); else button.replaceChildren(own);
    button.addEventListener('click', () => { if (!panel.hidden) return shut(); touched = Infinity; open(); });
    return { open: () => open(), drive(sample) {
      drove?.add(sample); pet?.drive(sample);
      if (!Number.isFinite(sample.roll)) return;
      const now = performance.now();
      roll = roll === null || now - rolled > 1000 ? sample.roll : roll + (sample.roll - roll) * 0.1; rolled = now;
      if (card === lean) tilt();
    }, close() { shut(); note.hidden = true; pet?.rest(); } };
  }
  return { mount };
})();
