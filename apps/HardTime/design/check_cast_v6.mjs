// Fast build gate for the v6 cast (2026-11-12): what the game mounts is what
// design/cast_v6 built. Every layer CastFigureV6 lists is a drawing of the
// installed rig, in the same order, with a registered texture whose PNG size is
// the rig's crop; the rig is Spine 4.3, overlay-layered, maps every reaction
// the game sends, and its motion envelope was measured. The full motion gate
// (every clip, interruption and speed) is `pnpm check:cast-spine` — slow, run
// before packaging.
import fs from 'node:fs'; import path from 'node:path'; import assert from 'node:assert/strict'; import { fileURLToPath } from 'node:url';
const app = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const component = fs.readFileSync(path.join(app, 'src/components/CastFigureV6.svelte'), 'utf8');
const assets = fs.readFileSync(path.join(app, 'src/game/assets.ts'), 'utf8');
const png = (f) => { const b = fs.readFileSync(f); return [b.readUInt32BE(16), b.readUInt32BE(20)]; };
for (const who of ['prisoner', 'warden']) {
  const m = component.match(new RegExp(`${who}: \\[([^\\]]+)\\]`));
  assert(m, `${who}: layer list not found in CastFigureV6.svelte`);
  const layers = [...m[1].matchAll(/"([a-z_]+)"/g)].map((x) => x[1]);
  const dir = path.join(app, 'static/assets/castLayers/v6', who);
  const rig = JSON.parse(fs.readFileSync(path.join(dir, 'cast.spine.json'), 'utf8'));
  assert(rig.skeleton.spine.startsWith('4.3.'), `${who}: rig is not Spine 4.3`);
  assert.deepEqual(rig.cast.layers.map((l) => l.name), layers, `${who}: component layers differ from the rig's drawings`);
  assert.deepEqual(Object.values(rig.skins[0].attachments).flatMap((a) => Object.keys(a)).sort(), [...layers].sort(), `${who}: a slot holds a drawing the component does not load`);
  assert.equal(rig.cast.layering, 'overlay', `${who}: reactions must overlay the idle`);
  for (const kind of ['win', 'winBig', 'trigger', 'wild']) assert(rig.animations[rig.cast.reactions[kind]], `${who}: no clip for ${kind}`);
  assert(rig.animations[rig.cast.idle], `${who}: no idle clip`);
  assert(Array.isArray(rig.cast.envelope) && rig.cast.envelope[1] > rig.cast.envelope[0], `${who}: envelope not measured`);
  for (const l of rig.cast.layers) {
    const key = `htV6${who[0].toUpperCase()}${who.slice(1)}${l.name.split('_').map((w) => w[0].toUpperCase() + w.slice(1)).join('')}`;
    assert(assets.includes(`${key}: { type: 'sprite', src: new URL('../../assets/castLayers/v6/${who}/${l.name}.png'`), `${who}: ${key} not registered`);
    assert.deepEqual(png(path.join(dir, `${l.name}.png`)), l.crop.slice(2), `${who}/${l.name}: texture size differs from the rig crop`);
  }
}
const stale = ['castLayers/prisoner_crossed', 'castLayers/warden/', 'spines/htCast', '_spine_v2'];
for (const s of stale) assert(!assets.includes(s), `assets.ts still loads retired cast art: ${s}`);
console.log('check_cast_v6 ok');
