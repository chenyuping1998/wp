// Cast v9 (2026-11-25): Blender form light on every drawing of the figure.
//
//   python wp/tools/blender-fx/rim_light.py cast <app> <work>      (adds <prefix>rim_* frames to cast_atlas)
//   node --experimental-strip-types design/qa_cast/refine_cast_v9.mjs [appDir]
//
// Reads cast-motion-v8.json (the rollback) and writes cast-motion-v9.json. Each slot S gets a twin
// `rim_S` drawn right above it, additive, on the same bone, whose attachments are copies of S's
// (`rim_<name>`: the same mesh, weights and deforms, so it bends with the part) textured with the
// light Blender's raking sun puts on that part's relief (frames <prefix>rim_<name>). The sun is on
// the board side, so the figure is lit from where the lamps of the scene are. The twin follows S:
// its attachment swaps (blink, hand shapes), and its fades (an S alpha key scales the twin's). At
// rest it sits at RIM_BASE; the big acts (wins, cheer, signature, the cast) swell it once over the
// clip and bring it back by the end, so every clip still ends on the rest look.
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const app = path.resolve(process.argv[2] ?? path.join(path.dirname(fileURLToPath(import.meta.url)), '..', '..'));
const D = await import(pathToFileURL('E:/stake/spine-generator/src/rig/doc.ts').href);

const RIM_RGB = 'ffd8a8';
const RIM_BASE = 0.4;
const SWELL = 0.35;
const ACTS = /^(win|cheer|signature|tease|trans_out|convert_yes|react_small)/;
const hex = (a) => Math.round(Math.max(0, Math.min(1, a)) * 255).toString(16).padStart(2, '0');
const r5 = (v) => Math.round(v * 1e5) / 1e5;
const clone = (o) => JSON.parse(JSON.stringify(o));

for (const who of ['alchemist', 'homunculus']) {
  const dir = path.join(app, 'static/assets/castSpine43', who);
  const src = path.join(dir, 'cast-motion-v8.json');
  const atlasPath = path.join(dir, 'cast_atlas.json');
  if (!fs.existsSync(src) || !fs.existsSync(atlasPath)) continue;
  const frames = JSON.parse(fs.readFileSync(atlasPath, 'utf8')).frames;
  const j = JSON.parse(fs.readFileSync(src, 'utf8'));
  const prefix = j.wildAlchemy.prefix;
  const skin = j.skins.find((s) => s.name === 'default') ?? j.skins[0];
  const slots = [];
  let twins = 0;
  for (const slot of j.slots) {
    slots.push(slot);
    const atts = skin.attachments[slot.name];
    if (!atts) continue;
    const names = Object.keys(atts).filter((n) => frames[`${prefix}rim_${n}`]);
    if (!names.length) continue;
    const twin = `rim_${slot.name}`;
    const copies = {};
    for (const n of names) {
      const a = clone(atts[n]);
      delete a.name;
      delete a.path;
      copies[`rim_${n}`] = a;
    }
    skin.attachments[twin] = copies;
    const base = slot.color ? parseInt(slot.color.slice(6, 8) || 'ff', 16) / 255 : 1;
    slots.push({
      name: twin,
      bone: slot.bone,
      blend: 'additive',
      color: RIM_RGB + hex(RIM_BASE * base),
      ...(slot.attachment && copies[`rim_${slot.attachment}`] ? { attachment: `rim_${slot.attachment}` } : {}),
    });
    twins++;
  }
  j.slots = slots;

  for (const suffix of ['', '_02']) {
    const loop = j.animations[`trans_loop${suffix}`];
    if (loop) j.animations[`trans_released${suffix}`] = clone(loop);
  }
  for (const [clip, anim] of Object.entries(j.animations)) {
    const st = anim.slots ?? {};
    // Keep the face continuous as the cast returns and reacts to the Wild conversion.
    // The keyed head and look bones carry the expression, while the face and rim use one drawing.
    if ((clip.startsWith('trans_released') || ['trans_back', 'convert_yes', 'convert_no', 'cheer'].includes(clip)) && st.head?.attachment) {
      const end = st.head.attachment.at(-1);
      st.head.attachment = end.time ? [{ name: 'head_idle' }, { ...end, name: 'head_idle' }] : [{ name: 'head_idle' }];
    } else if (clip.startsWith('trans_out') && st.head?.attachment) {
      const end = st.head.attachment.at(-1);
      st.head.attachment = [{ name: 'head_focus' }, { time: 0.16, name: 'head_idle' }, end];
    }
    const out = {};
    let T = 0;
    for (const tl of Object.values(anim.bones ?? {})) for (const ch of Object.values(tl)) for (const k of ch) T = Math.max(T, k.time ?? 0);
    for (const tl of Object.values(st)) for (const ch of Object.values(tl)) for (const k of ch) T = Math.max(T, k.time ?? 0);
    for (const slot of j.slots) {
      if (!slot.name.startsWith('rim_')) continue;
      const S = slot.name.slice(4);
      const own = st[S] ?? {};
      const t = {};
      if (own.attachment) t.attachment = own.attachment.map((k) => ({ ...k, name: k.name ? (skin.attachments[slot.name][`rim_${k.name}`] ? `rim_${k.name}` : null) : null }));
      const fade = own.alpha ?? (own.rgba ? own.rgba.map((k) => ({ ...k, value: parseInt(k.color.slice(6, 8), 16) / 255, color: undefined })) : null);
      if (fade) {
        t.alpha = fade.map((k) => {
          const { color, ...rest } = k;
          const v = (k.value ?? 1) * RIM_BASE;
          const curve = Array.isArray(k.curve) ? k.curve.map((c, i) => (i % 2 ? c * RIM_BASE : c)) : k.curve;
          return { ...rest, value: r5(v), ...(curve !== undefined ? { curve } : {}) };
        });
      } else if (ACTS.test(clip) && T > 0.3) {
        // one swell over the act: up by 35% of the clip, held, down to rest by its end
        const n = Math.max(6, Math.round(T * 15));
        t.alpha = Array.from({ length: n + 1 }, (_, i) => {
          const u = i / n;
          const s = u < 0.35 ? Math.sin((Math.PI / 2) * (u / 0.35)) : u < 0.7 ? 1 : Math.cos((Math.PI / 2) * ((u - 0.7) / 0.3));
          const v = r5(RIM_BASE + SWELL * Math.max(0, s));
          return i ? { time: r5(u * T), value: v } : { value: v };
        });
      }
      if (Object.keys(t).length) out[slot.name] = t;
    }
    if (Object.keys(out).length) anim.slots = { ...st, ...out };
    // deforms keyed on a part's mesh are copied to its twin
    for (const [skinName, bySlot] of Object.entries(anim.attachments ?? {})) {
      for (const [S, byAtt] of Object.entries({ ...bySlot })) {
        if (!skin.attachments[`rim_${S}`]) continue;
        const copy = {};
        for (const [A, tl] of Object.entries(byAtt)) if (skin.attachments[`rim_${S}`][`rim_${A}`]) copy[`rim_${A}`] = clone(tl);
        if (Object.keys(copy).length) bySlot[`rim_${S}`] = copy;
      }
    }
  }
  const problems = D.validate(j);
  if (problems.length) throw new Error(`${who}: ${problems.join('; ')}`);
  j.wildAlchemy = { ...j.wildAlchemy, v9: { built: '2026-11-25', rimTwins: twins, rimBase: RIM_BASE } };
  fs.writeFileSync(path.join(dir, 'cast-motion-v9.json'), JSON.stringify(j));
  console.log(who, 'rim twins', twins);
}
