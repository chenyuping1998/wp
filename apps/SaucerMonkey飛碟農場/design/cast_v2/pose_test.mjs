// extreme poses straight on the bones, to see what the joints stand:  node pose_test.mjs mg|fg out.png
import fs from 'fs';
import path from 'path';
import { core, parse, dirOf, draws, readPng, sheet } from './stage42.mjs';
const [cast, out, only, ...v] = process.argv.slice(2);
const D = dirOf(cast), json = JSON.parse(fs.readFileSync(path.join(D, 'rig.json'))), page = readPng(path.join(D, 'monkey.png'));
const data = parse(json, fs.readFileSync(path.join(D, 'monkey.atlas'), 'utf8'));
const T = [
	{},
	{ upperR: 95, foreR: 40, upperL: -80, foreL: -60 },
	{ upperR: 60, foreR: 100, upperL: -30, foreL: -110, handL: -20 },
	{ upperR: 20, foreR: -100, handR: -30, upperL: -100, foreL: 30, head: 12 },
	{ belly: 10, chest: 10, head: -14, 'hip.x': 34, 'hip.y': -22, 'face.x': 10 },
	{ belly: -10, chest: -10, head: 14, 'hip.x': -34, 'hip.y': -22, 'face.x': -10, 'face.y': 5 },
	{ 'hip.y': -70, hip: 6, chest: -12, upperR: 30, foreR: 60, 'pot.y': 24, pot: 10 },
	{ 'footL.x': -50, 'footL.y': 60, footL: 20, 'hip.x': 26, 'hip.y': -8, upperR: 120, foreR: 10, upperL: -120, foreL: -10 },
].filter((_, i) => !only || only === 'all' || only.split(',').includes(String(i)));
const frames = T.map((p) => {
	const sk = new core.Skeleton(data);
	sk.setToSetupPose();
	for (const [k, d] of Object.entries(p)) { const [n, c = 'rotation'] = k.split('.'); const b = sk.findBone(n); if (b) b[c] += d; }
	sk.updateWorldTransform(core.Physics.none);
	return { draws: draws(sk) };
});
const o = v.length ? { view: v[0].split(',').map(Number), scale: Number(v[1]), cols: Number(v[2] ?? 4) } : { cols: 4, scale: 0.6 };
console.log(sheet(out, frames, page, o));
