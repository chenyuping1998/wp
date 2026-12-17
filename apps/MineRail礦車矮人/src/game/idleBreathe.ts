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

/**
 * A cell's own place in the breath, 0..2π.
 *
 * Two properties matter, and the gate checks both:
 *
 *  · **neighbours must be out of step** — including diagonals. Two cells beside
 *    each other rising and falling together is the block pulse this whole thing
 *    exists to avoid, and it is invisible in a screenshot: a still frame of a
 *    synchronised board looks exactly like a still frame of a scattered one.
 *  · **the phases must cover the circle** — twenty-five cells bunched into two
 *    clusters is a block pulse with extra steps.
 *
 * The obvious answer, the golden angle over a linear cell index, gets the second
 * property perfectly and fails the first: numbered row by row on this 5×5
 * board, the cell below is five index steps away, and five golden-angle steps
 * come back to 0.57 rad — about 230ms apart on a 2.6s breath, which is not
 * apart at all.
 *
 * So the phases are the twenty-five evenly spaced steps of 2π/25 (0.2513 rad,
 * 104 ms of the 2.6 s breath), and their ASSIGNMENT to cells is what was
 * searched (Hairpin Heat 2026-11-25; this board is 5×5 — the table it replaced
 * was a 5×4 one from three forks back, and the fifth row clamped onto the
 * fourth, so those two rows breathed together):
 *
 *  · neighbours are the eight around a cell, diagonals included (what the gate
 *    measures). An exhaustive search, one cell pinned to step 0 by rotational
 *    symmetry, proves 5 steps (1.2566 rad) is the most every neighbour pair can
 *    be apart on this board: 6 steps has no solution. This table is at 5.
 *  · of the 5-step assignments, this one puts the steps where the board needs
 *    them: rows are only 147 px apart against 224 px between reels, so every
 *    VERTICAL pair is at least 11 steps (2.76 rad, close to opposite), every
 *    diagonal at least 6, and the 5-step minimum falls only on 14 side-by-side
 *    pairs — the fewest of any 5-step table. (All vertical pairs at 12 is also
 *    reachable, but only as the pure lattice, every row a +5 march across the
 *    reels, which fires a symbol's acts along a row in a fixed sweep.)
 *
 * Written as steps rather than radians so the spacing is exact and readable.
 * Rows here are the five VISIBLE rows. The reel strip is padded — `symbolIndex`
 * runs 0..6 with a hidden row above and below — so padding rows clamp onto the
 * nearest visible one. They are never seen; what matters is that the visible
 * neighbourhood is the one the search optimised.
 */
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
