/**
 * What a symbol does when NOTHING is happening.
 *
 * Every animation pass in this game so far — the win motions, the landings, the
 * anticipation, the Neon Frame beats, the rigged parts — animates a MOMENT. The
 * state a player actually spends most of their time looking at is the one none
 * of them touch: a settled board between spins, where every symbol is a still
 * PNG.
 *
 * That is not a guess about taste. It is the diagnosis Stake's own review gave a
 * sibling game in this repo, recorded in the skill's review-log:
 *
 *     "Poor animation" was the absence of any. Every symbol was a still PNG: no
 *     idle motion, no per-symbol win animation, nothing moving on a settled
 *     board, which is what a player looks at most of the time.
 *
 * and the fix that closed it there was deliberately tiny: about 1% of scale,
 * phase-offset by cell position so the grid never pulses as one block. "Nearly
 * invisible; conspicuous when absent."
 *
 * ── Why this is not the "everything moves the same" bug again ────────────────
 *
 * The whole animation effort has been about making twelve symbols read
 * differently. This is the opposite on purpose: idle is AMBIENT, not identity.
 * A board where each symbol idles in its own character would be twelve things
 * competing for attention while the player is deciding whether to spin. What
 * must not happen is the board breathing IN UNISON, which reads as one object
 * inflating — so the variation lives in the phase, per cell, not in the shape.
 *
 * No imports, so design/check_idle_breathe.mjs can measure it in plain node.
 */

/** Scale deviation at the peak of the breath. ~1%, as the precedent says. */
export const IDLE_AMPLITUDE = 0.009;
/** One full breath, ms. Slow enough to read as breathing rather than flicker. */
export const IDLE_PERIOD_MS = 2600;

const PHASE_STEPS = 25;
const PHASE_STEP_TABLE: number[][] = [
	[6, 12, 17, 23, 3],
	[20, 0, 5, 11, 16],
	[9, 14, 19, 24, 4],
	[22, 2, 8, 13, 18],
	[10, 15, 21, 1, 7],
];
const PHASES: number[][] = PHASE_STEP_TABLE.map((row) => row.map((step) => (step * Math.PI * 2) / PHASE_STEPS));

export const VISIBLE_ROWS = PHASES.length;
export const VISIBLE_REELS = PHASES[0].length;

export const idlePhase = (reel: number, row: number) => {
	const r = Math.min(VISIBLE_ROWS - 1, Math.max(0, row - 1));
	const c = Math.min(VISIBLE_REELS - 1, Math.max(0, reel));
	return PHASES[r][c];
};

/**
 * The breath itself. `t` is milliseconds — any clock, as long as every cell
 * shares it, which is what keeps the phase offsets meaningful.
 */
export const idleScale = (t: number, phase: number) =>
	1 + IDLE_AMPLITUDE * Math.sin((Math.PI * 2 * t) / IDLE_PERIOD_MS + phase);
