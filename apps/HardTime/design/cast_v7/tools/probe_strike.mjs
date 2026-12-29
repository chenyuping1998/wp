// The bruiser's punch against the last reel, in the real page (2026-12-23, option B): a round whose win reaches reel 5,
// with a punch thrown into the volley, at every size. Every tick: he must be over the housing and under the symbols, his
// stance must be off the rail, and how far any symbol's ink on reel 5 laps over the fist (the symbol wins: it is drawn on
// top). Then photographs the full punch over a settled board, over the volley, and the tick with the most lap.
//   BB_BASE=http://localhost:4197 node design/cast_v7/tools/probe_strike.mjs <out dir> [size,size] [who]
import { mkdirSync } from 'node:fs';
import { open, sleep } from '../../qa/review_1127/tools/cdp_lib.mjs'; import { boot } from '../../qa/review_1127/tools/boot.mjs';
const [out, sizes = '1440x900,1600x900,1024x768,480x270,860x720'] = process.argv.slice(2); mkdirSync(out, { recursive: true });
const p = await open({ size: '1440x900', out, params: 'currency=USD&lang=en&inmate=bruiser' }); let bad = 0;
const ORDER = `(() => { const st = window.__PIXI_APP__.stage, k = st.children; const has = (o, f) => f(o) || (o.children || []).some((c) => has(c, f)); const src = (o) => o.texture?.source?.resource?.src || o.texture?.source?.label || '';
  return [k.findIndex((c) => has(c, (o) => /frame_bg/.test(src(o)))), k.findIndex((c) => /^ht-cast-/.test(c.label || '')), k.findIndex((c) => has(c, (o) => o.label === 'ht-board'))]; })()`;
try {
  await boot(p); await sleep(800);
  await p.evaluate(`(() => { const app = window.__PIXI_APP__, INK = { h1: .459, h2: .459, h3: .438, h4: .438, h5: .451, fs: .463, sw: .42, w: .469 }; const src = (o) => o.texture?.source?.resource?.src || o.texture?.source?.label || '';
    window.__M__ = null; window.__STOP__ = 0;
    app.ticker.add(() => { const m = window.__M__; if (!m) return; m.ticks++; let v = null, rail = null; const syms = [];
      const walk = (o, a) => { a *= o.alpha ?? 1; if (!o.visible || a < .3) return; if (o.label === 'ht-cast-bruiser') v ||= o; const f = src(o); if (/frame_bg/.test(f)) rail ||= o; const n = f.match(/hardTimeSymbols\\/(h[1-5]|fs|sw|w)\\./); if (n) syms.push([n[1], o]); for (const c of o.children || []) walk(c, a); };
      walk(app.stage, 1); if (!v || !rail) { m.missing++; return; } const b = rail.getBounds(), cells = b.x + b.width * 1195 / 1280, edge = b.x + b.width * 1274 / 1280;
      const fist = v.children.filter((c) => c.visible && /arm_front|fist_front|hand_front/.test(c.label || '')).map((c) => c.getBounds()).sort((x, y) => x.x - y.x)[0]; if (!fist) { m.noFist++; return; }
      const body = Math.min(...v.children.filter((c) => c.visible && !/arm_front|fist_front|hand_front|shadow/.test(c.label || '') && c.geometry).map((c) => c.getBounds().x));
      m.tip = Math.min(m.tip, fist.x - cells); m.body = Math.min(m.body, body - edge); let lap = -999, who = '';
      for (const [n, o] of syms) { const q = o.getBounds(); if (q.x + q.width / 2 < cells - b.width * .2) continue; if (q.y + q.height * .95 < fist.y || q.y + q.height * .05 > fist.y + fist.height) continue; const r = q.x + q.width / 2 + q.width * INK[n] - fist.x; if (r > lap) { lap = r; who = n; } }
      if (lap > m.lap) { m.lap = lap; m.who = who; m.at = m.ticks; } if (window.__STOPLAP__ && lap >= window.__STOPLAP__) { window.__STOPLAP__ = 0; window.__STOPPED__ = true; setTimeout(() => app.ticker.stop(), 0); }
      if (window.__STOP__ && fist.x - cells <= window.__STOP__) { window.__STOP__ = 0; window.__STOPPED__ = true; setTimeout(() => app.ticker.stop(), 0); } }, null, -45); return true; })()`);
  for (const s of sizes.split(',')) {
    const [width, height] = s.split('x').map(Number); await p.send('Emulation.setDeviceMetricsOverride', { width, height, deviceScaleFactor: 1, mobile: false }, p.sessionId); p.vw = width; p.vh = height; await sleep(900);
    const [frame, man, board] = await p.evaluate(ORDER); if (!(frame < man && man < board)) { bad++; console.log(s, 'FAIL order: frame, man, symbols =', frame, man, board); }
    const measure = async (name, run) => { await p.evaluate('window.__M__ = { ticks: 0, missing: 0, noFist: 0, tip: 999, body: 999, lap: -999, who: "", at: 0 }; true'); await run(); const m = await p.evaluate('(() => { const m = window.__M__; window.__M__ = null; return m; })()');
      console.log(s, name, `${m.ticks} ticks, fist ${m.tip.toFixed(1)} px from the last cell, body ${m.body.toFixed(1)} px from the rail, most symbol ink over the fist ${m.lap.toFixed(1)} px ${m.who}`, m.missing || m.noFist ? `(missing ${m.missing}, no fist ${m.noFist})` : ''); if (m.body < 0) { bad++; console.log('  FAIL body on the rail'); } return m; };
    const freeze = async (name, tip) => { await p.evaluate(`window.__STOPPED__ = false; window.__STOP__ = ${tip}; true`); const ok = await p.waitFor('window.__STOPPED__', 30, 100); await sleep(80); await p.css(`${s}_${name}`); await p.evaluate('window.__PIXI_APP__.ticker.start(); true'); if (!ok) { bad++; console.log('  FAIL never reached', name); } };
    let tip = -1; await measure('settled board', async () => { await p.evaluate("window.__HM_CAST__('win')"); await sleep(1500); tip = await p.evaluate('window.__M__.tip') + .6; });
    await measure('settled board again', async () => { await p.evaluate("window.__HM_CAST__('win')"); await freeze('punch', tip); await sleep(1200); });
    const { lap: most } = await measure('win on reel 5', async () => { await p.evaluate('__stub.force(22333); true'); await p.space(); await p.waitFor('window.__HM_LINES__().count > 0', 100, 50); await p.evaluate("window.__HM_CAST__('win')"); await freeze('volley', tip); await sleep(1500); await p.evaluate("window.__HM_CAST__('win')"); await sleep(1500); });
    if (most > 0) { await p.evaluate(`window.__STOPPED__ = false; window.__STOPLAP__ = ${most * .8}; window.__M__ = { lap: -999 }; __stub.force(22333); true`); await sleep(2500); await p.space(); await p.waitFor('window.__HM_LINES__().count > 0', 100, 50); let ok = false;
      for (let i = 0; i < 6 && !ok; i++) { await p.evaluate("window.__HM_CAST__('win')"); ok = await p.waitFor('window.__STOPPED__', 13, 100); } if (ok) await p.css(`${s}_most`); else console.log(s, 'the tick with the most lap did not come again'); await p.evaluate('window.__STOPLAP__ = 0; window.__M__ = null; window.__PIXI_APP__.ticker.start(); true'); await sleep(1500); }
    await p.waitFor("window.__HM_REELS__().every((r) => r.motion === 'stopped')", 40, 100); await sleep(2500);
  }
  const e = p.problems.filter((x) => !x.startsWith('WARNING')); if (e.length) { bad++; console.log(e[0].slice(0, 300)); }
} finally { p.cleanup(); }
console.log(bad ? `${bad} FAILED` : 'OK'); process.exit(bad ? 1 : 0);
