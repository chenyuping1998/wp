// probe_bones.mjs <cast.json> <anim> <t...> : world positions of the leg/arm chain (real Spine 4.3 runtime, read-only)
import fs from 'node:fs'; import path from 'node:path'; import { pathToFileURL } from 'node:url';
const core = path.resolve(path.dirname(new URL(import.meta.url).pathname), '../../../src/vendor/spine-core-4.3.13/index.js');
const S = await import(pathToFileURL(core).href);
const [file, anim, ...ts] = process.argv.slice(2);
const json = JSON.parse(fs.readFileSync(file, 'utf8'));
const loader = { newRegionAttachment: (_s, _p, name, p, seq) => { const r = new S.TextureRegion(); r.u2 = r.v2 = 1; r.width = r.height = r.originalWidth = r.originalHeight = 1; seq.regions.fill(r); const a = new S.RegionAttachment(name, seq); a.path = p || name; return a; }, newMeshAttachment: () => null, newPathAttachment: () => null, newClippingAttachment: () => null, newBoundingBoxAttachment: () => null, newPointAttachment: () => null };
const data = new S.SkeletonJson(loader).readSkeletonData(json);
for (const t of ts.map(Number)) {
  const sk = new S.Skeleton(data); const st = new S.AnimationState(new S.AnimationStateData(data));
  sk.setupPose(); st.setAnimation(0, anim, true); st.update(t); st.apply(sk); sk.updateWorldTransform(S.Physics.none);
  const w = (n) => { const b = sk.findBone(n).appliedPose ?? sk.findBone(n); const bb = sk.findBone(n); const a = bb.appliedPose; return [Math.round(a.worldX), Math.round(a.worldY)]; };
  const line = ['hip','thighF','shinF','footF','ik-foot-front','thighB','shinB','footB','ik-foot-back','upperArmF','foreArmF','handF','ik-fist-front','upperArmB','foreArmB','handB','ik-fist-back','head'].map(n => `${n}${JSON.stringify(w(n))}`).join(' ');
  console.log(anim, t, line);
}
