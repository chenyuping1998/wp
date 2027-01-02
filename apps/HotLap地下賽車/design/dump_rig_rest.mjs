// The setup pose of every symbol win rig as textured triangles, for design/bake_static_from_rigs.py (2026-12-12).
//   node design/dump_rig_rest.mjs
import fs from 'node:fs';
import path from 'node:path';
import { core42 } from '../../../tools/mascot-rig/lib/kit.ts';
const c = await core42();
const root = path.resolve(import.meta.dirname, '..');
const base = 'static/assets/spines/fangWins', out = {};
for (const sym of fs.readdirSync(path.join(root, base))) {
  const dir = `${base}/${sym}`;
  const atlas = new c.TextureAtlas(fs.readFileSync(path.join(root, dir, `${sym}.atlas`), 'utf8'));
  for (const p of atlas.pages) p.setTexture({ setFilters() {}, setWraps() {}, dispose() {}, getImage: () => ({ width: p.width, height: p.height }) });
  const data = new c.SkeletonJson(new c.AtlasAttachmentLoader(atlas)).readSkeletonData(JSON.parse(fs.readFileSync(path.join(root, dir, `${sym}.json`), 'utf8')));
  const sk = new c.Skeleton(data); sk.setToSetupPose(); sk.updateWorldTransform(c.Physics.update);
  const tris = [];
  for (const slot of sk.drawOrder) {
    const a = slot.getAttachment(); if (!a || slot.color.a === 0) continue;
    let v, uv, idx;
    if (a instanceof c.RegionAttachment) { v = new Float32Array(8); a.computeWorldVertices(slot, v, 0, 2); uv = Array.from(a.uvs); idx = [0, 1, 2, 2, 3, 0]; }
    else if (a instanceof c.MeshAttachment) { v = new Float32Array(a.worldVerticesLength); a.computeWorldVertices(slot, 0, a.worldVerticesLength, v, 0, 2); uv = Array.from(a.uvs); idx = Array.from(a.triangles); }
    else continue;
    tris.push({ slot: slot.data.name, page: a.region.page.name, blend: slot.data.blendMode, alpha: slot.color.a, color: [slot.color.r, slot.color.g, slot.color.b], v: Array.from(v), uv, idx });
  }
  out[sym] = { x: data.x, y: data.y, w: data.width, h: data.height, tris, dir };
}
fs.mkdirSync('D:/stake-tmp', { recursive: true });
fs.writeFileSync('D:/stake-tmp/rig_rest.json', JSON.stringify(out));
console.log('rigs:', Object.keys(out).join(' '));
