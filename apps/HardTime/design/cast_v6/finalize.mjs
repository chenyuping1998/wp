// out/<who>/rig.json -> checked Spine 4.3 rig. Picks each leg IK's bend
// direction (the one that keeps the drawn knee), proves the setup pose puts
// every vertex back on the drawing, measures the figure box and the motion
// envelope over every shipped clip (as the game plays them: over the idle),
// and writes out/<who>/cast.spine.json. With --install copies the rig and
// textures to static/assets/castLayers/v6/<prisoner|warden>/.
//   node design/cast_v6/finalize.mjs [--install]
import fs from 'node:fs';
import path from 'node:path';
import assert from 'node:assert/strict';
import { fileURLToPath } from 'node:url';
import { MeshAttachment, Physics, Skeleton, SkeletonJson, Vector2 } from '@esotericsoftware/spine-core';
import { castAttachmentLoader, readCastSkeleton } from '../../src/game/spineCastData.ts';
import { CastDirector } from '../../src/game/castDirector.ts';

const here = path.dirname(fileURLToPath(import.meta.url));
const app = path.resolve(here, '../..');
const install = process.argv.includes('--install');

for (const who of ['prisoner', 'warden']) {
  const dir = path.join(here, 'out', who);
  const rig = JSON.parse(fs.readFileSync(path.join(dir, 'rig.json'), 'utf8'));
  const [ox, oy] = rig.cast.origin;
  const world = rig.cast.world;
  delete rig.cast.world;
  // IK bend: try both, keep the one that reproduces the drawn knee.
  for (const c of rig.constraints.filter((k) => k.type === 'ik' && k.bones.length === 2)) {
    let best = null;
    for (const bendPositive of [true, false]) {
      c.bendPositive = bendPositive;
      const s = new Skeleton(new SkeletonJson(castAttachmentLoader).readSkeletonData({ ...rig, animations: {} }));
      s.setupPose(); s.updateWorldTransform(Physics.none);
      const shin = s.findBone(c.bones[1]).appliedPose;
      const want = world[c.bones[1]];
      const err = Math.hypot(shin.worldX - want.x, shin.worldY - want.y);
      if (!best || err < best.err) best = { bendPositive, err };
    }
    c.bendPositive = best.bendPositive;
    assert(best.err < 0.5, `${who}: ${c.name} moves the knee ${best.err}px`);
  }
  const ship = new Set(rig.cast.ship);
  const qaAnims = rig.animations;
  rig.animations = Object.fromEntries(Object.entries(qaAnims).filter(([n]) => ship.has(n)));
  delete rig.cast.ship;
  const sk = readCastSkeleton(rig);
  sk.setupPose(); sk.updateWorldTransform(Physics.none);
  const meshes = rig.cast.layers.map((l) => {
    const f = path.join(dir, `${l.name}.mesh.json`);
    return l.name.startsWith('prop_') ? null : JSON.parse(fs.readFileSync(f, 'utf8'));
  });
  // every drawing, swapped-in ones too (flick.py), found by name; a picture that is no mesh has no .mesh.json
  const index = new Map(rig.cast.layers.map((l, i) => [l.name, i]));
  const points = (skeleton, slot, a) => {
    const o = new Float32Array(a instanceof MeshAttachment ? a.worldVerticesLength : 8);
    if (a instanceof MeshAttachment) a.computeWorldVertices(skeleton, slot, 0, o.length, o, 0, 2);
    else a.computeWorldVertices(slot, a.getOffsets(slot.getAppliedPose()), o, 0, 2);
    return o;
  };
  const pose = (fn) => sk.data.defaultSkin.getAttachments().forEach(({ slotIndex, attachment }) => {
    const o = points(sk, sk.slots[slotIndex], attachment);
    for (let i = 0; i < o.length; i += 2) fn(index.get(attachment.name), i / 2, o[i] + ox, oy - o[i + 1]);
  });
  let bind = 0;
  pose((si, v, x, y) => { if (!meshes[si]) return; const [vx, vy] = meshes[si].verts[v]; bind = Math.max(bind, Math.hypot(x - vx, y - vy)); });
  assert(bind < 0.35, `${who}: setup pose moves vertices by ${bind}px`);
  rig.cast.figureBox = [
    Math.min(...rig.cast.layers.map((l) => l.inkBox[0])), Math.min(...rig.cast.layers.map((l) => l.inkBox[1])),
    Math.max(...rig.cast.layers.map((l) => l.inkBox[2])), Math.max(...rig.cast.layers.map((l) => l.inkBox[3]))];
  // visible vertices only (within a cell of ink) count toward the envelope
  const ink = meshes.map((m, si) => {
    if (!m) return [true, true, true, true];
    const l = rig.cast.layers[si];
    return m.verts.map(([x, y]) => x >= l.inkBox[0] - 2 && x <= l.inkBox[2] + 2 && y >= l.inkBox[1] - 2 && y <= l.inkBox[3] + 2);
  });
  let lo = Infinity, hi = -Infinity, top = Infinity;
  const measure = () => pose((si, v, x, y) => { if (!ink[si][v]) return; lo = Math.min(lo, x); hi = Math.max(hi, x); top = Math.min(top, y); });
  const json = { ...rig };
  for (const reaction of [null, ...Object.keys(rig.cast.reactions)]) {
    for (const phase of [0, 0.5, 1.0, 1.5]) {
      const s2 = readCastSkeleton(json);
      const d = new CastDirector(s2, { ...rig.cast, variants: [] });
      for (let t = 0; t < phase; t += 1 / 60) d.step(1 / 60);
      if (reaction) d.react(reaction, 1);
      for (let f = 0; f < 60 * 2.6; f++) {
        d.step(1 / 60);
        s2.slots.forEach((slot) => {
          const a = slot.getAppliedPose().attachment;
          if (!a) return;
          const si = index.get(a.name), o = points(s2, slot, a);
          for (let i = 0; i < o.length; i += 2) { if (!ink[si][i / 2]) continue; const x = o[i] + ox, y = oy - o[i + 1]; lo = Math.min(lo, x); hi = Math.max(hi, x); top = Math.min(top, y); }
        });
      }
    }
  }
  rig.cast.envelope = [Math.floor(lo), Math.ceil(hi)];
  rig.cast.generator = 'design/cast_v6 (compose.py + build_v6.py harmonic weights + motions.py clips; Turf War v6 recipe)';
  fs.writeFileSync(path.join(dir, 'cast.spine.json'), JSON.stringify(rig));
  // QA copy keeps the range-of-motion clip
  fs.writeFileSync(path.join(dir, 'cast.qa.spine.json'), JSON.stringify({ ...rig, animations: qaAnims }));
  console.log(who, 'bind', bind.toFixed(4), 'figureBox', rig.cast.figureBox, 'envelope', rig.cast.envelope, 'top', Math.round(top),
    'IK', rig.constraints.map((c) => `${c.name}:${c.bendPositive}`).join(' '));
  if (install) {
    assert(!rig.cast.standIn, `${who}: stand-in drawings`);
    const dest = path.join(app, 'static/assets/castLayers/v6', who);
    fs.rmSync(dest, { recursive: true, force: true }); fs.mkdirSync(dest, { recursive: true });
    for (const l of rig.cast.layers) fs.copyFileSync(path.join(dir, `${l.name}.png`), path.join(dest, `${l.name}.png`));
    fs.writeFileSync(path.join(dest, 'cast.spine.json'), JSON.stringify(rig));
    console.log('installed', dest);
  }
}

if (install) {
  // claude-review:after-render
  const { spawnSync: claudeReviewSpawn } = await import('node:child_process');
  const claudeReviewResult = claudeReviewSpawn('/Applications/anaconda3/bin/python3', ["/Users/stone/stake-engine/qc-hub/claude-review/render_hook.py", new URL(import.meta.url).pathname], { stdio: 'inherit' });
  if (claudeReviewResult.status !== 0) throw new Error('動畫已保存；Claude 複查未完成，保持待驗收。');
}
