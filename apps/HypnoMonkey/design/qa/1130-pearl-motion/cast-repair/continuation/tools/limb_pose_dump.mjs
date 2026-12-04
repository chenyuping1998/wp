// limb_pose_dump.mjs — dump every frame of a Spine 4.3 rig as the game's runtime plays it, for check_limb_pose.py.
//
//   node limb_pose_dump.mjs <skeleton.json> <out.json> [--fps 60] [--clips a,b] [--mix 0.16] [--from idle]
//                            [--spine-core <path to spine-core 4.3 index.js>]
//
// Each clip starts from <from> (default idle, the clip every reaction leaves from) with the game's mix (default
// 0.16 s, CastSpine43 stateData.defaultMix), then plays once. Per frame: every visible region attachment's four world
// corners (BL, UL, UR, BR; y up) and alpha, every bone's world matrix and length, and the slot → bone / bone → parent
// maps. Region attachments only (the spine-motion-kit rigs); meshes are reported and skipped.
import fs from 'node:fs';
import path from 'node:path';
import { pathToFileURL } from 'node:url';

const args = process.argv.slice(2);
const opt = (name, dflt) => {
  const i = args.indexOf(`--${name}`);
  if (i < 0) return dflt;
  const v = args[i + 1];
  args.splice(i, 2);
  return v;
};
const fps = +opt('fps', 60);
const sequence = opt('sequence', '');
const clipsArg = opt('clips', '');
const mix = +opt('mix', 0.16);
const from = opt('from', 'idle');
const home = process.env.HOME;
const coreCandidates = [
  opt('spine-core', ''),
  process.env.SPINE_CORE ?? '',
  path.join(home, 'tools/spine-generator/node_modules/@esotericsoftware/spine-core/dist/index.js'),
  path.join(home, 'tools/spine-generator-ss/node_modules/@esotericsoftware/spine-core/dist/index.js'),
].filter(Boolean);
const corePath = coreCandidates.find((p) => fs.existsSync(p));
if (!corePath) throw new Error('spine-core 4.3 not found: pass --spine-core <index.js>');
const S = await import(pathToFileURL(path.resolve(corePath)).href);
const [skelPath, outPath] = args;
if (!skelPath || !outPath) {
  console.error('usage: node limb_pose_dump.mjs <skeleton.json> <out.json> [--fps 60] [--clips a,b]');
  process.exit(2);
}
const json = JSON.parse(fs.readFileSync(skelPath, 'utf8'));
if (!String(json.skeleton?.spine ?? '').startsWith('4.3')) throw new Error(`${skelPath}: not a Spine 4.3 skeleton`);
const skipped = new Set();
const loader = {
  newRegionAttachment: (_skin, _ph, name, p, seq) => {
    const r = new S.TextureRegion();
    r.u2 = r.v2 = 1;
    r.width = r.height = r.originalWidth = r.originalHeight = 1;
    seq.regions.fill(r);
    const a = new S.RegionAttachment(name, seq);
    a.path = p || name;
    return a;
  },
  newMeshAttachment: (_s, name) => (skipped.add(`mesh ${name}`), null),
  newBoundingBoxAttachment: () => null,
  newPathAttachment: () => null,
  newPointAttachment: () => null,
  newClippingAttachment: () => null,
};
const data = new S.SkeletonJson(loader).readSkeletonData(json);
const clips = clipsArg ? clipsArg.split(',') : data.animations.map((a) => a.name);
const hasFrom = !!data.findAnimation(from);
const out = {
  skeleton: path.resolve(skelPath),
  fps,
  mix,
  from: hasFrom ? from : null,
  slotBone: Object.fromEntries(data.slots.map((s) => [s.name, s.boneData.name])),
  boneParent: Object.fromEntries(data.bones.map((b) => [b.name, b.parent?.name ?? null])),
  skipped: [...skipped],
  clips: {},
};
const corners = new Float32Array(8);
const pose = (sk, t) => {
  const slots = [];
  const order = sk.drawOrder.appliedPose ?? sk.drawOrder;
  for (const slot of order) {
    const p = slot.getAppliedPose ? slot.getAppliedPose() : slot;
    const a = p.attachment;
    if (!(a instanceof S.RegionAttachment)) continue;
    a.computeWorldVertices(slot, a.getOffsets ? a.getOffsets(p) : a.offset, corners, 0, 2);
    slots.push([slot.data.name, a.name, a.path, Array.from(corners, (v) => Math.round(v * 100) / 100), p.color.a]);
  }
  const bones = {};
  for (const b of sk.bones) {
    const q = b.appliedPose ?? b;
    bones[b.data.name] = [q.worldX, q.worldY, q.a, q.b, q.c, q.d, b.data.length].map((v) => Math.round(v * 10000) / 10000);
  }
  return { t: Math.round(t * 10000) / 10000, slots, bones };
};
for (const clip of clips) {
  const anim = data.findAnimation(clip);
  if (!anim) throw new Error(`no clip ${clip}`);
  const sk = new S.Skeleton(data);
  const sd = new S.AnimationStateData(data);
  sd.defaultMix = mix;
  const st = new S.AnimationState(sd);
  sk.setupPose ? sk.setupPose() : sk.setToSetupPose();
  if (sequence) {
    // Locally scoped diagnostic: actual preceding clips are evaluated to their end.
    for (const prior of sequence.split(',')) {
      const anim0 = data.findAnimation(prior);
      if (!anim0) throw new Error(`no prior clip ${prior}`);
      st.setAnimation(0, prior, false);
      for (let t = 0; t < anim0.duration - 1e-8;) {
        const dt = Math.min(1 / fps, anim0.duration - t);
        st.update(dt); st.apply(sk); sk.update?.(dt); sk.updateWorldTransform(S.Physics.update); t += dt;
      }
    }
  } else if (hasFrom) {
    st.setAnimation(0, from, true);
    st.update(0);
    st.apply(sk);
    sk.updateWorldTransform(S.Physics.update);
  }
  st.setAnimation(0, clip, false);
  const frames = [];
  for (let i = 0; ; i++) {
    const dt = i === 0 ? 0 : 1 / fps;
    st.update(dt);
    st.apply(sk);
    sk.update?.(dt);
    sk.updateWorldTransform(S.Physics.update);
    frames.push(pose(sk, i / fps));
    if (i / fps >= anim.duration - 1e-6) break;
  }
  out.clips[clip] = frames;
}
fs.writeFileSync(outPath, JSON.stringify(out));
console.log(`${path.basename(skelPath)}: ${Object.entries(out.clips).map(([k, v]) => `${k} ${v.length}`).join(', ')} frames @ ${fps} fps${skipped.size ? ` (skipped ${skipped.size} non-region)` : ''}`);
