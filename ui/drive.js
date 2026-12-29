// How the tractor steers, in numbers. The guidance program's page gives what it draws ten times a second; this keeps the last minutes that AutoSteer
// drove, and sums them up when the helper is asked. It measures nothing itself, sends nothing and sets nothing. No position is kept.
'use strict';

const Drive = (() => {
  const HZ = 10, KEEP = 300 * HZ, LEAST = 8 * HZ, LONG = 256;         // 5 minutes; what a judgement needs
  const START = 4 * HZ, SETTLE = 10 * HZ;        // the first seconds on a line are looked at by themselves: so long a real tractor needs to come onto it
  const BEGIN = 30 * HZ, BEGINS = 20;            // what is looked at of a beginning, and how many of them are kept
  const NAMES = ['xte', 'asked', 'actual', 'pwm', 'roll', 'imu', 'gps', 'speed', 'fix'];
  const PLAYS = [0, 0.7, 1.4, 2.1, 3, 4, 5.5, 7.5, 10];
  const RAD = Math.PI / 180, turned = d => ((d + 540) % 360) - 180;
  const BANDS = [[1, 1], [2, 2], [3, 3], [4, 5], [6, 7], [8, 11], [12, 15], [16, 23], [24, 31], [32, 47], [48, 63], [64, 127]];      // parts of a 25.6 s look: 25.6 s ... 0.2 s

  class Drive {
    constructor() { this.runs = []; this.count = 0; this.at = null; this.begins = []; this.moved = []; }

    // One look of the page: {t (s), engaged, line (which pass), xte (m), asked, actual (degrees), pwm, roll, imu, gps (headings, degrees), speed (km/h), fix}.
    add(s) {
      if (this.at !== null && s.t - this.at < 0.08) return;
      const gap = this.at === null || s.t - this.at > 0.5;
      this.at = s.t;
      const drives = s.engaged && s.speed > 1, begins = drives && !gap && !this.drove;
      this.drove = drives;
      // The program turns by itself: the motor works although it is not told as steering the line.
      if (!drives) { this.moved.push(Math.abs(s.pwm) > 0 ? 1 : 0); if (this.moved.length > HZ) this.moved.shift(); }
      if (!drives || gap || s.line !== this.line) this.run = null;
      this.line = s.line;
      if (!drives) return;
      if (!this.run) this.runs.push(this.run = Object.fromEntries(NAMES.map(n => [n, []])));
      for (const n of NAMES) this.run[n].push(Number.isFinite(s[n]) ? s[n] : NaN);
      if (begins) { this.run.begins = this.moved.length === HZ && mean(this.moved) >= 0.5 ? 'own' : 'begin'; this.moved = []; }
      if (this.run.begins && this.run.xte.length === BEGIN) this.begin(this.run);
      if (++this.count > KEEP) {
        const old = this.runs[0];
        for (const n of NAMES) old[n].shift();
        this.count--;
        if (!old.xte.length) this.runs.shift();
      }
    }

    /* One time that AutoSteer went on, by the driver or behind a turn of the program: how far beside the line and how far over the wheels stood, against where they are later on, and how
       many metres it took until the line was held for good. What is kept of it is a few numbers, so that they may be older than the five minutes. */
    begin(r) {
      const x = r.xte.map(v => v * 100), rest = middle(x.slice(BEGIN / 2)), at = x.findIndex(Number.isFinite), off = x.map(v => v - rest);
      if (at < 0 || at > 5 || !Number.isFinite(rest)) return;
      const holds = Math.max(5, 2 * spread(x.slice(BEGIN / 2)));
      let last = -1;
      for (let i = at; i + HZ <= BEGIN; i++) if (Math.abs(mean(off.slice(i, i + HZ))) > holds) last = i;
      this.begins.push({ by: r.begins, From: Math.abs(off[at]), Wheels: Math.abs(mean(r.actual.slice(0, 3)) - middle(r.actual.slice(BEGIN / 2))), Way: r.speed.slice(0, last + 1).reduce((sum, v) => sum + (v || 0) / 3.6 / HZ, 0), Off: rms(off.slice(0, 10 * HZ)) });
      if (this.begins.length > BEGINS) this.begins.shift();
    }

    // The first seconds of each time that AutoSteer went on: there the wheels have the longest way to go.
    start(put) {
      let over = 0, wrong = 0, quick = 0, slow = 0, first = 0, far = 0;
      for (const r of this.runs) {
        const n = Math.min(START, r.actual.length);
        if (n < 2) continue;
        const from = r.actual[0], way = Math.sign(r.asked[Math.min(2, n - 1)] - from);
        let most = 0;
        first++;
        for (let i = 1; i < n; i++) {
          const d = r.actual[i] - r.actual[i - 1], p = Math.abs(r.pwm[i - 1]);
          over = Math.max(over, way * (r.actual[i] - r.asked[i])); wrong = Math.max(wrong, -way * (r.actual[i] - from)); most = Math.max(most, Math.abs(r.actual[i] - from));
          if (p > 30) quick = Math.max(quick, Math.abs(d) * HZ / p);
          far = Math.max(far, Math.abs(r.asked[i] - r.actual[i]));
        }
        slow += most;
      }
      put('starts', first); put('startOver', over); put('startWrong', wrong); put('startQuick', quick); put('startWay', first ? slow / first : 0); put('startFar', far);
    }

    /* The sums, or null as long as too little was driven. set: the settings that matter, {gain, minPwm, maxPwm, hold, integral, wheelbase, method}, and what the program has learnt,
       {offset, dead, rate, centre}. method: 0 pure pursuit, 1 Stanley, 2 to 4 those that plan ahead, 5 and 6 those that plan every step anew; the settings hold and integral matter to 0 only. off: why AutoSteer went off by itself the last time, "wheels" and the like; then little is enough. */
    sums(set, off = '') {
      const runs = this.runs.map(r => Object.fromEntries(NAMES.map(n => [n, r[n].slice(SETTLE)]))).filter(r => r.xte.length >= 5 * HZ);
      if (runs.reduce((n, r) => n + r.xte.length, 0) < LEAST && !(off && this.count > 1)) return null;
      const out = {}, all = n => runs.flatMap(r => r[n]), put = (name, x) => { out[name] = Number.isFinite(x) ? x : 0; };
      this.start(put);
      for (const by of ['begin', 'own']) {
        const all = this.begins.filter(b => b.by === by);
        put(by + 'Many', all.length);
        for (const n of ['From', 'Wheels', 'Way', 'Off']) put(by + n, middle(all.map(b => b[n])));
      }
      for (const [name, word] of Object.entries(OFF)) put(name, off.includes(word) ? 1 : 0);
      const xte = all('xte').map(x => x * 100), asked = all('asked'), actual = all('actual'), speed = all('speed'), roll = all('roll'), pwm = all('pwm');
      const v = mean(speed) / 3.6, base = set.wheelbase || 2.8;
      put('seconds', xte.length / HZ); put('speed', mean(speed)); put('speedSpread', spread(speed));
      put('rtk', share(all('fix'), f => f === 4));

      // Off the line: as a whole, and by the way the tractor looks, since a tilted antenna shows itself to the other side there.
      const ways = [[], []], rolls = [[], []], wheel = [[], []], crab = [[], []];
      let north = null;
      for (const r of runs) {
        const h = middle(r.gps.some(Number.isFinite) ? r.gps : r.imu);
        north ??= h;
        const w = Math.abs(turned(h - north)) > 90 ? 1 : 0;
        ways[w].push(...r.xte.map(x => x * 100)); rolls[w].push(...r.roll); wheel[w].push(...r.asked);
        crab[w].push(...r.imu.map((a, i) => turned(a - r.gps[i])));
      }
      put('off', Math.log10(rms(xte) + 0.1)); put('offMean', mean(xte)); put('offMiddle', middle(xte)); put('offFar', Math.log10(part(xte.map(Math.abs), 0.98) + 0.1));
      put('bothWays', ways[1].length ? (mean(ways[0]) + mean(ways[1])) / 2 : mean(xte)); put('eachWay', ways[1].length ? (mean(ways[0]) - mean(ways[1])) / 2 : 0);
      put('two', ways[1].length ? 1 : 0);
      put('roll', mean(roll)); put('rollSpread', Math.log10(spread(roll) + 0.01));
      put('rollBoth', rolls[1].length ? (mean(rolls[0]) + mean(rolls[1])) / 2 : 0); put('rollEach', rolls[1].length ? (mean(rolls[0]) - mean(rolls[1])) / 2 : 0);
      put('rollWithOff', together(xte, roll));
      // On a slope the wheels point uphill, and so does the tractor, a little. A roll that is counted the wrong way round says the opposite; and it adds the antenna's
      // swinging to the position instead of taking it out.
      const each = p => p[1].length ? (mean(p[0]) - mean(p[1])) / 2 : 0, rollEach = each(rolls), from = middle(crab[0]);
      put('askedEach', each(wheel)); put('askedBoth', wheel[1].length ? (mean(wheel[0]) + mean(wheel[1])) / 2 : mean(asked)); put('askedUphill', each(wheel) * rollEach);
      put('crabUphill', crab[1].length && Number.isFinite(from) ? (mean(crab[0].map(d => turned(d - from))) - mean(crab[1].map(d => turned(d - from)))) / 2 * rollEach : 0);
      for (const [name, by] of [['Quick', 2], ['Slow', 8]]) {
        const a = [], b = [];
        for (const r of runs) for (let i = 2 * by; i < r.xte.length; i++) { a.push(r.roll[i] - 2 * r.roll[i - by] + r.roll[i - 2 * by]); b.push((r.xte[i] - 2 * r.xte[i - by] + r.xte[i - 2 * by]) * 100); }
        put('sway' + name, slope(a, b)); put('swayWith' + name, together(a, b));
      }

      // The wheels after what was asked: how late, how far, how exactly.
      const behind = actual.map((a, i) => a - asked[i]);
      put('askedMean', mean(asked)); put('askedSpread', Math.log10(spread(asked) + 0.01)); put('actualMean', mean(actual)); put('actualSpread', Math.log10(spread(actual) + 0.01));
      put('behind', Math.log10(rms(behind) + 0.01)); put('behindMean', mean(behind)); put('behindFar', Math.log10(part(behind.map(Math.abs), 0.98) + 0.01));
      let best = [-2, 0, 0];
      for (let lag = 0; lag <= 25; lag++) {
        const a = [], b = [];
        for (const r of runs) for (let i = lag; i < r.asked.length; i++) { a.push(r.asked[i - lag]); b.push(r.actual[i]); }
        const c = together(a, b);
        if (c > best[0]) best = [c, lag / HZ, slope(a, b)];
      }
      put('follows', best[0]); put('late', best[1]); put('reaches', best[2]);

      // The motor: what it is given, and what the wheels do then.
      const most = set.maxPwm || 250, move = [], still = [], jump = [], same = [];
      let given = 0, stuck = 0, reversed = 0;
      for (const r of runs) for (let i = 1; i < r.pwm.length; i++) {
        const d = r.actual[i] - r.actual[i - 1], p = Math.abs(r.pwm[i - 1]), gap = r.asked[i - 1] - r.actual[i - 1];
        if (p > 5) { given++; if (Math.abs(d) < 0.03) stuck++; if (Math.abs(gap) > 0.5 && Math.sign(d) === -Math.sign(gap) && Math.abs(d) > 0.05) reversed++; move.push(Math.abs(d) * HZ / p); }
        else still.push(Math.abs(d) * HZ);
        same.push(d === 0 ? 1 : 0);
        if (i > 1) jump.push(Math.abs(d - (r.actual[i - 1] - r.actual[i - 2])));
      }
      put('pwm', mean(pwm.map(Math.abs)) / 100); put('pwmMost', share(pwm, p => Math.abs(p) >= 0.9 * most)); put('pwmNone', share(pwm, p => Math.abs(p) < 1));
      put('moves', Math.log10(mean(move) + 1e-3)); put('stuck', given ? stuck / given : 0); put('against', given ? reversed / given : 0); put('stillMoves', Math.log10(mean(still) + 1e-2));
      put('frozen', mean(same)); put('jump', Math.log10(part(jump, 0.999) + 0.01)); put('rough', Math.log10(rms(jump) + 0.001)); put('jumpy', part(jump, 0.999) / (part(jump, 0.9) + 0.05));
      put('steps', share(jump, j => j > 3) * 100);

      // Does the tractor turn as the wheels say? A second is long enough for the receiver, short enough for the steering.
      for (const [name, head] of [['gps', 'gps'], ['imu', 'imu']]) {
        const says = [], does = [];
        for (const r of runs) for (let i = HZ; i < r[head].length; i++) {
          const w = mean(r.actual.slice(i - HZ, i)), s = r.speed[i] / 3.6;
          if (s < 0.7) continue;
          const turn = turned(r[head][i] - r[head][i - HZ]);
          if (Number.isFinite(turn)) { says.push(w); does.push(Math.atan(turn * RAD * base / s) / RAD); }
        }
        const by = slope(says, does), shift = mean(does) - by * mean(says), rest = does.map((d, i) => d - by * says[i] - shift);
        put(name + 'Has', does.length ? 1 : 0); put(name + 'Turns', by); put(name + 'Shift', shift); put(name + 'Zero', mean(does) - mean(says));
        put(name + 'Rest', Math.log10(rms(rest) + 0.01)); put(name + 'With', together(says, does));
        // With the first seconds, where the wheels stand far over: there a sensor that counts too much or too little shows itself.
        const large = [0, 0], zero = mean(says) - mean(does);
        for (const r of this.runs) for (let i = HZ; i < r[head].length; i++) {
          const w = mean(r.actual.slice(i - HZ, i)) - zero, s = r.speed[i] / 3.6, turn = turned(r[head][i] - r[head][i - HZ]);
          if (s < 0.7 || Math.abs(w) < 1.5 || !Number.isFinite(turn)) continue;
          large[0] += w * Math.atan(turn * RAD * base / s) / RAD; large[1] += w * w;
        }
        // Play that the sensor does not see: the wheels stay where they are until the sensor has come that far back. Which width of it explains best how the tractor turns?
        let none = 0, least = Infinity, width = 0;
        for (const play of PLAYS) {
          const a = [], b = [];
          for (const r of runs) {
            let w = r.actual[0];
            const wheels = r.actual.map(x => w = Number.isFinite(x) ? Math.min(x + play / 2, Math.max(x - play / 2, w)) : w);
            for (let i = HZ; i < r[head].length; i++) {
              const s = r.speed[i] / 3.6, turn = turned(r[head][i] - r[head][i - HZ]);
              if (s >= 0.7 && Number.isFinite(turn)) { a.push(mean(wheels.slice(i - HZ, i))); b.push(Math.atan(turn * RAD * base / s) / RAD); }
            }
          }
          const p = pairs(a, b), left = Math.sqrt(Math.max(0, p.b - (p.a > 1e-9 ? Math.max(0, p.ab) ** 2 / p.a : 0))) + 0.02;
          if (!play) none = left;
          if (left < least) { least = left; width = play; }
        }
        put(name + 'Play', width); put(name + 'PlayTells', does.length ? Math.log10(none / least) * 10 : 0);
        put(name + 'Large', large[1] ? large[0] / large[1] : by); put(name + 'LargeHas', Math.log10(large[1] + 1));
      }
      // The two headings against each other: noise, and a slow run away.
      const apart = [], drift = [], quick = [];
      for (const r of runs) {
        const d = r.imu.map((a, i) => turned(a - r.gps[i])).filter(Number.isFinite), m = middle(d);
        if (d.length < 5 * HZ) continue;
        const e = d.map(x => turned(x - m));
        apart.push(...e); drift.push(slope(e.map((_, i) => i / HZ / 60), e));
        for (let i = 1; i < r.imu.length; i++) quick.push(turned(r.imu[i] - r.imu[i - 1]));
      }
      put('headApart', Math.log10(rms(apart) + 0.01)); put('headDrift', mean(drift)); put('imuQuick', Math.log10(rms(quick) + 0.01));

      // Jumps of the position: the way to the side in a tenth of a second that no wheel can make.
      const side = [];
      for (const r of runs) for (let i = 2; i < r.xte.length; i++) side.push(Math.abs(r.xte[i] - 2 * r.xte[i - 1] + r.xte[i - 2]) * 100);
      put('sideQuick', Math.log10(rms(side) + 0.01)); put('sideJump', Math.log10(part(side, 0.998) + 0.01)); put('sideJumpy', part(side, 0.998) / (part(side, 0.8) + 0.2));

      // How fast it swings: the strength in twelve bands, from one swing in 25 s to five in a second.
      for (const [name, get, times] of [['x', r => r.xte, 100], ['a', r => r.asked, 1], ['w', r => r.actual, 1], ['e', r => r.actual.map((a, i) => a - r.asked[i]), 1]]) {
        const sum = new Float64Array(BANDS.length);
        let looks = 0;
        for (const r of runs) {
          const s = get(r).map(x => Number.isFinite(x) ? x * times : 0);
          for (let at = 0; at === 0 || at + LONG <= s.length; at += LONG / 2) { strength(s.slice(at, at + LONG)).forEach((p, i) => { sum[i] += p; }); looks++; }
        }
        const whole = sum.reduce((a, b) => a + b, 0);
        sum.forEach((p, i) => put(name + i, Math.log10(p / looks + 1e-5)));
        put(name + 'One', whole ? Math.max(...sum) / whole : 0);
      }
      put('learntOffset', set.offset || 0); put('learntDead', set.dead || 0); put('learntRate', (set.rate || 0) / 10); put('learntCentre', set.centre || 0); put('integral', set.integral || 0);
      put('gain', (set.gain || 0) / 10); put('minPwm', (set.minPwm || 0) / 10); put('maxPwm', most / 100); put('hold', set.hold || 0);
      const by = set.method;
      put('methodPure', by === 0 ? 1 : 0); put('methodStanley', by === 1 ? 1 : 0); put('methodPlans', by >= 2 ? 1 : 0); put('methodChosen', by >= 5 ? 1 : 0);
      return out;
    }
  }

  // What the program says when it lets go: AgOpenWeb, SteerWatch.
  const OFF = { offAway: 'turned away', offMoved: 'moved away', offStands: 'do not follow', offOther: 'turns otherwise' };

  const real = a => a.filter(Number.isFinite);
  const mean = a => { a = real(a); return a.length ? a.reduce((s, x) => s + x, 0) / a.length : NaN; };
  const rms = a => { a = real(a); return a.length ? Math.sqrt(a.reduce((s, x) => s + x * x, 0) / a.length) : NaN; };
  const spread = a => { const m = mean(a); return rms(a.map(x => x - m)); };
  const part = (a, p) => { a = real(a).sort((x, y) => x - y); return a.length ? a[Math.min(a.length - 1, Math.floor(p * a.length))] : NaN; };
  const middle = a => part(a, 0.5);
  const share = (a, is) => { a = real(a); return a.length ? a.filter(is).length / a.length : 0; };
  function pairs(a, b) {
    let n = 0, x = 0, y = 0, xx = 0, yy = 0, xy = 0;
    for (let i = 0; i < a.length; i++) if (Number.isFinite(a[i]) && Number.isFinite(b[i])) { n++; x += a[i]; y += b[i]; xx += a[i] * a[i]; yy += b[i] * b[i]; xy += a[i] * b[i]; }
    return n ? { a: xx / n - (x / n) ** 2, b: yy / n - (y / n) ** 2, ab: xy / n - x / n * (y / n) } : { a: 0, b: 0, ab: 0 };
  }
  const slope = (a, b) => { const p = pairs(a, b); return p.a > 1e-9 ? p.ab / p.a : 0; };
  const together = (a, b) => { const p = pairs(a, b); return p.a > 1e-9 && p.b > 1e-9 ? p.ab / Math.sqrt(p.a * p.b) : 0; };

  // The strength of the swings in the bands: a look of 256 values, faded in and out, through a Fourier transform.
  function strength(s) {
    const n = s.length, m = s.reduce((a, x) => a + x, 0) / n, re = new Float64Array(LONG), im = new Float64Array(LONG);
    let fade = 0;
    for (let i = 0; i < n; i++) { const w = 0.5 - 0.5 * Math.cos(2 * Math.PI * (i + 0.5) / n); re[i] = (s[i] - m) * w; fade += w * w; }
    for (let i = 1, j = 0; i < LONG; i++) {
      let bit = LONG >> 1;
      for (; j & bit; bit >>= 1) j ^= bit;
      j ^= bit;
      if (i < j) [re[i], re[j]] = [re[j], re[i]];
    }
    for (let len = 2; len <= LONG; len <<= 1) for (let i = 0; i < LONG; i += len) for (let k = 0; k < len / 2; k++) {
      const c = Math.cos(-2 * Math.PI * k / len), d = Math.sin(-2 * Math.PI * k / len), a = i + k, b = a + len / 2;
      const x = re[b] * c - im[b] * d, y = re[b] * d + im[b] * c;
      re[b] = re[a] - x; im[b] = im[a] - y; re[a] += x; im[a] += y;
    }
    return BANDS.map(([from, to]) => { let p = 0; for (let k = from; k <= to; k++) p += re[k] * re[k] + im[k] * im[k]; return 2 * p / fade / LONG; });
  }
  return Drive;
})();

if (typeof module !== 'undefined') module.exports = { Drive };
