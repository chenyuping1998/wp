import { stateBet } from 'state-shared';
import { BOOK_AMOUNT_MULTIPLIER } from 'constants-shared/bet';

/**
 * THE FEATURE'S TOTAL WIN INCLUDES THE SPIN THAT TRIGGERED IT.
 *
 * The maths' `freeSpinEnd.amount` is the free game's wins only (win_manager.freegame_wins), so the end
 * panel read less than the round paid whenever the trigger spin had won something: about half of all
 * features (2026-12-22 self-review; the same point Stake raised on Go Bananas Boat, 2026-10-04).
 * The round's running total is what setTotalWin last said (stateBet.winBookEventAmount); checked on
 * 5,900 features from the books, the larger of the two always equals the round's payout.
 *
 * The win level is re-derived with the maths' own thresholds (game_config.get_win_level).
 */
export const featureTotal = (freeGameAmount: number) => {
	const amount = Math.max(freeGameAmount, stateBet.winBookEventAmount);
	const x = amount / BOOK_AMOUNT_MULTIPLIER;
	const winLevel = x < 25 ? 1 : x < 50 ? 2 : x < 100 ? 3 : x < 200 ? 4 : 5;
	return { amount, winLevel } as const;
};
