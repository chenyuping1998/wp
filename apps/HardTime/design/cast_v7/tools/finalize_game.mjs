// out/<who>/rig.json (export_game.py) -> checked game rig with its measured box and reach (2026-12-22).
//   node design/cast_v7/tools/finalize_game.mjs [--install]
// Proves, through the classes the game itself runs (spineCastData, castDirector):
//  1. every shipped clip, cropped pictures and all, puts every picture where the working rig (whole canvases) does,
//     and shows the same pictures — the crop and the joined win_big changed nothing;
//  2. no drawing swap is left after the fade-out starts: in overlay mode a swapped drawing drops back the moment the
//     clip begins to fade (Spine applies no attachment keys of a track that is mixing out).
// Then measures the rest box and the sideways reach over every reaction, started at several idle phases, from the
// pictures' ink outlines (hulls.json), in the space the game draws (mirrored for the boxer), and writes
// out/<who>/cast.spine.json. --install copies rig + sheet to static/assets/castLayers/v7/<who>/ and runs the review hook.
import fs from 'node:fs';
import path from 'node:path';
import assert from 'node:assert/strict';
import { fileURLToPath } from 'node:url';
import { AnimationState, AnimationStateData, Physics } from '@esotericsoftware/spine-core';
import { readCastSkeleton } from '../../../src/game/spineCastData.ts';
import { CastDirector } from '../../../src/game/castDirector.ts';

const cast = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const app = path.resolve(cast, '../..');
const STRIKE = { bruiser: ['win', 'enter'] };      // the reactions (one punch; three jabs) that reach out of the space he otherwise needs
const CHAIN = { digger: { win_big: ['win_big', 'win_big_end'] } };
const buf = new Float32Array(8);

/** picture name -> function mapping (u, v) of its crop to skeleton space */
const shown = (sk) => sk.slots.flatMap((slot) => {
  const pose = slot.getAppliedPose(), a = pose.attachment;
  if (!a) return [];
  a.computeWorldVertices(slot, a.getOffsets(pose), buf, 0, 2);
  const [blx, bly, ulx, uly, urx, ury] = buf;       // Spine order BL UL UR BR
  return [{ name: a.name, w: a.width, h: a.height, at: (u, v) => [ulx + (urx - ulx) * u + (blx - ulx) * v, uly + (ury - uly) * u + (bly - uly) * v] }];
});
const player = (json, name) => {
  const sk = readCastSkeleton(json), st = new AnimationState(new AnimationStateData(sk.data));
  st.setAnimation(0, name, false);
  return (dt) => { st.update(dt); sk.setupPose(); st.apply(sk); sk.updateWorldTransform(Physics.update); return shown(sk); };
};

for (const who of ['bruiser', 'digger']) {
  const dir = path.join(cast, 'out', who);
  const rig = JSON.parse(fs.readFileSync(path.join(dir, 'rig.json'), 'utf8'));
  const work = JSON.parse(fs.readFileSync(path.join(cast, who, 'spine', `${who}.json`), 'utf8'));
  const hulls = JSON.parse(fs.readFileSync(path.join(dir, 'hulls.json'), 'utf8'));
  const crops = JSON.parse(fs.readFileSync(path.join(dir, 'crops.json'), 'utf8'));
  const data = readCastSkeleton(rig).data;

  // 1. same pictures in the same place as the working rig
  let worst = 0, frames = 0;
  for (const { name, duration } of data.animations) {
    const parts = CHAIN[who]?.[name] ?? [name];
    const a = player(rig, name);
    let k = 0, b = player(work, parts[0]), start = 0;
    const length = () => readCastSkeleton(work).data.findAnimation(parts[k]).duration;
    let end = length();
    for (let i = 0; i < Math.floor(duration * 60); i++) {
      const t = 0.004 + i / 60;           // off the 60 fps grid the keys sit on, so rounding never decides a swap
      let step = i ? 1 / 60 : 0.004;
      const got = a(step);
      // (>= : at a joint the next part's own first key rules)
      while (k + 1 < parts.length && t >= start + end - 1e-6) { start += end; k++; end = length(); b = player(work, parts[k]); step = t - start; }
      const want = b(step);
      frames++;
      assert.deepEqual(got.map((g) => g.name), want.map((g) => g.name), `${who} ${name} @${t.toFixed(3)}: different pictures`);
      got.forEach((g, n) => {
        const c = crops[g.name];
        for (const [u, v] of [[0, 0], [1, 0], [0, 1], [1, 1]]) {
          const p = g.at(u, v), q = want[n].at((c.x + u * g.w) / want[n].w, (c.y + v * g.h) / want[n].h);
          worst = Math.max(worst, Math.hypot(p[0] - q[0], p[1] - q[1]));
        }
      });
    }
  }
  assert(worst < 0.05, `${who}: a picture sits ${worst}px off the working rig`);

  // 2. swaps are over before the fade-out
  const out = rig.cast.mix.out;
  for (const name of new Set([...Object.values(rig.cast.reactions), ...(rig.cast.variants ?? [])])) {
    const anim = rig.animations[name];
    assert(anim, `${who}: no clip ${name}`);
    const last = Math.max(0, ...Object.values(anim.slots ?? {}).flatMap((s) => s.attachment.map((k) => k.time ?? 0)));
    const length = data.findAnimation(name).duration;
    assert(last <= length - out + 1e-6, `${who} ${name}: a drawing swaps at ${last}s, the fade-out starts at ${(length - out).toFixed(3)}s`);
  }

  // 3. rest box and reach, in drawn space
  const [ox, oy] = rig.cast.origin, flip = rig.cast.mirror ? -1 : 1;
  const box = () => [Infinity, Infinity, -Infinity, -Infinity];
  const add = (b, sk) => {
    for (const g of shown(sk)) for (const [u, v] of hulls[g.name]) {
      const [wx, wy] = g.at(u, v), x = ox + flip * wx, y = oy - wy;
      b[0] = Math.min(b[0], x); b[1] = Math.min(b[1], y); b[2] = Math.max(b[2], x); b[3] = Math.max(b[3], y);
    }
  };
  const rest = box(), sk0 = readCastSkeleton(rig);
  sk0.setupPose(); sk0.updateWorldTransform(Physics.none); add(rest, sk0);
  const all = box(), by = {}, raw = {};
  for (const reaction of [null, ...Object.keys(rig.cast.reactions), ...(rig.cast.variants ?? [])]) {
    const mine = box();
    for (const phase of [0, 0.5, 1.0, 1.5]) {
      const sk = readCastSkeleton(rig), d = new CastDirector(sk, { ...rig.cast, variants: [] });
      for (let i = 0; i < phase * 60; i++) d.step(1 / 60);
      if (reaction && rig.cast.reactions[reaction]) d.react(reaction, 1); else if (reaction) d.overlayPlay(reaction, 1);
      const last = reaction ? data.findAnimation(rig.cast.reactions[reaction] ?? reaction).duration + 0.3 : data.findAnimation('idle').duration;
      for (let i = 0; i < last * 60; i++) { d.step(1 / 60); add(mine, sk); }
    }
    raw[reaction ?? 'idle'] = [...mine];
    by[reaction ?? 'idle'] = mine.map(Math.round);
    mine.forEach((v, i) => { all[i] = i < 2 ? Math.min(all[i], v) : Math.max(all[i], v); });
  }
  rig.cast.figureBox = [Math.floor(rest[0]), Math.floor(rest[1]), Math.ceil(rest[2]), Math.ceil(rest[3])];
  rig.cast.envelope = [Math.floor(all[0]), Math.ceil(all[2])];
  rig.cast.top = Math.floor(all[1]);
  if (STRIKE[who]) {
    // where he stands without it, and how high it is out there
    const others = Object.entries(raw).filter(([n]) => !STRIKE[who].includes(n)).map(([, b]) => b);
    rig.cast.stance = Math.floor(Math.min(...others.map((b) => b[0])));
    let top = Infinity;
    for (const strike of STRIKE[who]) {
    assert(Math.max(...others.map((b) => b[2])) >= raw[strike][2] - 12, `${who}: the strike ${strike} also reaches backwards`);
    const sk = readCastSkeleton(rig), d = new CastDirector(sk, { ...rig.cast, variants: [] });
    d.react(strike, 1);
    for (let i = 0; i < 120; i++) {
      d.step(1 / 60);
      for (const g of shown(sk)) {
        // the outline clipped at the stance edge: its highest point out there
        const pts = hulls[g.name].map(([u, v]) => { const [wx, wy] = g.at(u, v); return [ox + flip * wx, oy - wy]; });
        pts.forEach((p, k) => {
          const q = pts[(k + 1) % pts.length];
          if (p[0] < rig.cast.stance) top = Math.min(top, p[1]);
          if ((p[0] < rig.cast.stance) !== (q[0] < rig.cast.stance)) top = Math.min(top, p[1] + ((q[1] - p[1]) * (rig.cast.stance - p[0])) / (q[0] - p[0]));
        });
      }
    }
    }
    rig.cast.strikeTop = Math.floor(top);
  }
  rig.cast.generator = 'design/cast_v7/tools (build_*.sh -> export_game.py -> finalize_game.mjs)';
  fs.writeFileSync(path.join(dir, 'cast.spine.json'), JSON.stringify(rig));
  console.log(who, `${frames} frames, worst ${worst.toFixed(4)} px off the working rig; figureBox`, rig.cast.figureBox.join(' '),
    'envelope', rig.cast.envelope.join(' '), 'top', rig.cast.top, 'stance', rig.cast.stance, 'strikeTop', rig.cast.strikeTop, '\n  reach by clip', JSON.stringify(by));
  if (process.argv.includes('--install')) {
    assert(!rig.cast.standIn, `${who}: stand-in drawings`);
    const dest = path.join(app, 'static/assets/castLayers/v7', who);
    fs.mkdirSync(dest, { recursive: true });
    for (const f of ['cast.spine.json', 'cast_atlas.json', 'cast_atlas.png']) fs.copyFileSync(path.join(dir, f), path.join(dest, f));
    console.log('  installed', dest);
  }
}
if (process.argv.includes('--install')) {
  // claude-review:after-render
  const { spawnSync: claudeReviewSpawn } = await import('node:child_process');
  const claudeReviewResult = claudeReviewSpawn('/Applications/anaconda3/bin/python3', ['/Users/stone/stake-engine/qc-hub/claude-review/render_hook.py', new URL(import.meta.url).pathname], { stdio: 'inherit' });
  if (claudeReviewResult.status !== 0) throw new Error('動畫已保存；Claude 複查未完成，保持待驗收。');
}
