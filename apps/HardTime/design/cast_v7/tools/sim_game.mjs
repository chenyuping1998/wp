// The inmates as the game plays them (its own CastDirector: idle running underneath, reactions faded in and out over it),
// 2026-12-22. Every frame check before this played a clip alone. Two answers:
//   node design/cast_v7/tools/sim_game.mjs <who> <out.json>
// 1. between fade-in and fade-out a reaction draws exactly what the clip draws alone (so the clip's own frame checks hold),
//    and while it fades only the at-rest drawings are up (no swapped arm on a half-blended body);
// 2. the fading frames themselves (every reaction x idle phases x normal / turbo, a reaction queued behind another, one
//    arriving during the idle variation) go to <out.json> in frames.mjs' format, whole canvases, for frame_check.py.
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { AnimationState, AnimationStateData, Physics } from '@esotericsoftware/spine-core';
import { readCastSkeleton } from '../../../src/game/spineCastData.ts';
import { CastDirector } from '../../../src/game/castDirector.ts';

const [who, out] = process.argv.slice(2);
const cast = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..'), dir = path.join(cast, 'out', who);
const read = (f) => JSON.parse(fs.readFileSync(path.join(dir, f), 'utf8'));
const rig = read('cast.spine.json'), crops = read('crops.json'), work = JSON.parse(fs.readFileSync(path.join(cast, who, 'spine', `${who}.json`), 'utf8'));
const [ox, oy] = rig.cast.origin, mix = rig.cast.mix, buf = new Float32Array(8), size = {};
for (const s of Object.values(work.skins[0].attachments)) for (const [n, a] of Object.entries(s)) size[n] = [a.width, a.height];
const rest = new Set(readCastSkeleton(rig).data.slots.map((s) => s.attachmentName).filter(Boolean));
if (who === 'digger') for (const n of ['head_blink', 'shadow_l', 'shadow_r', 'crease_r']) rest.add(n);   // the idle's own
const snap = (sk) => sk.slots.flatMap((slot) => {
  const pose = slot.getAppliedPose(), a = pose.attachment;
  if (!a) return [];
  a.computeWorldVertices(slot, a.getOffsets(pose), buf, 0, 2);
  const [blx, bly, ulx, uly, urx, ury] = buf, c = crops[a.name], [W, H] = size[a.name];
  const at = (px, py) => { const u = (px - c.x) / a.width, v = (py - c.y) / a.height; return [ox + ulx + (urx - ulx) * u + (blx - ulx) * v, oy - (uly + (ury - uly) * u + (bly - uly) * v)]; };
  return [[a.name, [...at(0, 0), ...at(W, 0), ...at(0, H)]]];
});
const alone = (name) => {
  const sk = readCastSkeleton(rig), st = new AnimationState(new AnimationStateData(sk.data));
  st.setAnimation(0, name, false); let now = 0;
  return (t) => { st.update(t - now); now = t; sk.setupPose(); st.apply(sk); sk.updateWorldTransform(Physics.update); return snap(sk); };
};
const clips = {};
let worst = 0, checked = 0, fading = 0, bad = 0;
const idleLen = readCastSkeleton(rig).data.findAnimation('idle').duration;
const names = [...new Set([...Object.values(rig.cast.reactions), ...(rig.cast.variants ?? [])])];
const far = {};
const start = (phase) => { const sk = readCastSkeleton(rig), d = new CastDirector(sk, { ...rig.cast, variants: [] }); for (let i = 0; i < Math.round(phase * 60); i++) d.step(1 / 60); return [sk, d]; };
const swapped = (f) => f.filter(([n]) => !rest.has(n)).map(([n]) => n);
for (const name of names) for (const speed of [1, 2]) for (let phase = 0; phase < idleLen; phase += idleLen / 5) {
  const [sk, d] = start(phase), solo = alone(name), length = sk.data.findAnimation(name).duration, keep = [];
  d.overlayPlay(name, speed);
  for (let i = 1; i / 60 < length / speed + mix.out + 0.1; i++) {
    d.step(i > 1 ? 1 / 60 : 1 / 60 + 0.004);     // off the grid the keys sit on, so rounding never decides a swap
    const t = i / 60 + 0.004, local = t * speed, f = snap(sk), full = t >= mix.in && local < length - mix.out - 1e-6;
    if (full) {
      const s = solo(local); checked++;
      if (s.map((x) => x[0]).join() !== f.map((x) => x[0]).join()) { bad++; console.log(`  ${name} x${speed} phase ${phase.toFixed(1)} @${local.toFixed(3)}: other drawings`, f.map((x) => x[0]).filter((n) => !s.some((x) => x[0] === n)).join(), '/', s.map((x) => x[0]).filter((n) => !f.some((x) => x[0] === n)).join()); }
      else f.forEach((x, k) => x[1].forEach((v, n) => { const e = Math.abs(v - s[k][1][n]), id = `${name} x${speed}`; worst = Math.max(worst, e); if (e > (far[id]?.[0] ?? 0.05)) far[id] = [+e.toFixed(1), x[0], +local.toFixed(3), +phase.toFixed(1)]; }));
    } else {
      fading++;
      if (swapped(f).length) { bad++; console.log(`  ${name} x${speed} phase ${phase.toFixed(1)} @${local.toFixed(3)}: ${swapped(f)} while fading`); }
      if (i % 2 === 0) keep.push({ t: +t.toFixed(3), slots: f });
    }
  }
  clips[`${name}_x${speed}_p${phase.toFixed(1)}`] = keep;
}
// one reaction behind another, and one arriving during the idle variation: the frames around the hand-over
const kinds = Object.keys(rig.cast.reactions);
const pairs = [...kinds.flatMap((a) => kinds.map((b) => [rig.cast.reactions[a], b])), ...(rig.cast.variants ?? []).flatMap((v) => kinds.map((b) => [v, b]))];
const seen = new Set();
for (const [a, b] of pairs) {
  const key = `${a}>${rig.cast.reactions[b]}`;
  if (seen.has(key)) continue; seen.add(key);
  const [sk, d] = start(0.7), la = sk.data.findAnimation(a).duration, keep = [];
  d.overlayPlay(a, 1);
  for (let i = 1; i / 60 < la + 0.4; i++) {
    if (i === 20) d.react(b, 1);
    d.step(1 / 60);
    const t = i / 60;
    if (t >= la - mix.out - 1e-6 && t < la - mix.out + mix.in + 0.05) {
      const f = snap(sk); fading++;
      if (swapped(f).length) { bad++; console.log(`  ${key} @${t.toFixed(3)}: ${swapped(f)} at the hand-over`); }
      keep.push({ t: +t.toFixed(3), slots: f });
    }
  }
  clips[`then_${key}`] = keep;
}
console.log('  furthest', JSON.stringify(far));
fs.writeFileSync(out, JSON.stringify({ fps: 60, clips }));
console.log(who, `${checked} frames at full strength, max ${worst.toFixed(3)} px from the clip alone; ${fading} fading frames, ${bad} with a wrong drawing; ${Object.values(clips).reduce((n, c) => n + c.length, 0)} frames kept`);
