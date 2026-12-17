// How much the v4 physics adds: world rotation of the robe/beard bones, v4 minus v1, over a clip.
// usage: node physics_probe.mjs <v1.json> <v4.json> <anim> [seconds]
import fs from 'node:fs'; import path from 'node:path'; import { fileURLToPath, pathToFileURL } from 'node:url';
const here = path.dirname(fileURLToPath(import.meta.url));
const core = await import(pathToFileURL(path.join(here, '../../src/vendor/spine-core-4.3.13/index.js')).href);
const loader = { newRegionAttachment: (_s, _p, name, _path, seq) => { const r = new core.TextureRegion(); r.u2 = r.v2 = 1; r.width = r.height = r.originalWidth = r.originalHeight = 1; seq.regions.fill(r); return new core.RegionAttachment(name, seq); } };
const [a, b, anim, secs] = process.argv.slice(2);
const run = (file) => { const data = new core.SkeletonJson(loader).readSkeletonData(JSON.parse(fs.readFileSync(file, 'utf8')));
  const sk = new core.Skeleton(data); const st = new core.AnimationState(new core.AnimationStateData(data)); sk.setupPose(); st.setAnimation(0, anim, false);
  const out = []; const D = Number(secs ?? data.findAnimation(anim).duration + 1); const dt = 1 / 60;
  for (let t = 0; t <= D; t += dt) { st.update(dt); st.apply(sk); sk.update(dt); sk.updateWorldTransform(core.Physics.update);
    out.push(Object.fromEntries(['robeFront', 'robeL', 'robeR', 'beard1'].map((n) => [n, sk.findBone(n)?.appliedPose?.getWorldRotationX?.() ?? sk.findBone(n)?.getWorldRotationX?.()]))); }
  return out; };
const A = run(a), B = run(b);
for (const n of ['robeFront', 'robeL', 'robeR', 'beard1']) { if (A[0][n] === undefined || A[0][n] === null) continue;
  const d = A.map((r, i) => B[i][n] - r[n]); const max = Math.max(...d.map(Math.abs)); const tail = Math.max(...d.slice(-20).map(Math.abs));
  console.log(`${n.padEnd(10)} max ${max.toFixed(2)}°  at end ${tail.toFixed(2)}°`); }
