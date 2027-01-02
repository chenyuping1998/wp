// Pose the rig by hand, to look at its joints.
//   node pose.mjs <rig folder> <out> '<json: [{label, bones:{name:{r,x,y,sx,sy}}, eyes, mouth}]>'
import fs from 'fs';
import path from 'path';
import { core, parse, draws, writeFrames } from './runtime.mjs';

const [dir, out, spec] = process.argv.slice(2);
const data = parse(fs.readFileSync(path.join(dir, 'rig.json'), 'utf8'), fs.readFileSync(path.join(dir, 'monkey.atlas'), 'utf8'));
const shots = JSON.parse(fs.existsSync(spec) ? fs.readFileSync(spec, 'utf8') : spec);
const frames = shots.map((s) => {
	const sk = new core.Skeleton(data);
	sk.setToSetupPose();
	for (const [n, p] of Object.entries(s.bones ?? {})) {
		const b = sk.findBone(n);
		if (!b) throw new Error(`no bone ${n}`);
		b.rotation += p.r ?? 0; b.x += p.x ?? 0; b.y += p.y ?? 0; b.scaleX *= p.sx ?? 1; b.scaleY *= p.sy ?? 1;
	}
	for (const slot of ['eyes', 'mouth', 'ball']) if (s[slot]) sk.setAttachment(slot, s[slot] === true ? slot : `${slot}_${s[slot]}`);
	sk.updateWorldTransform(core.Physics.none);
	return { label: s.label, draws: draws(sk) };
});
writeFrames(out, frames, path.join(dir, 'monkey.png'), data);
