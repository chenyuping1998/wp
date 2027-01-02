// Look at single poses given in channels.   node still.mjs <rig folder> <who> <out> '<json: [{label, eyes, mouth, ball, ...pose}]>'
import fs from 'fs';
import path from 'path';
import { draws, writeFrames, core } from './runtime.mjs';
import { Stage } from './flow.mjs';

const [dir, who, out, spec] = process.argv.slice(2);
const stage = new Stage(JSON.parse(fs.readFileSync(path.join(dir, 'rig.json'), 'utf8')), fs.readFileSync(path.join(dir, 'monkey.atlas'), 'utf8'), (await import(`./who_${who}.mjs`)).default);
const shots = JSON.parse(fs.existsSync(spec) ? fs.readFileSync(spec, 'utf8') : spec);
const frames = shots.map(({ label, eyes, mouth, ball, ...p }) => {
	const notes = {};
	const sk = stage.put(stage.pose(p, stage.home), notes);
	if (eyes) sk.setAttachment('eyes', `eyes_${eyes}`);
	if (mouth) sk.setAttachment('mouth', `mouth_${mouth}`);
	if (ball) { sk.setAttachment('ball', 'ball'); const b = sk.findBone('ball'); [b.x, b.y] = ball; }
	sk.updateWorldTransform(core.Physics.none);
	console.log(label, Object.entries(notes).map(([k, v]) => `${k} ${v.toFixed(1)}`).join('  '));
	return { label, draws: draws(sk) };
});
writeFrames(out, frames, path.join(dir, 'monkey.png'), stage.data);
