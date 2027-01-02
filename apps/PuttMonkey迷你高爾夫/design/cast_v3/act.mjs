// Bake the clips into the rig.   node act.mjs <rig folder> <who> [names...]  -> <rig folder>/monkey.json
import fs from 'fs';
import path from 'path';
import { Stage } from './flow.mjs';

const [dir, who, ...names] = process.argv.slice(2);
const rig = JSON.parse(fs.readFileSync(path.join(dir, 'rig.json'), 'utf8'));
const stage = new Stage(rig, fs.readFileSync(path.join(dir, 'monkey.atlas'), 'utf8'), (await import(`./who_${who}.mjs`)).default);
const clips = (await import(`./acts_${who}.mjs`)).default;
const anims = {};
for (const [n, spec] of Object.entries(clips)) {
	if (names.length && !names.includes(n)) continue;
	const { anim, notes } = stage.clip(n, spec);
	anims[n] = anim;
	const bad = Object.entries(notes).filter(([k, v]) => v > ({ lift: 4, slide: 9, over: 4, overR: 4, wristL: 74, wristR: 70, elbowL: 100, elbowR: 100 }[k] ?? 1e9));
	console.log(`${n.padEnd(13)} ${spec.duration}s ${(JSON.stringify(anim).length / 1024).toFixed(0)} KB ${bad.map(([k, v]) => `${k} ${v.toFixed(0)}`).join('  ')}`);
}
rig.animations = anims;
fs.writeFileSync(path.join(dir, 'monkey.json'), JSON.stringify(rig));
