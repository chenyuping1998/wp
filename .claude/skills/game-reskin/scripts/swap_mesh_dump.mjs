// swap_mesh_dump.mjs — where the drawings of an arm really are at given instants, for check_swap_pose.py ("mesh" pairs).
//
//   node swap_mesh_dump.mjs <skeleton.json> <jobs.json> <out.json> [--spine-core <path to spine-core 4.3 index.js>]
//
// jobs: [{"clip": "win", "times": [0.1, ...], "slots": ["arm_l_upper", "arm_l_lower"], "bones": ["foreArmB", ...]}]
// out:  {"mesh": {name: {uv, tri}}, "jobs": [[{"slots": {slot: [drawing, [x, y, ...]]}, "bones": {name: [x, y, deg]}} per time]]}
// The clip is set on the setup pose with no mix and read with the Spine 4.3 core itself: IK, constraints, deform keys and
// weights are all in. World units, y up.
import fs from 'node:fs';
import path from 'node:path';
import { pathToFileURL } from 'node:url';

const args = process.argv.slice(2);
const at = args.indexOf('--spine-core');
const given = at < 0 ? '' : args.splice(at, 2)[1];
const home = process.env.HOME;
const core = [
  given,
  process.env.SPINE_CORE ?? '',
  path.join(home, 'tools/spine-generator/node_modules/@esotericsoftware/spine-core/dist/index.js'),
  path.join(home, 'tools/spine-generator-ss/node_modules/@esotericsoftware/spine-core/dist/index.js'),
].filter(Boolean).find((p) => fs.existsSync(p));
if (!core) throw new Error('spine-core 4.3 not found: pass --spine-core <index.js>');
const S = await import(pathToFileURL(path.resolve(core)).href);
const [skel, jobsPath, out] = args;
const json = JSON.parse(fs.readFileSync(skel, 'utf8'));
if (!String(json.skeleton?.spine ?? '').startsWith('4.3')) throw new Error(`${skel}: not a Spine 4.3 skeleton`);
const region = (seq) => {
  const r = new S.TextureRegion();
  r.u2 = r.v2 = 1;
  r.width = r.height = r.originalWidth = r.originalHeight = 1;
  seq.regions.fill(r);
};
const data = new S.SkeletonJson({
  newRegionAttachment: (_s, _p, name, _path, seq) => (region(seq), new S.RegionAttachment(name, seq)),
  newMeshAttachment: (_s, _p, name, _path, seq) => (region(seq), new S.MeshAttachment(name, seq)),
  newBoundingBoxAttachment: () => null,
  newPathAttachment: () => null,
  newPointAttachment: () => null,
  newClippingAttachment: () => null,
}).readSkeletonData(json);
const mesh = {};
const jobs = JSON.parse(fs.readFileSync(jobsPath, 'utf8')).map(({ clip, times, slots, bones }) => {
  const animation = data.findAnimation(clip);
  if (!animation) throw new Error(`no clip ${clip}`);
  return times.map((time) => {
    const sk = new S.Skeleton(data);
    sk.setupPose();
    const state = new S.AnimationState(new S.AnimationStateData(data));
    state.setAnimation(0, clip, false).trackTime = time;
    state.apply(sk);
    sk.updateWorldTransform(S.Physics.none);
    const row = { slots: {}, bones: {} };
    for (const slot of sk.slots) {
      if (!slots.includes(slot.data.name)) continue;
      const a = slot.getAppliedPose().attachment;
      if (!(a instanceof S.MeshAttachment)) {
        row.slots[slot.data.name] = [a ? a.name : null, null];
        continue;
      }
      const v = new Array(a.worldVerticesLength);
      a.computeWorldVertices(sk, slot, 0, v.length, v, 0, 2);
      mesh[a.name] ??= { uv: Array.from(a.regionUVs), tri: Array.from(a.triangles) };
      row.slots[slot.data.name] = [a.name, v];
    }
    for (const b of sk.bones) {
      if (!bones.includes(b.data.name)) continue;
      const q = b.getAppliedPose();
      row.bones[b.data.name] = [q.worldX, q.worldY, q.getWorldRotationX()];
    }
    return row;
  });
});
fs.writeFileSync(out, JSON.stringify({ mesh, jobs }));
