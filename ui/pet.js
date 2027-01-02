'use strict';
/* Agronika's figure. It sleeps beside her button, comes out when one talks with her, goes to the button that an answer names and points at it. While the tractor stands it takes a walk now and then.
   The driver chooses which one it is, or none. It is silent, takes no touch away, and never stands on what it shows.
   Drawn only while it moves: the machine has more to do. A new picture of the page is what costs, whatever is on it, so none is asked for that is not needed: 30 a second on its way, 12 when only its parts move.
   Asleep, standing or pointing for a while it costs nothing. */
const AgronikaPet = (() => {
  const KINDS = ['bird', 'sign', 'ear'], POSES = ['stand', 'walk', 'fly', 'point', 'talk', 'sleep'];
  const INK = '#141c29', STRAW = '#f6d77a', CREAM = '#efdfb0', BLUE = '#7cc0ff', WIDE = 132, HIGH = 126;      // the picture: 120 x 120 with some room, the feet at 112, looking to the right
  const swing = (most, t, often = 1) => most * Math.sin(t * 2 * Math.PI * often);
  const shape = (d, fill, w = 3) => `<path d="${d}" fill="${fill}" stroke="${INK}" stroke-width="${w}" stroke-linejoin="round" stroke-linecap="round"/>`;
  const stroke = (d, c, w) => `<path d="${d}" fill="none" stroke="${c}" stroke-width="${w}" stroke-linecap="round" stroke-linejoin="round"/>`;
  const limb = (d, c, w, rim = 5) => stroke(d, INK, w + rim) + stroke(d, c, w);
  const part = (name, inner) => `<g data-p="${name}">${inner}</g>`;
  const eye = (x, y, r = 4.6) => `<ellipse cx="${x}" cy="${y}" rx="${r}" ry="${r * 1.2}" fill="${INK}"/><circle cx="${x + r * 0.35}" cy="${y - r * 0.45}" r="${r * 0.36}" fill="#fff"/>`;
  const lid = (x, y, r = 5, c = INK) => stroke(`M${x - r} ${y}q${r} ${r} ${r * 2} 0`, c, 2.8);
  const LONG = [7, 15, 7], bars = (x, y) => LONG.map((l, i) => part('bar' + i, limb(`M${x + i * 8} ${y}v-${l}`, BLUE, 4.5, 3.5))).join('');
  const voice = (y, t, most = 0.45) => Object.fromEntries(LONG.map((_, i) => ['bar' + i, `translate(0 ${y}) scale(1 ${1 + swing(most, t + i * 0.27, 2.1)}) translate(0 ${-y})`]));
  const snore = (x, y) => part('zed', stroke(`M${x} ${y}h9l-9 10h9`, INK, 6.5) + stroke(`M${x} ${y}h9l-9 10h9`, '#fff', 3));
  // Which parts are to be seen only in some poses.
  const SEEN = { arm: p => p === 'point', fold: p => p !== 'point' && p !== 'fly', flap: p => p === 'fly', hang: p => p !== 'point', open: p => p !== 'sleep', shut: p => p === 'sleep', zed: p => p === 'sleep', talk: p => p === 'talk' };

  const DRAWN = {
    // The wagtail: the bird that walks behind the plough, in the fresh furrow.
    bird: {
      flies: true,
      draw: () => part('tail', shape('M42 70 3 60q-6-1-5 5l1 3q0 3 4 4l37 11z', '#2f3d55') + stroke('M36 74 4 65', '#fff', 2.6))
        + part('legB', limb('M55 90v19h8', '#4a5468', 3, 4)) + part('legA', limb('M67 90v19h8', '#4a5468', 3, 4))
        + shape('M28 73C28 54 46 46 66 46c22 0 31 16 26 33-5 15-22 19-39 16-15-2-25-10-25-22z', STRAW) + '<path d="M30 72C31 56 46 48 64 48 62 66 48 77 31 77z" fill="#7289ab"/>'
        + part('head', shape('M50 40a26 26 0 1 1 52 1c0 15-12 24-26 24S50 55 50 40z', '#fff') + '<path d="M51.600 42C50 24 62 15.600 76 15.600c11 0 20 6 23.500 15-9-3-14 1-21 1-9 0-11 11-26.900 10.400z" fill="#3b4c69"/>'
          + shape('M85 47l19 5.500-19 6.500q-4-6 0-12z', '#f0963c', 2.6) + part('open', eye(74, 43) + eye(93, 41.5, 4.2)) + part('shut', lid(74, 44) + lid(92, 43, 4)))
        + part('fold', shape('M56 60C42 56 27 68 22 89c17 4 35-1 42-15 3-7-1-12-8-14z', '#566c90') + stroke('M32 84c9 0 18-3 24-10M38 76c6 0 12-2 16-6', '#dfe8f5', 2.6))
        + part('arm', shape('M60 62c16-4 34-9 56-22-3 11-8 17-14 21 3 0 1 6-7 9 1 4-5 7-11 7-8 5-19 4-24-1-5-5-4-12 0-14z', '#566c90') + stroke('M76 68c9-2 17-6 24-11M78 75c6 0 10-2 14-5', '#dfe8f5', 2.6))
        + part('flap', shape('M62 62C52 40 30 22 8 16c0 10 3 17 8 22-3 1-1 8 6 11 0 5 6 9 12 10 6 9 18 12 26 10z', '#566c90') + stroke('M22 27c12 7 22 16 29 27M28 42c7 4 12 8 16 13', '#dfe8f5', 2.6))
        + part('talk', bars(98, 20)) + snore(98, 14),
      move(p, t, aim) {
        const walk = p === 'walk', fly = p === 'fly', down = p === 'sleep' ? 'translate(0 -7)' : '';
        return { ...voice(20, t), all: `translate(0 ${fly ? swing(3, t, 2.5) : walk ? -Math.abs(swing(3, t, 1.2)) : p === 'sleep' ? 7 : 0})${fly ? ' rotate(-8 60 70)' : ''}`,
          tail: `rotate(${walk ? swing(7, t, 2.4) : p === 'point' ? 8 + swing(8, t, 2.2) : p === 'stand' ? swing(9, t, 2.2) : p === 'sleep' ? -6 : 4} 42 76)`,
          legA: fly ? 'rotate(70 66 90)' : walk ? `rotate(${swing(28, t, 1.2)} 66 90)` : down, legB: fly ? 'rotate(74 56 90)' : walk ? `rotate(${-swing(28, t, 1.2)} 55 90)` : down,
          head: p === 'sleep' ? 'translate(-3 9) rotate(12 76 50)' : `translate(${walk ? swing(3, t, 2.4) : 0} 0) rotate(${p === 'talk' ? swing(4, t, 0.8) : p === 'point' ? aim * 0.4 - 4 : 0} 70 60)`,
          flap: `translate(62 66) scale(1 ${0.25 + 1.05 * Math.sin(t * 2 * Math.PI * 4)}) translate(-62 -66)`, arm: `translate(2 9) rotate(${aim + 6 + swing(4, t, 1.3)} 62 70)` };
      },
    },
    // The button itself, got down from the strip: its mouth is the three bars of the voice. Asleep it is the button again, and not to be seen beside it.
    sign: {
      button: true,
      draw: () => part('armB', limb('M33 62 17 70 15 84', CREAM, 6)) + part('legB', limb('M49 82 41 107h-5', CREAM, 7)) + part('legA', limb('M71 82 79 107h6', CREAM, 7))
        + part('head', `<circle cx="60" cy="56" r="34" fill="#24344f" stroke="${INK}" stroke-width="3"/><circle cx="60" cy="56" r="30.500" fill="none" stroke="${CREAM}" stroke-width="4"/>`
          + part('open', '<ellipse cx="54" cy="50" rx="4.600" ry="6.600" fill="#fff"/><ellipse cx="73" cy="50" rx="4.600" ry="6.600" fill="#fff"/>') + part('shut', lid(54, 51, 5, '#fff') + lid(73, 51, 5, '#fff'))
          + [4, 10, 4].map((l, i) => part('bar' + i, stroke(`M${56 + i * 8} ${70 - l / 2}v${l}`, BLUE, 5))).join('')
          + shape('M22 33c17 9 59 9 76 0 3-2 1-5-3-5l-14-1C80 13 73 9 60 9S40 13 39 27l-14 1c-4 0-6 3-3 5z', STRAW) + '<path d="M39.500 26c11 4.500 30 4.500 41 0" fill="none" stroke="#c9503c" stroke-width="5"/>')
        + part('hang', part('armA', limb('M87 62 103 70 105 84', CREAM, 6))) + part('arm', limb('M87 62 104 62 122 54', CREAM, 6)) + snore(104, 10),
      move(p, t, aim) {
        const walk = p === 'walk', asleep = p === 'sleep', down = asleep ? 'translate(0 -4)' : '';
        return { ...(p === 'talk' ? voice(70, t, 0.55) : Object.fromEntries(LONG.map((_, i) => ['bar' + i, asleep ? 'translate(0 70) scale(1 .4) translate(0 -70)' : '']))),
          all: `translate(0 ${walk ? -Math.abs(swing(4, t, 1.2)) : asleep ? 4 : 0}) rotate(${walk ? swing(4, t, 1.2) : p === 'talk' || p === 'stand' ? swing(2.5, t, 0.8) : p === 'point' ? 4 : 0} 60 108)`,
          legA: walk ? `rotate(${swing(24, t, 1.2)} 71 82)` : down, legB: walk ? `rotate(${-swing(24, t, 1.2)} 49 82)` : down, armA: walk ? `rotate(${-swing(22, t, 1.2)} 87 62)` : '',
          armB: walk ? `rotate(${swing(22, t, 1.2)} 33 62)` : p === 'talk' ? `rotate(${40 + swing(16, t, 0.9)} 33 62)` : '', head: asleep ? 'translate(2 3) rotate(9 60 60)' : '', arm: `rotate(${aim + swing(5, t, 1.3)} 87 62)` };
      },
    },
    // An ear of wheat: the ear is its hair, the leaves its arms.
    ear: {
      draw: () => part('legB', limb('M52 92v15h-7', '#5c9a4a', 5)) + part('legA', limb('M67 92v15h8', '#5c9a4a', 5)) + part('leafB', shape('M40 78C26 74 15 80 8 95c14 5 27 1 34-9z', '#74b45c'))
        + part('head', part('hair', limb('M60 20V-2M52 24 42 2M68 24 78 2', STRAW, 2.4, 2.6) + shape('M60 6c8 7 8 17 0 25-8-8-8-18 0-25z', '#f3cd63') + shape('M45 20c10 1 15 9 13 20-10-1-16-9-13-20z', '#e9b94c') + shape('M75 20c-10 1-15 9-13 20 10-1 16-9 13-20z', '#e9b94c')
            + shape('M35 34c11-1 18 6 18 18-11 1-19-6-18-18z', '#f3cd63') + shape('M85 34c-11-1-18 6-18 18 11 1 19-6 18-18z', '#f3cd63')) + shape('M31 70c0-16 12-27 29-27s29 11 29 27-12 26-29 26-29-10-29-26z', STRAW)
          + '<ellipse cx="42" cy="76" rx="5" ry="3.400" fill="#f1b268"/><ellipse cx="84" cy="76" rx="4" ry="3.400" fill="#f1b268"/>' + part('open', eye(54, 67, 5) + eye(76, 67, 5)) + part('shut', lid(54, 68) + lid(76, 68)) + lid(65, 79))
        + part('hang', part('leafA', shape('M80 80c14-4 25 2 32 17-14 5-27 1-34-9z', '#74b45c'))) + part('arm', shape('M78 78c8-14 22-22 42-26-4 20-16 34-38 36z', '#74b45c') + stroke('M84 82c8-11 17-18 28-24', '#d5efc4', 2.4))
        + part('talk', bars(98, 30)) + snore(96, 12),
      move(p, t, aim) {
        const walk = p === 'walk', asleep = p === 'sleep';
        return { ...voice(30, t), all: `translate(0 ${walk ? -Math.abs(swing(4, t, 1.2)) : asleep ? 3 : 0})${walk ? ` rotate(${swing(4, t, 1.2)} 60 110)` : ''}`,
          legA: walk ? `rotate(${swing(26, t, 1.2)} 67 92)` : '', legB: walk ? `rotate(${-swing(26, t, 1.2)} 52 92)` : '', leafB: walk ? `rotate(${swing(16, t, 1.2)} 42 82)` : p === 'talk' ? `rotate(${20 + swing(16, t, 0.9)} 42 82)` : '',
          leafA: walk ? `rotate(${swing(16, t, 1.2)} 80 84)` : '', hair: `rotate(${asleep ? 0 : swing(walk ? 5 : 3, t, walk ? 1.2 : 0.6)} 60 60)`, head: asleep ? 'translate(0 5) rotate(9 60 92)' : '', arm: `rotate(${aim + swing(5, t, 1.3)} 80 84)` };
      },
    },
  };
  const move = (kind, pose, t, aim = 0) => DRAWN[kind].move(pose, t, aim);
  const parts = kind => ['all', ...[...DRAWN[kind].draw().matchAll(/data-p="(\w+)"/g)].map(m => m[1])];

  // The drawing is made of what stands above and of nothing else; no style is written into it, which the terminal's rules for the page would not allow.
  function figure(kind, size) {
    const el = document.adoptNode(new DOMParser().parseFromString(`<svg xmlns="http://www.w3.org/2000/svg" viewBox="-6 -10 ${WIDE} ${HIGH}" width="${size}" height="${size * HIGH / WIDE}" aria-hidden="true">`
      + `<ellipse data-p="ground" cx="60" cy="112" rx="34" ry="5" fill="#000" opacity=".3"/>${part('all', DRAWN[kind].draw())}</svg>`, 'image/svg+xml').documentElement), all = [...el.querySelectorAll('[data-p]')];
    return { el, pose(pose, t = 0, aim = 0) {
      const how = move(kind, pose, t, aim), blinks = pose !== 'sleep' && t % 3.7 > 3.55;
      for (const x of all) {
        const n = x.dataset.p;
        if (how[n] !== undefined && x.getAttribute('transform') !== how[n]) x.setAttribute('transform', how[n]);
        if (SEEN[n]) x.style.display = (n === 'open' ? !blinks && SEEN.open(pose) : n === 'shut' ? blinks || SEEN.shut(pose) : SEEN[n](pose)) ? '' : 'none';
        else if (n === 'ground') x.style.display = pose === 'fly' ? 'none' : '';
      }
    } };
  }

  // By itself it walks only where it disturbs nobody: the tractor stands, and that was told a moment ago; nobody steers, and nobody has touched the screen for a while.
  const roams = ({ sample, now, touched, busy, calm }) => !busy && !calm && !!sample && now - sample.at < 5000 && !sample.engaged && Math.abs(sample.speed) < 0.15 && now - touched > 15000;

  // Beside the button, where there is more room; above or below it where there is none at its sides.
  function beside({ x, y, w, h }, size, wide, high) {
    const gap = 10, right = wide - (x + w) - gap, left = x - gap, top = Math.max(0, Math.min(high - size, y + h / 2 - size * 0.58));
    const at = Math.max(left, right) >= size ? { x: right > left ? x + w + gap : x - gap - size, y: top }
      : { x: Math.max(0, Math.min(wide - size, x + w / 2 - size)), y: y + h + gap + size <= high ? y + h + gap : Math.max(0, y - gap - size) };
    return { ...at, turn: at.x + size / 2 < x + w / 2 ? 1 : -1 };
  }

  /* One figure on the page. button: hers; panel, floor: where the panel ends and where the keys begin; where: asks the pages for the place of a name. */
  function live({ button, panel, floor = () => innerHeight, where, calm = () => false }) {
    const box = document.createElement('div'), ring = document.createElement('div');
    box.className = 'aoa-pet'; ring.className = 'aoa-pet aoa-ring'; box.hidden = ring.hidden = true; document.body.append(ring, box);
    let kind = null, drawing = null, size = 96, at = null, pose = 'sleep', turn = 1, aim = 0, goal = null, began = 0, frame = 0, drawn = 0, looks = '', until = 0, says = false;
    let shown = null, place = null, watch = 0, sample = null, touched = performance.now(), walk = 0, next = 0;       // walk: how many stops are left of a walk of its own
    const clock = () => performance.now(), later = () => clock() + 25000 + Math.random() * 35000;

    function home() {
      const b = button.getBoundingClientRect(), side = panel.hidden ? b.right + 8 : panel.getBoundingClientRect().right + 8;
      return { x: side, y: Math.max(0, Math.min(panel.hidden ? b.bottom : innerHeight, floor() - 2) - size) };
    }
    let wide = innerWidth;
    const gone = () => pose === 'sleep' && DRAWN[kind].button || at.x + size > wide;      // there is no room beside the panel on a narrow screen
    function put() {
      if (box.hidden !== gone()) box.hidden = gone();
      const small = pose === 'sleep' ? 0.7 : 1;       // asleep it covers less of the map
      box.style.transform = `translate(${at.x.toFixed(1)}px,${at.y.toFixed(1)}px) translate(0,${(size * (1 - small)).toFixed(1)}px) scale(${turn * small},${small})`;
      const is = pose + !!goal + box.hidden;
      if (is === looks) return;
      looks = is; box.style.transformOrigin = small < 1 ? '0 0' : '50% 0'; box.style.willChange = goal ? 'transform' : ''; box.dataset.pose = pose; button.classList.toggle('aoa-away', !!DRAWN[kind].button && !box.hidden);
    }
    function draw() {
      frame = 0;
      if (!kind) return;
      const now = clock(), t = now / 1000;
      if (goal) {
        const k = Math.min(1, (now - began) / goal.takes), even = goal.fly ? k * k * (3 - 2 * k) : k;
        at = { x: goal.from.x + (goal.x - goal.from.x) * even, y: goal.from.y + (goal.y - goal.from.y) * even - (goal.fly ? Math.sin(k * Math.PI) * 60 : 0) };
        pose = goal.fly ? 'fly' : 'walk';
        if (k === 1) { const then = goal.then; goal = null; at.y = Math.max(0, at.y); turn = 1; pose = 'stand'; until = now + 3000; then?.(); }
      } else if (says && pose !== 'point') { pose = 'talk'; until = now + 1000; }
      else if (now > until && pose !== 'point') { if (walk) stroll(); else pose = panel.hidden ? 'sleep' : 'stand'; }
      // What it does goes on for a few seconds and then stands still: also the arm that points.
      const still = !goal && !says && now > until;
      if (still || !goal || now - drawn > 80) { drawn = now; drawing.pose(pose, still ? 0 : t, aim); }
      put();
      if (!still) frame = setTimeout(() => requestAnimationFrame(draw), goal ? 20 : 70);
    }
    const wake = () => { if (kind && !frame) frame = requestAnimationFrame(draw); };
    function go(to, then) {
      if (!kind) return;
      const b = button.getBoundingClientRect();
      if (pose === 'sleep' && DRAWN[kind].button) at = { x: b.x + b.width / 2 - size / 2, y: b.y + b.height / 2 - size / 2 };       // down from its place
      const far = Math.hypot(to.x - at.x, to.y - at.y), fly = !!DRAWN[kind].flies && far > size * 2.5;
      if (far < 3 || calm()) { at = { x: to.x, y: to.y }; goal = null; pose = 'stand'; turn = 1; until = clock() + 3000; then?.(); }
      else { if (Math.abs(to.x - at.x) > 3) turn = to.x > at.x ? 1 : -1; began = clock(); pose = fly ? 'fly' : 'walk'; goal = { ...to, from: at, fly, then, takes: Math.max(300, far / size / (fly ? 5.5 : 3) * 1000) }; put(); }
      wake();
    }
    const back = () => { walk = 0; go(home()); };
    const stroll = () => { walk--; const h = home(); walk ? go({ x: Math.min(innerWidth - size, h.x + innerWidth * (0.08 + Math.random() * 0.25)), y: h.y }) : back(); };

    // It looks again and again where the button is: windows open, and the next name of the answer comes to be seen.
    async function look() {
      const mine = shown;
      if (!mine) return;
      if (clock() > mine.until) return rest();
      let found = null;
      try { found = await where(mine.names); } catch { /* not to be seen */ }
      if (mine !== shown) return;
      if (!found) { if (place) { place = null; ring.hidden = true; back(); } return; }
      if (place && ['x', 'y', 'w', 'h'].every(k => Math.abs(place[k] - found[k]) < 2)) return;
      place = found; ring.hidden = false;
      for (const [k, v] of [['left', found.x - 7], ['top', found.y - 7], ['width', found.w + 14], ['height', found.h + 14]]) ring.style[k] = v + 'px';
      if (!kind) return;
      const to = beside(found, size, innerWidth, floor());
      go(to, () => { turn = to.turn; pose = 'point'; until = clock() + 5000;
        const dx = Math.abs(found.x + found.w / 2 - to.x - size / 2), dy = found.y + found.h / 2 - to.y - size * 0.58; aim = Math.max(-60, Math.min(40, Math.atan2(dy, Math.max(dx, 1)) * 180 / Math.PI)); });
    }
    function rest() { clearInterval(watch); shown = place = null; ring.hidden = true; if (pose === 'point' || goal) back(); }

    addEventListener('pointerdown', () => { touched = clock(); if (walk) back(); }, true);
    addEventListener('resize', () => { if (kind) { measure(); if (!shown) back(); else place = null; } });
    const measure = () => { wide = innerWidth; size = Math.round(Math.max(72, Math.min(112, Math.min(innerWidth, innerHeight) * 0.12))); Object.assign(drawing.el.style, { width: size + 'px', height: size * HIGH / WIDE + 'px' }); };        // the page has a size of its own for drawings
    setInterval(() => {
      if (!kind || walk || goal || pose !== 'sleep' || document.hidden) return;
      if (!roams({ sample, now: clock(), touched, busy: !panel.hidden || !!shown, calm: calm() })) { next = 0; return; }
      if (!next) next = later(); else if (clock() > next) { next = 0; walk = 2 + Math.round(Math.random()); stroll(); }
    }, 1000);

    return {
      // Which one it is from now on; null for none. shows: it comes out at once, for the driver has just chosen it.
      take(which, shows) {
        kind = KINDS.includes(which) ? which : null; box.replaceChildren(); button.classList.remove('aoa-away'); walk = 0; goal = null; pose = 'sleep'; looks = '';
        if (!kind) { box.hidden = true; return; }
        drawing = figure(kind, size); box.dataset.kind = kind; box.append(drawing.el); measure(); at = home(); drawing.pose(pose); put();
        if (shows) { pose = 'stand'; until = clock() + 3000; wake(); }
      },
      show(names) { rest(); if (!names.length) return; shown = { names, until: clock() + 120000 }; watch = setInterval(look, 700); look(); },
      rest, settle() { if (kind && !shown) back(); },
      says(yes) { if (says !== yes) { says = yes; wake(); } },
      drive(s) { sample = { at: clock(), speed: s.speed, engaged: s.engaged }; if (walk && !roams({ sample, now: clock(), touched: -1e9, busy: false, calm: false })) back(); },
    };
  }
  return { KINDS, POSES, figure, live, roams, beside, parts, move };
})();
if (typeof module !== 'undefined') module.exports = AgronikaPet;
