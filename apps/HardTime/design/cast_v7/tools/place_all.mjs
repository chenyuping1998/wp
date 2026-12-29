// Where every figure stands, at every window size, in one page (2026-12-23): scale, x, y, whether he is in front of the
// housing, and the housing / symbol-cell edges next to him. Run before and after a placement change and diff the two.
//   BB_BASE=http://localhost:4197 node design/cast_v7/tools/place_all.mjs <out.json> [who,who] [size,size,...] [fg]
// `fg` = play the stub's free-games book and measure the warden beside the board there (not the one on the opening card).
import { writeFileSync } from 'node:fs'; import path from 'node:path';
import { open, sleep } from '../../qa/review_1127/tools/cdp_lib.mjs'; import { boot } from '../../qa/review_1127/tools/boot.mjs';
const SIZES = '1440x900,1600x900,1920x1080,1280x720,1024x768,900x720,860x720,800x450,480x270,844x390,600x800,390x844,360x640';
const [out, whos = 'prisoner,digger,bruiser', sizes = SIZES, fg] = process.argv.slice(2); const rows = {};
const p = await open({ size: '1440x900', out: path.dirname(out), params: 'currency=USD&lang=en' });
const at = (who) => `(() => { const app = window.__PIXI_APP__, st = app.stage; let v = null, cell = null, rail = null;
  const walk = (o) => { if (!o.visible) return; if (o.label === 'ht-cast-${who}' && o.parent === st) v ||= o; if (/frame_bg/.test(o.texture?.source?.resource?.src || o.texture?.source?.label || '')) rail ||= o; for (const c of o.children || []) walk(c); }; walk(st);
  if (!v) return null; const kids = st.children, up = (o) => { while (o.parent !== st) o = o.parent; return kids.indexOf(o); }; const b = rail?.getBounds();
  return { scale: v.scale.x, x: v.x, y: v.y, inFront: rail ? up(v) > up(rail) : null, underBoard: up(v) < kids.findIndex((c) => c.children.some((k) => k.label === 'ht-board')),
    rail: b && b.x + b.width * 1274 / 1280, window: b && b.x + b.width * 1221 / 1280, cells: b && b.x + b.width * 1195 / 1280, w: innerWidth }; })()`;
const resize = async (s) => { const [width, height] = s.split('x').map(Number); await p.send('Emulation.setDeviceMetricsOverride', { width, height, deviceScaleFactor: 1, mobile: false }, p.sessionId); await sleep(900); };
try {
  await boot(p); await sleep(800);
  if (fg) { await p.evaluate('__stub.force(11); true'); await p.space();
    for (let i = 0; i < 80 && !(await p.evaluate(`window.__HM_GAME__().gameType === 'freegame' && !!${at('warden')}`)); i++) { await sleep(400); if (i % 10 === 9) await p.click(p.vw / 2, p.vh * 0.42); } }
  for (const who of fg ? ['warden'] : whos.split(',')) {
    if (!fg) await p.evaluate(`window.__HM_INMATE__('${who}')`);
    for (const s of sizes.split(',')) { await resize(s); await p.waitFor(`!!${at(who)}`, 6); rows[`${who} ${s}`] = await p.evaluate(at(who)); }
  }
  console.log(p.problems.filter((s) => !s.startsWith('WARNING')).slice(0, 2).join('\n').slice(0, 400));
} finally { p.cleanup(); }
writeFileSync(out, JSON.stringify(rows, null, 1)); console.log(Object.keys(rows).length, 'rows', Object.entries(rows).filter(([, r]) => !r).map(([k]) => k).join(', ')); process.exit(0);
