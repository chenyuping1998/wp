// 2026-11-27 (user: more motion): the cards land. SymbolSprite's per-symbol landing table zeroes every
// transform for framed art, and every symbol in these games is a framed card — so a stopping reel's
// cards simply appeared at rest. Now each landed reel's cards play their game's own landing, whole
// card, read by ReelSymbol (weighted by its tier, Scatter/WILD hardest):
//   spray    rubber: squash on the floor and spring back, rippling UP the column from the bottom card
//   gallery  hung frames: each card tips on its hook and settles, alternating sides, top to bottom
//   fjord    a plank dropped: the whole column thuds down a few px together and settles, no squash
// The clock runs only while a landing is live.
import symbolManifest from './artBriefSymbols.json';
import { BOARD_DIMENSIONS, SYMBOL_SIZE } from './constants';
import { isTurbo } from './timeScale';
import type { WavePose } from './boardWave.svelte';

const THEME = (symbolManifest as { theme?: string }).theme ?? 'spray';
const S = SYMBOL_SIZE;
const ROWS = BOARD_DIMENSIONS.y;
const REST: WavePose = { x: 0, y: 0, r: 0, sx: 1, sy: 1 };
/** ms of one card's landing, and the stagger across the column */
const LAND_S = THEME === 'gallery' ? 0.7 : THEME === 'fjord' ? 0.38 : 0.5;
const STAGGER_S = THEME === 'gallery' ? 0.025 : THEME === 'fjord' ? 0 : 0.03;
// long enough for the heaviest big-card landing too (blockLandPose, 6x6 0.66 s)
const TOTAL_MS = Math.max(THEME === 'gallery' ? 1300 : 720, (LAND_S + STAGGER_S * ROWS) * 1000);

export const reelLand = $state({ now: 0, latest: -Infinity, at: [] as number[] });

let raf = 0;
const tick = (t: number) => {
	reelLand.now = t;
	raf = reelLand.at.some((a) => t - a < TOTAL_MS) ? requestAnimationFrame(tick) : 0;
};

export const landReel = (reel: number) => {
	const t = performance.now();
	const at = reelLand.at.slice();
	at[reel] = t;
	reelLand.at = at;
	reelLand.now = t;
	reelLand.latest = t;
	if (!raf) raf = requestAnimationFrame(tick);
};

// 12-25 (user: stronger symbol motion): a card does not only drop onto its hook, what is painted on it lands too —
// each symbol its own small act (clip `land` of its skeleton, design/qa_symbols/build_gallery_symbols.mjs), starting
// with the card's own drop and running down the column with it. Turbo plays it half as fast again.
/** ms of the clip; must stay the builder's CLIPS.land */
export const CARD_LAND_MS = 600;
export const landRate = () => (isTurbo() ? 1.5 : 1);
/** ms the card in `row` starts after its reel */
export const landLag = (row: number) => Math.max(0, row) * STAGGER_S * 1000;
/** how far a merged block's one big card is into its act; -1 when it is not landing */
export const blockLandAct = (reel: number): number => {
	const at = reelLand.at[reel];
	if (at === undefined) return -1;
	const t = (reelLand.now - at) * landRate();
	return t >= 0 && t < CARD_LAND_MS ? t : -1;
};

const smooth = (u: number) => u * u * (3 - 2 * u);
const keyed = (keys: number[][], s: number) => {
	if (s <= keys[0][0]) return keys[0][1];
	for (let i = 1; i < keys.length; i++) {
		const [a, x] = keys[i - 1];
		const [b, y] = keys[i];
		if (s <= b) return x + (y - x) * smooth((s - a) / (b - a));
	}
	return keys[keys.length - 1][1];
};
// 11-28 (user, Spray Monkey: the ordinary stop needs more motion, win or not): deeper squash, a higher
// rebound with a little hop and a wobble
const SQUASH = [[0, 1], [0.05, 0.8], [0.15, 1.1], [0.27, 0.95], [0.38, 1.03], [0.5, 1]];
const HOP = [[0, 0], [0.08, 0], [0.17, -1], [0.29, 0.15], [0.4, 0], [0.5, 0]];
const THUD = [[0, 0], [0.05, 1], [0.13, -0.25], [0.21, 0.08], [0.3, 0]];

/** the landing pose of the card at reel/row; `weight` is the symbol's tier (0.7 … 1.25) */
export const landPose = (reel: number, row: number, weight = 1): WavePose => {
	const at = reelLand.at[reel];
	if (at === undefined) return REST;
	const t0 = (reelLand.now - at) / 1000;
	if (t0 < 0 || t0 * 1000 >= TOTAL_MS) return REST;
	if (THEME === 'gallery') {
		const s = t0 - row * STAGGER_S;
		if (s <= 0 || s >= LAND_S) return REST;
		const side = (reel + row) % 2 ? 1 : -1;
		// 11-28 second pass: bigger — the frame drops onto its hook, then swings
		const r = side * 0.075 * weight * Math.exp(-5 * s) * Math.sin(Math.PI * 2 * 2 * s);
		const py = -S * 0.5;
		const drop = keyed([[0, -1], [0.09, 0.3], [0.18, -0.08], [0.28, 0]], s) * S * 0.05 * weight;
		return { x: py * Math.sin(r), y: py * (1 - Math.cos(r)) + drop, r, sx: 1, sy: 1 };
	}
	if (THEME === 'fjord') {
		if (t0 >= LAND_S) return REST;
		// 11-28 second pass: harder — a heavy plank: it thuds, squashes a touch and shudders
		const k = keyed(THUD, t0);
		const sy = 1 - 0.07 * weight * Math.max(0, k);
		const shudder = t0 > 0.04 && t0 < 0.22 ? S * 0.012 * weight * Math.sin(t0 * 120) * (1 - (t0 - 0.04) / 0.18) : 0;
		return { x: shudder, y: k * S * 0.075 * weight + (1 - sy) * S * 0.5, r: 0, sx: 1 + (1 - sy) * 0.5, sy };
	}
	// spray: from the bottom card up
	const s = t0 - (ROWS - 1 - row) * STAGGER_S;
	if (s <= 0 || s >= LAND_S) return REST;
	const sy = 1 + (keyed(SQUASH, s) - 1) * weight;
	const wob = ((reel + row) % 2 ? 1 : -1) * 0.035 * weight * Math.sin(Math.PI * Math.min(1, Math.max(0, (s - 0.12) / 0.3))) * Math.cos((s - 0.12) * 18);
	return { x: 0, y: (1 - sy) * S * 0.5 + keyed(HOP, s) * S * 0.06 * weight, r: wob, sx: 1 + (1 - sy) * 0.6, sy };
};

/**
 * 11-28 (user, Spray Monkey: big symbols should land heavier, and heavier the bigger — a 2x2 more than a 1x1
 * and so on): the whole big card squashes on its bottom edge and drops, the depth and the rebound growing
 * with its size. Read by WideReels for the strip of big symbols as its reel lands. Spray Monkey only.
 */
export const blockLandPose = (reel: number, size: number): WavePose => {
	const at = reelLand.at[reel];
	if (at === undefined) return REST;
	const t = (reelLand.now - at) / 1000;
	// a hung frame needs longer to settle its swing
	const dur = THEME === 'gallery' ? 0.9 + 0.06 * size : 0.42 + 0.04 * size;
	if (t < 0 || t >= dur) return REST;
	const u = t / dur;
	const heavy = Math.min(1, 0.45 + 0.11 * (size - 1));
	const span0 = S * size;
	if (THEME === 'gallery') {
		// a big frame drops onto its hook and swings — the bigger, the slower and heavier
		const r = 0.05 * heavy * Math.exp(-4 * t) * Math.sin(Math.PI * 2 * (1.7 / Math.sqrt(size)) * t);
		const py = -span0 / 2;
		const drop = keyed([[0, -1], [0.1, 0.35], [0.22, -0.1], [0.34, 0]], u) * S * 0.07 * heavy;
		return { x: py * Math.sin(r), y: py * (1 - Math.cos(r)) + drop, r, sx: 1, sy: 1 };
	}
	if (THEME === 'fjord') {
		// a heavy plank slammed down: drop, squash, a shudder, the bigger the harder
		const k = keyed([[0, 0], [0.08, 1], [0.2, -0.3], [0.34, 0.1], [0.5, 0], [1, 0]], u);
		const sy = 1 - 0.12 * heavy * Math.max(0, k);
		const shudder = u > 0.06 && u < 0.4 ? S * 0.02 * heavy * Math.sin(t * 110) * (1 - (u - 0.06) / 0.34) : 0;
		return { x: shudder, y: k * S * 0.09 * heavy + (1 - sy) * span0 * 0.5, r: 0, sx: 1 + (1 - sy) * 0.5, sy };
	}
	const sq = keyed([[0, 0], [0.1, 1], [0.26, -0.42], [0.42, 0.16], [0.6, -0.05], [1, 0]], u);
	const sy = 1 - 0.16 * heavy * sq;
	const span = S * size;
	return { x: 0, y: (1 - sy) * span * 0.5 + 0.05 * S * heavy * Math.max(0, sq), r: 0, sx: 1 + (1 - sy) * 0.55, sy };
};
