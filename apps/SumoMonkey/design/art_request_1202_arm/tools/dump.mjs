// usage: node dump.mjs <app> <cast> <anim> <fps> [from] [to]  -> JSON on stdout: per frame parts {name, M:[a,b,c,d,tx,ty] canvas->screen (y down), mesh?:{v,uv,idx}}
import { readFileSync } from 'node:fs';
const [app, cast, anim, fpsS, fromS, toS] = process.argv.slice(2);
const S = await import(app + '/src/vendor/spine43/index.js');
const { AnimationState, AnimationStateData, Skeleton, SkeletonJson, Physics, RegionAttachment, MeshAttachment, BoundingBoxAttachment, PathAttachment, PointAttachment, ClippingAttachment } = S;
const rig = JSON.parse(readFileSync(process.env.RIG || `${app}/design/sumo_cast/${cast}/${cast}_spine/${cast}.json`, "utf8"));
const binding = JSON.parse(readFileSync(`${app}/design/sumo_cast/${cast}/shoulder-region-binding.json`, 'utf8'));
const loader = {
  newRegionAttachment: (_s, _p, name, _path, seq) => { const a = new RegionAttachment(name, seq); a.updateSequence = () => {}; return a; },
  newMeshAttachment: (_s, _p, name, _path, seq) => { const a = new MeshAttachment(name, seq); a.updateSequence = () => {}; return a; },
  newBoundingBoxAttachment: (_s, n) => new BoundingBoxAttachment(n), newPathAttachment: (_s, n) => new PathAttachment(n),
  newPointAttachment: (_s, n) => new PointAttachment(n), newClippingAttachment: (_s, n) => new ClippingAttachment(n),
};
const data = new SkeletonJson(loader).readSkeletonData(rig);
const sk = new Skeleton(data);
const mixing = new AnimationStateData(data); mixing.defaultMix = .12;
for (const a of data.animations) { mixing.setMix(a.name, 'idle', .24); mixing.setMix(a.name, 'celebrate', .3); }
mixing.setMix('idle', 'ready', .18); mixing.setMix('ready', 'ready_up', .06); mixing.setMix('ready_up', 'ready', .15);
mixing.setMix('ready', 'punch', .18); mixing.setMix('ready_up', 'punch', .15); mixing.setMix('ready', 'idle_weave', .3);
mixing.setMix('idle', 'idle_weave', .32); mixing.setMix('idle_weave', 'idle', .4);
const st = new AnimationState(mixing);
const skin = rig.skins[0].attachments;
const fps = +fpsS;
const out = { frames: [] };
{ sk.setupPose(); sk.updateWorldTransform(Physics.none); const m = n => { const q = sk.findBone(n).getAppliedPose(); return [q.a, q.b, q.c, q.d, q.worldX, q.worldY]; };
  out.setup = {}; for (const n of ['upperArmF', 'foreArmF', 'upperArmB', 'foreArmB']) out.setup[n] = m(n);
  out.skeleton = rig.skeleton; }
function grab(t, label) {
  const parts = [];
  for (const slot of rig.slots) {
    const rs = sk.findSlot(slot.name); const att = rs.getAppliedPose().getAttachment();
    if (!att) continue;
    const p = rs.bone.getAppliedPose();
    const reg = att instanceof MeshAttachment ? binding : skin[slot.name][att.name];
    const r = (reg.rotation ?? 0) * Math.PI / 180, cr = Math.cos(r), sr = Math.sin(r);
    const a = (p.a * cr + p.b * sr) * (reg.scaleX ?? 1), c = (-p.a * sr + p.b * cr) * (reg.scaleY ?? 1);
    const b = (p.c * cr + p.d * sr) * (reg.scaleX ?? 1), d = (-p.c * sr + p.d * cr) * (reg.scaleY ?? 1);
    const ex = p.worldX + p.a * (reg.x ?? 0) + p.b * (reg.y ?? 0) - a * reg.width / 2 + c * reg.height / 2;
    const ey = p.worldY + p.c * (reg.x ?? 0) + p.d * (reg.y ?? 0) - b * reg.width / 2 + d * reg.height / 2;
    const part = { name: att.name, M: [a, -c, ex, -b, d, -ey] };
    if (att instanceof MeshAttachment) {
      const v = new Float32Array(att.worldVerticesLength);
      att.computeWorldVertices(sk, rs, 0, v.length, v, 0, 2);
      for (let i = 1; i < v.length; i += 2) v[i] = -v[i];
      const uv = Array.from(att.regionUVs, (u, i) => i % 2 ? u * binding.height : u * binding.width);
      part.mesh = { v: Array.from(v), uv, idx: Array.from(att.triangles) };
    }
    parts.push(part);
  }
  const bone = n => { const q = sk.findBone(n).getAppliedPose(); return [q.worldX, -q.worldY, Math.atan2(-q.c, q.a) * 180 / Math.PI]; };
  const mat = n => { const q = sk.findBone(n).getAppliedPose(); return [q.a, q.b, q.c, q.d, q.worldX, q.worldY]; };
  const bm = {}; for (const n of ['upperArmF', 'foreArmF', 'upperArmB', 'foreArmB']) bm[n] = mat(n);
  out.frames.push({ t: +t.toFixed(4), label, parts, bones: { upperArmF: bone('upperArmF'), foreArmF: bone('foreArmF'), handF: bone('handF') }, bm });
}
if (anim.startsWith('seq:')) {
  // game-like: idle 0.6 s -> each listed clip in turn (mixes as sumoMotionScene) -> idle 0.6 s
  const list = anim.slice(4).split(',');
  st.setAnimation(0, 'idle', true); sk.setupPose();
  let T = 0; const dt = 1 / fps;
  const run = (secs, label) => { for (let k = 0; k < Math.round(secs * fps); k++) { st.update(dt); sk.setupPose(); st.apply(sk); sk.updateWorldTransform(Physics.none); T += dt; grab(T, label); } };
  run(0.3, 'idle');
  for (const c of list) { const [n, secs] = c.split(':'); st.setAnimation(0, n, n === 'ready'); run(secs ? +secs : data.findAnimation(n).duration, n); }
  st.setAnimation(0, 'idle', true); run(0.5, 'idle');
} else {
  const D = data.findAnimation(anim).duration;
  const from = fromS ? +fromS : 0, to = toS ? +toS : D;
  for (let t = from; t <= to + 1e-6; t += 1 / fps) {
    st.clearTracks(); sk.setupPose(); const e = st.setAnimation(0, anim, false); e.mixDuration = 0; e.trackTime = t;
    st.apply(sk); sk.updateWorldTransform(Physics.none); grab(t, anim);
  }
}
process.stdout.write(JSON.stringify(out));
