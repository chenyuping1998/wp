/**
 * What a symbol does when nothing is happening: a breath of about 1 %, every cell on its own phase. It is ambient on
 * purpose, the same for every symbol; the one thing it must not do is breathe in unison, which reads as one block swelling.
 *
 * No imports, so design/check_idle_breathe.mjs can measure it in plain node.
 */

/** Scale deviation at the peak of the breath. */
export const IDLE_AMPLITUDE = 0.009;
/** One full breath, ms. Slow enough to read as breathing rather than flicker. */
export const IDLE_PERIOD_MS = 2600;

export const VISIBLE_REELS = 6;
export const VISIBLE_ROWS = 4;
const CELLS = VISIBLE_REELS * VISIBLE_ROWS;

/**
 * A cell's own place in the breath, 0 to 2 pi: all 24 phases are different and evenly spaced, and no two neighbours,
 * diagonal ones included, are closer than 5 of the 24 steps (1.31 rad).
 */
export const idlePhase = (reel: number, row: number) => {
	const r = Math.min(VISIBLE_REELS - 1, Math.max(0, reel));
	const c = Math.min(VISIBLE_ROWS - 1, Math.max(0, row));
	return (((11 * r + 6 * c) % CELLS) / CELLS) * Math.PI * 2;
};

/**
 * The breath itself. `t` is milliseconds — any clock, as long as every cell
 * shares it, which is what keeps the phase offsets meaningful.
 */
export const idleScale = (t: number, phase: number) =>
	1 + IDLE_AMPLITUDE * Math.sin((Math.PI * 2 * t) / IDLE_PERIOD_MS + phase);
