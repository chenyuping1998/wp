import type { Inmate } from './stateGame.svelte';

/**
 * The inmate's throw and the win lines it starts (SPEC #14, #15, #19): the
 * figure beside the board registers itself here, the win handler asks it to
 * throw and starts the lines the moment the thing leaves the hand.
 */
export type CanvasPoint = { x: number; y: number };
/** what flies along the lines, and the hand it left (null: it comes in by itself) */
export type LineThrow = { who: Inmate; from: CanvasPoint | null };

type Thrower = { who: Inmate; go: (speed: number, within: number) => Promise<CanvasPoint | null> };

let thrower: Thrower | null = null;

/** Called by the figure while it stands there; the returned function takes it away. */
export const setLineThrower = (next: Thrower) => {
	thrower = next;
	return () => {
		if (thrower === next) thrower = null;
	};
};

/** The lines never wait longer than this for a hand (SPEC #19). */
const WAIT_S = 0.3;

/** Who would throw now, or null: free games, and an inmate without a throw. */
export const lineThrowerNow = () => thrower?.who ?? null;

// for design/cast_v7/tools/throw_frames.mjs: when the last throw started and let go
const debug = typeof window !== 'undefined' && /[?&]hmdebug=1(&|$)/.test(window.location.search);
const note = (key: '__HM_THROW__' | '__HM_RELEASE__') => {
	if (debug) (window as unknown as Record<string, number>)[key] = performance.now();
};

export const throwForLines = async (speed: number): Promise<LineThrow | null> => {
	const now = thrower;
	if (!now) return null;
	// a frozen or hidden page steps no figure: the lines must still come
	note('__HM_THROW__');
	const late = new Promise<null>((resolve) => setTimeout(() => resolve(null), WAIT_S * 1000 + 80));
	const from = await Promise.race([now.go(speed, WAIT_S), late]);
	if (from) note('__HM_RELEASE__');
	return { who: now.who, from };
};
