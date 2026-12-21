// Framed symbols as real Spine 4.3 skeletons (2026-11-23, "做出 2D Spine 的那種效果").
//
//   node --experimental-strip-types design/qa_symbols/build_symbol_spine.mjs [appDir]
//
// Until now the high and WILD cards moved as pixi part sprites plus a hand-made
// body grid (ArtBriefSymbol.svelte). This builds each one as a Spine skeleton with
// the Spine editor's own library (E:\stake\spine-generator\src\rig), so the game
// plays real weighted meshes and bone chains, and the user can open every card in
// the hub (角色入口) and tune it:
//
//   bones    root > symbol > plate (still: the painted plate, the frame, every
//            pinned vertex) and content (the picture inside the window, pivot at
//            the bottom middle like the pixi group) > itemBase > itemMid > itemTop
//            > look — the editor's layered-symbol names, so its 演法 / 特效層
//            tools recognise the rig. Joints come from symbolBodies.json: itemBase
//            at the bottom under the head, itemMid at the chest, itemTop at the
//            chin, look at the face.
//   body     a 16×16 mesh over the whole cut-out, weighted with the same model as
//            game/symbolBody.ts: the head band to itemTop (part of it to look, a
//            Gaussian on the face: the fake-3D turn), the torso ramp to itemMid,
//            the rest and everything near the window edge to plate.
//   parts    each prop on a bone parented to the body bone that owns its pivot.
//            Soft ones (cloth, sail, the chain) are 6×6 meshes on a three-bone
//            chain along the part's own reach, the two outer links with Spine
//            physics, so they BEND and trail instead of turning rigid. The
//            closed-eye layer and the hand over a prop are meshes with the body's
//            own weights, so they stay glued to it.
//   clips    win (0.97 s), idle (1.2 s), land (0.24 s), baked at 30 fps from
//            game/SymbolGesture.ts (the same motion the pixi version plays), the
//            physics mix keyed down to 0 over each clip's last 0.25 s so every clip
//            ends exactly on the still card the board hands back to.
//
// Writes static/assets/symbolSpine/<id>.json (images: ../artBriefSymbols/) and
// symbolSpine/index.json.
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const app = path.resolve(process.argv[2] ?? path.join(path.dirname(fileURLToPath(import.meta.url)), '..', '..'));
const KIT = 'E:/stake/spine-generator/src/rig';
const D = await import(pathToFileURL(`${KIT}/doc.ts`).href);
const C = await import(pathToFileURL(`${KIT}/constraints.ts`).href);
const G = await import(pathToFileURL(path.join(app, 'src/game/SymbolGesture.ts')).href);
const B = await import(pathToFileURL(path.join(app, 'src/game/symbolBody.ts')).href);
const manifest = JSON.parse(fs.readFileSync(path.join(app, 'src/game/artBriefSymbols.json'), 'utf8'));
const bodies = JSON.parse(fs.readFileSync(path.join(app, 'src/game/symbolBodies.json'), 'utf8')).bodies;
const geometry = JSON.parse(fs.readFileSync(path.join(app, 'design/qa_symbols/part_geometry.json'), 'utf8'));
const theme = manifest.theme;
const outDir = path.join(app, 'static/assets/symbolSpine');
fs.mkdirSync(outDir, { recursive: true });

const FPS = 30;
// 2026-12-19: Spray Monkey's landing is 0.7 s — the impact (0-0.24 s, SymbolGesture) and then each card's own little
// act once the reel has settled (spray_acts.mjs, the Fang Frenzy direction). The other themes keep 0.24 s.
const CLIPS = { win: 0.97, idle: 1.2, land: theme === 'spray' ? 0.7 : 0.24 };
const ACTS = theme === 'spray' ? (await import(pathToFileURL(path.join(path.dirname(fileURLToPath(import.meta.url)), 'spray_acts.mjs')).href)).sprayActs : null;
const r2 = (v) => Math.round(v * 100) / 100;
const r5 = (v) => Math.round(v * 1e5) / 1e5;
const deg = (rad) => (rad * 180) / Math.PI;
/** image px (y down, 0..512) → skeleton units (y up, card centre at 0) */
const W = (x, y) => [x - 256, 256 - y];
const stem = (file) => file.replace(/\.png$/i, '');

function boneWorld(j, name) {
  const m = D.worldMatrices(j).get(name);
  return { m, rot: deg(Math.atan2(m.c, m.a)) };
}
/** add a bone given its WORLD position and rotation */
function addBoneWorld(j, name, parent, wx, wy, worldRot, length = 0, color) {
  const p = boneWorld(j, parent);
  const [lx, ly] = D.apply(D.invert(p.m), wx, wy);
  return D.addBone(j, { name, parent, x: r2(lx), y: r2(ly), rotation: r2(worldRot - p.rot), length: r2(length), ...(color ? { color } : {}) });
}

/** a weighted mesh over [x0,y0,x1,y1] (image px) of a 512² texture; weightsAt(x,y) → [[bone, w], ...] */
function weightedMesh(j, file, box, cols, rows, weightsAt) {
  const [x0, y0, x1, y1] = box;
  const bonesList = D.bones(j).map((b) => b.name);
  const mats = D.worldMatrices(j);
  const at = (r, c) => r * (cols + 1) + c;
  const hull = [];
  for (let c = 0; c <= cols; c++) hull.push(at(0, c));
  for (let r = 1; r <= rows; r++) hull.push(at(r, cols));
  for (let c = cols - 1; c >= 0; c--) hull.push(at(rows, c));
  for (let r = rows - 1; r >= 1; r--) hull.push(at(r, 0));
  const inner = [];
  for (let r = 1; r < rows; r++) for (let c = 1; c < cols; c++) inner.push(at(r, c));
  const order = [...hull, ...inner];
  const index = new Map(order.map((g, i) => [g, i]));
  const uvs = [];
  const vertices = [];
  for (const g of order) {
    const r = Math.floor(g / (cols + 1));
    const c = g % (cols + 1);
    const x = x0 + ((x1 - x0) * c) / cols;
    const y = y0 + ((y1 - y0) * r) / rows;
    uvs.push(r5(x / 512), r5(y / 512));
    let ws = weightsAt(x, y).filter(([, w]) => w > 0.01);
    const sum = ws.reduce((s, [, w]) => s + w, 0) || 1;
    ws = ws.map(([b, w]) => [b, w / sum]);
    vertices.push(ws.length);
    const [wx, wy] = W(x, y);
    for (const [b, w] of ws) {
      const [lx, ly] = D.apply(D.invert(mats.get(b)), wx, wy);
      vertices.push(bonesList.indexOf(b), r2(lx), r2(ly), Math.round(w * 1e4) / 1e4);
    }
  }
  const triangles = [];
  for (let r = 0; r < rows; r++)
    for (let c = 0; c < cols; c++) {
      const a = index.get(at(r, c)), b = index.get(at(r, c + 1)), d = index.get(at(r + 1, c)), e = index.get(at(r + 1, c + 1));
      triangles.push(a, d, b, b, d, e);
    }
  return { type: 'mesh', path: stem(file), uvs, triangles, vertices, hull: hull.length, width: 512, height: 512 };
}

/** dense 30 fps keys with Hermite handles from a sampled function */
function keys(val, T) {
  const n = Math.max(2, Math.round(T * FPS));
  const step = T / n;
  const slope = (t) => { const a = Math.max(0, t - 1e-3), b = Math.min(T, t + 1e-3); return (val(b) - val(a)) / (b - a); };
  const out = [];
  for (let i = 0; i <= n; i++) {
    const t = i * step;
    const k = i === 0 ? { value: r5(val(t)) } : { time: r5(t), value: r5(val(t)) };
    if (i < n) {
      const t1 = (i + 1) * step;
      k.curve = [r5(t + step / 3), r5(val(t) + (slope(t) * step) / 3), r5(t1 - step / 3), r5(val(t1) - (slope(t1) * step) / 3)];
    }
    out.push(k);
  }
  return out;
}
const varies = (f, T, rest) => {
  for (let i = 0; i <= 60; i++) if (Math.abs(f((i / 60) * T) - rest) > 1e-4) return true;
  return false;
};

const softOf = (id, p) => p.motion === 'cloth' || p.motion === 'sail' || (theme === 'spray' && /^w?_?h1$/.test(id) && p.motion === 'prop');

const index = {};
for (const [id, rig] of Object.entries(manifest.rigs)) {
  const kind = rig.kind;
  if (!['high', 'wild', 'low', 'scatter'].includes(kind)) continue;
  const spec = bodies[id];
  if ((kind === 'high' || kind === 'wild') && !spec) continue;
  const j = D.newSkeleton(`${theme}_${id}`);
  j.skeleton = { ...j.skeleton, x: -256, y: -256, width: 512, height: 512, images: '../artBriefSymbols/' };
  D.addBone(j, { name: 'symbol', parent: 'root', color: '6fcf97ff' });
  D.addBone(j, { name: 'plate', parent: 'symbol' });
  addBoneWorld(j, 'content', 'symbol', ...W(256, 480), 0);
  let bodyWeights = null;
  let glyphWeights = null;
  if (spec) {
    const [hx, hy] = spec.head;
    const neck = spec.neck;
    const yMid = neck + 0.45 * (512 - neck);
    addBoneWorld(j, 'itemBase', 'content', ...W(hx, 512), 90, 512 - yMid, 'f2c94cff');
    addBoneWorld(j, 'itemMid', 'itemBase', ...W(hx, yMid), 90, yMid - neck, 'f2c94cff');
    addBoneWorld(j, 'itemTop', 'itemMid', ...W(hx, neck), 90, Math.max(40, neck - (hy - spec.r)), 'f2c94cff');
    addBoneWorld(j, 'look', 'itemTop', ...W(hx, hy), 90, 0, 'e67e22ff');
    // the body's weights, from the same model the pixi mesh used
    bodyWeights = (x, y) => {
      const w = B.bodyWeights(spec, new Float32Array([x, y]));
      const head = w[0], torso = w[1], keep = Math.min(w[2], head);
      const mid = (1 - head) * torso;
      return [['itemTop', head - keep], ['look', keep], ['itemMid', mid], ['plate', Math.max(0, 1 - head - mid)]];
    };
  } else if (kind === 'low') {
    // the glyph stands on a three-bone chain up its height: squash and stretch from its foot,
    // the top a beat behind (the editor's layered-symbol subject, here a jelly)
    const [x0, y0, x1, y1] = geometry[id][rig.parts[0].file].bbox;
    const cx = (x0 + x1) / 2, h = y1 - y0;
    const ym = y1 - 0.42 * h, yt = y1 - 0.78 * h;
    addBoneWorld(j, 'itemBase', 'content', ...W(cx, y1), 90, y1 - ym, 'f2c94cff');
    addBoneWorld(j, 'itemMid', 'itemBase', ...W(cx, ym), 90, ym - yt, 'f2c94cff');
    addBoneWorld(j, 'itemTop', 'itemMid', ...W(cx, yt), 90, Math.max(20, yt - y0), 'f2c94cff');
    const sm = (t) => { const u = Math.max(0, Math.min(1, t)); return u * u * (3 - 2 * u); };
    glyphWeights = (x, y) => {
      if (y >= ym) { const t = sm((y1 - y) / (y1 - ym)); return [['itemBase', 1 - t * 0.5], ['itemMid', t * 0.5]]; }
      if (y >= yt) { const t = sm((ym - y) / (ym - yt)); return [['itemBase', 0.5 * (1 - t)], ['itemMid', 0.5 + 0.1 * t], ['itemTop', 0.4 * t]]; }
      const t = sm((yt - y) / Math.max(1, yt - y0));
      return [['itemMid', 0.6 * (1 - t)], ['itemTop', 0.4 + 0.6 * t]];
    };
  } else {
    // scatter: the medallion's subject sits on one base bone (the hub's acts get a handle on it)
    const [x0, , x1, y1] = geometry[id][rig.parts[0].file].bbox;
    addBoneWorld(j, 'itemBase', 'content', ...W((x0 + x1) / 2, y1), 90, 120, 'f2c94cff');
  }
  /** the body bone that owns a point (a prop's parent) */
  const ownerOf = (x, y) => (bodyWeights ? bodyWeights(x, y).filter(([b]) => b !== 'look').sort((a, b) => b[1] - a[1])[0][0].replace('plate', 'content') : 'itemBase');
  // 2026-11-25: Blender form light (wp/tools/blender-fx/rim_light.py) instead of the flat warm copy: the
  // light the piece's relief catches from a warm sun at the upper left (rimL) and a cool one at the right
  // (rimR), as additive copies of the same mesh, so they bend with it. rimL sits at 0.3 on the board.
  const RIM = { rimL: 'ffe2b84d', rimR: 'c8dcff00' };
  const hasRim = (name) => fs.existsSync(path.join(app, 'static/assets/artBriefSymbols', `${name}_rimL.png`));
  const glowOf = (meshAtt, name) => {
    if (!hasRim(name)) return;
    for (const [slot, color] of Object.entries(RIM)) {
      D.addSlot(j, { name: slot, bone: 'content', blend: 'additive', color });
      j.skins[0].attachments[slot] = { [`${name}_${slot}`]: { ...meshAtt, path: `${name}_${slot}` } };
      j.slots.find((s) => s.name === slot).attachment = `${name}_${slot}`;
    }
  };

  const region = (slot, bone, file) => {
    D.addSlot(j, { name: slot, bone });
    D.addRegion(j, { slot, name: stem(file), path: stem(file), x: 0, y: 0, rotation: 0, width: 512, height: 512 });
  };
  region('plate', 'plate', rig.plate);
  const props = [];
  rig.parts.forEach((p, i) => {
    const geo = geometry[id]?.[p.file];
    const name = stem(p.file);
    const slot = `part${i}`;
    const isBody = bodyWeights && (p.motion === 'none' || p.motion === 'awake') && /_body|_subject/.test(p.file);
    if (isBody) {
      D.addSlot(j, { name: slot, bone: 'content' });
      const mesh = weightedMesh(j, p.file, [0, 0, 512, 512], 16, 16, bodyWeights);
      j.skins[0].attachments[slot] = { [name]: mesh };
      j.slots.find((s) => s.name === slot).attachment = name;
      glowOf(mesh, name);
      return;
    }
    if (glyphWeights && p.motion === 'glyph') {
      const bb = geometry[id][p.file].bbox;
      const box = [Math.max(0, bb[0] - 6), Math.max(0, bb[1] - 6), Math.min(512, bb[2] + 6), Math.min(512, bb[3] + 6)];
      D.addSlot(j, { name: slot, bone: 'content' });
      const mesh = weightedMesh(j, p.file, box, 8, 10, glyphWeights);
      j.skins[0].attachments[slot] = { [name]: mesh };
      j.slots.find((s) => s.name === slot).attachment = name;
      glowOf(mesh, name);
      props.push({ i, p, slot, bone: 'itemBase', glyph: true, chain: [] });
      return;
    }
    // 11-27 (user: the gold chain should sit on the neck): Spray Monkey h1's chain had its own bone and swing, so
    // when the head rose or nodded the neck moved and the chain stayed behind or swung off onto the shoulder. A
    // necklace is worn: it is now glued to the body mesh with the body's own weights, so it rides the neck exactly.
    const necklace = theme === 'spray' && id === 'h1' && p.motion === 'prop';
    if (bodyWeights && (p.motion === 'eyes' || /hand_occlusion/.test(p.file) || p.motion === 'none' || necklace)) {
      // glued to the body: the same weights as the body under it
      const bb = geo?.bbox ?? [0, 0, 512, 512];
      const pad = 6;
      const box = [Math.max(0, bb[0] - pad), Math.max(0, bb[1] - pad), Math.min(512, bb[2] + pad), Math.min(512, bb[3] + pad)];
      // the closed-eye layer is hidden at rest and only shows on a blink (the pixi stack did the same)
      D.addSlot(j, { name: slot, bone: 'content', ...(p.motion === 'eyes' ? { color: 'ffffff00' } : {}) });
      j.skins[0].attachments[slot] = { [name]: weightedMesh(j, p.file, box, 6, 6, bodyWeights) };
      j.slots.find((s) => s.name === slot).attachment = name;
      props.push({ i, p, slot, bone: null });
      return;
    }
    // a prop: its own bone at the pivot, under the body bone that owns that point
    const [px, py] = p.pivot;
    const owner = ownerOf(px, py);
    const bone = `prop${i}`;
    const soft = softOf(id, p) && geo;
    if (!soft) {
      addBoneWorld(j, bone, owner, ...W(px, py), 0, 30, '56ccf2ff');
      D.addSlot(j, { name: slot, bone });
      const bm = boneWorld(j, bone).m;
      const [lx, ly] = D.apply(D.invert(bm), 0, 0);
      D.addRegion(j, { slot, name, path: name, x: r2(lx), y: r2(ly), rotation: 0, width: 512, height: 512 });
      props.push({ i, p, slot, bone, chain: [] });
      // the scatter's main subject carries the form light
      if (kind === 'scatter' && !j.slots.some((s) => s.name === 'rimL') && hasRim(name)) {
        for (const [rs, color] of Object.entries(RIM)) {
          D.addSlot(j, { name: rs, bone, blend: 'additive', color });
          D.addRegion(j, { slot: rs, name: `${name}_${rs}`, path: `${name}_${rs}`, x: r2(lx), y: r2(ly), rotation: 0, width: 512, height: 512 });
        }
      }
      return;
    }
    // soft: a three-bone chain along the ink's reach, physics on the two outer links
    const [dx, dy] = geo.dir;
    const reach = geo.reach;
    const ang = deg(Math.atan2(-dy, dx));       // y up
    addBoneWorld(j, bone, owner, ...W(px, py), ang, reach * 0.45, '56ccf2ff');
    addBoneWorld(j, `${bone}_2`, bone, ...W(px + dx * reach * 0.45, py + dy * reach * 0.45), ang, reach * 0.35, '27ae60ff');
    addBoneWorld(j, `${bone}_3`, `${bone}_2`, ...W(px + dx * reach * 0.8, py + dy * reach * 0.8), ang, reach * 0.3, '27ae60ff');
    const bb = geo.bbox;
    const box = [Math.max(0, bb[0] - 4), Math.max(0, bb[1] - 4), Math.min(512, bb[2] + 4), Math.min(512, bb[3] + 4)];
    const hat = (t, a, b, c) => (t <= a || t >= c ? 0 : t <= b ? (t - a) / (b - a) : (c - t) / (c - b));
    D.addSlot(j, { name: slot, bone });
    j.skins[0].attachments[slot] = {
      [name]: weightedMesh(j, p.file, box, 6, 6, (x, y) => {
        const t = Math.max(0, Math.min(1, ((x - px) * dx + (y - py) * dy) / reach));
        return [[bone, t <= 0.45 ? 1 - t / 0.45 : 0], [`${bone}_2`, hat(t, 0, 0.45, 0.8)], [`${bone}_3`, t >= 0.45 ? Math.min(1, (t - 0.45) / 0.35) : 0]];
      }),
    };
    j.slots.find((s) => s.name === slot).attachment = name;
    const phys = [];
    for (const link of [`${bone}_2`, `${bone}_3`]) {
      const [n] = C.addPhysics(j, { bones: [link], rotate: 1 });
      const c = j.constraints.find((x) => x.name === n);
      // 11-27: a rigid-linked prop (Spray Monkey's gold chain) folded into a V when the soft chain bent fully;
      // it now bends a third as far and the physics carries less of it — cloth and sails keep the full bend
      Object.assign(c, { inertia: 0.55, strength: 95, damping: 0.86, mass: 1, mix: p.motion === 'prop' ? 0.35 : 1 });
      phys.push(n);
    }
    props.push({ i, p, slot, bone, chain: [`${bone}_2`, `${bone}_3`], phys, ang });
  });
  if (rig.frame) region('frame', 'plate', rig.frame);

  // ── clips, baked from SymbolGesture ──────────────────────────────────────────
  const setupRot = (name) => boneWorld(j, D.bone(j, name).parent ?? 'root').rot;
  j.animations = {};
  for (const [clip, T] of Object.entries(CLIPS)) {
    // follow-through: the head arrives a beat after the body and the face after the head,
    // each still landing on rest exactly at T (its clock is compressed, not just shifted)
    const lagged = (lag) => (t) => Math.min(T, Math.max(0, ((t - lag) * T) / (T - lag)));
    const headT = lagged(0.05), faceT = lagged(0.08);
    // 2026-11-26 (user: 獎圖動態要大): the win is played big — the picture's tilt x2.5 and rise x3, the body
    // and head x1.9, every prop and the glyph x1.9 — and the figure pops forward on the beats (content
    // scale below). The idle and the landing keep their restraint.
    // per kind: the low glyphs and the scatter's soft sail tear or leave their card above ~1.5
    // 11-26 second pass (繼續加強): high / WILD 1.9 → 2.2
    const GAIN = kind === 'low' ? 1.5 : kind === 'scatter' ? 1.4 : 2.2;
    // per card (pop_caps.json, measure_pop_caps.mjs): everything that lifts the face is scaled together
    const popCap = (() => { try { return JSON.parse(fs.readFileSync(path.join(app, 'design/qa_symbols/pop_caps.json'), 'utf8'))[id] ?? 1; } catch { return 1; } })();
    const bodyGain = 1 + (GAIN - 1) * popCap;
    const big = (p) => ({
      group: { rotation: p.group.rotation * 2.5, dy: p.group.dy * (1 + 2 * popCap) },
      body: Object.fromEntries(Object.entries(p.body).map(([k, v]) => [k, v * bodyGain])),
      parts: p.parts.map((q) => ({ ...q, rotation: q.rotation * GAIN, skew: q.skew * GAIN, dx: q.dx * GAIN, dy: q.dy * GAIN, sx: 1 + (q.sx - 1) * GAIN, sy: 1 + (q.sy - 1) * GAIN })),
    });
    // 11-28 (user, Spray Monkey: the ordinary stop needs more motion, win or not): the landing played twice as big
    const LAND_GAIN = theme === 'spray' ? 2 : 1.6;
    const landBig = (p) => LAND_GAIN === 1 ? p : ({
      group: { rotation: p.group.rotation * LAND_GAIN, dy: p.group.dy * LAND_GAIN },
      body: Object.fromEntries(Object.entries(p.body).map(([k, v]) => [k, v * LAND_GAIN])),
      parts: p.parts.map((q) => ({ ...q, rotation: q.rotation * LAND_GAIN, skew: q.skew * LAND_GAIN, dx: q.dx * LAND_GAIN, dy: q.dy * LAND_GAIN, sx: 1 + (q.sx - 1) * LAND_GAIN, sy: 1 + (q.sy - 1) * LAND_GAIN })),
    });
    const basePose = (t) =>
      clip === 'win' ? big(G.symbolGesture(theme, id, rig, t * 1000))
      : clip === 'land' ? landBig(G.symbolLandGesture(theme, id, rig, t * 1000))
      : G.symbolIdleGesture(theme, id, rig, t / T);
    // 2026-11-27 (user: make the picture inside the card move like 2D Spine): the people on the high and
    // WILD cards barely acted — in the contact sheet the idle frames were identical (head 1.2°, a 4 px
    // glance on a 512 canvas) and the win moved mostly the whole picture. On top of the baked gesture
    // each person now ACTS with the bones the rig already has (itemBase body, itemTop head, look = the
    // fake-3D face turn), every beat landing back on rest at T:
    //   idle  breathe in, glance aside (the face turns), tilt the head with it, a small nod, back
    //   win   head thrown back on the first pop and a big look to the viewer, a nod-and-grin beat on the
    //         second pop, the chest swelling on both
    const acts = kind === 'high' || kind === 'wild';
    const envA = (pts, u) => { if (u <= pts[0][0]) return pts[0][1]; for (let k = 1; k < pts.length; k++) { const [a, x] = pts[k - 1], [b, y] = pts[k]; if (u <= b) { const v = (u - a) / (b - a); return x + (y - x) * v * v * (3 - 2 * v); } } return pts[pts.length - 1][1]; };
    // each card glances its own way (stable per id)
    const side = [...id].reduce((a, c) => a + c.charCodeAt(0), 0) % 2 ? 1 : -1;
    const ACT = clip === 'idle' ? {
      head: (u) => side * 0.075 * envA([[0, 0], [0.28, 1], [0.58, 0.75], [0.8, -0.2], [1, 0]], u),
      look: (u) => side * 15 * envA([[0, 0], [0.2, 1], [0.6, 1], [0.84, 0], [1, 0]], u),
      nod: (u) => 9 * envA([[0, 0], [0.62, 0], [0.72, 1], [0.84, -0.3], [1, 0]], u),
      breath: (u) => 0.03 * Math.sin(Math.PI * u) ** 2,
      torso: (u) => side * 0.025 * envA([[0, 0], [0.35, 1], [0.8, -0.3], [1, 0]], u),
    } : clip === 'win' ? {
      head: (u) => -side * 0.12 * envA([[0, 0], [0.12, 0.25], [0.3, 1], [0.46, -0.35], [0.64, 0.5], [0.84, 0], [1, 0]], u),
      look: (u) => side * 26 * envA([[0, 0], [0.1, -0.3], [0.3, 1], [0.66, 0.8], [0.88, 0], [1, 0]], u),
      nod: (u) => 14 * envA([[0, 0], [0.44, 0], [0.52, 1], [0.6, -0.4], [0.7, 0.6], [0.8, 0], [1, 0]], u),
      breath: (u) => 0.05 * envA([[0, 0], [0.3, 1], [0.48, 0.2], [0.66, 0.8], [0.86, 0], [1, 0]], u),
      torso: (u) => -side * 0.04 * envA([[0, 0], [0.3, 1], [0.48, -0.3], [0.66, 0.5], [0.86, 0], [1, 0]], u),
    } : null;
    const poseAt = (t) => {
      const p = basePose(t);
      if (!acts || !ACT) return p;
      const u = Math.max(0, Math.min(1, t / T));
      const b = p.body ?? {};
      return { ...p, body: { ...b, head: (b.head ?? 0) + ACT.head(u), lookY: (b.lookY ?? 0) + ACT.look(u), nod: (b.nod ?? 0) + ACT.nod(u), breath: (b.breath ?? 0) + ACT.breath(u), torso: (b.torso ?? 0) + ACT.torso(u) } };
    };
    const anim = { bones: {}, slots: {} };
    // channels are collected first (the last put of a channel wins, as before) so a theme's acts can be laid on
    // top of them before they are baked
    const chans = new Map();
    const put = (bone, ch, f, rest) => { if (varies(f, T, rest)) chans.set(`${bone}|${ch}`, { bone, ch, f, rest }); };
    // the picture inside the window
    put('content', 'rotate', (t) => -deg(poseAt(t).group.rotation), 0);
    // the pop: forward and up on the two beats, from the bottom of the window (the content pivot)
    const POP = [[0, 0], [0.1, -0.15], [0.3, 1], [0.48, 0.25], [0.66, 0.65], [0.84, 0.05], [1, 0]];
    const pop = (u) => { if (u <= 0 || u >= 1) return 0; for (let k = 1; k < POP.length; k++) { const [a, x] = POP[k - 1], [b, y] = POP[k]; if (u <= b) { const v = (u - a) / (b - a); return x + (y - x) * v * v * (3 - 2 * v); } } return 0; };
    put('content', 'translatey', (t) => -poseAt(t).group.dy + (clip === 'win' ? (kind === 'low' ? 14 : 20) * popCap * Math.max(0, pop(t / T)) : 0), 0);
    if (clip === 'win') {
      // the face must stay under the frame's top bar at the peak (the frame draws over the picture): the
      // pop and rise of each card are scaled by design/qa_symbols/pop_caps.json (measure_pop_caps.mjs)
      const amp = (kind === 'low' ? 0.05 : kind === 'scatter' ? 0.1 : 0.17) * popCap;
      put('content', 'scalex', (t) => 1 + amp * pop(t / T) * (pop(t / T) < 0 ? -0.6 : 0.9), 1);
      put('content', 'scaley', (t) => 1 + amp * pop(t / T) * 1.1, 1);
    }
    // the body (parents point up: local x = up, local y = left)
    put('itemBase', 'rotate', (t) => -deg(poseAt(t).body.torso), 0);
    put('itemBase', 'scalex', (t) => 1 + poseAt(t).body.breath, 1);
    put('itemTop', 'rotate', (t) => -deg(poseAt(headT(t)).body.head), 0);
    put('itemTop', 'translatex', (t) => -poseAt(headT(t)).body.nod, 0);
    put('look', 'translatex', (t) => -poseAt(faceT(t)).body.lookY, 0);
    put('look', 'translatey', (t) => -poseAt(faceT(t)).body.lookX, 0);
    if (j.slots.some((s) => s.name === 'rimL')) {
      // the form light through each clip (rgba timelines: the hub's review reads them as "the win lights
      // up"). win: the warm key swells on the two beats, the cool one takes over between them as the head
      // turns (the light seems to cross the figure), both back to rest at T. idle: a slow swell. land: a flick.
      const env = (pts, u) => { for (let k = 1; k < pts.length; k++) { const [a, x] = pts[k - 1], [b, y] = pts[k]; if (u <= b) { const v = (u - a) / (b - a); return x + (y - x) * v * v * (3 - 2 * v); } } return pts[pts.length - 1][1]; };
      const L = clip === 'win' ? (u) => 0.3 + 0.55 * env([[0, 0], [0.1, 0], [0.3, 1], [0.48, 0.15], [0.66, 0.8], [0.84, 0.05], [1, 0]], u)
        : clip === 'idle' ? (u) => 0.3 + 0.14 * Math.sin(Math.PI * u) ** 2
        : (u) => 0.3 + 0.3 * env([[0, 0], [0.35, 1], [1, 0]], u);
      const R = clip === 'win' ? (u) => 0.5 * env([[0, 0], [0.3, 0], [0.45, 1], [0.6, 0], [1, 0]], u) : () => 0;
      const n = Math.round(T * FPS);
      const track = (rgb, f) => Array.from({ length: n + 1 }, (_, i) => {
        const a = Math.round(Math.max(0, Math.min(1, f(i / n))) * 255).toString(16).padStart(2, '0');
        return i ? { time: r5((i / n) * T), color: rgb + a } : { color: rgb + a };
      });
      (anim.slots ??= {}).rimL = { rgba: track('ffe2b8', L) };
      if (clip === 'win') anim.slots.rimR = { rgba: track('c8dcff', R) };
    }
    for (const pr of props) {
      const part = (t) => poseAt(t).parts[pr.i];
      if (pr.glyph) {
        // the glyph's pop / squash / tilt rides the chain's foot (local x = up: the part's sy runs along it);
        // the middle and the top follow late and further: a jelly, not a sticker
        put('itemBase', 'rotate', (t) => -deg(part(t).rotation), 0);
        put('itemBase', 'scalex', (t) => part(t).sy, 1);
        put('itemBase', 'scaley', (t) => part(t).sx, 1);
        put('itemBase', 'translatex', (t) => part(t).dx, 0);
        put('itemBase', 'translatey', (t) => -part(t).dy, 0);
        const midT = lagged(0.04), topT = lagged(0.08);
        put('itemMid', 'rotate', (t) => -deg(part(midT(t)).rotation) * 0.35, 0);
        put('itemTop', 'rotate', (t) => -deg(part(topT(t)).rotation) * 0.6, 0);
        put('itemTop', 'scalex', (t) => 1 + 0.45 * (part(topT(t)).sy - 1), 1);
        put('itemTop', 'scaley', (t) => 1 + 0.45 * (part(topT(t)).sx - 1), 1);
        continue;
      }
      if (!pr.bone) {
        // glued parts only change their alpha (the closed-eye layer)
        if (varies((t) => part(t).alpha, T, pr.p.motion === 'eyes' ? 0 : 1)) {
          anim.slots[pr.slot] = { alpha: keys((t) => part(t).alpha, T) };
        }
        continue;
      }
      // the part's translate is in screen px: into its parent's frame
      const pr0 = setupRot(pr.bone) * (Math.PI / 180);
      const local = (dx, dy) => [dx * Math.cos(pr0) + -dy * Math.sin(pr0), -dx * Math.sin(pr0) + -dy * Math.cos(pr0)];
      put(pr.bone, 'rotate', (t) => -deg(part(t).rotation), 0);
      put(pr.bone, 'translatex', (t) => local(part(t).dx, part(t).dy)[0], 0);
      put(pr.bone, 'translatey', (t) => local(part(t).dx, part(t).dy)[1], 0);
      put(pr.bone, 'scalex', (t) => part(t).sx, 1);
      put(pr.bone, 'scaley', (t) => part(t).sy, 1);
      put(pr.bone, 'sheary', (t) => deg(part(t).skew), 0);
      if (varies((t) => part(t).alpha, T, 1)) anim.slots[pr.slot] = { alpha: keys((t) => part(t).alpha, T) };
      // the chain trails the root a beat late and a little further (follow-through), physics on top
      const bendK = pr.p.motion === 'prop' ? 0.35 : 1;
      pr.chain.forEach((link, k) => put(link, 'rotate', (t) => -deg(part(Math.max(0, t - 0.05 * (k + 1))).rotation + part(Math.max(0, t - 0.05 * (k + 1))).skew * 0.8) * (0.5 + 0.3 * k) * bendK, 0));
    }
    // the card's own act (spray_acts.mjs): added to the baked gesture, or replacing it
    for (const a of ACTS?.(clip, id) ?? []) {
      if (!D.bones(j).some((b) => b.name === a.bone)) throw new Error(`${id} ${clip}: no bone ${a.bone}`);
      const k = `${a.bone}|${a.ch}`;
      const rest = /^scale/.test(a.ch) ? 1 : 0;
      const base = chans.get(k);
      const f = a.mode === 'set' || !base ? (a.mode === 'set' ? a.f : (t) => rest + a.f(t)) : ((bf) => (t) => bf(t) + a.f(t))(base.f);
      chans.set(k, { bone: a.bone, ch: a.ch, f, rest });
    }
    for (const { bone, ch, f, rest } of chans.values()) {
      if (varies(f, T, rest)) ((anim.bones[bone] ??= {})[ch] = keys(f, T));
    }
    if (!Object.keys(anim.slots).length) delete anim.slots;
    j.animations[clip] = anim;
    // physics fades out over the last 0.25 s so the clip lands on the still card
    for (const pr of props) for (const n of pr.phys ?? []) {
      const mx = pr.p.motion === 'prop' ? 0.35 : 1;
      C.setMixKey(j, clip, n, 0, mx);
      C.setMixKey(j, clip, n, Math.max(0, T - 0.25), mx);
      C.setMixKey(j, clip, n, T, 0);
    }
  }
  const problems = D.validate(j);
  if (problems.length) throw new Error(`${id}: ${problems.join('; ')}`);
  j.wildAlchemy = { prefix: '', symbol: id, built: '2026-11-23', clips: CLIPS };
  fs.writeFileSync(path.join(outDir, `${id}.json`), JSON.stringify(j));
  index[id] = { file: `${id}.json`, kind, clips: CLIPS, soft: props.filter((p) => p.chain?.length).map((p) => p.p.file) };
}
fs.writeFileSync(path.join(outDir, 'index.json'), JSON.stringify({ built: '2026-11-23', theme, symbols: index }, null, 1));
console.log(Object.entries(index).map(([id, v]) => `${id}${v.soft.length ? ` (soft: ${v.soft.join(', ')})` : ''}`).join('\n'));
