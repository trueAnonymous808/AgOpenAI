'use strict';
/* Does in the guidance program what the driver asked Agronika for. It runs in the program's own page, and is the only place that sends a command: what is not in the list below can not be done.
   It sends what the program's button sends, so every condition of the program holds. It looks first how things are, since the buttons switch over, and it says "done" only when the program tells it back.

   const deeds = AgronikaDeeds.make({
     send: command => {},          // to the program, such as 'autosteer.toggle'
     tick: () => tick,             // what the program drew last: {op: {...}, tools: {...}, activeTrackName, crossTrackError}
     config: () => config,         // {autosteer: {nudgeDistance}, display: {isDayMode}}
     flags: () => 3,               // how many there are; may be left out
     sim: () => ({on, speed, ten}),   // the simulator, the speed that is set there in km/h, and whether it goes ten times as fast; without it nothing is done with the simulator
     linked: () => true,           // the program is there
     mine: () => true,             // this screen has the control
     view: { get: () => ({ scale, tilt, steep }), set: ({ scale, tilt }) => {} },   // the map on this screen: pixels to a metre, how far it is tilted, and how far it can be; without it the view stays as it is
     bounded: () => true,          // the field has a boundary; without it nothing is said about that
     said: () => ({text, at}),     // the last thing that the program told its driver, in the driver's language, and when (performance.now())
   });
   await deeds.act('steer-on', { cm, until })   // until: Date.now() after which it is not wanted any more (performance.now() is another one in each page)
      -> { done: true, was: false }             // was: it was so already, nothing was sent
       | { done: false, why: 'control' | 'link' | 'late' | 'failed', said: 'AutoSteer not available - no active track' }
      with, where it is so: name (the line that is chosen now), cm (how far the line was shifted), stopped: true (the steering went off because of it),
      idle: true (AutoSteer is on, but the steering module says that it does not steer), few: 4 (there is no such section, only so many),
      contour: true (while contour is on the program follows no line and makes no turn), turning: true (not while it makes a turn), bare: true (the field has no boundary, so no turn comes by itself),
      ended: ['turns-off'] (what the program switched off with it), before: true (the sections are as they were, some on and some off)
   deeds.now()   -> how each thing is, for the tiles; null without the program

   'line-back' and 'sections-back' undo the last shift, and what was last done to all the sections; id tells then which deed that was.

   cm is how far a line is shifted, in cm. For one section it is which one, for the rows that are skipped in a turn how many.
   docs/PLAN-DEEDS.md says why it is as it is. */
const AgronikaDeeds = (() => {
  const WAIT = 2000, NEXT = 3000, PLANS = 4000, LOOK = 50, SETTLE = 300, HEARD = 1000, HOLDS = 600, MOST = 200, STEPS = 40, KMH = 8, ZOOM = 1.7, NEAREST = 200, FARTHEST = 0.2;       // ms until the program has to have told it back; so long the next one waits for it; a turn is looked for first; between two looks; until what was sent has had its effect; after the program's words, then they were its no; so long the steering has to have stayed on; cm; so many touches of a button at most

  function make({ send, tick, config, flags = () => null, sim = null, linked, mine, view = null, bounded = null, said = () => null }) {
    const op = () => tick()?.op || {}, tools = () => tick()?.tools || {};
    // How it is, what makes it so, for each thing that is on or off.
    const SWITCH = {
      steer: { is: () => !!op().autoSteer, on: ['autosteer.toggle'], off: () => ['autosteer.toggle'] },
      // One that was switched by its number leaves the button for all of them as it is: so each is looked at, and with that button alone these would stay.
      sections: { is: () => !!op().sectionAuto && !codes().includes(0), any: () => !!(op().sectionAuto || op().sectionManual) || codes().some(c => c), get on() { return op().sectionAuto ? touch(() => true) : ['section.master']; },
        off: () => op().sectionAuto ? ['section.master'] : op().sectionManual ? ['section.manual'] : touch(() => false) },
      turns: { is: () => !!op().youturn, on: ['youturn.toggle'], off: () => ['youturn.toggle'] },
      contour: { is: () => !!op().contour, on: ['contour.toggle'], off: () => ['contour.toggle'] },
      headland: { is: () => !!tools().headlandOn, on: ['headland.toggle'], off: () => ['headland.toggle'] },
      pick: { is: () => !!tools().autoTrack, on: ['track.autoTrack'], off: () => ['track.autoTrack'] },
      ...(sim ? { sim: { is: () => !!sim()?.on, on: ['sim.toggleEnable'], off: () => ['sim.toggleEnable'] } } : {}),
    };
    const goes = () => (sim?.()?.speed || 0) * (sim?.()?.ten ? 10 : 1);
    const day = () => !!config()?.display?.isDayMode, name = () => tick()?.activeTrackName || '', off = () => op().nudgeOffset || 0;

    // The line goes by the step that is set in the program, or by a quarter of it: as near as these come.
    function shift(side, cm) {
      const step = config()?.autosteer?.nudgeDistance;
      if (!(step > 0)) return null;
      const way = side === 'left' ? 'Left' : 'Right', quarters = cm === null ? 4 : Math.max(1, Math.round(4 * cm / step)), whole = Math.floor(quarters / 4), rest = quarters % 4;
      if (cm !== null && !(typeof cm === 'number' && cm > 0 && cm <= MOST) || whole + rest > STEPS) return null;
      return { cm: quarters * step / 4, commands: [...Array(whole).fill('track.nudge' + way), ...Array(rest).fill('track.fineNudge' + way)] };
    }
    /* The last shift, taken back. The program shifts to the driver's left or right, and tells the offset so: after the turn at the end of the field both are the other way round.
       So what was "right" may have to be undone with "right". Whether the tractor turned round is told by the offset itself; where that is nought, by the heading. */
    let last = null;
    const heading = () => tick()?.pose?.heading;
    function undo() {
      if (!last || name() !== last.name) return null;
      const turned = last.off && Math.abs(Math.abs(off()) - Math.abs(last.off)) < 0.001 ? off() * last.off < 0 : Math.cos(heading() - last.heading) < 0;
      return 'line-' + ((last.side === 'left') === turned ? 'left' : 'right');
    }
    // How the map lies on this screen. Nothing is sent for that, and it needs no control.
    function sight(id) {
      const v = view?.get(), zoom = { 'zoom-in': ZOOM, 'zoom-out': 1 / ZOOM }[id];
      if (!v || !zoom && id !== 'flat' && id !== 'deep') return null;
      const to = zoom ? { ...v, scale: Math.min(NEAREST, Math.max(FARTHEST, v.scale * zoom)) } : { ...v, tilt: id === 'deep' ? v.steep : 0 };
      return { is: Math.abs(to.scale / v.scale - 1) < 0.01 && Math.abs(to.tilt - v.tilt) < 0.01, to };
    }
    // One section, or one zone where the program has its sections in zones. A touch makes automatic of off, on of automatic, and off of on.
    function section(n) {
      const t = config()?.tool || {}, zones = t.isSectionsNotZones === false && t.zoneRanges ? t.zones : 0;
      return { many: zones || tick()?.sections?.length || 0, how: () => tick()?.sections?.[zones ? t.zoneRanges[n] - 1 : n - 1], command: zones ? `section.toggleZone|${n}` : `section.toggle|${n - 1}` };
    }
    const codes = () => Array.from(tick()?.sections || []);
    // Each of them, on or off; and the touches that bring those on, or off, that are not as they are wanted.
    const each = () => Array.from({ length: section(1).many }, (_, i) => section(i + 1).how() !== 0);
    const touch = to => each().flatMap((on, i) => { const s = section(i + 1); return on === to(i) ? [] : Array(to(i) || s.how() === 1 ? 1 : 2).fill(s.command); });
    /* What was done to all the sections, taken back: those that it switched are as they were, and no other. Were they switched by the button for all of them, that one comes first, or their own touches would leave it off. */
    let switched = null;
    function restore() {
      if (!switched || switched.was.length !== section(1).many) return null;
      const { was, is, button } = switched, now = each(), want = now.map((on, i) => was[i] !== is[i] ? was[i] : on), same = () => String(each()) === String(want);
      const all = want.every(Boolean), none = !want.some(Boolean), more = { id: none ? 'sections-off' : 'sections-on', ...(all || none ? {} : { before: true }) };
      if (none) return { ...plan('sections-off'), more };
      let first = button && !op()[button];
      return { is: same() && !first, commands: first ? [button === 'sectionAuto' ? 'section.master' : 'section.manual'] : touch(i => want[i]), so: same, more, first: () => first && op()[button] && each().every(Boolean), then: () => { first = false; return touch(i => want[i]); } };
    }
    const rows = () => tools().skipRows || 0, skips = () => tools().skipMode || 0, tram = () => tools().tramMode || 0;
    const skip = n => Array((n - rows() + 10) % 10).fill('youturn.skipCycle');            // 0 to 9, and round again
    // What a deed is: {is: it is so already, commands, so: the program tells that it is done, more: what else is to be told; first, then: so far, and what is to be sent now}
    function plan(id, cm) {
      if (id === 'sections-back') return restore();
      const [what, how] = id.split(/-(?=[a-z]+$)/), s = Object.hasOwn(SWITCH, what) && SWITCH[what];
      // On, but the module does not steer: that is not what was asked for, and is told.
      if (id === 'steer-on') return { is: s.is(), commands: s.on, so: () => s.is() && !op().moduleNotSteering, half: s.is };
      if (what === 'sim' && !sim?.()) return null;
      // Its tractor drives off at a working speed; the button makes it half a km/h faster. Only the simulator's: no word makes a real tractor go or stop.
      if (id === 'sim-go') return sim().on ? { is: goes() > 0, commands: Array(Math.ceil(2 * ((sim().ten ? 1 : KMH) - sim().speed))).fill('sim.speedUp'), so: () => goes() > 0 } : null;
      if (id === 'sim-stop') return sim().on ? { is: !goes(), commands: ['sim.stop'], so: () => !goes() } : null;
      if (s && how === 'on') return { is: s.is(), commands: s.on, so: s.is };
      if (s && how === 'off') return { is: !(s.any || s.is)(), commands: s.off(), so: () => !(s.any || s.is)() };
      if (id === 'night' || id === 'day') return { is: day() === (id === 'day'), commands: ['display.toggleTheme'], so: () => day() === (id === 'day') };
      if (id === 'turn-left' || id === 'turn-right') return { is: false, commands: ['youturn.manual' + (how === 'left' ? 'Left' : 'Right')], so: () => !!op().executing, wait: PLANS };
      if (id === 'line-left' || id === 'line-right') {
        const to = shift(how, cm), was = off();
        return to && { side: how, is: false, commands: to.commands, so: () => Math.abs(Math.abs(off() - was) - to.cm / 100) < 0.004, more: { cm: to.cm } };
      }
      if (id === 'line-here') { const was = off(), xte = tick()?.crossTrackError; return { is: !!name() && !op().executing && Math.abs(xte) < 0.005, commands: ['track.snapPivot'], so: () => Math.abs(off() - was) > 0.0005 }; }
      if (id === 'line-next' || id === 'line-before') { const was = name(); return { is: false, commands: [how === 'next' ? 'track.cycle' : 'track.cycleBack'], so: () => name() && name() !== was, name: true }; }
      if (id === 'line-zero') return { is: !!name() && Math.abs(off()) < 0.0005, commands: ['track.resetNudge'], so: () => !!name() && Math.abs(off()) < 0.0005 };
      if (what === 'section') {
        const s = section(cm), on = () => s.how() !== 0;
        if (!Number.isInteger(cm) || cm < 1 || cm > s.many) return { few: s.many };
        return { is: on() === (how === 'on'), commands: Array(how === 'off' && s.how() !== 1 ? 2 : 1).fill(s.command), so: () => on() === (how === 'on'), more: { cm } };
      }
      if (id === 'skip') return Number.isInteger(cm) && cm > 0 && cm < 10 ? { is: rows() === cm, commands: skip(cm), so: () => rows() === cm, more: { cm } } : null;
      // The mode that skips every other row, or what is worked already, ends first: with it the program skips one at least.
      if (id === 'skip-off') { let mode = skips(); return { is: !mode && !rows(), commands: mode ? Array(3 - mode).fill('youturn.skipToggle') : skip(0), so: () => !skips() && !rows(), first: () => mode && !skips(), then: () => { mode = 0; return skip(0); } }; }
      // All, only the lines, only the outer ones, off; or on and off, where there are only lines: so one touch, and a look.
      if (what === 'tram') { let was = tram(); return { is: (was > 0) === (how === 'on'), commands: ['tram.cycle'], so: () => (tram() > 0) === (how === 'on'), first: () => tram() !== was, then: () => { was = tram(); return ['tram.cycle']; } }; }
      if (id === 'flag') { const was = flags(); return { is: false, commands: ['flag.placeHere'], so: () => was === null || flags() > was }; }
      return null;
    }

    let busy = null, sent = 0, leaving = null, left = -1, ends = null, offAt = -1;    // the deed that is under way, and since when; the steering that is being switched off, and when that was last sent; it may go off by itself now; when "off" was last asked for
    const look = () => new Promise(r => setTimeout(r, LOOK));
    /* Whoever wants the steering off sees that something is wrong: that waits for no other deed. But the button only switches over, so it is touched once, and not blindly:
       "on" that the program has not told back yet, or another line, which switches the steering off by itself, would make "on" of it. */
    /* The program calls its link quiet when nothing came for 0.8 s, and gives it up after 2.5 s: an order in between waits as long as it may. What stands there when the link is back is old until the next
       word of the program: it may have let go of the steering meanwhile, and of the control, which it then gives back. */
    async function reach(until) {
      const old = tick(), here = () => linked() && tick() && tick() !== old;
      while (performance.now() < until && !(here() && mine())) await look();
      return here();
    }
    async function leave(until) {
      if (!linked() || !tick()) { if (!await reach(until)) return { done: false, why: 'link' }; }
      else if (mine() && performance.now() > until) return { done: false, why: 'late' };
      const steered = !!op().autoSteer, since = performance.now();
      while (performance.now() - since < WAIT && (busy === 'steer-on' ? !op().autoSteer : (busy || ends) && op().autoSteer && performance.now() - sent < SETTLE)) await look();
      if (!linked() || !tick()) return { done: false, why: 'link' };
      if (!mine()) return { done: false, why: 'control' };
      if (!op().autoSteer) return { done: true, was: !steered };
      const p = plan('steer-off'), from = performance.now();
      left = from; p.commands.forEach(send);
      while (performance.now() - from < WAIT) { await look(); if (p.so()) return { done: true, was: false }; }
      return refused(from);
    }
    const refused = (since, more) => { const s = said(); return { done: false, why: linked() ? 'failed' : 'link', ...(s && s.at >= since && s.text ? { said: String(s.text).slice(0, 300) } : {}), ...more }; };
    async function act(id, { cm = null, until = Date.now() + WAIT } = {}) {
      // It comes from another page, so it is a time of day. From here on the time of day does not count: the GPS or the network may set it at any moment.
      until = performance.now() + Math.min(until - Date.now(), WAIT);
      const no = (why, more) => ({ done: false, why, ...more });
      const asked = performance.now(), sees = sight(id);
      if (sees) { if (!sees.is) view.set(sees.to); return { done: true, was: sees.is }; }
      if (id === 'steer-off') { offAt = asked; return leaving ||= leave(until).finally(() => { leaving = null; }); }
      if (!linked() || !tick()) {
        if (!await reach(until)) return no('link');
        if (id === 'steer-on' && offAt >= asked) return no('failed');              // "off" was said after it
      }
      if (!mine()) return no('control');
      if (performance.now() > until) return no('late');
      // One after the other: what comes while the program still takes on the one before waits for that.
      if (busy === id || leaving && id === 'steer-on') return no('failed');        // the same once more at the same moment: a finger that shook; and it is going off
      const from = performance.now();
      while ((busy || leaving) && performance.now() - asked < NEXT) await look();
      if (busy || leaving) return no('late');
      until += performance.now() - from;
      if (id === 'steer-on' && offAt >= asked) return no('failed');
      if (!linked() || !tick()) return no('link');
      const back = id === 'line-back';
      if (back && last) { id = undo(); cm = last.cm; }
      // In contour mode the line is not followed, and the program has no button for it then. Shifted all the same, it would lie wrong without a word when contour is off again.
      // And it makes no turn then, by itself or by hand, and chooses no line.
      if (/^line-|^turn-|^(turns|pick)-on$/.test(id) && op().contour) return no('failed', { contour: true });
      // At the end of a turn the tractor looks back along the next row already, and the program still counts from the row before: "to the right" went to the left.
      if (/^line-(left|right|here)$|^turn-/.test(id) && op().executing) return no('failed', { turning: true });
      const p = typeof id === 'string' ? plan(id, cm) : null;
      if (p && 'few' in p) return no('failed', p.few ? { few: p.few } : {});
      if (!p) return no('failed');
      const steered = !!op().autoSteer, turned = !!op().youturn, since = performance.now(), sections = /^sections-/.test(id) && { was: each(), button: op().sectionAuto ? 'sectionAuto' : op().sectionManual ? 'sectionManual' : null };
      // Another line ends the automatic turns as well, and nothing on the card for the steering says so.
      const ended = () => turned && !op().youturn && id !== 'turns-off' ? ['turns-off'] : [];
      const end = more => ({ ...more, ...(p.more || {}), ...(ended().length ? { ended: ended() } : {}), ...(id === 'turns-on' && bounded?.() === false ? { bare: true } : {}), ...(id === 'contour-on' && op().youturn ? { contour: true } : {}), ...(p.name ? { name: name() } : {}), ...(back ? { id } : {}), ...(p.half && op().moduleNotSteering ? { idle: true } : {}), ...(steered && !op().autoSteer ? { stopped: true } : {}) });
      if (p.is) return end({ done: true, was: true });
      busy = id; sent = since;
      let under = true;                             // it is still this deed that is under way
      const free = () => { if (under) busy = null; under = false; };
      try {
        for (const c of p.commands) send(c);
        while (performance.now() - since < (p.wait || WAIT)) {
          await look();
          if (id === 'steer-on' && left >= since) return end({ done: true, was: false });     // it was on, and the driver has switched it off since
          if (!p.so()) {
            if (p.first?.()) p.then().forEach(send);
            // The program said something, and a second later it is still not so: that was its no. The steering has its whole time, so that it is never on after "it did not work".
            const s = said();
            if (id !== 'steer-on' && s?.text && s.at >= since && performance.now() - s.at > HEARD) break;
            continue;
          }
          if (sections) switched = { ...sections, is: each() };
          if (p.side) last = { side: p.side, cm: p.more.cm, name: name(), off: off(), heading: heading() };
          // With nothing to follow, or too fast, the program drops the steering that it just took on; another line, contour or the simulator's switch ends it. Both show a moment later (measured: up to 0.26 s).
          const holds = id === 'steer-on' || steered && /^contour|^line-(next|before)|^sim-o/.test(id);
          if (holds) { free(); if (id !== 'steer-on') ends = id; }     // the program has done it: the next one need not wait for that
          for (const at = performance.now(); holds && op().autoSteer && performance.now() - at < HOLDS;) await look();
          if (id === 'steer-on' && !op().autoSteer && left < since) return refused(since);
          return end({ done: true, was: false });
        }
        if (p.half?.()) return end({ done: true, was: false });
      } finally { free(); if (ends === id) ends = null; }
      return refused(since, { ...(steered && !op().autoSteer ? { stopped: true } : {}), ...(ended().length ? { ended: ended() } : {}) });
    }
    function now() {
      if (!linked() || !tick()) return null;
      return { ...Object.fromEntries(Object.entries(SWITCH).map(([n, s]) => [n, (s.any || s.is)()])), able: !!op().autoSteerAvail, idle: !!(op().autoSteer && op().moduleNotSteering), day: day(), name: name(),
        off: Math.round(100 * off()), step: config()?.autosteer?.nudgeDistance ?? null, mine: !!mine(), ...(sim ? { simSpeed: goes() } : {}), ...(view ? { view: true } : {}) };
    }
    return { act, now };
  }
  return { make };
})();
if (typeof module === 'object') module.exports = AgronikaDeeds;
