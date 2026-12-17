// Cast v8 (2026-11-23, "做出 2D Spine 的那種效果"): the joints bend instead of hinging.
//
//   node --experimental-strip-types design/qa_cast/refine_cast_v8.mjs [appDir]
//
// Reads cast-motion-v7.json (the rollback) and writes cast-motion-v8.json. Up to v7
// the torso, neck, upper and lower arms (and legs) were rigid cut-outs on one bone
// each, so a bend at the elbow, waist or neck read as two pieces of card turning
// on a pin. Here each becomes a weighted mesh bound ACROSS its joints with the
// Spine editor's tools (regionToMesh → bindAuto → smoothWeights), the way a 2D
// Spine character is rigged: the torso spans hip / chest / neck so the waist and
// chest curve, the neck spans chest / neck / head, an upper arm spans the shoulder
// (chest), a forearm the elbow and the wrist, a thigh the
// hip and the knee. The clips are unchanged; they now bend the art.
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const app = path.resolve(process.argv[2] ?? path.join(path.dirname(fileURLToPath(import.meta.url)), '..', '..'));
const KIT = 'E:/stake/spine-generator/src/rig';
const D = await import(pathToFileURL(`${KIT}/doc.ts`).href);
const M = await import(pathToFileURL(`${KIT}/mesh.ts`).href);

// slot → [cols, rows, bones it spans, max influences]
const PARTS = {
  torso: [4, 7, ['hip', 'chest', 'neck'], 2],
  neck: [3, 4, ['chest', 'neck', 'head'], 2],
  pelvis: [4, 3, ['hip', 'chest'], 2],
  // an upper arm spans the shoulder only: across the elbow its inside folds over when the can is raised
  // (audit_cast43: arm_r_upper flips in win_02 / trans_loop); the forearm takes the elbow's bend
  arm_l_upper: [3, 6, ['chest', 'upperArmB'], 2],
  arm_l_lower: [3, 6, ['upperArmB', 'foreArmB', 'handB'], 2],
  arm_r_upper: [3, 6, ['chest', 'upperArmF'], 2],
  arm_r_lower: [3, 6, ['upperArmF', 'foreArmF', 'handF'], 2],
  leg_l_upper: [3, 6, ['hip', 'thighB', 'shinB'], 2],
  leg_r_upper: [3, 6, ['hip', 'thighF', 'shinF'], 2],
  leg_l_lower: [3, 6, ['thighB', 'shinB', 'footB'], 2],
  leg_r_lower: [3, 6, ['thighF', 'shinF', 'footF'], 2],
};

const report = [];
for (const who of ['alchemist', 'homunculus']) {
  const dir = path.join(app, 'static/assets/castSpine43', who);
  const src = path.join(dir, 'cast-motion-v7.json');
  if (!fs.existsSync(src)) continue;
  const j = JSON.parse(fs.readFileSync(src, 'utf8'));
  const skin = j.skins.find((s) => s.name === 'default') ?? j.skins[0];
  const done = [];
  for (const [slot, [cols, rows, bones, maxBones]] of Object.entries(PARTS)) {
    const att = skin.attachments?.[slot];
    if (!att) continue;
    const names = Object.keys(att).filter((n) => (att[n].type ?? 'region') === 'region');
    if (!names.length) continue;
    const have = bones.filter((b) => j.bones.some((x) => x.name === b));
    if (have.length < 2) continue;
    for (const name of names) {
      const ref = M.regionToMesh(j, slot, name, cols, rows);
      M.bindAuto(j, ref, have, maxBones, 4);
      M.smoothWeights(j, ref, 0.5, 2);
    }
    done.push(slot);
  }
  const problems = D.validate(j);
  if (problems.length) throw new Error(`${who}: ${problems.join('; ')}`);
  j.wildAlchemy = { ...(j.wildAlchemy ?? {}), v8: { built: '2026-11-23', meshedAcrossJoints: done } };
  fs.writeFileSync(path.join(dir, 'cast-motion-v8.json'), JSON.stringify(j));
  report.push(`${who}: ${done.join(', ')}`);
}
console.log(report.join('\n'));
