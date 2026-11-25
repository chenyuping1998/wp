import type { DuelWinner } from './duelTimeline';

/**
 * What the DUEL book does not carry, drawn by the client (SPEC §1, brief
 * 2026-11-14): which side wins, and the multiplier the loser showed. Pure
 * presentation; the win is the book's. Always called with the board's seeded
 * generator (bookEventHandlerMap boardSeed), so a replay draws the same.
 */

/**
 * Loser multiplier weights: the same shape as the multipliers the base game really awards (about half
 * the time x2, a thin tail above x10), so the losing side never advertises big multipliers more often
 * than the game pays them. It may still be larger than the winner's: nobody can read the result off it.
 */
export const LOSER_MULTIPLIER_WEIGHTS: readonly [number, number][] = [
	[2, 560], [4, 150], [5, 100], [6, 50], [7, 45], [8, 40], [9, 20], [10, 15],
	[15, 6], [20, 3.5], [25, 2], [50, 0.8], [75, 0.3], [100, 0.15], [200, 0.05],
];

export const pickLoserMultiplier = (random: () => number) => {
	const total = LOSER_MULTIPLIER_WEIGHTS.reduce((sum, [, weight]) => sum + weight, 0);
	let left = random() * total;
	for (const [value, weight] of LOSER_MULTIPLIER_WEIGHTS) {
		left -= weight;
		if (left < 0) return value;
	}
	return LOSER_MULTIPLIER_WEIGHTS[0][0];
};

/** top = the ronin wins, bottom = the rival wins; even odds. */
export const pickDuelWinner = (random: () => number): DuelWinner => (random() < 0.5 ? 'top' : 'bottom');
