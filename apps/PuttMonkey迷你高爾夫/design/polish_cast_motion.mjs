// Rebuild the anticipation loop from the existing authored idle, preserving
// arm IK, attachment cels and breathing. No image generation or new textures.
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const duration = 4.8;
const envelope = t => Math.sin(Math.PI * Math.max(0, Math.min(1, t / duration))) ** 2;
const round = n => Math.round(n * 100000) / 100000;
// Shape-preserving Hermite interpolation: continuous velocity without adding
// overshoot to a joint whose mesh already has a measured deformation limit.
function soften(keys, fields, scale = 1, fallback = 0) {
	const xs = keys.map(k => (k.time ?? 0) * scale);
	const samples = new Set([...xs, ...Array.from({ length: Math.ceil(xs.at(-1) * 60) + 1 }, (_, i) => Math.min(xs.at(-1), i / 60))]);
	const times = [...samples].sort((a, b) => a - b);
	const channels = fields.map(field => {
		const ys = keys.map(k => k[field] ?? fallback);
		const slopes = xs.slice(1).map((x, i) => (ys[i + 1] - ys[i]) / (x - xs[i]));
		const tangents = ys.map((_, i) => {
			if (!i || i === ys.length - 1) return 0;
			const a = slopes[i - 1], b = slopes[i];
			return a * b <= 0 ? 0 : 2 * a * b / (a + b);
		});
		return { field, ys, tangents };
	});
	return times.map(time => {
		let i = Math.max(0, xs.findIndex(x => x >= time) - 1);
		if (time >= xs.at(-1)) i = xs.length - 2;
		const h = xs[i + 1] - xs[i], u = (time - xs[i]) / h;
		return Object.fromEntries([['time', round(time)], ...channels.map(({ field, ys, tangents }) => [field, round((2*u**3-3*u**2+1)*ys[i]+(u**3-2*u**2+u)*h*tangents[i]+(-2*u**3+3*u**2)*ys[i+1]+(u**3-u**2)*h*tangents[i+1])])]);
	});
}
for (const directory of ['sushiMaster', 'sushiApprentice']) {
	const file = path.join(root, 'static/assets/spines', directory, 'monkey.json');
	const raw = JSON.parse(fs.readFileSync(file, 'utf8'));
	if (directory === 'sushiMaster') raw.animations.cheer = JSON.parse(fs.readFileSync(path.join(root, 'design/source/putt/animation/mg-putt.polished.json'), 'utf8'));
	if (directory === 'sushiApprentice') {
		const costume = JSON.parse(fs.readFileSync(path.join(root, 'design/source/putt/animation/fg-costume.source.json'), 'utf8'));
		for (const [name, bones] of Object.entries(costume)) {
			if (!raw.animations[name]) continue;
			for (const [bone, timelines] of Object.entries(bones)) {
				for (const key of timelines.rotate ?? []) key.value = round((key.value ?? 0) * 0.62);
				raw.animations[name].bones[bone] = timelines;
			}
		}
		// Source kept separately so repeated builds cannot progressively slow it.
		const cheer = JSON.parse(fs.readFileSync(path.join(root, 'design/source/putt/animation/fg-cheer.source.json'), 'utf8'));
		for (const name of ['clubs', 'towel', 'tail']) for (const key of cheer.bones[name]?.rotate ?? []) key.value = round((key.value ?? 0) * 0.62);
		for (const timelines of Object.values(cheer.bones)) for (const [name, keys] of Object.entries(timelines)) {
			if (keys.length < 2) continue;
			const fields = name === 'rotate' ? ['value'] : ['x', 'y'];
			timelines[name] = soften(keys, fields, 1.24, name === 'scale' ? 1 : 0);
		}
		// The old hop starts a sine at full velocity and stops it at full
		// velocity. Use a continuous arc with zero take-off/landing velocity,
		// rather than letting interpolation accelerate between those samples.
		cheer.bones.root.translate = Array.from({ length: 128 }, (_, i) => {
			const time = Math.min(2.108, i / 60);
			const u = Math.max(0, Math.min(1, (time - 0.34) / 0.89));
			return { time: round(time), x: 0, y: round(30 * Math.sin(Math.PI * u) ** 2) };
		});
		for (const timelines of Object.values(cheer.slots ?? {})) for (const keys of Object.values(timelines)) for (const key of keys) key.time = round((key.time ?? 0) * 1.24);
		raw.animations.cheer = cheer;
		// Costume belongs to track 0. A permanent track 1 previously overwrote
		// its authored follow-through during every action.
		for (const [bone, amplitude, phase] of [['clubs', 1.2, 0.1], ['towel', 1.6, 0.22], ['tail', -2, 0.3]]) {
			raw.animations.idle.bones[bone] = { rotate: Array.from({ length: 289 }, (_, i) => {
				const time = i / 60;
				return { time: round(time), value: round(amplitude * Math.sin(2 * Math.PI * (time / duration - phase))) };
			}) };
		}
	}
	// 2026-11-22: the anticipation loop is wp/tools/build_cast_mesh.py's own now
	// (a lean toward the held reel, faster breath, the costume swaying, and
	// the hands from design/swing/); it is no longer rebuilt from the idle here.
	fs.writeFileSync(file, JSON.stringify(raw));
	console.log(`${directory}: cheer and costume polish applied`);
}
