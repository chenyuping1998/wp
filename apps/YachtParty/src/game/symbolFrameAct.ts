import type { SymbolName } from './types';

/** Eight drawings: approved resting art at both ends, six new internal drawings.
 * The card, ribbon and labels keep their original pixels in every drawing. */
/** greybox: no symbol has drawn frames yet (the source app's acts are not registered) */
export const FRAME_SYMBOLS = [] as const;
export const FRAME_HOLDS = [90, 80, 90, 140, 140, 90, 80, 90] as const;
export const FRAME_ACT_MS = FRAME_HOLDS.reduce((sum, ms) => sum + ms, 0);
export const hasFrameAct = (name: string) => (FRAME_SYMBOLS as readonly string[]).includes(name);

/** A landing (and an ore turning WILD) plays the same eight drawings twice as fast, so
 *  the act is over by the time the reference lets the next hand start (stopToNext,
 *  0.4 s after the last reel rests); a win plays them at full length inside its 1.0 s. */
export const LAND_ACT_SPEED = 2;
export const LAND_ACT_MS = FRAME_ACT_MS / LAND_ACT_SPEED;

export const frameActKey = (name: SymbolName, age: number, speed = 1): string | null => {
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
export const WIN_ONLY_FRAMES = [] as const;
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
