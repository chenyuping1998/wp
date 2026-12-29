import { RIG_MS } from './symbolRig';

/**
 * Which base-game symbols act when, and for how long (12-24: the acts are game/symbolRig.ts, every part placed
 * every frame; before, eight whole-card drawings a second and a half apart).
 */
export const FRAME_SYMBOLS = ['H1', 'H2', 'H3', 'H4', 'C', 'W', 'POT', 'S'] as const;
export const hasFrameAct = (name: string) => (FRAME_SYMBOLS as readonly string[]).includes(name);

/** a win's act; it fits the 1.0 s presentation for the fifth reel too (symbolWin.svelte.ts WIN_STAGGER_MS) */
export const FRAME_ACT_MS = RIG_MS.win;
/** A landing (and an ore turning WILD) is over by the time the reference lets the next hand start (stopToNext,
 *  0.4 s after the last reel rests). */
export const LAND_ACT_MS = RIG_MS.land;

let busyUntil = 0;
/** Landing and winning acts finish even when the next spin is held or turbo is on. */
export const noteSymbolAct = (name: string, start = performance.now(), length = FRAME_ACT_MS) => {
	if (hasFrameAct(name)) busyUntil = Math.max(busyUntil, start + length);
};
export const symbolActsRemainingMs = (now = performance.now()) => Math.max(0, Math.ceil(busyUntil - now));
/** the lows and the prize ore act only at a win (C1b keeps the lows out of landing acts); they finish too */
export const noteWinOnlyAct = (start: number, length: number) => {
	busyUntil = Math.max(busyUntil, start + length);
};
