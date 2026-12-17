import type { DuelWinner } from './duelTimeline';

/**
 * What the DUEL book does not carry, drawn by the client (SPEC §1, brief
 * 2026-11-14): which side wins, and the multiplier the loser showed. Pure
 * presentation; the win is the book's. Always called with the board's seeded
 * generator (bookEventHandlerMap boardSeed), so a replay draws the same.
 */

/**
 * Loser multiplier weights: the shape of the base game's HEAD TO HEAD table (math game_config.py
 * MULT_VS_BASE), so the losing side never advertises big multipliers more often than the game pays them.
 * It may still be larger than the winner's: nobody can read the result off it. From x5 like every duel
 * plate (Stone 2026-11-26: a duel is stronger than a car; featureRules.duelMultipliers).
 *
 * Never the winner's own value (Stone 2026-11-26: 「對決不要有一樣倍數的對決」): before the duel table
 * started at x5, about a third of the base game's duels showed x2 vs x2. The winner's value is taken out
 * of the table before the draw (still exactly one random() call, so a replay draws the same).
 */
export const LOSER_MULTIPLIER_WEIGHTS: readonly [number, number][] = [
	[5, 130], [6, 120], [7, 110], [8, 110], [9, 80], [10, 110],
	[15, 95], [20, 60], [25, 38], [50, 13], [75, 4.5], [100, 2.2], [200, 0.7],
];

export const pickLoserMultiplier = (random: () => number, winnerMultiplier: number) => {
	const table = LOSER_MULTIPLIER_WEIGHTS.filter(([value]) => value !== winnerMultiplier);
	const total = table.reduce((sum, [, weight]) => sum + weight, 0);
	let left = random() * total;
	for (const [value, weight] of table) {
		left -= weight;
		if (left < 0) return value;
	}
	return table[0][0];
};

/** The upper and lower charges are equally likely to be the winning side. */
export const pickDuelWinner = (random: () => number): DuelWinner => (random() < 0.5 ? 'top' : 'bottom');
