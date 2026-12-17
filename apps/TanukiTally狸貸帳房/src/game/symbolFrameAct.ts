import type { SymbolName } from './types';

/** Eight drawings: approved resting art at both ends, six new internal drawings.
 * The card, ribbon and labels keep their original pixels in every drawing. */
export const FRAME_SYMBOLS = ['H1', 'H2', 'H3', 'H4', 'C', 'W', 'POT', 'S'] as const;
export const FRAME_HOLDS = [90, 80, 90, 140, 140, 90, 80, 90] as const;
export const FRAME_ACT_MS = FRAME_HOLDS.reduce((sum, ms) => sum + ms, 0);
export const hasFrameAct = (name: string) => (FRAME_SYMBOLS as readonly string[]).includes(name);

/** A landing (and an ore turning WILD) used to blast all eight drawings at 2x (50 ms a drawing: it read as a
 *  flicker; 2026-12-06 review "Poor animations"). It now plays only the first three internal drawings out and back
 *  at a readable pace, the card rising into its act and settling again, while Symbol.svelte squashes and rebounds
 *  the cell. Same 400 ms total, so the next hand still starts on time; a win plays all eight inside its 1.0 s. */
const LAND_SEQ = [0, 1, 2, 3, 2, 1] as const;
const LAND_HOLDS = [30, 60, 80, 110, 65, 55] as const;
export const LAND_ACT_MS = LAND_HOLDS.reduce((sum, ms) => sum + ms, 0);
/** kept for callers that pass a speed: the land act ignores it and runs its own holds */
export const LAND_ACT_SPEED = 0;

const drawnKey = (name: string, f: number) => (f === 0 || f === 7 ? `tt${name}` : `tt${name}f${f + 1}`);
const landActKey = (name: SymbolName, age: number): string | null => {
	if (!hasFrameAct(name) || age < 0 || age >= LAND_ACT_MS) return null;
	let left = age;
	for (let i = 0; i < LAND_SEQ.length; i++) {
		if (left < LAND_HOLDS[i]) return drawnKey(name, LAND_SEQ[i]);
		left -= LAND_HOLDS[i];
	}
	return null;
};

/** the cell's landing squash: compressed on impact, a small overshoot, settled by ~0.45 s (1 when not landing) */
export const landSquash = (ageMs: number) => {
	if (ageMs < 0 || ageMs > 450) return { x: 1, y: 1 };
	const t = ageMs / 1000;
	const y = 1 - 0.07 * Math.exp(-7 * t) * Math.cos(16 * t);
	return { x: 1 + 0.5 * (1 - y), y };
};

export const frameActKey = (name: SymbolName, age: number, speed = 1): string | null => {
	if (speed === LAND_ACT_SPEED) return landActKey(name, age);
	if (!hasFrameAct(name) || age < 0 || age * speed >= FRAME_ACT_MS) return null;
	let left = age * speed;
	for (let f = 0; f < FRAME_HOLDS.length; f++) {
		if (left < FRAME_HOLDS[f]) return f === 0 || f === 7 ? `tt${name}` : `tt${name}f${f + 1}`;
		left -= FRAME_HOLDS[f];
	}
	return null;
};

let busyUntil = 0;
/** Landing and winning acts finish even when the next spin is held or turbo is on. */
export const noteSymbolAct = (name: string, start = performance.now(), length = FRAME_ACT_MS) => {
	if (hasFrameAct(name)) busyUntil = Math.max(busyUntil, start + length);
};
export const symbolActsRemainingMs = (now = performance.now()) => Math.max(0, Math.ceil(busyUntil - now));

/** Win-only drawn acts (2026-12-02, review "symbol win animations"): the three lows and the prize ore's face.
 *  They have no landing or idle act (C1b keeps the lows out of those); at a win they play like the others. */
export const WIN_ONLY_FRAMES = ['L1', 'L2', 'L3', 'OP'] as const;
const WIN_REST: Record<string, string> = { OP: 'ttOrePrize' };
export const winOnlyFrameKey = (name: string, age: number, speed = 1): string | null => {
	if (!(WIN_ONLY_FRAMES as readonly string[]).includes(name) || age < 0 || age * speed >= FRAME_ACT_MS) return null;
	let left = age * speed;
	for (let f = 0; f < FRAME_HOLDS.length; f++) {
		if (left < FRAME_HOLDS[f]) return f === 0 || f === 7 ? (WIN_REST[name] ?? `tt${name}`) : `tt${name}f${f + 1}`;
		left -= FRAME_HOLDS[f];
	}
	return null;
};
/** a win-only act also finishes before an autoplay / Space-hold hand starts (like the others) */
export const noteWinOnlyAct = (start: number, length: number) => {
	busyUntil = Math.max(busyUntil, start + length);
};
