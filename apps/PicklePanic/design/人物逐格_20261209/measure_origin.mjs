import * as S from '/Users/stone/stake-engine/wp-banandit/node_modules/.pnpm/@esotericsoftware+spine-core@4.2.74/node_modules/@esotericsoftware/spine-core/dist/index.js';
import { readFileSync, writeFileSync } from 'node:fs';
// Rig origin inside frames/rest_<who>.png (= the game's rest render: renderer.extract of the Spine at idle t=0, whose frame
// is the union of the attachments' world vertices — spine-pixi-v8 Spine.updateBounds with no bounding boxes).
// cut_keys.py pastes that render (half size = 1 px per unit) at (PAD, PAD), so origin = PAD - min.  node measure_origin.mjs
const HERE = decodeURIComponent(new URL('./frames/', import.meta.url).pathname); const PAD = 420;
const base = '/Users/stone/stake-engine/wp-banandit/apps/PicklePanic/static/assets/spines/';
S.Skeleton.yDown = true;
for (const who of ['pickleBoss', 'picklePepper']) {
  const atlas = new S.TextureAtlas(readFileSync(base + who + '/cast.atlas', 'utf8'));
  for (const p of atlas.pages) p.setTexture({ setFilters(){}, setWraps(){}, dispose(){}, getImage(){ return { width: p.width, height: p.height }; } });
  const json = new S.SkeletonJson(new S.AtlasAttachmentLoader(atlas));
  const data = json.readSkeletonData(JSON.parse(readFileSync(base + who + '/cast.json', 'utf8')));
  const sk = new S.Skeleton(data);
  const st = new S.AnimationState(new S.AnimationStateData(data));
  sk.setToSetupPose();
  const e = st.setAnimation(0, 'idle', false); e.trackTime = 0; st.update(0); st.apply(sk); sk.updateWorldTransform(S.Physics.update);
  let minX = 1e9, minY = 1e9, maxX = -1e9, maxY = -1e9, bb = 0;
  for (const slot of sk.drawOrder) {
    const a = slot.getAttachment(); if (!a) continue;
    if (a instanceof S.BoundingBoxAttachment) bb++;
    let v;
    if (a instanceof S.RegionAttachment) { v = new Float32Array(8); a.computeWorldVertices(slot, v, 0, 2); }
    else if (a instanceof S.MeshAttachment) { v = new Float32Array(a.worldVerticesLength); a.computeWorldVertices(slot, 0, a.worldVerticesLength, v, 0, 2); }
    else continue;
    for (let i = 0; i < v.length; i += 2) { minX = Math.min(minX, v[i]); maxX = Math.max(maxX, v[i]); minY = Math.min(minY, v[i+1]); maxY = Math.max(maxY, v[i+1]); }
  }
  const f = HERE + (who === "pickleBoss" ? "rest_cook.json" : "rest_pepper.json"); const R = JSON.parse(readFileSync(f, "utf8"));
  R.ox = Math.round((PAD - minX) * 100) / 100; R.oy = Math.round((PAD - minY) * 100) / 100; writeFileSync(f, JSON.stringify(R, null, 1));
  console.log(who, { minX, minY, maxX, maxY, w: maxX - minX, h: maxY - minY, bb, ox: R.ox, oy: R.oy });
}
