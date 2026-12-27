// Speech to text for AgOpenAI, for Cloudflare Workers with Workers AI and one Durable Object.
// It gets a recording and its language, gives back what was said, and keeps and logs neither.
const MODEL = '@cf/openai/whisper-large-v3-turbo';
const MOST = 96 * 1024;                         // 15 seconds of speech are about 45 KB
const EACH = 20, PLACE = 60, ALL = 1200;        // recordings a day: one machine, one internet address, everybody
const LANGS = new Set('bg cs da de en es et fi fr gu hr hu it ja lt lv nl no pl pt ro ru sk sl sr sv ta tr uk ur vi zh'.split(' '));

const say = (status, body) => new Response(JSON.stringify(body), { status, headers: { 'Content-Type': 'application/json', 'Cache-Control': 'no-store' } });

// One connection has a whole /64 of IPv6 addresses: they count as one.
export function place(ip) {
  if (!ip.includes(':')) return ip;
  const [head, tail] = ip.toLowerCase().split('::'), groups = head ? head.split(':') : [];
  if (tail !== undefined) while (groups.length < 4) groups.push('0');
  return groups.slice(0, 4).map(g => g.replace(/^0+(?=.)/, '')).join(':');
}

function base64(bytes) {
  let out = '';
  for (let i = 0; i < bytes.length; i += 0x6000) out += String.fromCharCode.apply(null, bytes.subarray(i, i + 0x6000));
  return btoa(out);
}

async function hear(request, env) {
  const lang = request.headers.get('X-Lang') || '', day = request.headers.get('X-Day') || '', size = Number(request.headers.get('Content-Length'));
  if (!LANGS.has(lang) || !/^[0-9a-f]{16}$/.test(day)) return say(400, { error: 'bad-request' });
  if (!(size > 0 && size <= MOST)) return say(size > MOST ? 413 : 411, { error: 'bad-request' });
  const sound = new Uint8Array(await request.arrayBuffer());
  // Every WebM file begins so.
  if (sound.length !== size || [0x1a, 0x45, 0xdf, 0xa3].some((b, i) => sound[i] !== b)) return say(400, { error: 'bad-request' });
  const counted = await env.DAY.get(env.DAY.idFromName('day')).fetch('https://day/', { method: 'POST', body: JSON.stringify({ day, place: place(request.headers.get('CF-Connecting-IP') || '') }) });
  if (counted.status === 429) return say(429, { error: 'used-up' });
  if (!counted.ok) return say(503, { error: 'failed' });
  const told = await env.AI.run(MODEL, { audio: base64(sound), task: 'transcribe', language: lang });
  return say(200, { text: String(told?.text ?? '').trim().slice(0, 400) });
}

export default {
  async fetch(request, env) {
    try {
      if (new URL(request.url).pathname !== '/v1/hear') return say(404, { error: 'bad-request' });
      if (request.method !== 'POST') return say(405, { error: 'bad-request' });
      return await hear(request, env);
    } catch (e) {
      // 3036: the free share of the account is used up. The free plan refuses, it does not bill.
      return /\b3036\b|daily free/i.test(`${e?.code} ${e?.message}`) ? say(429, { error: 'used-up' }) : say(503, { error: 'failed' });
    }
  },
};

// The day's counts. Neither an address nor a machine's number is kept, only hashes with a salt that is thrown away with them.
export class Day {
  constructor(state) { this.storage = state.storage; }

  async fetch(request) {
    const { day, place } = await request.json(), sql = this.storage.sql, today = new Date().toISOString().slice(0, 10);
    sql.exec('CREATE TABLE IF NOT EXISTS seen (who TEXT PRIMARY KEY, times INTEGER NOT NULL)');
    sql.exec('CREATE TABLE IF NOT EXISTS salt (today TEXT, secret TEXT)');
    let salt = sql.exec('SELECT today, secret FROM salt').toArray()[0];
    if (salt?.today !== today) {
      sql.exec('DELETE FROM seen');
      sql.exec('DELETE FROM salt');
      salt = { today, secret: crypto.randomUUID() };
      sql.exec('INSERT INTO salt VALUES (?, ?)', salt.today, salt.secret);
      await this.storage.setAlarm(Date.parse(today) + 86400000);
    }
    const hash = async text => [...new Uint8Array(await crypto.subtle.digest('SHA-256', new TextEncoder().encode(salt.secret + text)))].map(b => b.toString(16).padStart(2, '0')).join('');
    const who = [[await hash('machine ' + day), EACH], [await hash('place ' + place), PLACE], ['all', ALL]];
    // From here on nothing waits, so two at the same time can not both be the last one.
    if (who.some(([w, most]) => (sql.exec('SELECT times FROM seen WHERE who = ?', w).toArray()[0]?.times ?? 0) >= most)) return new Response(null, { status: 429 });
    for (const [w] of who) sql.exec('INSERT INTO seen VALUES (?, 1) ON CONFLICT (who) DO UPDATE SET times = times + 1', w);
    return new Response(null, { status: 204 });
  }

  // Midnight UTC.
  async alarm() { await this.storage.deleteAll(); }
}
