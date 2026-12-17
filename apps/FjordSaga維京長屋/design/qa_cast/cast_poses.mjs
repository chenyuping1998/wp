// Batch pose dump for contact sheets of a Spine 4.3 cast (app's vendored spine-core).
// usage: node cast_poses.mjs <cast.json> <out.json> <anim>@<t>[,<t>...] [<anim>@...]
// Each anim is played from 0 at 60 Hz with physics, sampling the listed times.
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
const here = path.dirname(fileURLToPath(import.meta.url));
const core = await import(pathToFileURL(path.join(here, '../../src/vendor/spine-core-4.3.13/index.js')).href);
const [file, out, ...specs] = process.argv.slice(2);
const json = JSON.parse(fs.readFileSync(file, 'utf8'));
const unit = (sequence) => { const r = new core.TextureRegion(); r.u2 = r.v2 = 1; r.width = r.height = r.originalWidth = r.originalHeight = 1; sequence.regions.fill(r); };
const loader = { newRegionAttachment: (_s, _p, name, _path, sequence) => { unit(sequence); return new core.RegionAttachment(name, sequence); },
  newMeshAttachment: (_s, _p, name, _path, sequence) => { unit(sequence); return new core.MeshAttachment(name, sequence); } };
const data = new core.SkeletonJson(loader).readSkeletonData(json);
const frames = [];
for (const spec of specs) {
  const [anim, ts] = spec.split('@');
  const times = ts.split(',').map(Number).sort((a, b) => a - b);
  const skeleton = new core.Skeleton(data);
  const state = new core.AnimationState(new core.AnimationStateData(data));
  skeleton.setupPose();
  if (anim !== 'setup') state.setAnimation(0, anim, false);
  state.update(0); state.apply(skeleton); skeleton.updateWorldTransform(core.Physics.update);
  let now = 0;
  for (const T of times) {
    while (now < T - 1e-9) { const dt = Math.min(1 / 60, T - now); state.update(dt); skeleton.update(dt); state.apply(skeleton); skeleton.updateWorldTransform(core.Physics.update); now += dt; }
    const order = skeleton.drawOrder?.appliedPose ?? skeleton.drawOrder;
    const v = new Float32Array(8); const quads = [];
    for (const slot of order) { const pose = slot.getAppliedPose(); const att = pose.attachment;
      if (att instanceof core.MeshAttachment) { const w = new Float32Array(att.worldVerticesLength); att.computeWorldVertices(skeleton, slot, 0, att.worldVerticesLength, w, 0, 2); quads.push({ slot: slot.data.name, attachment: att.name, path: att.path ?? att.name, alpha: pose.color.a, add: slot.data.blendMode === core.BlendMode.Additive, rgb: [pose.color.r, pose.color.g, pose.color.b], mesh: true, w: Array.from(w), uvs: Array.from(att.regionUVs), tris: att.triangles }); continue; }
      if (!(att instanceof core.RegionAttachment)) continue; att.computeWorldVertices(slot, att.getOffsets(pose), v, 0, 2); quads.push({ slot: slot.data.name, attachment: att.name, path: att.path ?? att.name, alpha: pose.color.a, add: slot.data.blendMode === core.BlendMode.Additive, rgb: [pose.color.r, pose.color.g, pose.color.b], v: Array.from(v) }); }
    frames.push({ label: `${anim} ${T.toFixed(2)}`, quads });
  }
}
fs.writeFileSync(out, JSON.stringify({ skeleton: json.skeleton, prefix: json.wildAlchemy?.prefix ?? '', frames }));
console.log(out, frames.length, 'frames');
