// What the driver means: the network of mind/, counted here in a thread of its own, so that the page never waits for it.
// Nothing leaves the machine. In:  {id, say, before}   out: {id, sure: [[class, share], ...]} with the likeliest first, or {id, bad}.
'use strict';

const START = 0, PAD = 1, END = 2, STRANGE = 3, MOST = 64, BEFORE = 24;

class Mind {
  // file: an ArrayBuffer that mind/pack.py wrote. "AOM1", length of the head, the head, then all numbers on borders of four bytes.
  constructor(file) {
    const long = new DataView(file).getUint32(4, true), text = (from, size) => new TextDecoder().decode(new Uint8Array(file, from, size));
    if (text(0, 4) !== 'AOM1') throw new Error('not a mind');
    Object.assign(this, JSON.parse(text(8, long)));
    const base = 8 + long, words = text(base + this.words[0], this.words[1]).split('\n');
    this.score = new Float32Array(file, base + this.score, words.length);
    this.word = new Map(words.map((w, n) => [w, n]));
    this.longest = words.reduce((most, w) => Math.max(most, w.length), 0);
    this.t = {};
    for (const [name, [rows, cols, at, by]] of Object.entries(this.tables))
      this.t[name] = { rows, cols, w: by < 0 ? new Float32Array(file, base + at, rows * cols) : new Int8Array(file, base + at, rows * cols), by: by < 0 ? null : new Float32Array(file, base + by, rows) };
  }

  // The best way to put the text together from known pieces.
  pieces(text) {
    text = text.normalize('NFKC').replace(/[\u0000-\u0008\u000e-\u001f\u007f\u200b\u200e\u200f\u2060\ufeff]/g, '').replace(/[\s\u200c\u200d\u2581]+/g, ' ');
    if (!text) return [];
    const s = '\u2581' + text.replace(/^ /, '').replace(/ /g, '\u2581'), n = s.length;
    const best = new Float64Array(n + 1).fill(-Infinity), from = new Int32Array(n + 1), piece = new Int32Array(n + 1);
    best[0] = 0;
    for (let i = 0; i < n; i++) {
      if (best[i] === -Infinity) continue;
      const one = s.codePointAt(i) > 0xffff ? 2 : 1;
      let alone = false;
      for (let len = 1; len <= this.longest && i + len <= n; len++) {
        const id = this.word.get(s.substr(i, len));
        if (id === undefined || id <= STRANGE) continue;
        alone ||= len === one;
        if (best[i] + this.score[id] > best[i + len]) { best[i + len] = best[i] + this.score[id]; from[i + len] = i; piece[i + len] = id; }
      }
      if (!alone && best[i] + this.strange > best[i + one]) { best[i + one] = best[i] + this.strange; from[i + one] = i; piece[i + one] = STRANGE; }
    }
    const out = [];
    for (let i = n; i > 0; i = from[i]) if (piece[i] !== STRANGE || out[out.length - 1] !== STRANGE) out.push(piece[i]);       // strange signs in a row are one
    return out.reverse();
  }

  numbers(say, before) {
    const stood = before ? this.pieces(before) : [];
    return [START, ...(stood.length ? [...stood.slice(0, BEFORE), END] : []), ...this.pieces(say).slice(0, MOST - BEFORE - 3), END];
  }

  // y = W x + b for every piece; x and y hold them one after the other.
  _through(x, many, name, y) {
    const { rows, cols, w, by } = this.t[name + '.weight'], plus = this.t[name + '.bias'].w;
    for (let m = 0; m < many; m++) {
      const at = m * cols, to = m * rows;
      for (let r = 0; r < rows; r++) {
        const row = r * cols;
        let a = 0, b = 0, c = 0, d = 0;
        for (let k = 0; k < cols; k += 4) {
          a += w[row + k] * x[at + k];
          b += w[row + k + 1] * x[at + k + 1];
          c += w[row + k + 2] * x[at + k + 2];
          d += w[row + k + 3] * x[at + k + 3];
        }
        y[to + r] = (a + b + c + d) * (by ? by[r] : 1) + plus[r];
      }
    }
    return y;
  }

  // Each piece to mean 0 and spread 1, then the learnt factor and shift.
  _even(x, many, name) {
    const g = this.t[name + '.weight'].w, b = this.t[name + '.bias'].w, wide = this.wide;
    for (let m = 0; m < many; m++) {
      const at = m * wide;
      let mean = 0, spread = 0;
      for (let k = 0; k < wide; k++) mean += x[at + k];
      mean /= wide;
      for (let k = 0; k < wide; k++) spread += (x[at + k] - mean) ** 2;
      const by = 1 / Math.sqrt(spread / wide + 1e-12);
      for (let k = 0; k < wide; k++) x[at + k] = (x[at + k] - mean) * by * g[k] + b[k];
    }
  }

  // The logarithms of the shares of all classes.
  read(say, before) {
    const ids = this.numbers(say, before), many = ids.length, { wide, heads, inner } = this, each = wide / heads;
    const words = this.t['words.weight'], places = this.t['places.weight'], x = new Float32Array(many * wide);
    ids.forEach((id, m) => {
      for (let k = 0; k < wide; k++) x[m * wide + k] = words.w[id * wide + k] * words.by[id] + places.w[m * wide + k] * places.by[m];
    });
    this._even(x, many, 'first');
    const q = new Float32Array(many * wide), k = new Float32Array(many * wide), v = new Float32Array(many * wide), y = new Float32Array(many * wide), o = new Float32Array(many * wide);
    const up = new Float32Array(many * inner), share = new Float64Array(many), root = 1 / Math.sqrt(each);
    for (let n = 0; n < this.layers; n++) {
      const l = `layers.${n}.`;
      this._through(x, many, l + 'q', q); this._through(x, many, l + 'k', k); this._through(x, many, l + 'v', v);
      y.fill(0);
      for (let h = 0; h < heads; h++) for (let i = 0; i < many; i++) {
        const qi = i * wide + h * each;
        let most = -Infinity, sum = 0;
        for (let j = 0; j < many; j++) {
          const kj = j * wide + h * each;
          let a = 0;
          for (let e = 0; e < each; e++) a += q[qi + e] * k[kj + e];
          share[j] = a * root;
          if (share[j] > most) most = share[j];
        }
        for (let j = 0; j < many; j++) sum += share[j] = Math.exp(share[j] - most);
        for (let j = 0; j < many; j++) {
          const a = share[j] / sum, vj = j * wide + h * each;
          for (let e = 0; e < each; e++) y[qi + e] += a * v[vj + e];
        }
      }
      this._through(y, many, l + 'o', o);
      for (let i = 0; i < x.length; i++) x[i] += o[i];
      this._even(x, many, l + 'n1');
      this._through(x, many, l + 'up', up);
      for (let i = 0; i < up.length; i++) up[i] = bend(up[i]);
      this._through(up, many, l + 'down', o);
      for (let i = 0; i < x.length; i++) x[i] += o[i];
      this._even(x, many, l + 'n2');
    }
    const mean = new Float32Array(wide);
    for (let m = 0; m < many; m++) for (let e = 0; e < wide; e++) mean[e] += x[m * wide + e] / many;
    const out = this._through(mean, 1, 'last', new Float32Array(this.classes.length)), most = Math.max(...out);
    let sum = 0;
    for (const a of out) sum += Math.exp(a - most);
    return out.map(a => a - most - Math.log(sum));
  }

  // The classes in their order: [[name, share], ...]
  sure(say, before, many = 6) {
    const p = this.read(say, before);
    return Array.from(p, (a, n) => [this.classes[n], Math.exp(a)]).sort((a, b) => b[1] - a[1]).slice(0, many);
  }
}

// GELU, x * (1 + erf(x / sqrt 2)) / 2. The error function by Numerical Recipes' erfc, right to seven places.
function bend(x) {
  const z = Math.abs(x) * Math.SQRT1_2, t = 1 / (1 + 0.5 * z);
  const c = t * Math.exp(-z * z - 1.26551223 + t * (1.00002368 + t * (0.37409196 + t * (0.09678418 + t * (-0.18628806 + t * (0.27886807 + t * (-1.13520398 + t * (1.48851587 + t * (-0.82215223 + t * 0.17087277)))))))));
  return x * (x >= 0 ? 1 - c / 2 : c / 2);
}

if (typeof module !== 'undefined') module.exports = { Mind };
else if (typeof WorkerGlobalScope !== 'undefined') {
  const ready = fetch(new URL('mind.bin', self.location.href)).then(r => { if (!r.ok) throw new Error(r.status); return r.arrayBuffer(); }).then(b => new Mind(b));
  ready.then(() => postMessage({ ready: true }), e => postMessage({ ready: false, bad: String(e) }));
  onmessage = async e => {
    const { id, say, before } = e.data;
    try { postMessage({ id, sure: (await ready).sure(say, before) }); }
    catch (bad) { postMessage({ id, bad: String(bad) }); }
  };
}
