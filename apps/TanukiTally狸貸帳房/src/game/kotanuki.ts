/**
 * Kotanuki, the BONUS walker, and the key, drawn frame by frame (2026-12-05, design/art-source-20261205;
 * cut by design/symbols_20261205/process_kotanuki.py into static/assets/sprites/kotanuki/ + kotanukiFrames.json).
 *
 *  - walk (16): one cycle per column moved, over the move's own time; drawn walking right, mirrored walking left;
 *  - land (6): once, as she arrives on the walkway;
 *  - collect (8): over the collect beat (refTiming collectorCollect), opening the ledger, the abacus, closing it;
 *  - rest: between the acts, facing the way she last walked.
 * Every act begins and ends on the standing drawing (collect 1 and 8 and land 6 are that drawing).
 *
 * The key (15) turns half round, stands up, flicks its cord and settles, on its rest drawing at both ends.
 */
import { Rectangle, Texture } from 'pixi.js';
import data from './kotanukiFrames.json';

export type KotanukiAct = 'walk' | 'land' | 'collect' | 'key';
export const KOTANUKI = data;
export const KOTANUKI_ASSET: Record<KotanukiAct, string> = {
	walk: 'kotanukiWalk',
	land: 'kotanukiLand',
	collect: 'kotanukiCollect',
	key: 'kotanukiKey',
};

/** hold weights per drawing (a landing drops fast and stays on the squash; the collect lingers on the abacus) */
const WEIGHTS: Record<'land' | 'collect' | 'key', number[]> = {
	land: [0.7, 0.8, 1.4, 1.0, 0.9, 1.2],
	collect: [0.6, 1.0, 1.1, 1.4, 1.6, 1.3, 1.1, 0.9],
	key: [1.2, 0.8, 0.7, 0.7, 0.8, 1.0, 1.4, 1.2, 0.9, 0.8, 0.8, 0.9, 1.0, 1.1, 1.2],
};
export const LAND_MS = 520;
export const KEY_MS = 900;

/** the drawing `t` ms into an act lasting `total` ms, or -1 once it is over */
export const drawingAt = (act: 'land' | 'collect' | 'key', t: number, total: number): number => {
	if (t < 0) return 0;
	const w = WEIGHTS[act];
	const sum = w.reduce((a, b) => a + b, 0);
	let left = (t / total) * sum;
	for (let i = 0; i < w.length; i++) {
		if (left < w[i]) return i;
		left -= w[i];
	}
	return -1;
};

const cache = new Map<string, Texture[]>();
/** the act's drawings as textures over its atlas (made once per atlas source) */
export const actTextures = (act: KotanukiAct, atlas: Texture | undefined): Texture[] => {
	if (!atlas) return [];
	const id = `${act}:${atlas.source.uid}`;
	const hit = cache.get(id);
	if (hit) return hit;
	const d = KOTANUKI[act];
	const list = Array.from({ length: d.n }, (_, i) => new Texture({
		source: atlas.source,
		frame: new Rectangle((i % d.cols) * d.cell, Math.floor(i / d.cols) * d.cell, d.cell, d.cell),
	}));
	cache.set(id, list);
	return list;
};
