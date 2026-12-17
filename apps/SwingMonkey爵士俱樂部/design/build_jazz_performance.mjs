// Additive authoring pass: keep the original action clips and skin bindings.
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { setChannel } from '../../../../spine-generator/src/rig/anim.ts';
import { smoothPoseKeys } from './spinePoseKeys.mjs';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const smooth = p => { p = Math.max(0, Math.min(1, p)); return p * p * (3 - 2 * p); };
const write = (data, clip, bone, channel, poses) => {
	setChannel(data, clip, bone, channel, smoothPoseKeys(poses));
};
const conductor = {
	armR:        [[0, 0], [.07, -15], [.145, 20], [.30, 8], [.54, -18], [.725, 16], [.92, 6], [1.13, -10], [1.305, 11], [1.44, 0]],
	armR_fore:   [[0, 0], [.085, 9], [.175, -14], [.29, 3], [.57, 11], [.755, -13], [.91, 2], [1.16, 8], [1.33, -9], [1.44, 0]],
	armR_hand:   [[0, 0], [.115, -6], [.2, 12], [.36, -4], [.62, -9], [.785, 13], [.9, -4], [1.35, 6], [1.44, 0]],
	torso:       [[0, 0], [.145, 4.2], [.40, -2], [.61, -3.4], [.725, 3.6], [.97, -1.5], [1.305, 2.1], [1.44, 0]],
	head:        [[0, 0], [.19, -7], [.46, 3], [.64, 5.6], [.77, -5], [1.04, 2.2], [1.44, 0]],
	armL:        [[0, 0], [.22, -9], [.42, -4], [.65, 6], [.82, -6], [1.22, -3], [1.44, 0]],
	tail:        [[0, 0], [.27, 7], [.81, -7], [1.37, 3], [1.44, 0]],
};
const tapDancer = {
	torso:       [[0, 0], [.145, -5.4], [.43, 2.0], [.725, 5.2], [.98, -1.5], [1.305, -3.2], [1.44, 0]],
	head:        [[0, 0], [.18, 6], [.46, -3], [.76, -6], [1.02, 3], [1.44, 0]],
	armL:        [[0, 0], [.115, -16], [.31, -6], [.51, 3], [.725, 10], [.96, 0], [1.26, -9], [1.44, 0]],
	armL_fore:   [[0, 0], [.18, 8], [.4, -3], [.77, -6], [1.30, 5], [1.44, 0]],
	armR:        [[0, 0], [.145, 11], [.40, 2], [.57, -6], [.725, -17], [.96, -5], [1.31, 9], [1.44, 0]],
	armR_fore:   [[0, 0], [.22, -8], [.61, 4], [.77, 9], [1.0, -2], [1.44, 0]],
	coatL:       [[0, 0], [.245, 7], [.85, -6], [1.39, 2.5], [1.44, 0]],
	coatR:       [[0, 0], [.25, -6], [.86, 8], [1.39, -2], [1.44, 0]],
	tail:        [[0, 0], [.26, -7], [.83, 7], [1.38, -3.4], [1.44, 0]],
};
const tapWeight = [[0, 0], [.08, 8], [.23, 5], [.47, 0], [.65, -8], [.83, -5], [1.13, 0], [1.23, 5], [1.44, 0]];
const tapDip = [[0, 0], [.145, -5], [.31, 2], [.725, -5], [.88, 2], [1.305, -3], [1.44, 0]];

function writeTapSteps(data, clip, hits, end) {
	for (const [side, direction] of [['L', -1], ['R', 1]]) {
		const leg = 'leg' + side;
		for (const [bone, amount] of [[leg, 9], [leg + '_calf', -12], [leg + '_foot', 17]]) {
			const poses = hits.filter(([foot]) => foot === side).flatMap(([, hit, strength]) => {
				const peak = amount * direction * strength;
				return [[hit - .11, 0], [hit - .044, peak], [hit, 0],
					[hit + .058, peak * .38], [Math.min(end - .01, hit + .14), 0]];
			});
			write(data, clip, bone, 'rotate', [[0, 0], ...poses, [end, 0]]);
		}
	}
}

for (const cast of ['sushiMaster', 'sushiApprentice']) {
	const file = path.join(root, 'static/assets/spines', cast, 'monkey.json');
	const data = JSON.parse(fs.readFileSync(file, 'utf8'));
	// Older generator output carried a 4.1 label despite using 4.2 physics constraints.
	if (data.skeleton.spine === '4.1.20' && data.physics?.length) data.skeleton.spine = '4.2.74';
	const available = new Set(data.bones.map(b => b.name));
	const base = cast === 'sushiMaster';
	const rot = (duration, fn) => Array.from({ length: Math.round(duration * 60) + 1 }, (_, i) => {
		const time = Math.min(duration, i / 60);
		return { time: +time.toFixed(5), value: +fn(time).toFixed(4) };
	});
	const idle = structuredClone(data.animations.idle);
	const duration = base ? 4.8 : 6;
	// Counter-motion above the hips: feet and the existing breathing stay intact.
	for (const [name, amplitude, phase] of [['armR', 5.2, 0], ['armR_fore', 3.4, -0.5], ['armR_hand', 4.5, -0.9], ['armL_hand', 3.2, 0.7]]) {
		if (!available.has(name)) continue;
		idle.bones[name] ??= {};
		idle.bones[name].rotate = rot(duration, t => amplitude * (Math.sin(t / duration * Math.PI * 4 + phase) - Math.sin(phase)));
	}
	data.animations.jazzIdle = idle;
	data.animations.jazzGroove = { bones: {}, slots: structuredClone(data.animations.nod.slots ?? {}) };
	for (const [bone, keys] of Object.entries(base ? conductor : tapDancer)) {
		write(data, 'jazzGroove', bone, 'rotate', keys);
	}
	if (!base) {
		write(data, 'jazzGroove', 'hip', 'x', tapWeight);
		write(data, 'jazzGroove', 'hip', 'y', tapDip);
		// Shift the weight over the supporting shoe while its planted pivot holds.
		for (const leg of ['legL', 'legR']) {
			write(data, 'jazzGroove', leg, 'x', tapWeight.map(([time, x]) => [time, -x]));
			write(data, 'jazzGroove', leg, 'y', tapDip.map(([time, y]) => [time, -y]));
		}
		writeTapSteps(data, 'jazzGroove', [['L', .145, 1], ['R', .725, 1], ['L', 1.305, .72]], 1.44);
	}
	const act = (duration, motions, face = 'nod') => {
		const clip = { bones: {}, slots: structuredClone(data.animations[face].slots ?? {}) };
		for (const [name, amplitude, delay] of motions) {
			if (!available.has(name)) continue;
			clip.bones[name] = { rotate: rot(duration, t => {
				const p = Math.max(0, Math.min(1, (t - delay) / (duration - delay)));
				const envelope = smooth(p / 0.22) * smooth((1 - p) / 0.28);
				return amplitude * envelope * (0.78 + 0.22 * Math.sin(p * Math.PI * 3));
			}) };
		}
		return clip;
	};
	// Listen is a short reaction to an actual tease, not a prediction of a result.
	data.animations.jazzListen = act(1.12, [['head', 5, 0], ['torso', -1.3, 0], ['armR', -5, 0.05], ['armR_fore', 3, 0.09]], 'alert');
	// Super Win: broad conductor's cutoff in the main game, open-armed finish in free spins.
	data.animations.jazzFinale = act(1.8, base
		? [['torso', -4.6, 0], ['head', 6, 0.06], ['armR_fore', -13, 0.06], ['armR_hand', 8, 0.11], ['armL', -15, 0.04], ['tail', -7, 0.08]]
		: [['torso', 5.4, 0], ['head', -6, 0.08], ['armR', 21, 0.04], ['armL_fore', 10, 0.09], ['armR_fore', 7, 0.09], ['coatL', 7, 0.11], ['coatR', -7, 0.14], ['tail', 7, 0.13]]);
	write(data, 'jazzFinale', base ? 'armR' : 'armL', 'rotate', base
		? [[0, 0], [.19, -19], [.43, 25], [.65, 17], [.93, -15], [1.17, 19], [1.35, 18], [1.8, 0]]
		: [[0, 0], [.24, 6], [.48, -22], [.75, -17], [1.02, -27], [1.45, -19], [1.8, 0]]);
	if (!base) writeTapSteps(data, 'jazzFinale', [['L', .42, 1], ['R', .81, 1], ['L', 1.15, .74]], 1.8);
	fs.writeFileSync(file, JSON.stringify(data) + '\n');
	console.log(`${cast}: jazzIdle ${duration}s / jazzGroove 1.44s / jazzListen 1.12s / jazzFinale 1.8s`);
}
