// Tearing + anatomy audit for the Spine 4.3 cast (2026-11-23), the same rules as
// wp/tools/blender-fx/audit_rig.mjs (which only reads 4.2 skeletons with a .atlas):
//
//   node design/qa_cast/audit_cast43.mjs <cast-motion-vN.json> [more.json ...]
//
// 破圖: every clip, every 1/30 s with physics, every triangle of every visible mesh
//   (coat tails, beard, faces) compared with its winding in the setup pose; a
//   flipped triangle is turned inside out on screen. Triangles under 2 px² ignored.
// 人體工學: head vs chest within 40°, wrist vs forearm within 75°, elbow bend
//   within 120°, chest vs hip twist within 30° — all as CHANGES from the setup
//   pose, because this rig's setup already has the arms bent.
// Exit code 1 when anything fails.
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const here = path.dirname(fileURLToPath(import.meta.url));
const core = await import(pathToFileURL(path.join(here, '../../src/vendor/spine-core-4.3.13/index.js')).href);
const unit = (sequence) => { const r = new core.TextureRegion(); r.u2 = r.v2 = 1; r.width = r.height = r.originalWidth = r.originalHeight = 1; sequence.regions.fill(r); };
const loader = {
  newRegionAttachment: (_s, _p, name, _path, sequence) => { unit(sequence); return new core.RegionAttachment(name, sequence); },
  newMeshAttachment: (_s, _p, name, _path, sequence) => { unit(sequence); return new core.MeshAttachment(name, sequence); },
};
const norm = (a) => ((a + 540) % 360) - 180;
const LIMITS = [
  ['head', 'chest', 40, 'head vs chest'],
  ['handF', 'foreArmF', 75, 'wrist (front)'],
  ['handB', 'foreArmB', 75, 'wrist (back)'],
  ['foreArmF', 'upperArmF', 120, 'elbow (front)'],
  ['foreArmB', 'upperArmB', 120, 'elbow (back)'],
  ['chest', 'hip', 30, 'chest twist'],
];

let failed = 0;
for (const file of process.argv.slice(2)) {
  const json = JSON.parse(fs.readFileSync(file, 'utf8'));
  const data = new core.SkeletonJson(loader).readSkeletonData(json);
  const sk = new core.Skeleton(data);
  const angle = (name) => { const b = sk.findBone(name); if (!b) return null; const p = b.appliedPose ?? b; return (Math.atan2(p.c, p.a) * 180) / Math.PI; };
  const rel = (a, b) => { const x = angle(a), y = angle(b); return x === null || y === null ? null : norm(x - y); };
  sk.setupPose();
  sk.updateWorldTransform(core.Physics.none);
  const restRel = Object.fromEntries(LIMITS.map(([a, b]) => [`${a}|${b}`, rel(a, b)]));
  // triangle windings of every mesh attachment in the setup pose, per slot+attachment
  const windings = new Map();
  const meshTris = (slot, att) => {
    const v = new Float32Array(att.worldVerticesLength);
    att.computeWorldVertices(sk, slot, 0, att.worldVerticesLength, v, 0, 2);
    const t = att.triangles, out = [];
    for (let i = 0; i < t.length; i += 3) {
      const a = t[i] * 2, b = t[i + 1] * 2, c = t[i + 2] * 2;
      out.push(((v[b] - v[a]) * (v[c + 1] - v[a + 1]) - (v[c] - v[a]) * (v[b + 1] - v[a + 1])) / 2);
    }
    return out;
  };
  // faces swap: measure each face mesh in the setup pose by forcing it on
  for (const slot of sk.slots) {
    const entries = [];
    for (const skin of data.skins) for (const e of skin.getAttachments()) if (e.slotIndex === slot.data.index && e.attachment instanceof core.MeshAttachment) entries.push(e.attachment);
    for (const att of entries) {
      const pose = slot.getAppliedPose?.() ?? slot.pose ?? slot;
      const prev = pose.attachment;
      pose.setAttachment ? pose.setAttachment(att) : (pose.attachment = att);
      windings.set(`${slot.data.name}|${att.name}`, meshTris(slot, att));
      pose.setAttachment ? pose.setAttachment(prev) : (pose.attachment = prev);
    }
  }
  const rows = [];
  for (const anim of data.animations) {
    sk.setupPose();
    const state = new core.AnimationState(new core.AnimationStateData(data));
    state.setAnimation(0, anim.name, false);
    state.update(0); state.apply(sk); sk.updateWorldTransform(core.Physics.update);
    const n = Math.max(1, Math.round(anim.duration * 30));
    let flips = 0, worstJoint = null;
    const where = new Map();
    for (let f = 0; f <= n; f++) {
      if (f) { state.update(1 / 30); sk.update(1 / 30); state.apply(sk); sk.updateWorldTransform(core.Physics.update); }
      for (const slot of sk.slots) {
        const pose = slot.getAppliedPose();
        const att = pose.attachment;
        if (!(att instanceof core.MeshAttachment)) continue;
        const ref = windings.get(`${slot.data.name}|${att.name}`);
        if (!ref) continue;
        const now = meshTris(slot, att);
        for (let i = 0; i < now.length; i++) if (Math.abs(now[i]) > 2 && Math.abs(ref[i]) > 2 && Math.sign(now[i]) !== Math.sign(ref[i])) { flips++; where.set(slot.data.name, (where.get(slot.data.name) ?? 0) + 1); }
      }
      for (const [a, b, lim, label] of LIMITS) {
        const r = rel(a, b), r0 = restRel[`${a}|${b}`];
        if (r === null || r0 === null) continue;
        const d = Math.abs(norm(r - r0));
        if (d > lim && (!worstJoint || d > worstJoint.d)) worstJoint = { label, d, t: f / 30 };
      }
    }
    if (flips || worstJoint) {
      failed++;
      rows.push(`  ✗ ${anim.name}: ${flips ? `${flips} flipped triangle-frames (${[...where].map(([k, v]) => `${k} ${v}`).join(', ')})` : ''}${flips && worstJoint ? '; ' : ''}${worstJoint ? `${worstJoint.label} ${worstJoint.d.toFixed(0)}° at ${worstJoint.t.toFixed(2)}s` : ''}`);
    }
  }
  console.log(`${path.basename(path.dirname(file))}/${path.basename(file)}: ${data.animations.length} clips, ${windings.size} meshes, ${rows.length ? `${rows.length} FAIL` : 'all clean (0 flips, joints in range)'}`);
  if (rows.length) console.log(rows.join('\n'));
}
process.exit(failed ? 1 : 0);
