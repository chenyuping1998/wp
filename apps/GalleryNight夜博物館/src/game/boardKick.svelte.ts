// 2026-11-27: a new WILD lands with weight. When a card finishes turning gold (WildTransfer),
// the settled symbols around it are pushed a few pixels away from it and spring back, the
// nearer the harder — the board answers the landing instead of only the card itself.
// Round 17 (same day): anticipation before it — while a card gathers, its neighbours are drawn
// a little TOWARD it (a slow lean over the charge), let go at the outcome, and on a gold shoved
// out again; and the room lights up for a moment on each landing (sceneFlash, Game.svelte).
// ReelSymbol and Blocks read `kickOffset`; the clock runs only while something is live.

import { SYMBOL_SIZE } from './constants';
import { sceneCue } from './sceneEvents';

type Kick = { kind: 'kick' | 'pull' | 'flash'; reel: number; row: number; size: number; at: number; power: number; dur: number; lit?: boolean };

const KICK_MS = 620;
/** a pull lets go this fast once its charge is over */
const RELEASE_MS = 110;
/** pixels at one cell from the WILD's edge (SYMBOL_SIZE 96) */
const PUSH = SYMBOL_SIZE * 0.07;
/** the lean toward a gathering card, as a share of the push */
const PULL = 0.4;
const REACH = 2.6;
const FLASH_MS = 520;

export const boardKick = $state({ now: 0, list: [] as Kick[], skip: [] as string[], bigAt: -1e9 });

const liveMs = (k: Kick) => (k.kind === 'pull' ? k.dur * 1000 + RELEASE_MS : k.kind === 'flash' ? FLASH_MS * 1.6 : Math.max(KICK_MS, FLASH_MS));

let raf = 0;
const tick = (t: number) => {
	boardKick.now = t;
	const live = boardKick.list.filter((k) => t - k.at < liveMs(k));
	if (live.length !== boardKick.list.length) boardKick.list = live;
	raf = live.length > 0 ? requestAnimationFrame(tick) : 0;
};
const add = (k: Kick) => {
	boardKick.list = [...boardKick.list, k];
	boardKick.now = k.at;
	if (!raf) raf = requestAnimationFrame(tick);
};

/** a WILD of `size` x `size` cells (top-left reel/row) has just landed */
export const kickFrom = (reel: number, row: number, size: number, mult = 1) =>
	add({ kind: 'kick', reel, row, size, at: performance.now(), power: (size > 1 ? 1.35 : 1) * mult, dur: 0, lit: true });

/**
 * Round 22 (11-27): a merged big block landing on its reel stop shoves the settled cells beside it
 * too — lighter than a new WILD (`power` 0.6) and without the room's light.
 */
export const kickLand = (reel: number, row: number, size: number, power = 0.6) =>
	add({ kind: 'kick', reel, row, size, at: performance.now(), power, dur: 0, lit: false });

/** a card is gathering for `seconds`: its neighbours lean in, and let go when the charge ends */
export const kickPull = (reel: number, row: number, size: number, seconds: number) =>
	add({ kind: 'pull', reel, row, size, at: performance.now(), power: size > 1 ? 1.35 : 1, dur: Math.max(0.05, seconds) });

/**
 * Round 20 (11-27): the room lights up with the big moments too, not only the landings — each tier
 * the big win climbs to, and the free games' trigger (`power` 1 = a landing's light). No shove.
 */
export const flashScene = (power = 1) => {
	add({ kind: 'flash', reel: -99, row: -99, size: 1, at: performance.now(), power, dur: 0 });
	// the big-moment backdrop (BigMomentFx) holds for a while after this
	boardKick.bigAt = performance.now();
	// and the backdrop's own acts all play at once (round 25)
	sceneCue();
};

/** cells under the conversion's own overlay this round: they are covered, so they never move */
export const kickSkip = (cells: { reel: number; row: number; size: number }[]) => {
	const keys: string[] = [];
	for (const c of cells)
		for (let i = 0; i < c.size; i++) for (let j = 0; j < c.size; j++) keys.push(`${c.reel + i}:${c.row + j}`);
	boardKick.skip = keys;
};

export const kickClear = () => {
	boardKick.list = [];
	boardKick.skip = [];
};

const smooth = (v: number) => v * v * (3 - 2 * v);

// a fast shove out (60 ms), then a damped spring back that is still by ~0.5 s
const kickEnvelope = (ms: number) => {
	const s = ms / 1000;
	if (s <= 0 || ms >= KICK_MS) return 0;
	if (s < 0.06) return 1 - (1 - s / 0.06) ** 2;
	const u = s - 0.06;
	return Math.exp(-u * 8) * Math.cos(u * 26);
};

// a slow lean in through the charge (eased, no wobble), then let go quickly
const pullEnvelope = (ms: number, dur: number) => {
	const s = ms / 1000;
	if (s <= 0) return 0;
	if (s < dur) return -PULL * smooth(s / dur);
	const r = (s - dur) / (RELEASE_MS / 1000);
	return r >= 1 ? 0 : -PULL * (1 - smooth(r));
};

/** the offset (px) of the area `size` cells wide whose top-left is reel/row */
export const kickOffset = (reel: number, row: number, size = 1) => {
	const list = boardKick.list;
	if (list.length === 0) return { x: 0, y: 0 };
	if (boardKick.skip.includes(`${reel}:${row}`)) return { x: 0, y: 0 };
	const cx = reel + (size - 1) / 2;
	const cy = row + (size - 1) / 2;
	let x = 0;
	let y = 0;
	for (const k of list) {
		if (k.kind === 'flash') continue;
		// the cells under the block itself stay put (they sit behind its backing)
		if (reel >= k.reel && reel < k.reel + k.size && row >= k.row && row < k.row + k.size) continue;
		const kx = k.reel + (k.size - 1) / 2;
		const ky = k.row + (k.size - 1) / 2;
		const dx = cx - kx;
		const dy = cy - ky;
		const len = Math.hypot(dx, dy);
		if (len < 1e-3) continue;
		// distance from the WILD's edge, not its centre: a 2x2 shoves its ring of neighbours as hard
		const d = Math.max(1, len - (k.size - 1) / 2 - (size - 1) / 2);
		if (d > REACH) continue;
		const ms = boardKick.now - k.at;
		const e = k.kind === 'kick' ? kickEnvelope(ms) : pullEnvelope(ms, k.dur);
		// a big block is heavy: it moves a share of what a single card does
		const m = (PUSH * k.power * e) / d / size;
		x += (dx / len) * m;
		y += (dy / len) * m;
	}
	return { x, y };
};

/** 0..1: the room's light answering the latest landings (a quick swell, a slower fade) */
export const sceneFlash = () => {
	let v = 0;
	for (const k of boardKick.list) {
		if (k.kind === 'pull' || (k.kind === 'kick' && !k.lit)) continue;
		const s = (boardKick.now - k.at) / 1000;
		// a big moment's light swells a little slower and stays longer than a landing's
		const span = k.kind === 'flash' ? FLASH_MS * 1.6 : FLASH_MS;
		if (s < 0 || s * 1000 >= span) continue;
		const rise = k.kind === 'flash' ? 0.1 : 0.07;
		const f = s < rise ? s / rise : Math.exp(-(s - rise) * (k.kind === 'flash' ? 4.2 : 6.5));
		v = Math.max(v, f * Math.min(1.3, 0.75 * k.power));
	}
	return v;
};
