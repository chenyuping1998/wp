// Cast v5 (2026-11-22): the coat tails and the beard BEND instead of swinging rigid.
//
//   node --experimental-strip-types design/qa_cast/mesh_robes_v5.mjs [appDir]
//
// Built with the Spine editor's own mesh tools (E:\stake\spine-generator\src\rig:
// regionToMesh, addBone, bindAuto, smoothWeights) on top of v4
// (cast-motion-v4.json, left as the rollback) into cast-motion-v5.json:
//
//   - robe_front / robe_l / robe_r (and beard_1 where the rig has one) become
//     grid meshes that look identical at rest;
//   - each gets a three-bone chain (its own bone, shortened to a third, plus
//     two children down its length) and is weighted to it automatically, then
//     smoothed, so the hem can curve;
//   - (2026-11-23) the hand trails the torso in idle_look / signature
//     (spine-generator anim.ts partDelay, the hub's per-part timing);
//   - the two child bones carry Spine 4.3 physics, so every clip — the idle
//     loop, the cheer, a weight shift — drags the hem a beat late without any
//     new keys. The game renderer draws meshes since this change
//     (castSpine43.ts).
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const app = path.resolve(process.argv[2] ?? path.join(path.dirname(fileURLToPath(import.meta.url)), '..', '..'));
const KIT = 'E:/stake/spine-generator/src/rig';
const D = await import(pathToFileURL(`${KIT}/doc.ts`).href);
const M = await import(pathToFileURL(`${KIT}/mesh.ts`).href);
const A = await import(pathToFileURL(`${KIT}/anim.ts`).href);

// slot, grid cols x rows, physics for the two child bones [inertia, strength, damping, mix]
const PARTS = [
  { slot: 'robe_front', cols: 3, rows: 6, phys: [0.55, 70, 0.86, 1] },
  { slot: 'robe_l', cols: 3, rows: 6, phys: [0.6, 62, 0.86, 1] },
  { slot: 'robe_r', cols: 3, rows: 6, phys: [0.6, 66, 0.86, 1] },
  // the beard hangs off the head, so every nod drives it: stiffer, or it reads as a noodle (19 deg in win_02 at 80)
  { slot: 'beard_1', cols: 2, rows: 5, phys: [0.4, 150, 0.88, 0.8] },
];

/** the idle loop's length: its last key */
const idle_period = (anim) => {
  let t = 0;
  for (const chans of Object.values(anim.bones ?? {})) for (const keys of Object.values(chans)) for (const k of keys) t = Math.max(t, k.time ?? 0);
  for (const s of Object.values(anim.slots ?? {})) for (const keys of Object.values(s)) for (const k of keys) t = Math.max(t, k.time ?? 0);
  return t || 10.4;
};

const report = [];
for (const who of ['alchemist', 'homunculus']) {
  const dir = path.join(app, 'static/assets/castSpine43', who);
  const src = path.join(dir, 'cast-motion-v4.json');
  if (!fs.existsSync(src)) continue;
  const j = JSON.parse(fs.readFileSync(src, 'utf8'));
  const skin = j.skins.find((s) => s.name === 'default') ?? j.skins[0];
  const done = [];
  for (const part of PARTS) {
    const slot = j.slots.find((s) => s.name === part.slot);
    if (!slot) continue;
    const name = slot.attachment;
    if (skin.attachments?.[part.slot]?.[name]?.type === 'mesh') continue;
    const root = slot.bone;
    const rootBone = D.bone(j, root);
    const L = rootBone.length ?? 300;
    // the root's own segment is the top third, so the weighting splits the length in three
    D.setBone(j, root, { length: Math.round(L / 3) });
    const b2 = D.addBone(j, { name: `${root}_2`, parent: root, x: L / 3, y: 0, rotation: 0, length: L / 3, color: '27ae60ff' });
    const b3 = D.addBone(j, { name: `${root}_3`, parent: b2, x: L / 3, y: 0, rotation: 0, length: L / 3, color: '27ae60ff' });
    const ref = M.regionToMesh(j, part.slot, name, part.cols, part.rows);
    M.bindAuto(j, ref, [root, b2, b3], 2, 4);
    M.smoothWeights(j, ref, 0.5, 2);
    const [inertia, strength, damping, mix] = part.phys;
    for (const b of [b2, b3]) {
      j.constraints.push({ name: `phys-${b}`, type: 'physics', bone: b, rotate: 1, inertia, strength, damping, mass: 1, mix });
    }
    done.push(part.slot);
    // The idle loop does not move the hip, so physics has nothing to answer:
    // a small keyed breath along the chain (tip a beat late) keeps the hem alive.
    const idle = j.animations.idle_refined;
    if (idle) {
      const T = idle_period(idle), n = Math.round(T * 30);
      const amp = part.slot === 'beard_1' ? [0.8, 1.4] : [1.0, 1.6];
      const phase = { robe_front: 0, robe_l: 1.1, robe_r: 2.3, beard_1: 0.6 }[part.slot] ?? 0;
      [b2, b3].forEach((b, k) => {
        const keys = [];
        for (let i = 0; i <= n; i++) {
          const t = (i / n) * T;
          const v = amp[k] * Math.sin((2 * Math.PI * 3 * t) / T + phase - 0.6 * k);
          const dv = (amp[k] * 2 * Math.PI * 3 / T) * Math.cos((2 * Math.PI * 3 * t) / T + phase - 0.6 * k);
          const step = T / n;
          const key = i === 0 ? { value: +v.toFixed(4) } : { time: +t.toFixed(5), value: +v.toFixed(4) };
          if (i < n) {
            const t1 = ((i + 1) / n) * T, v1 = amp[k] * Math.sin((2 * Math.PI * 3 * t1) / T + phase - 0.6 * k);
            const dv1 = (amp[k] * 2 * Math.PI * 3 / T) * Math.cos((2 * Math.PI * 3 * t1) / T + phase - 0.6 * k);
            key.curve = [+(t + step / 3).toFixed(5), +(v + dv * step / 3).toFixed(4), +(t1 - step / 3).toFixed(5), +(v1 - dv1 * step / 3).toFixed(4)];
          }
          keys.push(key);
        }
        ((idle.bones ??= {})[b] ??= {}).rotate = keys;
      });
    }
  }
  // Follow-through (the hub's motion review flagged idle_look, and the Fjord FG
  // figure's signature, as moving in one block): the hand trails the torso a
  // beat, and in the signature the head too. Same call as the hub's per-part
  // "時間" slider, so the user can keep tuning it there. idle_look is a loop
  // (starts and ends at rest), the signature is one-shot (gets dt longer).
  const FOLLOW = { idle_look: [['handF', 0.1]], signature: [['head', 0.05], ['handF', 0.08]] };
  const followed = [];
  for (const [anim, list] of Object.entries(FOLLOW)) {
    if (!j.animations[anim]) continue;
    for (const [b, dt] of list) {
      if (!j.animations[anim].bones?.[b]) continue;
      A.partDelay(j, anim, b, dt, anim.startsWith('idle'));
      followed.push(`${anim}.${b}+${dt}s`);
    }
  }
  const problems = D.validate(j);
  if (problems.length) throw new Error(`${who}: ${problems.join('; ')}`);
  j.wildAlchemy = { ...(j.wildAlchemy ?? {}), meshV5: { built: '2026-11-23', meshes: done, followThrough: followed } };
  fs.writeFileSync(path.join(dir, 'cast-motion-v5.json'), JSON.stringify(j));
  report.push(`${who}: meshes ${done.join(', ')}; follow ${followed.join(', ')}`);
}
console.log(report.join('\n'));
