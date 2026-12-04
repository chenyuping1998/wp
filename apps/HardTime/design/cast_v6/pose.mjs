// QA: pose the rig directly (bone offsets over the setup pose) and dump
// frames for render.py.  node design/cast_v6/pose.mjs <rigDir> <out.json> "upperArmL=-6,clavL=-3" ["..."]
import fs from 'node:fs'; import path from 'node:path';
import { Physics } from '@esotericsoftware/spine-core';
import { readCastSkeleton } from '../../src/game/spineCastData.ts';
const [dir, out, ...poses] = process.argv.slice(2);
const json = JSON.parse(fs.readFileSync(path.join(dir, 'cast.spine.json'), 'utf8'));
const [ox, oy] = json.cast.origin; const sk = readCastSkeleton(json);
const header = sk.slots.map((s) => { const a = s.getAppliedPose().attachment; return { name: s.data.name, uvs: Array.from(a.regionUVs), tris: Array.from(a.triangles) }; });
const frames = poses.map((p, i) => {
  sk.setupPose();
  for (const kv of p.split(',').filter(Boolean)) {
    const [k, v] = kv.split('='); const [bone, ch = 'rotate'] = k.split('.');
    const b = sk.findBone(bone).pose;
    if (ch === 'rotate') b.rotation += Number(v); else if (ch === 'x') b.x += Number(v); else if (ch === 'y') b.y += Number(v);
  }
  sk.updateWorldTransform(Physics.none);
  return { t: i, slots: sk.slots.map((s) => { const a = s.getAppliedPose().attachment; const o = new Float32Array(a.worldVerticesLength); a.computeWorldVertices(sk, s, 0, o.length, o, 0, 2); const v = []; for (let k = 0; k < o.length; k += 2) v.push(+(o[k] + ox).toFixed(2), +(oy - o[k + 1]).toFixed(2)); return v; }) };
});
fs.writeFileSync(out, JSON.stringify({ dir, header, frames }));
