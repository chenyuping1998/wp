// Fast build gate for the two new inmates (2026-12-22), check_cast_v6's twin: what the game mounts is what
// design/cast_v7 built. The rig is Spine 4.3 and overlay-layered; every drawing any clip shows is a frame of the
// installed sheet at the rig's size; no drawing is swapped once a reaction is fading out; no reaction leaves a bone the
// idle moves unkeyed (the idle keeps running underneath: the boxer's guard hand flew 241 px off his chin until then);
// the placement numbers were measured. Every frame: design/cast_v7/tools/sim_game.mjs.
import fs from 'node:fs'; import path from 'node:path'; import assert from 'node:assert/strict'; import { fileURLToPath } from 'node:url';
const app = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const component = fs.readFileSync(path.join(app, 'src/components/CastFigureV6.svelte'), 'utf8');
for (const who of ['digger', 'bruiser']) {
  const dir = path.join(app, 'static/assets/castLayers/v7', who);
  const rig = JSON.parse(fs.readFileSync(path.join(dir, 'cast.spine.json'), 'utf8')), cast = rig.cast;
  const { frames } = JSON.parse(fs.readFileSync(path.join(dir, 'cast_atlas.json'), 'utf8'));
  const b = fs.readFileSync(path.join(dir, 'cast_atlas.png')), W = b.readUInt32BE(16), H = b.readUInt32BE(20);
  for (const f of ['cast.spine.json', 'cast_atlas.json', 'cast_atlas.png']) assert(component.includes(`castLayers/v7/${who}/${f}`), `${who}: CastFigureV6 does not load ${f}`);
  assert(rig.skeleton.spine.startsWith('4.3.'), `${who}: rig is not Spine 4.3`);
  assert.equal(cast.layering, 'overlay', `${who}: reactions must overlay the idle`);
  const art = Object.fromEntries(rig.skins[0] ? Object.values(rig.skins[0].attachments).flatMap((s) => Object.entries(s)) : []);
  const shown = new Set(rig.slots.map((s) => s.attachment).filter(Boolean));
  if (cast.blinkSwap) shown.add(cast.blinkSwap.closed);
  const played = new Set([cast.idle, ...Object.values(cast.reactions), ...(cast.variants ?? [])]);
  const idle = rig.animations[cast.idle];
  for (const name of played) {
    const clip = rig.animations[name]; assert(clip, `${who}: no clip ${name}`);
    let end = 0; JSON.stringify(clip, (k, v) => { if (k === 'time') end = Math.max(end, v); return v; });
    for (const [slot, tl] of Object.entries(clip.slots ?? {})) for (const k of tl.attachment ?? []) {
      if (k.name) shown.add(k.name);
      if (name !== cast.idle) assert((k.time ?? 0) <= end - cast.mix.out + 1e-6, `${who}/${name}: ${slot} changes drawing at ${k.time}, after the fade-out starts (${(end - cast.mix.out).toFixed(3)})`);
    }
    if (name !== cast.idle) for (const [bone, tls] of Object.entries(idle.bones)) for (const tl of Object.keys(tls)) assert(clip.bones?.[bone]?.[tl], `${who}/${name}: the idle's ${bone} ${tl} would leak into it`);
  }
  for (const n of shown) {
    const f = frames[n]; assert(f && art[n], `${who}: no picture for ${n}`);
    const r = f.frame ?? f; assert.deepEqual([r.w, r.h], [art[n].width, art[n].height], `${who}/${n}: picture size differs from the rig`);
    assert(r.x >= 0 && r.y >= 0 && r.x + r.w <= W && r.y + r.h <= H, `${who}/${n}: outside the sheet`);
  }
  assert(cast.envelope?.[1] > cast.envelope?.[0] && Number.isFinite(cast.top) && cast.top < cast.figureBox[1], `${who}: reach not measured`);
}
console.log('check_cast_v7 ok');
