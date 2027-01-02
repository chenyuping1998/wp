/**
 * Where each cell is in the round of idle acts (symbolIdleMotion.ts), 0..2 pi: they take turns, or the whole board
 * would jump at once. (Until 12-25 this file was idleBreathe.ts and the board also swelled by 1 %.)
 *
 * 1. Neighbours are out of step, diagonals included. 2. The phases cover the circle: 25 cells bunched into two groups
 * would be a block pulse with extra steps. The golden angle over a cell index does the second and fails the first (the
 * cell below is five steps on, 0.57 rad), so the phases are the 25 even steps of the circle and their ASSIGNMENT was
 * searched (Hairpin Heat, 2026-11-25, for this 5 x 5 board):
 *   - 5 steps (1.2566 rad) is the most by which every pair of neighbours can be apart; 6 has no solution.
 *   - of the tables that reach it, this one puts the steps where they are needed: rows are 147 apart and reels 224, so
 *     every vertical pair is at least 11 steps apart (nearly opposite), every diagonal at least 6, and the minimum of
 *     5 is left to 14 side-by-side pairs, the fewest of any.
 *
 * No imports: design/check_symbol_idle.mjs measures it in plain node.
 */
const STEPS = 25;
/** by visible row, then reel */
const STEP_TABLE = [
	[6, 12, 17, 23, 3],
	[20, 0, 5, 11, 16],
	[9, 14, 19, 24, 4],
	[22, 2, 8, 13, 18],
	[10, 15, 21, 1, 7],
];
export const VISIBLE_ROWS = STEP_TABLE.length;
export const VISIBLE_REELS = STEP_TABLE[0].length;

const clamp = (v: number, last: number) => Math.min(last, Math.max(0, v));
/** `row`: the index on the reel strip, 1 the first visible one (the padding rows take their neighbour's phase) */
export const idlePhase = (reel: number, row: number) =>
	(STEP_TABLE[clamp(row - 1, VISIBLE_ROWS - 1)][clamp(reel, VISIBLE_REELS - 1)] * 2 * Math.PI) / STEPS;
