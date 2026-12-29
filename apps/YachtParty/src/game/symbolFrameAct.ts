import type { SymbolName } from './types';

/** Eight drawings: approved resting art at both ends, six new internal drawings (house rule C1b).
 * The frame, the plate / ribbon and their letters keep their original pixels in every drawing
 * (new-games/yacht-party/art/2026-12-06-symbol-frames/process.py). A guest (F) acts in her own tier's
 * drawings: the art code is F0..F4 (constants.ts guestKey), every other symbol's code is its name. */
export const FRAME_SYMBOLS = ['H1', 'H2', 'H3', 'H4', 'F', 'W', 'S1', 'S2'] as const;
export const FRAME_HOLDS = [90, 80, 90, 140, 140, 90, 80, 90] as const;
export const FRAME_ACT_MS = FRAME_HOLDS.reduce((sum, ms) => sum + ms, 0);
export const hasFrameAct = (name: string) => (FRAME_SYMBOLS as readonly string[]).includes(name);

/** A landing plays the same eight drawings twice as fast, so
 *  the act is over by the time the reference lets the next hand start (stopToNext,
 *  0.4 s after the last reel rests); a win plays them at full length inside its 1.0 s. */
export const LAND_ACT_SPEED = 2;
export const LAND_ACT_MS = FRAME_ACT_MS / LAND_ACT_SPEED;

/** the art code a symbol acts in: its name, or the guest's tier (F0..F4) */
export const actCode = (name: SymbolName, guestArtKey?: string) => (name === 'F' && guestArtKey ? guestArtKey.replace(/^yp/, '') : name);

/** `code` is the art code (actCode): H1, W, F3, ... */
export const frameActKey = (code: string, age: number, speed = 1): string | null => {
	if (!hasFrameAct(code.startsWith('F') ? 'F' : code) || age < 0 || age * speed >= FRAME_ACT_MS) return null;
	let left = age * speed;
	for (let f = 0; f < FRAME_HOLDS.length; f++) {
		if (left < FRAME_HOLDS[f]) return f === 0 || f === 7 ? `yp${code}` : `yp${code}f${f + 1}`;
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

/** Win-only drawn acts: none in this game (the royals keep their painted sparkle idle, SymbolIdle.svelte;
 *  C1b keeps the lows out of drawn acts). Kept so the win path reads the same as the sibling apps'. */
export const WIN_ONLY_FRAMES = [] as const;
const WIN_REST: Record<string, string> = {};
export const winOnlyFrameKey = (name: string, age: number, speed = 1): string | null => {
	if (!(WIN_ONLY_FRAMES as readonly string[]).includes(name) || age < 0 || age * speed >= FRAME_ACT_MS) return null;
	let left = age * speed;
	for (let f = 0; f < FRAME_HOLDS.length; f++) {
		if (left < FRAME_HOLDS[f]) return f === 0 || f === 7 ? (WIN_REST[name] ?? `yp${name}`) : `yp${name}f${f + 1}`;
		left -= FRAME_HOLDS[f];
	}
	return null;
};
/** a win-only act also finishes before an autoplay / Space-hold hand starts (like the others) */
export const noteWinOnlyAct = (start: number, length: number) => {
	busyUntil = Math.max(busyUntil, start + length);
};
