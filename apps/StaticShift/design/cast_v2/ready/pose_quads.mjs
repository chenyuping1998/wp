// pose_quads.mjs <cast.json> <anim> <out.json> <t...> : every drawn quad (draw order, world corners, attachment name)
// at each time, on the real Spine 4.3 runtime. Read-only; render_pose.py draws them from the game atlas.
import fs from 'node:fs'; import path from 'node:path'; import { pathToFileURL } from 'node:url';
const core = path.resolve(path.dirname(new URL(import.meta.url).pathname), '../../../src/vendor/spine-core-4.3.13/index.js');
const S = await import(pathToFileURL(core).href);
const [file, anim, out, ...ts] = process.argv.slice(2);
const json = JSON.parse(fs.readFileSync(file, 'utf8'));
const loader = { newRegionAttachment: (_s, _p, name, p, seq) => { const r = new S.TextureRegion(); r.u2 = r.v2 = 1; r.width = r.height = r.originalWidth = r.originalHeight = 1; seq.regions.fill(r); const a = new S.RegionAttachment(name, seq); a.path = p || name; return a; }, newMeshAttachment: () => null, newPathAttachment: () => null, newClippingAttachment: () => null, newBoundingBoxAttachment: () => null, newPointAttachment: () => null };
const data = new S.SkeletonJson(loader).readSkeletonData(json);
const frames = [];
const [a0, a1] = anim.split('>'); // "idle>ready" = the mix the game plays (mix seconds from MIX env)
for (const t of ts.map(Number)) {
  const sk = new S.Skeleton(data); const sd = new S.AnimationStateData(data); sd.defaultMix = Number(process.env.MIX || 0.16);
  const st = new S.AnimationState(sd); sk.setupPose();
  if (a1) { st.setAnimation(0, a0, true); st.update(Number(process.env.FROM_T || 1)); st.apply(sk); st.setAnimation(0, a1, true); }
  else st.setAnimation(0, a0, true);
  // step at 60 fps like the game
  let left = t; while (left > 1e-6) { const dt = Math.min(1 / 60, left); st.update(dt); left -= dt; }
  st.apply(sk); sk.updateWorldTransform(S.Physics.none);
  const quads = []; const v = new Float32Array(8);
  for (const slot of sk.drawOrder.appliedPose ? sk.drawOrder.appliedPose : sk.drawOrder) {
    const pose = slot.getAppliedPose ? slot.getAppliedPose() : slot.appliedPose; const att = pose.attachment;
    if (!(att instanceof S.RegionAttachment)) continue;
    att.computeWorldVertices(slot, att.getOffsets(pose), v, 0, 2);
    quads.push({ name: att.name, v: Array.from(v), a: pose.color.a });
  }
  frames.push({ t, quads });
}
fs.writeFileSync(out, JSON.stringify(frames));
