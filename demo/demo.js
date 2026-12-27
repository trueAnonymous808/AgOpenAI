'use strict';
/* A made-up machine: what the terminal's page would tell the service is set here by hand. */
const $ = id => document.getElementById(id), params = new URLSearchParams(location.search);
let lang = LANGS[params.get('lang')] ? params.get('lang') : 'en', page = 'program';
const SAID = { '': '', 'RTK lost': 'AutoSteer disengaged - RTK fix lost', 'Too fast': 'AutoSteer disengaged - above maximum steering speed (25.0 km/h)',
  'Wheels the wrong way': 'AutoSteer off: steering runaway: the wheels turned away from the steer angle (at 12.1°, asked for -3.0°).',
  'Switch at the steering': 'AutoSteer off: steer module stopped steering (switch, button or kickout)' };
const m = { app: true, operator: true, steer: false, line: true, lost: false, rtk: true, sim: false, ntrip: true, data: true, steerModule: true, idle: false, said: '' };
const state = () => ({ app: m.app, operator: m.operator, steer: m.steer, idle: m.idle, line: m.line, lost: m.lost, fix: m.rtk ? 4 : 1, sim: m.sim,
  ntrip: m.ntrip, data: m.data, modules: { steer: m.steerModule }, ...(m.said ? { said: SAID[m.said], ago: 5 } : {}) });
const LABELS = { app: 'Guidance program answers', operator: 'This screen has the control', steer: 'AutoSteer is on', idle: 'Module says: not steering', line: 'A line is chosen',
  lost: 'No position', rtk: 'RTK fix', sim: 'Simulator', ntrip: 'NTRIP switched on', data: 'Correction arrives', steerModule: 'Steering module heard' };

function el(tag, props, ...kids) { const e = Object.assign(document.createElement(tag), props); e.append(...kids); return e; }
const ask = AgOpenAI.mount({
  box: document.querySelector('main'), button: $('st-ask'), lang: () => lang, rtl: () => RTL.includes(lang), state,
  call: async r => (await fetch('/api/ask', { method: 'POST', body: JSON.stringify(r) })).json(),
  page: name => { page = name; draw(); },
});
function draw() {
  $('t1').textContent = STR.en['tab-program']; $('t2').textContent = STR.en['tab-system'];
  $('tab-program').classList.toggle('on', page === 'program'); $('tab-system').classList.toggle('on', page !== 'program');
  document.documentElement.lang = lang;
  const choose = el('select', { onchange: e => { lang = e.target.value; ask.close(); } }, ...Object.entries(LANGS).map(([v, n]) => el('option', { value: v, textContent: n, selected: v === lang })));
  const said = el('select', { onchange: e => { m.said = e.target.value; } }, ...Object.keys(SAID).map(s => el('option', { value: s, textContent: s || '-', selected: s === m.said })));
  $('demo').replaceChildren(el('h1', { textContent: 'A made-up machine' }), el('p', { textContent: 'Set how it is, then press ? at the left. Open page: ' + page }), choose,
    ...Object.entries(LABELS).map(([k, label]) => el('label', { className: 'row' }, el('input', { type: 'checkbox', checked: m[k], onchange: e => { m[k] = e.target.checked; } }), el('span', { className: 'name', textContent: label }))),
    el('p', { textContent: 'The program said just now:' }), said);
}
$('tab-program').onclick = () => { page = 'program'; draw(); };
$('tab-system').onclick = () => { page = 'ready'; draw(); };
draw();
