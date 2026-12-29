// cut_check.mjs — cut from the middle of one clip to another and see that nothing of the first stays (12-22: frames.mjs resets the pose every
// frame, so it cannot see a pose drawing left on). The skeleton is NOT reset here, as in the game.
//   node tools/cut_check.mjs <rig.json> from[,from] [to[,to]]      every 0.1 s of each `from`, mix 0 and 0.16, compared 0.5 s after the cut
//   --raw   control: clips applied without an AnimationState, which is what restores the slots; it must report leftovers
import fs from 'node:fs'; import path from 'node:path'; import { pathToFileURL } from 'node:url';
const S = await import(pathToFileURL(path.join(process.env.HOME, 'tools/spine-generator-ss/node_modules/@esotericsoftware/spine-core/dist/index.js')).href);
const RAW = process.argv.includes('--raw'); const [rig, a, b] = process.argv.slice(2).filter((x) => x !== '--raw'); const none = () => null;
const loader = { newRegionAttachment: (_s, _p, name, p, seq) => { const r = new S.TextureRegion(); r.u2 = r.v2 = 1; r.width = r.height = r.originalWidth = r.originalHeight = 1; seq.regions.fill(r); return new S.RegionAttachment(name, seq); }, newMeshAttachment: none, newBoundingBoxAttachment: none, newPathAttachment: none, newPointAttachment: none, newClippingAttachment: none };
const data = new S.SkeletonJson(loader).readSkeletonData(JSON.parse(fs.readFileSync(rig, 'utf8')));
const pose = (s) => s.appliedPose ?? s.getAppliedPose?.() ?? s;
const snap = (sk) => ({ att: sk.slots.map((s) => `${s.data.name}=${pose(s).attachment?.name ?? '-'}`), bone: sk.bones.map((q) => { const p = pose(q); return [p.worldX, p.worldY, p.a, p.b, p.c, p.d]; }) });
function run(from, t, to, mix, after) {
  const sk = new S.Skeleton(data), sd = new S.AnimationStateData(data); sd.defaultMix = mix; const st = new S.AnimationState(sd); sk.setupPose();
  const go = (sec) => { for (let k = Math.round(sec * 60); k > 0; k--) { st.update(1 / 60); st.apply(sk); sk.update(1 / 60); sk.updateWorldTransform(S.Physics.update); } };
  if (RAW) { const ap = (n, t) => { data.findAnimation(n).apply(sk, t, t, false, null, 1, S.MixFrom ? S.MixFrom.current : S.MixBlend.replace, false, false, false); sk.updateWorldTransform(S.Physics.update); }; if (from) ap(from, t); ap(to, after); return snap(sk); }
  if (from) { st.setAnimation(0, from, false); st.apply(sk); go(t); }
  st.setAnimation(0, to, true); st.apply(sk); go(after); return snap(sk);
}
let bad = 0, n = 0; const all = data.animations.map((x) => x.name);
for (const from of a.split(',')) for (const to of b ? b.split(',') : all) for (const mix of [0, 0.16]) {
  if (from === to) continue; const want = run(null, 0, to, 0, 0.5); const len = data.findAnimation(from).duration; const left = new Set(); let move = 0;
  for (let t = 0.05; t < len; t += 0.1) { n++; const got = run(from, t, to, mix, 0.5); got.att.forEach((v, i) => { if (v !== want.att[i]) left.add(`${v} (want ${want.att[i].split('=')[1]})`); }); got.bone.forEach((v, i) => { move = Math.max(move, Math.hypot(v[0] - want.bone[i][0], v[1] - want.bone[i][1])); }); }
  if (left.size || move > 0.5) { bad++; console.log(from, '->', to, 'mix', mix, left.size ? [...left].join(', ') : '', move > 0.5 ? `bones off by ${move.toFixed(1)} px` : ''); }
}
console.log('cuts tried', n, 'pairs with leftovers', bad);
