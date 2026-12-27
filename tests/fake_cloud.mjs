// What Cloudflare gives a Worker, as far as cloud/worker.js uses it: for the tests, and for the demo without an account.
import { DatabaseSync } from 'node:sqlite';
import { Day } from '../cloud/worker.js';

export function storage() {
  let db = new DatabaseSync(':memory:');
  const rows = (text, ...values) => { const s = db.prepare(text); return /^SELECT/.test(text) ? s.all(...values) : (s.run(...values), []); };
  return {
    alarm: null,
    sql: { exec(...what) { const out = rows(...what); return { toArray: () => out }; } },
    async setAlarm(t) { this.alarm = t; },
    async deleteAll() { db = new DatabaseSync(':memory:'); },
    // Everything that is kept, as one text.
    all: () => JSON.stringify(rows("SELECT name FROM sqlite_master WHERE type = 'table'").flatMap(t => rows(`SELECT * FROM ${t.name}`))),
  };
}

// run: (model, input) => what the model says
export function cloud(run) {
  const kept = storage(), day = new Day({ storage: kept });
  return { kept, day, AI: { run }, DAY: { idFromName: name => name, get: () => ({ fetch: (url, init) => day.fetch(new Request(url, init)) }) } };
}
