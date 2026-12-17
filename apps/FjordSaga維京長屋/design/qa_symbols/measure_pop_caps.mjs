// How far each card's face rises in its win, measured on the 4.3 runtime (2026-11-26):
//
//   node design/qa_symbols/measure_pop_caps.mjs [appDir]
//
// The frame draws over the picture, so a face lifted past the frame's top bar gets a bar across
// the eyes at the peak of the win. build_symbol_spine.mjs reads design/qa_symbols/pop_caps.json
// (per card: a factor on its pop and rise) — this writes it: every win clip is posed at 120 fps,
// the face (bone `look`) is tracked in image space (y down, 512 card), and if its highest point
// comes above FACE_LIMIT the pop is scaled down so it does not. Run it, rebuild, run it again until
// it reports no change (two passes are enough).
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const app = path.resolve(process.argv[2] ?? path.join(path.dirname(fileURLToPath(import.meta.url)), '..', '..'));
const core = await import(pathToFileURL(path.join(app, 'src/vendor/spine-core-4.3.13/index.js')).href);
const unit = (s) => { const r = new core.TextureRegion(); r.u2 = r.v2 = 1; r.width = r.height = r.originalWidth = r.originalHeight = 1; s.regions.fill(r); };
const loader = { newRegionAttachment: (_a, _b, n, _p, s) => { unit(s); return new core.RegionAttachment(n, s); }, newMeshAttachment: (_a, _b, n, _p, s) => { unit(s); return new core.MeshAttachment(n, s); } };
const FACE_LIMIT = 58; // image px: under the frame's top bar (~27-45) with the eyes clear of it
const dir = path.join(app, 'static/assets/symbolSpine');
const idx = JSON.parse(fs.readFileSync(path.join(dir, 'index.json'), 'utf8'));
const capsPath = path.join(app, 'design/qa_symbols/pop_caps.json');
const caps = fs.existsSync(capsPath) ? JSON.parse(fs.readFileSync(capsPath, 'utf8')) : {};
let changed = 0;
for (const [id, meta] of Object.entries(idx.symbols)) {
  const data = new core.SkeletonJson(loader).readSkeletonData(JSON.parse(fs.readFileSync(path.join(dir, meta.file), 'utf8')));
  const win = data.findAnimation('win');
  if (!win || !data.findBone('look')) continue;
  const sk = new core.Skeleton(data);
  const st = new core.AnimationState(new core.AnimationStateData(data));
  sk.setupPose(); sk.updateWorldTransform(core.Physics.none);
  const rest = 256 - sk.findBone('look').appliedPose.worldY;
  st.setAnimation(0, 'win', false);
  const n = Math.round(win.duration * 120);
  let top = Infinity;
  for (let f = 0; f <= n; f++) {
    const dt = f ? win.duration / n : 0;
    st.update(dt); st.apply(sk); sk.update(dt); sk.updateWorldTransform(core.Physics.update);
    top = Math.min(top, 256 - sk.findBone('look').appliedPose.worldY);
  }
  const was = caps[id] ?? 1;
  let k = was;
  if (top < FACE_LIMIT) {
    // the rise above rest scales with the pop: shrink it by the share that is over the limit
    const rise = rest - top;
    const allowed = Math.max(0, rest - FACE_LIMIT);
    k = Math.max(0, was * (allowed / Math.max(1, rise)));
  }
  if (Math.abs(k - was) > 0.01) changed++;
  caps[id] = Math.round(k * 100) / 100;
  console.log(id.padEnd(5), 'face rest', rest.toFixed(0), 'peak', top.toFixed(0), 'cap', caps[id]);
}
fs.writeFileSync(capsPath, JSON.stringify(caps, null, 1));
console.log(changed ? `${changed} caps changed: rebuild and run again` : 'no change');
