// When each act of the figure peaks, measured on the rig (2026-11-25):
//
//   node design/qa_cast/act_fx_table.mjs [appDir]
//
// game/castActFx.ts lights the prop by phase (idle / charge / release / decay). The release has to fall
// on the frame the arm actually snaps, so it is measured, not guessed: every clip is posed on the
// vendored Spine 4.3 runtime at 60 fps and the prop's tip speed is tracked; the release is the fastest
// frame (outside the first and last 8% of the clip), the charge the 0.35 s before it, the strength the
// peak speed against the fastest act of that figure. Writes src/game/castActFx.json. Re-run after any
// change to the rig's motion.
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const app = path.resolve(process.argv[2] ?? path.join(path.dirname(fileURLToPath(import.meta.url)), '..', '..'));
const core = await import(pathToFileURL(path.join(app, 'src/vendor/spine-core-4.3.13/index.js')).href);
const unit = (s) => { const r = new core.TextureRegion(); r.u2 = r.v2 = 1; r.width = r.height = r.originalWidth = r.originalHeight = 1; s.regions.fill(r); };
const loader = { newRegionAttachment: (_a, _b, n, _p, s) => { unit(s); return new core.RegionAttachment(n, s); }, newMeshAttachment: (_a, _b, n, _p, s) => { unit(s); return new core.MeshAttachment(n, s); } };
// acts that get a release; the rest only breathe
const ACTS = /^(win_|cheer|signature|tease|convert_yes|react_small|idle_prop|trans_out)/;
const out = {};
for (const who of ['alchemist', 'homunculus']) {
  const file = path.join(app, 'static/assets/castSpine43', who, 'cast-motion-v10.json');
  if (!fs.existsSync(file)) continue;
  const data = new core.SkeletonJson(loader).readSkeletonData(JSON.parse(fs.readFileSync(file, 'utf8')));
  const clips = {};
  for (const anim of data.animations) {
    if (!ACTS.test(anim.name)) continue;
    const sk = new core.Skeleton(data);
    const st = new core.AnimationState(new core.AnimationStateData(data));
    sk.setupPose();
    st.setAnimation(0, anim.name, false);
    const n = Math.max(2, Math.round(anim.duration * 60));
    let prev = null, best = 0, at = 0;
    for (let f = 0; f <= n; f++) {
      const dt = f ? anim.duration / n : 0;
      st.update(dt); st.apply(sk); sk.update(dt); sk.updateWorldTransform(core.Physics.update);
      const b = sk.findBone('prop').appliedPose;
      const tip = { x: b.a * 150 + b.worldX, y: b.c * 150 + b.worldY };
      if (prev && f > n * 0.08 && f < n * 0.92) {
        const v = Math.hypot(tip.x - prev.x, tip.y - prev.y) / dt;
        if (v > best) { best = v; at = (f / n) * anim.duration; }
      }
      prev = tip;
    }
    // a throw releases where the light really leaves (its event), not on its fastest frame
    const thrown = JSON.parse(fs.readFileSync(file, 'utf8')).animations[anim.name].events?.find((e) => e.name === 'cast_release');
    if (thrown) at = thrown.time;
    clips[anim.name] = { duration: +anim.duration.toFixed(3), release: +at.toFixed(3), speed: Math.round(best) };
  }
  const top = Math.max(...Object.values(clips).map((c) => c.speed), 1);
  for (const c of Object.values(clips)) c.strength = +Math.min(1, Math.max(0.25, c.speed / top)).toFixed(2);
  out[who] = clips;
}
const dst = path.join(app, 'src/game/castActFx.json');
fs.writeFileSync(dst, JSON.stringify({ built: '2026-11-25', note: 'design/qa_cast/act_fx_table.mjs: release = fastest prop-tip frame', figures: out }, null, 1));
for (const [who, clips] of Object.entries(out)) console.log(who, Object.entries(clips).map(([k, v]) => `${k}@${v.release}(${v.strength})`).join(' '));
