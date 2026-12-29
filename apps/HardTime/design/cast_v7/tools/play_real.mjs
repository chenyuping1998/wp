//   BB_BASE=http://localhost:4197 OUT=<dir> node design/cast_v7/tools/play_real.mjs <size> <digger|bruiser> <book> <x1|turbo> <drawing> [drawing…]
//   base books: 11 = free games (torso_dig_*), 28 = 53.8x big win (torso_thump_*), 745 = a searchlight (head_peek)
// the new motions where the game itself plays them (no debug call): real rounds, photographed the moment a drawing appears
import { open, sleep } from '../../qa/review_1127/tools/cdp_lib.mjs';
import { boot } from '../../qa/review_1127/tools/boot.mjs';
const [size, who, book, turbo, ...names] = process.argv.slice(2);
const p = await open({ size, out: process.env.OUT, params: `currency=USD&lang=en&inmate=${who}` });
try { await boot(p); await sleep(1200);
  await p.evaluate(`(() => { const app = window.__PIXI_APP__; window.__HM_TURBO__(${turbo === 'turbo'}); const find = (o) => { if (o.label === 'ht-cast-${who}') return o; for (const c of o.children || []) { const r = find(c); if (r) return r; } };
    window.__LOG__ = []; window.__WAIT__ = null; window.__HIT__ = false; let last = ''; const t0 = performance.now(), T = () => +((performance.now() - t0) / 1000).toFixed(2);
    app.ticker.add(() => { const v = find(app.stage), on = v && v.visible; const s = on ? v.children.filter((m) => m.visible && /-(torso|head|arm_front_punch|arm_front_half)[-_a-z]*$/.test(m.label || '')).map((m) => m.label.replace('ht-cast-${who}-', '').replace(/head-head_(idle|blink)/, 'head')).join(' ') : 'gone';
      if (s !== last) { const was = last; last = s; window.__LOG__.push([T(), s]); const w = window.__WAIT__; const has = (t) => t.split(' ').some((x) => x.endsWith('-' + w)); if (w && has(s) && !has(was)) { window.__WAIT__ = null; setTimeout(() => { app.ticker.stop(); window.__HIT__ = true; }, 0); } } }); return true; })()`);
  await p.evaluate(`window.__LOG__.length = 0; window.__WAIT__ = '${names[0]}'; __stub.force(${book})`); await p.space();
  for (let i = 0; i < names.length; i++) {
    if (!await p.waitFor('window.__HIT__', 60)) { console.log(names[i], 'NEVER SEEN'); break; }
    await sleep(60); await p.css(`${size}_${who}_${turbo}_${i}_${names[i]}`); await p.evaluate(`window.__HIT__ = false; window.__WAIT__ = ${JSON.stringify(names[i + 1] ?? null)}; window.__PIXI_APP__.ticker.start(); true`);
  }
  await sleep(3500); console.log(size, who, turbo, (await p.evaluate('window.__LOG__')).map(([t, s]) => t + ' ' + s).join(' | ').slice(0, 1500)); console.log(p.problems.filter((s) => !s.startsWith('WARNING')).slice(0, 2).join('\n').slice(0, 300));
} finally { p.cleanup(); }
