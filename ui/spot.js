'use strict';
/* Where on this page the button is that an answer names. It goes into both pages, AgOpenOS's and the program's: only the page itself knows.
   It reads and touches nothing, and only a place goes back: which of the asked names it is, and its rectangle. */
const AgronikaSpot = (() => {
  // "▶ Full" is "Full", "Configure Tool…" is "Configure Tool", "Auto Steer" is "AutoSteer". The signs of vowels (\p{M}) belong to the letters.
  const plain = s => String(s ?? '').normalize('NFKC').replace(/[^\p{L}\p{M}\p{N}]+/gu, '').toLowerCase();
  /* Buttons of the program's map that are only a picture, or have another name than their window. They count only as the first thing to touch:
     "U-Turn" is a button of the map, but behind "Vehicle & Tool" it is a page of that window. */
  const PICTURES = { 'app:Vehicle & Tool': '#ln-vehicle', 'app:Auto Steer Configuration': '#ln-autosteer', 'app:Quick AB Line': '#bn-quickab', 'app:AutoSteer': '#rn-steer', 'app:Auto sections': '#rn-auto', 'app:Manual sections': '#rn-manual',
    'app:U-Turn': '#rn-youturn', 'app:Contour': '#rn-contour', 'app:Auto track': '#rn-autotrack', 'app:Next track': '#rn-cycle', 'app:Snap line to pivot': '[data-cmd="track.snapPivot"]', 'app:SIM': '#sim-enable,#sim-launch' };
  // What is still shut away behind another button: that one is shown, until the thing itself is to be seen.
  const BEHIND = { 'app:Quick AB Line': '#bn-abmenu', 'app:Place Flag Here': '#bn-flags', 'app:Steer Wizard': '#ln-tools', 'app:NTRIP Profiles': '#ln-network', 'app:Full access': '#sb-role', 'app:Delete Contour Paths': '#bn-abmenu', 'app:App Settings': '#sb-menu', 'app:Hotkeys': '#ln-autosteer' };
  const TOUCHED = 'button,a,label,summary,select,input,[role=button],[role=tab],[role=switch],[onclick]', OURS = '#aoa-panel,#aoa-note,#aoa-keys,.aoa-pet,script,style,noscript,option';
  const known = new WeakMap();                   // a text that did not change is not worked out again
  const said = (key, raw) => { const was = known.get(key); if (was && was[0] === raw) return was[1]; const is = plain(raw); known.set(key, [raw, is]); return is; };

  // Only what the driver sees now: on the screen, not hidden, and with nothing over its middle.
  function seen(el) {
    const r = el.getBoundingClientRect(), x = r.x + r.width / 2, y = r.y + r.height / 2;
    if (r.width < 8 || r.height < 8 || x < 0 || y < 0 || x > innerWidth || y > innerHeight || r.width * r.height > innerWidth * innerHeight * 0.3) return null;
    if (el.checkVisibility && !el.checkVisibility({ opacityProperty: true, visibilityProperty: true })) return null;
    const over = document.elementFromPoint(x, y);
    return over && (el.contains(over) || over.contains(el) || over.closest('.aoa-pet')) ? { x: r.x, y: r.y, w: r.width, h: r.height } : null;
  }

  /* names: [[as it is written, which one it is], ...]. They stand in the order in which they are touched. The last one that is to be seen counts: behind "Auto Steer Configuration" comes "Gain / PWM" as soon as its window is open. */
  function find(names, root = document.body) {
    names = names.slice(0, 20);
    const wanted = new Map(names.map(([n], i) => [plain(n), i]).filter(([n]) => n)), most = Math.max(0, ...names.map(([n]) => String(n).length)) + 8;
    if (!wanted.size || !root) return null;
    let best = null;
    const take = (el, n, button) => {
      if (n === undefined || best && (n < best.n || n === best.n && best.button >= button) || el.closest(OURS)) return;
      const place = seen(el);
      if (place) best = { n, button, place };
    };
    for (const el of root.querySelectorAll('[title],[aria-label]')) for (const name of ['aria-label', 'title']) {
      const raw = el.getAttribute(name);
      if (raw && raw.length <= most) take(el, wanted.get(plain(raw)), el.matches(TOUCHED) ? 3 : 0);
    }
    for (const [list, rank] of [[PICTURES, 2], [BEHIND, -1]]) if (list[names[0][1]]) for (const el of root.querySelectorAll(list[names[0][1]])) take(el, 0, rank);
    const all = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
    for (let t = all.nextNode(); t; t = all.nextNode()) {
      if (t.data.length > most + 40 || t.data.trim().length < 2 && !/\S/.test(t.data)) continue;
      const n = wanted.get(said(t, t.data));
      if (n === undefined) continue;
      const on = t.parentElement.closest(TOUCHED);
      take(on || t.parentElement, n, on ? 3 : 1);
    }
    return best && { n: best.n, ...best.place };
  }
  return { find, plain };
})();
if (typeof module !== 'undefined') module.exports = AgronikaSpot;
