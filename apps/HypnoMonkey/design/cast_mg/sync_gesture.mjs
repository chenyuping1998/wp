// The stand34 kit authors the swap timing. Preserve every shipped bone curve,
// event, attachment transform and unrelated animation; regenerate only the
// far-hand cue from the same hypno-gaze preset and the checked-in parameters.
import fs from 'node:fs';
import path from 'node:path';
import { createHash } from 'node:crypto';
import { fileURLToPath } from 'node:url';
import { compileRecipe } from '/Users/stone/tools/spine-generator-ss/src/recipe.ts';
import { ROLES34 } from '/Users/stone/tools/spine-generator-ss/src/stand34.ts';
import { estimateSize } from '/Users/stone/tools/spine-generator-ss/src/roles.ts';
const dir = path.dirname(fileURLToPath(import.meta.url));
const source = path.join(dir, 'cast_mg_spine/cast_mg.json');
const json = JSON.parse(fs.readFileSync(source));
const params = JSON.parse(fs.readFileSync(path.join(dir, 'motion.params.json'))).gaze;
const before = structuredClone(json);
const roles = { ...ROLES34 };
for (const [slot, attachments] of Object.entries(json.skins[0].attachments)) roles['swap:' + slot] = Object.keys(attachments);
const recipe = { fps: 30, facing: 1, size: estimateSize(json), roles, maxSegment: .1,
 animations: [{ name: 'gaze', preset: 'hypno-gaze', params }] };
const generated = compileRecipe(json, recipe).json;
json.animations.gaze.slots.hand_l = generated.animations.gaze.slots.hand_l;
const stripCue = (x) => { const copy = structuredClone(x); delete copy.animations.gaze.slots.hand_l; return JSON.stringify(copy); };
if (stripCue(before) !== stripCue(json)) throw Error('Gesture sync changed a bone curve or unrelated source');
fs.writeFileSync(path.join(dir, 'gesture.recipe.json'), JSON.stringify(recipe, null, 2) + '\n');
const output = JSON.stringify(json, null, 2) + '\n';
fs.writeFileSync(source, output);
const runtime = path.resolve(dir, '../../src/game/hypnoCastData.json');
fs.writeFileSync(runtime, output);
const hash = createHash('sha256').update(output).digest('hex');
const manifestPath = path.join(dir, 'runtime-manifest.json');
const manifest = JSON.parse(fs.readFileSync(manifestPath));
manifest.spineSha256 = hash; manifest.runtimeSpineSha256 = hash;
fs.writeFileSync(manifestPath, JSON.stringify(manifest, null, 2) + '\n');
console.log('Official stand34 hand cue:', JSON.stringify(json.animations.gaze.slots.hand_l));
console.log('All bone curves, throw 620ms, art, atlas and unrelated clips unchanged.');
