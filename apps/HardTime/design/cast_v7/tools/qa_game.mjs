// The inmates in the real game (2026-12-22): how big each one stands, and each reaction's key moment, per window size.
//   BB_BASE=http://localhost:4197 node design/cast_v7/tools/qa_game.mjs <out dir> <size> [who,who] [what@seconds,...]
// `what` is a __HM_CAST__ kind (win, winBig, trigger, warden = a searchlight landed) or `idle`. The ticker is stopped at
// that moment, so the picture is the frame the game drew then. Writes <who>_<what>_<t>.png and sizes.json.
import { mkdirSync, writeFileSync, existsSync, readFileSync } from 'node:fs';
import path from 'node:path';
import { open, sleep } from '../../qa/review_1127/tools/cdp_lib.mjs';
import { boot } from '../../qa/review_1127/tools/boot.mjs';

const [out, size, whos = 'prisoner,digger,bruiser', shots = 'idle@0'] = process.argv.slice(2);
mkdirSync(out, { recursive: true });
// one is already picked, or the pick screen would stand in front of everything
const preload = `try { localStorage.setItem('hardTime.inmate', '${whos.split(',')[0]}'); } catch {}`;
const p = await open({ size, out, params: 'currency=USD&lang=en', preload });
const rows = [];
try {
  await boot(p);
  await sleep(1500);
  await p.evaluate(`(() => {
    const app = window.__PIXI_APP__;
    const find = (o, l) => { if (o.label === l) return o; for (const c of o.children || []) { const r = find(c, l); if (r) return r; } return null; };
    window.__CAST_VIEW__ = (who) => find(app.stage, 'ht-cast-' + who);
    window.__FREEZE_AT__ = (kind, sec) => new Promise((done) => {
      app.ticker.start();
      if (kind !== 'idle') window.__HM_CAST__(kind);
      const t0 = performance.now();
      const tick = () => { if (performance.now() - t0 >= sec * 1000) { app.ticker.stop(); app.render(); done((performance.now() - t0) / 1000); } else requestAnimationFrame(tick); };
      requestAnimationFrame(tick);
    });
    return true; })()`);
  for (const who of whos.split(',')) {
    await p.evaluate(`window.__PIXI_APP__.ticker.start(); window.__HM_INMATE__('${who}')`);
    if (!await p.waitFor(`!!window.__CAST_VIEW__('${who}')`, 80)) throw Error(`${who} never appeared`);
    await sleep(700);
    const place = await p.evaluate(`(() => { const v = window.__CAST_VIEW__('${who}'); return { scale: v.scale.x, x: v.x, y: v.y, depth: v.parent.getChildIndex(v) }; })()`);
    rows.push({ size, who, ...place });
    console.log(size, who, JSON.stringify(place));
    for (const shot of shots.split(',')) {
      const [kind, t] = shot.split('@');
      const at = await p.evaluate(`window.__FREEZE_AT__('${kind}', ${Number(t)})`);
      await p.css(`${size}_${who}_${kind}_${t}`);
      if (Math.abs(at - t) > 0.06) console.log(`  ${kind}@${t}: caught at ${at.toFixed(3)}`);
      await p.evaluate('window.__PIXI_APP__.ticker.start(); true');
      await sleep(kind === 'idle' ? 100 : 2600);
    }
  }
  if (p.problems.length) console.log('problems:', p.problems.slice(0, 8).join('\n'));
  else console.log(size, 'no console errors or failed requests');
} finally {
  p.cleanup();
}
const f = path.join(out, 'sizes.json');
const old = existsSync(f) ? JSON.parse(readFileSync(f, 'utf8')) : [];
writeFileSync(f, JSON.stringify([...old.filter((r) => !rows.some((n) => n.size === r.size && n.who === r.who)), ...rows], null, 1));
process.exit(0);
