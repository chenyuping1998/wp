import * as S from '/Users/stone/stake-engine/wp-banandit/node_modules/.pnpm/@esotericsoftware+spine-core@4.2.74/node_modules/@esotericsoftware/spine-core/dist/index.js';
import { readFileSync, writeFileSync } from 'node:fs';
// every motion at 60 fps with physics, one sample per 0.12 s, as triangles for draw.py: node pose.mjs <rig folder> <out.json>
const [dir, out] = process.argv.slice(2); S.Skeleton.yDown = true;
const atlas = new S.TextureAtlas(readFileSync(dir + '/cast.atlas', 'utf8'));
for (const p of atlas.pages) p.setTexture({ setFilters(){}, setWraps(){}, dispose(){}, getImage(){ return { width: p.width, height: p.height }; } });
const data = new S.SkeletonJson(new S.AtlasAttachmentLoader(atlas)).readSkeletonData(JSON.parse(readFileSync(dir + '/cast.json', 'utf8')));
const F = []; const R = (x) => Math.round(x * 100) / 100;
for (const an of data.animations) {
  const sk = new S.Skeleton(data), st = new S.AnimationState(new S.AnimationStateData(data)); sk.setToSetupPose(); st.setAnimation(0, an.name, false);
  const N = Math.round(an.duration * 60);
  for (let i = 0; i <= N; i++) {
    const dt = i ? 1 / 60 : 0; st.update(dt); st.apply(sk); sk.update(dt); sk.updateWorldTransform(S.Physics.update);
    if (i % 7) continue;
    const slots = [];
    for (const slot of sk.drawOrder) {
      const a = slot.getAttachment(); if (!a || slot.color.a <= 0) continue; let v, uvs, t;
      if (a instanceof S.RegionAttachment) { v = new Float32Array(8); a.computeWorldVertices(slot, v, 0, 2); uvs = Array.from(a.uvs); t = [0, 1, 2, 2, 3, 0]; }
      else if (a instanceof S.MeshAttachment) { v = new Float32Array(a.worldVerticesLength); a.computeWorldVertices(slot, 0, a.worldVerticesLength, v, 0, 2); uvs = Array.from(a.uvs); t = Array.from(a.triangles); }
      else continue;
      slots.push({ slot: slot.data.name, v: Array.from(v, R), uvs: Array.from(uvs, (x) => Math.round(x * 1e5) / 1e5), t });
    }
    const ang = (n) => { const b = sk.findBone(n); return b ? Math.round(b.rotation) : 0; };
    F.push({ anim: an.name, time: R(i / 60), elbow: [ang('armL_fore'), ang('armR_fore')], slots });
  }
}
writeFileSync(out, JSON.stringify(F)); console.log(out, F.length, 'frames', [...new Set(F.map((f) => f.anim))].join(' '));
