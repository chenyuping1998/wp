// The inmates through real rounds (2026-12-22): a small win, a big win, reactions on top of reactions (normal and turbo),
// then free games (the warden must stand in) and back.
//   BB_BASE=http://localhost:4197 node design/cast_v7/tools/play_game.mjs <out dir> <size> <who> [turbo]
// Pictures of each stage + a line per stage: who stood there, which clips ran, console errors. Books are the playtest
// stub's: 745 = 0.6x with a searchlight, 28 = 53.8x, 11 = LOCKDOWN free games 27.4x.
import { mkdirSync } from 'node:fs';
import { open, sleep } from '../../qa/review_1127/tools/cdp_lib.mjs';
import { boot } from '../../qa/review_1127/tools/boot.mjs';
const [out, size, who, turbo] = process.argv.slice(2);
mkdirSync(out, { recursive: true });
const preload = `try { localStorage.setItem('hardTime.inmate', '${who}'); } catch {}`;      // already picked: no pick screen in the way
const p = await open({ size, out, params: `currency=USD&lang=en&inmate=${who}`, preload });
const tag = `${size}_${who}${turbo ? '_turbo' : ''}`;
let failed = 0;
const fail = (m) => { failed++; console.log('  FAIL', m); };
try {
  await boot(p); await sleep(1200);
  await p.evaluate(`(() => { const app = window.__PIXI_APP__;
    if (${!!turbo}) window.__HM_TURBO__(true);
    const all = () => { const r = []; const walk = (o) => { if (/^ht-cast-(prisoner|warden|digger|bruiser)$/.test(o.label || '') && o.visible) r.push(o); for (const c of o.children || []) walk(c); }; walk(app.stage); return r; };
    window.__SEEN__ = []; let last = '';
    app.ticker.add(() => { const s = all().map((v) => v.label.slice(8) + (v.alpha < 1 ? '~' : '')).join('+') + ' ' + window.__HM_GAME__().gameType; if (s !== last) { last = s; window.__SEEN__.push(s); } });
    return true; })()`);
  const seen = () => p.evaluate('window.__SEEN__.splice(0)');
  const spin = async (name, book, expected, picks) => {
    const start = await p.evaluate('__stub.stats()'); await seen();
    await p.evaluate(`__stub.force(${book})`); await p.space();
    const t0 = Date.now(); let n = 0, clickAt = Date.now(), done = false; const log = [];
    while (Date.now() - t0 < 60000) {
      const st = await p.evaluate('__stub.stats()');
      log.push(...await seen());
      if (n < picks.length && Date.now() - t0 > picks[n] * 1000) { await p.css(`${tag}_${name}_${String(picks[n]).padStart(4, '0')}`); n++; }
      if (st.rounds > start.rounds && Math.abs(st.won - start.won - expected) < 1e-5 && n >= picks.length) { done = true; break; }
      if (name === 'free' && Date.now() - clickAt > 5000) { await p.click(p.vw / 2, p.vh * 0.42); clickAt = Date.now(); }
      await sleep(150);
    }
    await sleep(2500); log.push(...await seen());
    await p.css(`${tag}_${name}_after`);
    console.log(tag, name, `${((Date.now() - t0) / 1000).toFixed(0)} s`, done ? 'settled' : 'NOT SETTLED', '|', log.join(' > '));
    if (!done) fail(`${name} did not settle`);
    return log;
  };
  await spin('small', 745, 0.6, turbo ? [1] : [2, 3]);
  await spin('big', 28, 53.8, turbo ? [1.5, 2.5] : [2.5, 3.5, 5]);
  for (const k of ['win', 'win', 'winBig', 'warden', 'win']) { await p.evaluate(`window.__HM_CAST__('${k}')`); await sleep(turbo ? 220 : 420); }
  await p.css(`${tag}_burst`);
  await sleep(2500);
  const log = await spin('free', 11, 27.4, turbo ? [6, 12] : [8, 16, 24]);
  if (!log.some((s) => s.includes('warden') && s.includes('freegame'))) fail('the warden never stood in the free games');
  if (!(await p.evaluate(`(() => { let ok = false; const walk = (o) => { if (o.label === 'ht-cast-${who}' && o.visible) ok = true; for (const c of o.children || []) walk(c); }; walk(window.__PIXI_APP__.stage); return ok; })()`))) fail(`${who} did not come back`);
  // back from the free games he stands where he belongs: the bruiser beside the board between the housing and the symbols
  // (option B), everyone else behind the housing
  const [frame, man, board] = await p.evaluate(`(() => { const k = window.__PIXI_APP__.stage.children, src = (o) => o.texture?.source?.resource?.src || o.texture?.source?.label || ''; const has = (o, f) => f(o) || (o.children || []).some((c) => has(c, f));
    return [k.findIndex((c) => has(c, (o) => /frame_bg/.test(src(o)))), k.findIndex((c) => c.label === 'ht-cast-${who}'), k.findIndex((c) => has(c, (o) => o.label === 'ht-board'))]; })()`);
  const front = who === 'bruiser' && p.vw > p.vh; console.log(tag, 'layers: housing', frame, who, man, 'symbols', board);
  if (!(man < board && (front ? man > frame : man < frame))) fail('he came back on the wrong layer');
  const errors = p.problems.filter((s) => !s.startsWith('WARNING'));
  if (errors.length) fail(errors.slice(0, 4).join('\n').slice(0, 700));
} finally { p.cleanup(); }
console.log(tag, failed ? `${failed} FAILED` : 'OK');
process.exit(failed ? 1 : 0);
