import { readFileSync, writeFileSync } from 'node:fs';
import { CURVES, channel, setChannel } from '../../../../spine-generator/src/rig/anim.ts';
import { to42, to43 } from '../../../../spine-generator/src/rig/compat42.ts';

const file = new URL('../static/assets/spines/fangCount/fangCount.json', import.meta.url);
const { json, source } = to43(JSON.parse(readFileSync(file, 'utf8')));

function pose(clip, bone, channel, points) {
	setChannel(json, clip, bone, channel, points.map(([time, value], i) => ({
		time, value, curve: i < points.length - 1 ? CURVES.ease : undefined,
	})));
}

function arms(clip, rotations) {
	for (const [bone, points] of Object.entries(rotations)) {
		// Match velocity on both sides of an in-between. Only a hold or
		// direction change comes to a stop.
		const slopes = points.slice(1).map(([t, v], i) => (v - points[i][1]) / (t - points[i][0]));
		const velocity = points.map((_, i) => {
			const a = slopes[i - 1] ?? 0, b = slopes[i] ?? 0;
			return a * b > 0 ? 2 * a * b / (a + b) : 0;
		});
		setChannel(json, clip, bone, 'rotate', points.map(([time, value], i) => ({
			time, value, curve: slopes[i]
				? [1/3, velocity[i] / slopes[i] / 3, 2/3, 1 - velocity[i+1] / slopes[i] / 3]
				: undefined,
		})));
	}
}

// Use the original airborne curve so rerunning the pass gives the same apex.
// Leave the crouch and the foot contact poses on their existing keys.
const baseline = new URL('./source/fang_delivery/character_v3/animations.json', import.meta.url);
const jump = JSON.parse(readFileSync(baseline, 'utf8')).cheer.bones.root.translatey;
const jumpPeak = Math.max(...jump.map((key) => key.value));
const airborne = new Map(jump.filter((key) => key.value > 0 && key.time > .28 && key.time < 1.04)
	.map((key) => [key.time, 73 * key.value / jumpPeak]));
setChannel(json, 'cheer', 'root', 'y', channel(json, 'cheer', 'root', 'y').map((key) => ({
	...key, value: airborne.get(key.time) ?? key.value,
})));

// The eyes turn first, the collar and chest follow, then the gaze returns.
pose('idle', 'neck', 'rotate', [[0, 0], [0.75, 0], [1.27, -3.6], [1.86, -3.2], [2.36, 1.8], [3.05, 0], [4.8, 0]]);
pose('idle', 'head', 'x', [[0, 0], [0.60, 0], [1.09, -4.4], [1.69, -4.1], [2.12, 2], [2.78, 0], [4.8, 0]]);
pose('idle', 'chest', 'scaleY', [[0, 1], [0.72, 1], [1.68, 1.015], [2.66, 0.994], [3.50, 1], [4.8, 1]]);

// Lift from the ribcage on takeoff, then absorb the landing before returning to idle.
pose('cheer', 'chest', 'rotate', [[0, 0], [0.18, -2.4], [0.33, 3.6], [0.57, 1.8], [0.95, -1.1], [1.11, -2.8], [1.34, 0.7], [1.65, 0]]);
pose('cheer', 'head', 'y', [[0, 0], [0.22, -2.5], [0.38, 3.3], [0.55, 4.7], [0.92, 0], [1.13, -3.4], [1.38, 0.8], [1.65, 0]]);
pose('cheer', 'neck', 'x', [[0, 0], [0.17, 1.9], [0.37, -2.4], [0.67, -1.4], [1.10, 2.3], [1.65, 0]]);

// Follow Volt's staggered arm lead, with the Count's elbows opening out
// and folding back before the hands reach above his head.
arms('cheer', {
	clavL: [[0, 0], [.23, 4], [.40, -5], [.57, -10], [.79, -8], [1.04, -5], [1.26, 1], [1.65, 0]],
	clavR: [[0, 0], [.24, -4], [.44, 5], [.62, 9], [.82, 8], [1.06, 5], [1.3, -1], [1.65, 0]],
	upperArmL: [[0, 0], [.23, 10], [.38, -24], [.53, -83], [.63, -95], [.78, -89], [.98, -81], [1.12, -53], [1.26, -14], [1.43, 2], [1.65, 0]],
	upperArmR: [[0, 0], [.24, -9], [.34, -22], [.43, 22], [.58, 78], [.68, 91], [.82, 85], [1, 78], [1.14, 52], [1.29, 9], [1.46, -6], [1.65, 0]],
	foreArmL: [[0, 0], [.24, -9], [.35, -105], [.48, -106], [.65, -68], [.83, -68], [1.02, -91], [1.15, -112], [1.27, -93], [1.43, -32], [1.59, 0]],
	foreArmR: [[0, 0], [.26, 9], [.35, 105], [.49, 109], [.69, 83], [.87, 85], [1.06, 100], [1.19, 111], [1.3, 102], [1.48, 29], [1.65, 0]],
});

// Keep the other regularly seen raised-hand poses compact at the full
// character size. Timings, facial cues and lower body stay driven by their clips.
arms('shock', {
	upperArmL: [[0, 0], [.12, -86], [.24, -80], [.39, -85], [.57, -79], [.75, -84], [.87, -71], [1.02, -9], [1.22, -21], [1.7, 0]],
	upperArmR: [[0, 0], [.13, 71], [.26, 84], [.40, 79], [.58, 83], [.78, 79], [.90, 77], [1.11, 15], [1.36, 19], [1.7, 0]],
	foreArmL: [[0, 0], [.055, -103], [.12, -102], [.24, -70], [.61, -65], [.86, -95], [1.00, -101], [1.18, -46], [1.42, 0], [1.7, 0]],
	foreArmR: [[0, 0], [.065, 103], [.15, 104], [.28, 71], [.65, 66], [.9, 91], [1.08, 105], [1.26, 49], [1.51, 0], [1.7, 0]],
});
arms('pointUp', {
	upperArmL: [[0, 0], [.12, -28], [.25, -91], [.36, -104], [.58, -101], [.84, -97], [1.06, -81], [1.28, -15], [1.6, 0]],
	foreArmL: [[0, 0], [.12, -95], [.22, -105], [.40, -49], [.78, -47], [1.06, -83], [1.19, -105], [1.30, -82], [1.48, -16], [1.60, 0]],
});
arms('fistPump', {
	upperArmR: [[0, 0], [.17, -22], [.29, 25], [.47, 94], [.58, 81], [.70, 101], [.81, 86], [.93, 99], [1.04, 86], [1.18, 98], [1.33, 46], [1.5, 0]],
	foreArmR: [[0, 0], [.18, 58], [.31, 106], [.45, 75], [.58, 70], [.70, 83], [.81, 65], [.93, 80], [1.05, 69], [1.18, 80], [1.31, 105], [1.43, 86], [1.51, 31], [1.65, 0]],
});
arms('waveBoth', {
	upperArmL: [[0, 0], [.10, -66], [.22, -105], [.44, -98], [.91, -99], [1.29, -97], [1.48, -58], [1.68, -5], [1.8, 0]],
	upperArmR: [[0, 0], [.11, -22], [.21, 48], [.36, 100], [.55, 96], [.95, 97], [1.26, 95], [1.48, 35], [1.66, 3], [1.8, 0]],
	foreArmL: [[0, 0], [.10, -92], [.19, -105], [.35, -65], [1.23, -69], [1.48, -100], [1.61, -73], [1.8, 0]],
	foreArmR: [[0, 0], [.13, 79], [.23, 106], [.42, 66], [1.24, 70], [1.46, 108], [1.59, 79], [1.8, 0]],
});
arms('wave', {
	upperArmR: [[0, 0], [.13, -13], [.24, 22], [.43, 72], [1.21, 70], [1.52, 34], [1.79, 0], [2.15, 0]],
	foreArmR: [[0, 0], [.19, 100], [.34, 112], [.48, 92], [1.24, 91], [1.49, 108], [1.66, 72], [1.87, 0], [2.15, 0]],
});
arms('stretch', {
	upperArmL: [[0, 0], [.45, -8], [.70, -51], [.97, -97], [1.28, -106], [1.65, -110], [1.9, -104], [2.14, -74], [2.37, -27], [2.67, -12], [3, 0]],
	upperArmR: [[0, 0], [.43, 12], [.66, 49], [.90, 94], [1.22, 103], [1.63, 108], [1.9, 103], [2.12, 74], [2.37, 25], [2.67, 12], [3, 0]],
	foreArmL: [[0, 0], [.44, 18], [.72, -6], [.97, -45], [1.35, -53], [1.70, -49], [2, -43], [2.28, -24], [2.62, 15], [3, 0]],
	foreArmR: [[0, 0], [.40, -18], [.70, 6], [.95, 44], [1.30, 52], [1.65, 49], [1.97, 44], [2.25, 24], [2.61, -15], [3, 0]],
});
arms('sideStretch', {
	upperArmR: [[0, 0], [.18, 33], [.37, 91], [.60, 107], [1.82, 108], [2.01, 97], [2.25, 49], [2.5, 3], [3, 0]],
	foreArmR: [[0, 0], [.21, 12], [.42, 43], [.65, 53], [1.8, 55], [2.04, 43], [2.28, 20], [2.53, 0], [3, 0]],
});
arms('yawn', {
	upperArmR: [[0, 0], [.53, 13], [.78, 56], [1.03, 97], [1.28, 107], [1.92, 108], [2.14, 88], [2.34, 46], [2.54, 2], [3.2, 0]],
	foreArmR: [[0, 0], [.49, -18], [.78, 11], [1.07, 46], [1.35, 56], [1.86, 55], [2.11, 46], [2.36, 25], [2.57, 0], [3.2, 0]],
});
arms('lassoSpin', {
	upperArmR: [[0, 0], [.13, 45], [.29, 92], [.48, 111], [.75, 103], [.98, 110], [1.23, 104], [1.45, 108], [1.69, 81], [1.86, 67], [2.10, 6], [2.4, 0]],
});

// The Count leans into his laugh and keeps the head beat slightly behind the chest.
pose('laugh', 'head', 'y', [[0, 0], [0.31, -2.2], [0.54, 3.1], [0.73, 0.7], [0.93, 2.8], [1.18, -1.9], [1.45, 2.0], [1.79, 0], [2.05, 0]]);
pose('laugh', 'neck', 'x', [[0, 0], [0.27, -2.2], [0.61, -3.2], [1.17, -1.5], [1.56, 1.3], [2.05, 0]]);

writeFileSync(file, JSON.stringify(to42(json, source)));
console.log('Count: compact raised-hand poses and performance keys saved as Spine 4.2.');
