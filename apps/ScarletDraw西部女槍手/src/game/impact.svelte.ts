/**
 * What a blow does to the board itself (2027-01-02). recoil.svelte.ts pushes the whole picture; this is the wall the symbols
 * hang on: struck in one cell it throws that cell in, and the blow runs out through the neighbours, each hopping off the wall
 * a little later and a little less the further away it is (waveAt, read by ReelSymbol). Chips of wood, paper and brass jump
 * out of the place (Debris.svelte) and the heavy blows leave a split behind the symbols (BoardCracks.svelte).
 *
 * Powers: a reel's Scatter .35, a nail .45, a reel caught .8, a stamp .55, the heroine 1, the last stamp 1.15.
 * Turbo: lighter and fewer. Reduced motion: nothing.
 */
import { stateBet } from 'state-shared';
import { SYMBOL_SIZE } from './constants';

export type Chip = 'wood' | 'paper' | 'nail' | 'brass' | 'leather';
/** board pixels; `aim` the middle of the fan they leave in (radians, -π/2 is up), `fan` its half width */
export type Chips = { at: number; x: number; y: number; n: number; power: number; of: Chip[]; aim?: number; fan?: number; across?: number };
/** dust driven out of a place along the wall: `dir` -1 / 0 / 1, `width` in board pixels */
export type Puff = { at: number; x: number; y: number; width: number; dir: number; ms: number };
type Wave = { at: number; reel: number; row: number; power: number; column: boolean };
export type Kick = { x: number; y: number; r: number; sx: number; sy: number };

export const STILL: Kick = { x: 0, y: 0, r: 0, sx: 1, sy: 1 };
/** ms the blow takes to reach the next cell */
const TRAVEL_MS = 36;
const LIFE_MS = 460;
const REACH_MS = TRAVEL_MS * 6 + LIFE_MS;
export const SPLIT_MS = 1300;

/** `now`: 0 while the board is still, so resting symbols cost nothing */
const clock = $state({ now: 0 });
let waves: Wave[] = [];
let raf = 0;
export const splits = $state({ list: [] as { id: number; at: number; ms: number; x: number; y: number; size: number; turn: number }[] });
let nextId = 1;
const waiting: Chips[] = [];
const puffs: Puff[] = [];

const calm = () => typeof matchMedia !== 'undefined' && matchMedia('(prefers-reduced-motion: reduce)').matches;
const tick = () => {
	const now = performance.now();
	waves = waves.filter((w) => now - w.at < REACH_MS);
	clock.now = waves.some((w) => now >= w.at) ? now : 0;
	raf = waves.length ? requestAnimationFrame(tick) : 0;
};

/** rows are padded rows, as in the books (visible 1..5) */
export const strike = (reel: number, row: number, power: number, at = performance.now(), column = false) => {
	if (calm()) return;
	waves.push({ at, reel, row, power: power * (stateBet.isTurbo ? 0.55 : 1), column });
	if (!raf) raf = requestAnimationFrame(tick);
};
export const throwChips = (chips: Chips) => {
	if (!calm()) waiting.push(stateBet.isTurbo ? { ...chips, n: Math.ceil(chips.n * 0.5) } : chips);
};
/** the chips whose moment has come */
export const dueChips = (now: number) => {
	const due: Chips[] = [];
	for (let i = waiting.length - 1; i >= 0; i--) if (now >= waiting[i].at) due.push(...waiting.splice(i, 1));
	return due;
};
export const throwDust = (puff: Puff) => { if (!calm()) puffs.push(puff); };
export const duePuffs = (now: number) => {
	const due: Puff[] = [];
	for (let i = puffs.length - 1; i >= 0; i--) if (now >= puffs[i].at) due.push(...puffs.splice(i, 1));
	return due;
};
export const split = (x: number, y: number, size: number, at = performance.now()) => {
	if (calm()) return;
	const now = performance.now();
	splits.list = [...splits.list.filter((s) => now < s.at + s.ms), { id: nextId, at, ms: stateBet.isTurbo ? SPLIT_MS * 0.6 : SPLIT_MS, x, y, size, turn: (nextId * 2.4) % (Math.PI * 2) }];
	nextId += 1;
};
export const clearImpacts = () => { waves = []; clock.now = 0; waiting.length = puffs.length = 0; splits.list = []; };

/** how the symbol resting in this cell stands off its place now (x, y in pixels) */
export const waveAt = (reel: number, row: number): Kick => {
	const now = clock.now;
	if (!now) return STILL;
	let x = 0, y = 0, r = 0, squash = 0;
	for (const w of waves) {
		const dx = reel - w.reel, dy = w.column ? 0 : row - w.row, d = Math.hypot(dx, dy);
		const t = now - w.at - d * TRAVEL_MS;
		if (t < 0 || t > LIFE_MS) continue;
		const a = w.power * Math.exp(-0.36 * d), hop = Math.sin(Math.PI * Math.min(1, t / 210));
		const down = t > 210 ? Math.sin(Math.PI * Math.min(1, (t - 210) / 170)) : 0, ring = Math.exp(-t / 130) * Math.cos(t / 46);
		if (d < 0.1 || (w.column && dx === 0)) { squash += 0.3 * a * ring; continue; }
		y += SYMBOL_SIZE * a * (-0.3 * hop + 0.04 * down);
		x += SYMBOL_SIZE * a * 0.1 * (dx / d) * hop;
		r += a * 0.24 * (dx ? Math.sign(dx) : row % 2 ? 1 : -1) * Math.exp(-t / 170) * Math.sin(t / 58);
		squash += a * (0.16 * down - 0.08 * hop);
	}
	squash = Math.max(-0.2, Math.min(0.3, squash));
	return { x, y: y + SYMBOL_SIZE * 0.4 * Math.max(0, squash), r, sx: 1 + squash * 0.7, sy: 1 - squash };
};
