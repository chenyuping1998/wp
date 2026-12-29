/**
 * The bar's WIN during a base-game BIG win (12-29). The math writes the round's total (setTotalWin, collect) before the
 * plaque starts, so the bar already read $25.80 while the plaque was still counting up from zero. playBet looks ahead:
 * when the round holds a big setWin the bar stops at what was shown before it (`before`), then rolls with the plaque
 * (Win.svelte writes `amount`), and is back on stateBet.winBookEventAmount once the count is done.
 * Free spins are left alone: the bar shows the feature's running total there, the plaque one spin.
 */
export const winRoll = $state({ held: false, rolling: false, before: 0, amount: 0 });

export const releaseWinRoll = () => {
	winRoll.held = false;
	winRoll.rolling = false;
	winRoll.before = 0;
	winRoll.amount = 0;
};
