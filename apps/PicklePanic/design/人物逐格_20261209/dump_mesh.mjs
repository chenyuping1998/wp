import * as S from '/Users/stone/stake-engine/wp-banandit/node_modules/.pnpm/@esotericsoftware+spine-core@4.2.74/node_modules/@esotericsoftware/spine-core/dist/index.js';
import { readFileSync, writeFileSync } from 'node:fs';
// The rig at idle t=0 as triangles (world vertices, page uvs), every slot in draw order, so rig_layers.py can draw any
// subset of it (the legs alone, for the held-cel lower body of the drawn moves, preflight A27) in the rest_<who>.png
// frame (origin ox, oy from measure_origin.mjs, 1 px per rig unit).  node dump_mesh.mjs -> frames/mesh_<who>.json
const HERE = decodeURIComponent(new URL('./frames/', import.meta.url).pathname);
const base = '/Users/stone/stake-engine/wp-banandit/apps/PicklePanic/static/assets/spines/';
S.Skeleton.yDown = true;
for (const [who, name] of [['pickleBoss', 'cook'], ['picklePepper', 'pepper']]) {
  const atlas = new S.TextureAtlas(readFileSync(base + who + '/cast.atlas', 'utf8'));
  for (const p of atlas.pages) p.setTexture({ setFilters(){}, setWraps(){}, dispose(){}, getImage(){ return { width: p.width, height: p.height }; } });
  const data = new S.SkeletonJson(new S.AtlasAttachmentLoader(atlas)).readSkeletonData(JSON.parse(readFileSync(base + who + '/cast.json', 'utf8')));
  const sk = new S.Skeleton(data);
  const st = new S.AnimationState(new S.AnimationStateData(data));
  sk.setToSetupPose();
  const e = st.setAnimation(0, 'idle', false); e.trackTime = 0; st.update(0); st.apply(sk); sk.updateWorldTransform(S.Physics.update);
  const out = { page: { file: atlas.pages[0].name, w: atlas.pages[0].width, h: atlas.pages[0].height }, slots: [] };
  for (const slot of sk.drawOrder) {
    const a = slot.getAttachment(); if (!a) continue;
    let v, uvs, tris;
    if (a instanceof S.RegionAttachment) { v = new Float32Array(8); a.computeWorldVertices(slot, v, 0, 2); uvs = Array.from(a.uvs); tris = [0, 1, 2, 2, 3, 0]; }
    else if (a instanceof S.MeshAttachment) { v = new Float32Array(a.worldVerticesLength); a.computeWorldVertices(slot, 0, a.worldVerticesLength, v, 0, 2); uvs = Array.from(a.uvs); tris = Array.from(a.triangles); }
    else continue;
    const c = slot.color;
    out.slots.push({ slot: slot.data.name, attachment: a.name, blend: slot.data.blendMode, color: [c.r, c.g, c.b, c.a], v: Array.from(v).map((x) => Math.round(x * 1000) / 1000), uvs, tris });
  }
  writeFileSync(HERE + `mesh_${name}.json`, JSON.stringify(out));
  console.log(name, out.slots.map((s) => `${s.slot}:${s.tris.length / 3}`).join(' '));
}
