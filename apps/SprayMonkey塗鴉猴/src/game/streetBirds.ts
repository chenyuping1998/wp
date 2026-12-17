import { PLATE_WIDTH } from './sceneFloor';
import type { SceneItem } from './sceneEvents';

const CELLS = 24;
const TAU = Math.PI * 2;
const smooth = (t: number) => {
	const u = Math.min(1, Math.max(0, t));
	return u * u * (3 - 2 * u);
};

const gaitGrid = Array.from({ length: (CELLS + 1) ** 2 }, (_, i) => [i % (CELLS + 1) / CELLS, Math.floor(i / (CELLS + 1)) / CELLS]);
export const pigeonBodyUvs = gaitGrid.flat();
export const pigeonBodyIndices = Array.from({ length: CELLS ** 2 }, (_, i) => {
	const a = Math.floor(i / CELLS) * (CELLS + 1) + i % CELLS;
	const b = a + CELLS + 1;
	return [a, a + 1, b, a + 1, b + 1, b];
}).flat();

// Each path wraps beyond the entire backdrop. The crop and its camera drift
// stay inside the plate, so the trailing wing can clear before the next pass.
const OUTSIDE = 155;
const PATH_LENGTH = PLATE_WIDTH + 2 * OUTSIDE;
const OUTSIDE_PAUSE = 1.1;
const STRIDE_LENGTH = 27;

const birds = [
	{ sign: 1, startX: 214, speed: 56, laneY: 10, offset: 0, shoulder: [0.57, 0.49], feet: [0.46, 0.62] },
	{ sign: -1, startX: 1710, speed: 51, laneY: 9, offset: 2.64, shoulder: [0.46, 0.51], feet: [0.39, 0.55] },
	{ sign: 1, startX: 1825, speed: 60, laneY: -10, offset: 5.37, shoulder: [0.58, 0.51], feet: [0.49, 0.63] },
] as const;

type Bird = {
	body: SceneItem; head: SceneItem; near: SceneItem; far: SceneItem;
	bodyMesh: Float32Array; settings: (typeof birds)[number]; order: number;
};

const point = (quad: Float32Array, u: number, v: number, axis: number) =>
	(quad[axis] * (1 - u) + quad[axis + 2] * u) * (1 - v) +
	(quad[axis + 4] * (1 - u) + quad[axis + 6] * u) * v;

const moveWing = (vertices: Float32Array, x: number, y: number, rotation: number, spread: number) => {
	const sin = Math.sin(rotation), cos = Math.cos(rotation);
	for (let k = 0; k < vertices.length; k += 2) {
		const dx = (vertices[k] - x) * (1 + 0.15 * spread);
		const dy = (vertices[k + 1] - y) * (1 + 0.28 * spread);
		vertices[k] = x + dx * cos - dy * sin;
		vertices[k + 1] = y + dx * sin + dy * cos;
	}
};

export function createStreetBirds(items: Map<string, SceneItem>, bodyMeshes: Map<string, Float32Array>) {
	const flock = birds.flatMap((settings, i): Bird[] => {
		const id = 'pigeon_' + (i + 1);
		const body = items.get(id + '_body'), head = items.get(id + '_head');
		const near = items.get(id + '_wing_near'), far = items.get(id + '_wing_far');
		const bodyMesh = bodyMeshes.get(id + '_body');
		if (!body || !head || !near || !far || !bodyMesh) return [];
		return [{ body, head, near, far, bodyMesh, settings, order: i }];
	});

	let cueAt = -Infinity;
	const update = (t: number) => {
		for (const { body, head, near, far, bodyMesh, settings: s, order } of flock) {
			const cycle = (t + s.offset) % 9;
			const start = s.sign > 0 ? -OUTSIDE : PLATE_WIDTH + OUTSIDE;
			const startDistance = Math.abs(s.startX - start);
			const distance = Math.min(PATH_LENGTH, (startDistance + t * s.speed) % (PATH_LENGTH + s.speed * OUTSIDE_PAUSE));
			const x = start + s.sign * distance;
			const step = distance / STRIDE_LENGTH * TAU;
			const naturalFlap = (cycle - 3.43) / 0.96;
			const responseFlap = (t - cueAt - order * 0.13) / 0.96;
			const flap = naturalFlap > 0 && naturalFlap < 1 ? naturalFlap : Math.min(1, Math.max(0, responseFlap));
			const flapWeight = flap > 0 && flap < 1 ? Math.sin(Math.PI * flap) ** 0.7 : 0;
			const flapAngle = 0.66 + 0.65 * Math.sin(flap * 3 * TAU - 0.9);
			const peck = (cycle - 8.34) / 0.52;
			const nibble = peck > 0 && peck < 1 ? Math.sin(peck * Math.PI) ** 2 : 0;
			// As the wings lift, tuck the feet and let the flap lift the body briefly.
			const walkWeight = 1 - 0.7 * flapWeight;
			const bob = -walkWeight * (2.5 + 2.7 * Math.cos(step * 2));
			const hop = -flapWeight * (6 + 3 * Math.sin(flap * 3 * TAU) ** 2);
			const quad = body.vertices;
			const shift = x - point(quad, 0.52, 0.57, 0);
			const layerY = s.laneY + hop;
			const wingX = point(quad, s.shoulder[0], s.shoulder[1], 0);
			const wingY = point(quad, s.shoulder[0], s.shoulder[1], 1);
			moveWing(far.vertices, wingX, wingY, s.sign * flapWeight * (0.53 + 0.48 * Math.sin(flap * 3 * TAU + 0.5)), flapWeight);
			moveWing(near.vertices, wingX, wingY, s.sign * flapWeight * flapAngle, flapWeight);
			const headDip = walkWeight * (1.2 + 2.25 * Math.sin(step + 0.65));
			const neckX = point(quad, s.sign > 0 ? 0.69 : 0.34, 0.48, 0);
			const neckY = point(quad, 0.5, 0.48, 1);
			moveWing(head.vertices, neckX, neckY, s.sign * nibble * 0.24, 0);

			for (const item of [near, far, head]) {
				const layer = item.vertices;
				for (let k = 0; k < layer.length; k += 2) {
					layer[k] = layer[k] + shift;
					layer[k + 1] += layerY + bob;
					if (item === head) {
						layer[k] += s.sign * (3.8 * walkWeight * Math.sin(step + 0.6) + 3 * nibble);
						layer[k + 1] += headDip + 4 * nibble;
					}
				}
			}
			for (let i = 0; i < gaitGrid.length; i++) {
				const [u, v] = gaitGrid[i];
				const ankle = smooth((v - 0.77) / 0.19);
				const left = ankle * (1 - smooth(Math.abs(u - s.feet[0]) / 0.145));
				const right = ankle * (1 - smooth(Math.abs(u - s.feet[1]) / 0.145));
				const lift = 5.2 * (left * Math.max(0, Math.sin(step)) + right * Math.max(0, -Math.sin(step)));
				const footX = s.sign * 5.9 * Math.cos(step) * (left - right);
				bodyMesh[2 * i] = point(quad, u, v, 0) + footX * walkWeight + shift;
				bodyMesh[2 * i + 1] = point(quad, u, v, 1) + layerY + bob * (1 - left - right) - lift * walkWeight;
			}
		}
	};
	return {
		update,
		respond: (t: number) => { if (t - cueAt > 1.22) cueAt = t; },
	};
}
