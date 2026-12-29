// The swap frames in the REAL renderer (2026-12-23): every tick of every reaction, normal and turbo, which drawings the
// page shows (one mesh per drawing, spineCastFigure.ts) against what the same CastDirector shows in Node: never two
// drawings in one slot, no combination the rig does not have, the clip's combinations in the clip's order. Then the
// first frame each swapped drawing appears and the first frame it is gone, photographed.
//   BB_BASE=http://localhost:4197 node --experimental-strip-types design/cast_v7/tools/probe_swaps.mjs <out dir> <who> [size]
import fs from 'node:fs'; import path from 'node:path'; import { fileURLToPath } from 'node:url';
import { readCastSkeleton } from '../../../src/game/spineCastData.ts'; import { CastDirector } from '../../../src/game/castDirector.ts';
import { open, sleep } from '../../qa/review_1127/tools/cdp_lib.mjs'; import { boot } from '../../qa/review_1127/tools/boot.mjs';
const [out, who, size = '1440x900'] = process.argv.slice(2); fs.mkdirSync(out, { recursive: true });
const rig = JSON.parse(fs.readFileSync(path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../../../static/assets/castLayers/v7', who, 'cast.spine.json'), 'utf8'));
const many = Object.fromEntries(Object.entries(rig.skins[0].attachments).map(([s, a]) => [s, Object.keys(a).length > 1]));
const open_ = (s) => s.replace(/head-head_(blink|idle)\b/, 'head-head');          // blinking runs on its own clock
const order = (kind) => { const sk = readCastSkeleton(rig), d = new CastDirector(sk, { ...rig.cast, variants: [] }), r = []; d.step(0.3); d.react(kind, 1);
  for (let i = 0; i < 1200; i++) { d.step(1 / 240); const s = open_(sk.slots.flatMap((x) => { const a = x.getAppliedPose().attachment; return a ? [many[x.data.name] ? `${x.data.name}-${a.name}` : x.data.name] : []; }).sort().join(' ')); if (s !== r.at(-1)) r.push(s); } return r; };
const all = Object.keys(rig.cast.reactions).map(order);
const p = await open({ size, out, params: `currency=USD&lang=en&inmate=${who}` }); let bad = 0;
try {
  await boot(p); await sleep(1000);
  await p.evaluate(`(() => { const app = window.__PIXI_APP__, pre = 'ht-cast-${who}-';
    const find = (o) => { if (o.label === 'ht-cast-${who}') return o; for (const c of o.children || []) { const r = find(c); if (r) return r; } return null; };
    window.__SIG__ = []; window.__STOP__ = null; window.__STOPPED__ = false; let last = '';
    app.ticker.add(() => { const v = find(app.stage); if (!v) return; const s = v.children.filter((m) => m.visible && m.geometry && String(m.label).startsWith(pre)).map((m) => m.label.slice(pre.length)).sort().join(' ');
      window.__TICKS__ = (window.__TICKS__ || 0) + 1; const prev = last; if (s !== last) { last = s; window.__SIG__.push(s); }
      const w = window.__STOP__; if (w && (w.on ? !prev.includes(w.name) && s.includes(w.name) : prev.includes(w.name) && !s.includes(w.name))) { window.__STOP__ = null; window.__STOPPED__ = true; setTimeout(() => app.ticker.stop(), 0); } }, null, -40);
    return true; })()`);
  for (const turbo of [false, true]) {
    await p.evaluate(`window.__HM_TURBO__(${turbo})`);
    for (const kind of Object.keys(rig.cast.reactions)) {
      await p.evaluate('window.__SIG__.length = 0; window.__TICKS__ = 0; true'); await p.evaluate(`window.__HM_CAST__('${kind === 'wild' ? 'warden' : kind}')`); await sleep(turbo ? 1700 : 2900);
      const [sig, ticks] = await p.evaluate('[window.__SIG__.slice(), window.__TICKS__]'), want = order(kind);
      const seen = sig.map(open_).filter((s, i, a) => s !== a[i - 1]);
      const twice = seen.filter((s) => { const slots = s.split(' ').map((x) => Object.keys(many).filter((n) => x === n || x.startsWith(n + '-')).sort((a, b) => b.length - a.length)[0]); return new Set(slots).size !== slots.length; });
      const alien = seen.filter((s) => !want.includes(s) && !all.some((w) => w.includes(s)));
      // the idle variation may come in on its own clock: every stretch between two rests must be some clip, in its order
      const rest = want[0], runs = [[]]; for (const s of seen) if (s === rest) runs.push([]); else runs.at(-1).push(s);
      const inOrder = (run, w) => { let k = 0; for (const s of run) { k = w.indexOf(s, k) + 1; if (!k) return false; } return true; };
      const played = runs.filter((r) => r.length); for (const r of played) if (!all.some((w) => inOrder(r, w))) alien.push('order of no clip: ' + r.map((s) => s.length).join('>'));
      if (twice.length || alien.length) bad++;
      console.log(who, kind, turbo ? 'turbo' : 'x1', `${ticks} ticks, ${seen.length} of ${want.length} drawing states`, twice.length || alien.length ? `BAD two in a slot: ${twice.slice(0, 2)} | not in the clip: ${alien.slice(0, 2)}` : `ok (${played.length} clip${played.length === 1 ? '' : 's'} in that time)`);
    }
  }
  await p.evaluate('window.__HM_TURBO__(false)');
  const clip = rig.cast.reactions, first = (kind) => { const names = (rig.animations[clip[kind]].slots?.torso?.attachment ?? []).map((k) => k.name).filter((n) => n && n !== 'torso'); return [names[0], ...names.slice(1).filter((n, i, a) => a.indexOf(n) === i && n !== names[0])]; };
  const picks = who === 'bruiser' ? [['win', 'arm_front_half', 1], ['win', 'arm_front_half', 0], ['winBig', first('winBig')[0], 1], ...first('winBig').slice(1).map((n) => ['winBig', n, 1]), ['trigger', 'torso_half', 1], ['trigger', 'torso_half', 0]]
    : [['win', 'torso_push', 1], ['winBig', 'torso_raise', 1], ['winBig', 'torso_raise', 0], ...first('trigger').map((n) => ['trigger', n, 1]), ['wild', 'head_peek', 1], ['wild', 'head_peek', 0]];
  for (const [kind, name, on] of picks) {
    // from rest only: `win` asked for while the idle variation plays the same clip is answered by it (castDirector), nothing new would appear
    await p.evaluate('window.__STOP__ = null; window.__PIXI_APP__.ticker.start(); true'); await p.waitFor("/torso-torso( |$)/.test(window.__SIG__.at(-1) || 'torso-torso') && !/arm_front_(half|punch)/.test(window.__SIG__.at(-1) || '')", 40); await sleep(300);
    await p.evaluate(`window.__STOPPED__ = false; window.__STOP__ = { name: '${name}', on: ${!!on} }; window.__HM_CAST__('${kind === 'wild' ? 'warden' : kind}')`);
    if (!await p.waitFor('window.__STOPPED__', 40)) { bad++; console.log(kind, name, 'never seen', await p.evaluate('JSON.stringify([window.__STOP__, window.__STOPPED__, window.__TICKS__, window.__PIXI_APP__.ticker.started, window.__SIG__.slice(-3)])')); }
    await sleep(120); await p.css(`${size}_${who}_${kind}_${name}_${on ? 'in' : 'out'}`); await p.evaluate('window.__PIXI_APP__.ticker.start(); true'); await sleep(2800);
  }
  const errors = p.problems.filter((s) => !s.startsWith('WARNING')); if (errors.length) { bad++; console.log(errors[0].slice(0, 300)); }
} finally { p.cleanup(); }
console.log(who, bad ? `${bad} BAD` : 'OK'); process.exit(bad ? 1 : 0);
