// Brief 1123B: carTimeline.ts carries a copy of the exporter's car_timeline.json (static/ is not
// importable). Fails if the copy and the file disagree, or the sheets do not have the drawings the
// sequence asks for.   node design/check_car_timeline.mjs
import { readFileSync } from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const app = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const dir = path.join(app, 'static/assets/sprites/hairpinHeat/car');
const json = JSON.parse(readFileSync(path.join(dir, 'car_timeline.json'), 'utf8'));
const src = readFileSync(path.join(app, 'src/game/carTimeline.ts'), 'utf8');
const block = src.match(/export const CAR_SHEET_TIMELINE = (\{[\s\S]*?\}) as const;/);
if (!block) throw new Error('CAR_SHEET_TIMELINE not found in carTimeline.ts');
const copy = Function(`return (${block[1]})`)();
const bad = [];
for (const [k, v] of Object.entries(copy)) if (JSON.stringify(v) !== JSON.stringify(json[k])) bad.push(`${k}: ts ${JSON.stringify(v)} json ${JSON.stringify(json[k])}`);
const launch = Object.keys(JSON.parse(readFileSync(path.join(dir, 'car_launch.json'), 'utf8')).frames);
const drive = Object.keys(JSON.parse(readFileSync(path.join(dir, 'car_drive.json'), 'utf8')).frames);
if (Math.max(...copy.launchSequence) >= launch.length) bad.push(`sequence asks for drawing ${Math.max(...copy.launchSequence)}, sheet has ${launch.length}`);
if (copy.launchSequence.length !== copy.launchHolds60fps.length) bad.push('sequence and holds differ in length');
if (bad.length) { console.error('check_car_timeline FAIL\n  ' + bad.join('\n  ')); process.exit(1); }
console.log(`check_car_timeline OK — ${launch.length} launch + ${drive.length} drive drawings, ${copy.launchSequence.length} steps, ${copy.launchHolds60fps.reduce((a, b) => a + b, 0)} frames`);
