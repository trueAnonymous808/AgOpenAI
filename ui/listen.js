'use strict';
/* Listens for the helper's name, "Agronika", in the page and nowhere else, and notices whether somebody speaks. It runs in the browser's thread for sound.
   Nothing is kept but the last two seconds, in memory, so that the recogniser hears the sentence from its beginning.
   The same steps as listener/sound.py, where they are explained; tests/listen.test.mjs compares the two. The numbers are in agronika.json.

   to it:    { record: true | false, back }             give the sound, or no more; back: also what came so many ms before, as far as it has it
             { over: true }                             the end
   from it:  { heard: sure, sound }                     the name has just ended; the two seconds until now, and from here on it records
             { sound, voice, sure, rang }               while it records, every 32 ms; voice above 0: somebody speaks; sure: how much it sounds like the name; rang: it has just ended once more */
const RATE = 16000, FRAME = 512, HOP = 256, BANDS = 40, SLOW = 0.04, EPS = 1e-5, GAIN = 0.9, BIAS = 2, ROOT = 0.5, KERNEL = 7, FIRST = 5, BEFORE = 2 * RATE, OPENS = 62, UP = 10;

/* The numbers of each layer in a fixed order, 16 bit each, behind a scale of 32 bit for each row (a row makes one number of the next layer). */
function unpack(buffer) {
  const v = new DataView(buffer);
  if (v.getUint32(0, true) !== 0x4e474132) throw Error('not a listener');       // "2AGN"
  const steps = Array.from({ length: v.getUint32(12, true) }, (_, i) => v.getUint32(16 + 4 * i, true));
  let at = 16 + 4 * steps.length;
  const limit = v.getFloat32(4, true), WIDE = v.getUint32(8, true);
  const rows = (n, each) => { const out = new Float32Array(n * each); for (let r = 0; r < n; r++) { const scale = v.getFloat32(at, true); at += 4; for (let i = 0; i < each; i++, at += 2) out[r * each + i] = v.getInt16(at, true) * scale; } return out; };
  const plain = n => { const out = new Float32Array(n); for (let i = 0; i < n; i++, at += 4) out[i] = v.getFloat32(at, true); return out; };
  const net = { limit, wide: WIDE, first: rows(WIDE, BANDS * FIRST), firstBias: plain(WIDE), blocks: steps.map(step => ({ step, time: rows(WIDE, KERNEL), mix: rows(WIDE, WIDE), bias: plain(WIDE) })), last: rows(2, WIDE), lastBias: plain(2) };
  if (at !== buffer.byteLength) throw Error('not a listener');
  return net;
}

class Listener {
  constructor(net) {
    this.net = net; this.wide = net.wide;
    const mel = f => 2595 * Math.log10(1 + f / 700), hz = m => 700 * (10 ** (m / 2595) - 1), lo = mel(80), hi = mel(7600);
    const at = Array.from({ length: BANDS + 2 }, (_, i) => hz(lo + (hi - lo) * i / (BANDS + 1)) / (RATE / FRAME));
    // Only the lines that a band has: [first line, weights]
    this.bands = Array.from({ length: BANDS }, (_, b) => {
      const all = Array.from({ length: FRAME / 2 + 1 }, (_, l) => Math.max(0, Math.min((l - at[b]) / (at[b + 1] - at[b]), (at[b + 2] - l) / (at[b + 2] - at[b + 1]))));
      const from = Math.max(0, all.findIndex(w => w > 0));
      return [from, Float32Array.from(all.slice(from).filter((w, i, rest) => rest.slice(i).some(x => x > 0)))];
    });
    this.window = Float32Array.from({ length: FRAME }, (_, i) => 0.5 - 0.5 * Math.cos(2 * Math.PI * i / FRAME));
    this.cos = Float64Array.from({ length: FRAME / 2 }, (_, i) => Math.cos(2 * Math.PI * i / FRAME));
    this.sin = Float64Array.from({ length: FRAME / 2 }, (_, i) => -Math.sin(2 * Math.PI * i / FRAME));
    this.turned = Uint16Array.from({ length: FRAME }, (_, i) => { let r = 0; for (let b = 1; b < FRAME; b <<= 1) r = r << 1 | (i & b ? 1 : 0); return r; });
    this.re = new Float64Array(FRAME); this.im = new Float64Array(FRAME); this.power = new Float64Array(FRAME / 2 + 1);
    this.reset();
  }
  reset() {
    this.opens = 0; this.asked = false;
    this.left = new Float32Array(FRAME); this.has = 0; this.slow = null; this.odd = 0;
    this.past = new Float32Array(BANDS * FIRST); this.at = 0;
    this.rings = this.net.blocks.map(b => ({ size: (KERNEL - 1) * b.step + 1, at: 0, data: new Float32Array(((KERNEL - 1) * b.step + 1) * this.wide) }));
  }
  /* As if it had listened to a still room for two seconds. With nothing behind it, it does not notice who speaks as soon as the microphone opens: of 130 such questions in the cab's
     noise 37 counted as silence, and in a still room one in ten was cut off. With this none. */
  settle() {
    let n = 1;
    this.hear(Float32Array.from({ length: 2 * RATE }, () => ((n = n * 48271 % 2147483647) / 2147483647 - 0.5) / 50));
    this.still = [this.past, ...this.rings.map(r => r.data)].map(x => x.slice()); this.places = [this.at, this.odd, ...this.rings.map(r => r.at)];
    this.begin();
  }
  /* Many a microphone gives nothing, or next to nothing, for a moment after it is opened, and some a gap behind the first bit. Measured against that the room that comes then is loud: it was
     taken for speech, and the question was over before anybody had spoken. So in the first second, until somebody speaks, it begins anew when the sound arrives only then.
     asked: the driver touched the button. While it only waits for the name nothing begins anew: there what comes out of the silence is the name, and its first part would be lost. */
  begin() {
    [this.past, ...this.rings.map(r => r.data)].forEach((x, i) => x.set(this.still[i]));
    [this.at, this.odd] = this.places; this.rings.forEach((r, i) => { r.at = this.places[2 + i]; });
    this.has = 0; this.slow = null; this.opens = OPENS;
  }
  arrives(e) {
    const all = x => x.reduce((sum, v) => sum + v), now = all(e);
    if (this.asked && (!now || this.slow && now > UP * all(this.slow))) { this.begin(); return true; }
    if (now) this.opens--;
    return false;
  }
  /* What this sound completes, for every 32 ms: [the name has just ended, somebody speaks], each above 0 when it is more likely than not. */
  hear(sound) {
    const out = [];
    for (let i = 0; i < sound.length;) {
      if (this.asked && this.opens && !this.has && !sound[i]) { i++; continue; }
      const some = Math.min(FRAME - this.has, sound.length - i);
      this.left.set(sound.subarray(i, i + some), this.has);
      this.has += some; i += some;
      if (this.has < FRAME) break;
      const bands = this.frame();
      if (!bands) continue;
      this.left.copyWithin(0, HOP); this.has = FRAME - HOP;
      const n = this.step(bands);
      if (n === null) continue;
      if (n[1] > 0) this.opens = 0;             // somebody speaks: what is quiet from now on is between the words
      out.push(n);
    }
    return out;
  }
  frame() {
    const { re, im, turned, cos, sin, power } = this;
    for (let i = 0; i < FRAME; i++) { re[turned[i]] = this.left[i] * this.window[i]; im[i] = 0; }
    for (let half = 1; half < FRAME; half <<= 1) {
      const skip = FRAME / 2 / half;
      for (let from = 0; from < FRAME; from += 2 * half) for (let k = 0; k < half; k++) {
        const a = from + k, b = a + half, c = cos[k * skip], s = sin[k * skip], x = re[b] * c - im[b] * s, y = re[b] * s + im[b] * c;
        re[b] = re[a] - x; im[b] = im[a] - y; re[a] += x; im[a] += y;
      }
    }
    for (let i = 0; i <= FRAME / 2; i++) power[i] = re[i] * re[i] + im[i] * im[i];
    const e = Float64Array.from(this.bands, ([from, w]) => { let sum = 0; for (let i = 0; i < w.length; i++) sum += w[i] * power[from + i]; return sum; });
    if (this.opens && this.arrives(e)) return null;
    if (!this.slow) this.slow = Float64Array.from(e);
    return Float32Array.from(e, (now, b) => { const slow = this.slow[b] += SLOW * (now - this.slow[b]); return (now / (EPS + slow) ** GAIN + BIAS) ** ROOT - BIAS ** ROOT; });
  }
  step(bands) {
    const { net, past, wide: WIDE } = this;
    past.set(bands, this.at * BANDS);
    const newest = this.at;
    this.at = (this.at + 1) % FIRST;
    if (this.odd++ % 2) return null;
    let x = new Float32Array(WIDE);
    for (let c = 0; c < WIDE; c++) {
      let sum = net.firstBias[c];
      const row = c * BANDS * FIRST;          // [band][time], the oldest first
      for (let t = 0; t < FIRST; t++) { const from = (newest + 1 + t) % FIRST * BANDS; for (let b = 0; b < BANDS; b++) sum += net.first[row + b * FIRST + t] * past[from + b]; }
      x[c] = sum > 0 ? sum : 0;
    }
    net.blocks.forEach((block, n) => {
      const ring = this.rings[n], { size, data } = ring, y = new Float32Array(WIDE), out = new Float32Array(WIDE);
      data.set(x, ring.at * WIDE);
      for (let t = 0; t < KERNEL; t++) {
        const from = (ring.at + size - (KERNEL - 1 - t) * block.step) % size * WIDE;
        for (let c = 0; c < WIDE; c++) y[c] += block.time[c * KERNEL + t] * data[from + c];
      }
      ring.at = (ring.at + 1) % size;
      for (let c = 0; c < WIDE; c++) { let sum = block.bias[c]; for (let i = 0, row = c * WIDE; i < WIDE; i++) sum += block.mix[row + i] * y[i]; out[c] = x[c] + (sum > 0 ? sum : 0); }
      x = out;
    });
    let name = net.lastBias[0], voice = net.lastBias[1];
    for (let c = 0; c < WIDE; c++) { name += net.last[c] * x[c]; voice += net.last[WIDE + c] * x[c]; }
    return [name, voice];
  }
}

/* The name was said when two numbers one after the other are above the limit; then it rests, so that one call counts once. */
class Bell {
  constructor(limit) { this.limit = limit; this.before = this.now = -99; this.rest = 0; }
  ring(n) {
    const both = this.now = Math.min(n, this.before);
    this.before = n;
    if (this.rest > 0) { this.rest--; return false; }
    if (both <= this.limit) return false;
    this.rest = 45;                            // about a second and a half
    return true;
  }
}

if (typeof module === 'object') module.exports = { Listener, Bell, unpack };
else registerProcessor('aoa-listen', class extends AudioWorkletProcessor {
  constructor({ processorOptions: { net, asked } }) {
    super();
    const numbers = unpack(net);
    this.ear = new Listener(numbers); this.ear.settle(); this.ear.asked = !!asked; this.bell = new Bell(numbers.limit);
    this.past = new Float32Array(BEFORE); this.at = 0; this.came = 0; this.part = new Float32Array(2 * HOP); this.has = 0; this.record = false; this.over = false; this.voice = -99; this.rang = false;
    this.port.onmessage = ({ data }) => {
      if (data.record && !this.record && data.back) this.before(data.back * RATE / 1000);
      if ('record' in data) this.record = this.ear.asked = data.record;
      if (data.over) this.over = true;
    };
  }
  // What was said just before the touch, in one piece.
  before(most) {
    const n = Math.min(most, this.came);
    if (n) this.port.postMessage({ sound: Float32Array.from({ length: n }, (_, i) => this.past[(this.at + BEFORE - n + i) % BEFORE]), voice: this.voice, sure: this.bell.now });
    this.has = 0;
  }
  process([[sound]]) {
    if (!sound) return !this.over;
    for (const x of sound) { this.past[this.at] = x; this.at = (this.at + 1) % BEFORE; }
    this.came = Math.min(BEFORE, this.came + sound.length);
    this.part.set(sound, this.has); this.has += sound.length;
    for (const [name, voice] of this.ear.hear(sound)) {
      this.voice = voice;
      if (!this.bell.ring(name)) continue;
      if (this.record) this.rang = true;         // called while it records already: what it records for may have been no call
      else {
        this.record = true; this.has = 0;
        this.port.postMessage({ heard: this.bell.now, sound: Float32Array.from(this.past, (_, i) => this.past[(this.at + i) % BEFORE]) });
      }
    }
    if (this.has === this.part.length) { if (this.record) this.port.postMessage({ sound: this.part.slice(), voice: this.voice, sure: this.bell.now, rang: this.rang }); this.has = 0; this.rang = false; }
    return !this.over;
  }
});
