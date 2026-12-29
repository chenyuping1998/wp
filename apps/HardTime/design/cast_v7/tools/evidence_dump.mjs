// What the game shows of an installed v7 inmate, frame by frame, for the review recording (make_evidence_v7.py):
// the game's own CastDirector on static/assets/castLayers/v7/<who>/, reactions through react() as the game sends them,
// the closed-eyes picture on the game's blink schedule. Corners (UL, UR, BL) in the drawing's canvas px, before mirroring.
//   node … evidence_dump.mjs <who> <out.json> <fps> <seconds> <kind@sec[xSpeed],…>
import fs from 'node:fs'; import path from 'node:path'; import { fileURLToPath } from 'node:url';
import { readCastSkeleton } from '../../../src/game/spineCastData.ts';
import { CastDirector } from '../../../src/game/castDirector.ts';
const [who, out, fps, dur, events] = process.argv.slice(2);
const rig = JSON.parse(fs.readFileSync(path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../../../static/assets/castLayers/v7', who, 'cast.spine.json'), 'utf8'));
let seed = 1222; const random = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
const sk = readCastSkeleton(rig), d = new CastDirector(sk, rig.cast, random), buf = new Float32Array(8), [ox, oy] = rig.cast.origin, swap = rig.cast.blinkSwap;
const queue = events.split(',').map((e) => { const m = e.match(/^(\w+)@([\d.]+)(?:x([\d.]+))?$/); return { kind: m[1], at: +m[2], speed: +(m[3] ?? 1) }; });
let blinkAt = 3 + random() * 3, shutUntil = 0; const frames = [];
for (let i = 0; i < fps * dur; i++) {
  const t = i / fps;
  while (queue.length && queue[0].at <= t) { const e = queue.shift(); d.react(e.kind, e.speed); }
  for (let k = 0; k < 60 / fps; k++) d.step(1 / 60);
  if (t >= blinkAt) { shutUntil = t + 0.12; blinkAt = t + 3 + random() * 3; }
  frames.push(sk.slots.flatMap((slot) => {
    const pose = slot.getAppliedPose(), a = pose.attachment; if (!a) return [];
    a.computeWorldVertices(slot, a.getOffsets(pose), buf, 0, 2);
    const [blx, bly, ulx, uly, urx, ury] = buf;
    return [[swap && slot.data.name === swap.slot && t < shutUntil ? swap.closed : a.name, [ox + ulx, oy - uly, ox + urx, oy - ury, ox + blx, oy - bly]]];
  }));
}
fs.writeFileSync(out, JSON.stringify({ mirror: !!rig.cast.mirror, frames }));
