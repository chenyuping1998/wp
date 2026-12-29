// frames.mjs — per-frame slot geometry of a Spine 4.3 rig (Tunnel Teller cast, 2026-11-28).
//   node tools/frames.mjs <rig.json> <out.json> [--fps 25] [--clips a,b] [--times anim@t,anim@t] [--from idle --mix 0.16]
// Each clip is played alone from its first frame (or mixed in from --from), sampled at fps (plus its last frame).
// Per frame: [[attachment, [ULx,ULy, URx,URy, BLx,BLy]] ...] in CANVAS px (x right, y down; root at 512,1456), draw order.
import fs from 'node:fs';
import path from 'node:path';
import { pathToFileURL } from 'node:url';
const args = process.argv.slice(2);
const opt = (n, d) => { const i = args.indexOf(`--${n}`); if (i < 0) return d; const v = args[i + 1]; args.splice(i, 2); return v; };
const fps = +opt('fps', 25), clipsArg = opt('clips', ''), timesArg = opt('times', ''), from = opt('from', ''), mix = +opt('mix', 0.16);
const S = await import(pathToFileURL(path.join(process.env.HOME, 'tools/spine-generator-ss/node_modules/@esotericsoftware/spine-core/dist/index.js')).href);
const [skelPath, outPath] = args;
const json = JSON.parse(fs.readFileSync(skelPath, 'utf8'));
const loader = {
  newRegionAttachment: (_s, _p, name, p, seq) => { const r = new S.TextureRegion(); r.u2 = r.v2 = 1; r.width = r.height = r.originalWidth = r.originalHeight = 1; seq.regions.fill(r); const a = new S.RegionAttachment(name, seq); a.path = p || name; return a; },
  newMeshAttachment: () => null, newBoundingBoxAttachment: () => null, newPathAttachment: () => null, newPointAttachment: () => null, newClippingAttachment: () => null,
};
const data = new S.SkeletonJson(loader).readSkeletonData(json);
const RX = -json.skeleton.x, RY = json.skeleton.height + json.skeleton.y; // canvas = (wx + RX, RY - wy)
const clips = clipsArg ? clipsArg.split(',') : data.animations.map((a) => a.name);
const out = { fps, clips: {} };
function snap(sk) {
  const v = new Float32Array(8), slots = [];
  for (const slot of (sk.drawOrder.appliedPose ?? sk.drawOrder)) {
    const pose = slot.getAppliedPose ? slot.getAppliedPose() : slot;
    const att = pose.attachment;
    if (!att || !(att instanceof S.RegionAttachment)) continue;
    if (pose.color && pose.color.a <= 0) continue;
    att.computeWorldVertices(slot, att.getOffsets ? att.getOffsets(pose) : att.offset, v, 0, 2);
    // spine order: BL(0,1) UL(2,3) UR(4,5) BR(6,7)
    const c = (i) => [v[i] + RX, RY - v[i + 1]];
    slots.push([att.name, [...c(2), ...c(4), ...c(0)]]);
  }
  return slots;
}
function play(name, times) {
  const sk = new S.Skeleton(data);
  const sd = new S.AnimationStateData(data); sd.defaultMix = mix;
  const st = new S.AnimationState(sd);
  sk.setupPose();
  const anim = data.findAnimation(name);
  let t0 = 0;
  if (from) { st.setAnimation(0, from, true); st.update(0.5); st.apply(sk); sk.updateWorldTransform(S.Physics.update); }
  st.setAnimation(0, name, anim.duration > 0 && /loop|^idle$/.test(name) ? true : false);
  const frames = [];
  let cur = 0;
  for (const t of times) {
    const dt = t - cur; cur = t;
    if (dt > 0) { st.update(dt); sk.update(dt); }
    sk.setupPose(); st.apply(sk); sk.updateWorldTransform(S.Physics.update);
    const bones = {};
    for (const b of sk.bones) { const q = b.appliedPose ?? b; bones[b.data.name] = [q.worldX + RX, RY - q.worldY, q.a, -q.c, -q.b, q.d, b.data.length]; }
    frames.push({ t: Math.round(t * 1000) / 1000, slots: snap(sk), bones });
  }
  return frames;
}
if (args.includes('--setup') || process.argv.includes('--setup')) {
  const sk = new S.Skeleton(data); sk.setupPose(); sk.updateWorldTransform(S.Physics.none);
  const bones = {};
  for (const b of sk.bones) { const q = b.appliedPose ?? b; bones[b.data.name] = [q.worldX + RX, RY - q.worldY, q.a, -q.c, -q.b, q.d, b.data.length]; }
  out.setup = bones;
}
if (timesArg) {
  for (const spec of timesArg.split(',')) {
    const [n, t] = spec.split('@');
    (out.clips[n] ??= []).push(...play(n, [0, +t].filter((x, i, a) => i === 1 || a[1] > 0)).slice(-1));
  }
} else {
  for (const n of clips) {
    const a = data.findAnimation(n); if (!a) { console.error('no clip', n); continue; }
    const D = a.duration, times = [];
    for (let k = 0; k * (1 / fps) < D - 1e-6; k++) times.push(k / fps);
    times.push(D);
    out.clips[n] = play(n, times);
  }
}
fs.writeFileSync(outPath, JSON.stringify(out));
console.log(Object.entries(out.clips).map(([k, v]) => `${k}:${v.length}`).join(' '));
