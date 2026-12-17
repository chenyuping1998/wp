// How far the v5 coat tails / beard bend: world rotation of each chain's tip bone minus its root, over a clip.
// usage: node bend_probe.mjs <cast-motion-v5.json> <anim>[,<anim>...]
import fs from 'node:fs'; import path from 'node:path'; import { fileURLToPath, pathToFileURL } from 'node:url';
const here = path.dirname(fileURLToPath(import.meta.url));
const core = await import(pathToFileURL(path.join(here, '../../src/vendor/spine-core-4.3.13/index.js')).href);
const unit = (seq) => { const r = new core.TextureRegion(); r.u2 = r.v2 = 1; r.width = r.height = r.originalWidth = r.originalHeight = 1; seq.regions.fill(r); };
const loader = { newRegionAttachment: (_s, _p, name, _path, seq) => { unit(seq); return new core.RegionAttachment(name, seq); },
  newMeshAttachment: (_s, _p, name, _path, seq) => { unit(seq); return new core.MeshAttachment(name, seq); } };
const [file, anims] = process.argv.slice(2);
const data = new core.SkeletonJson(loader).readSkeletonData(JSON.parse(fs.readFileSync(file, 'utf8')));
const chains = ['robeFront', 'robeL', 'robeR', 'beard1'].filter((b) => data.findBone(`${b}_3`));
for (const anim of anims.split(',')) {
  const sk = new core.Skeleton(data); const st = new core.AnimationState(new core.AnimationStateData(data));
  sk.setupPose(); st.setAnimation(0, anim, false);
  const D = data.findAnimation(anim).duration + 0.8, dt = 1 / 60; const max = {};
  for (let t = 0; t <= D; t += dt) { st.update(dt); st.apply(sk); sk.update(dt); sk.updateWorldTransform(core.Physics.update);
    for (const c of chains) { const r = sk.findBone(c).appliedPose.getWorldRotationX(), tip = sk.findBone(`${c}_3`).appliedPose.getWorldRotationX();
      let d = tip - r; while (d > 180) d -= 360; while (d < -180) d += 360; max[c] = Math.max(max[c] ?? 0, Math.abs(d)); } }
  console.log(anim.padEnd(12), chains.map((c) => `${c} ${max[c].toFixed(1)}°`).join('  '));
}
