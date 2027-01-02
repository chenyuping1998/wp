/**
 * The moment the last reel is down (12-25). What the board brings is known then, and that is when the player looks up:
 * the figure answers and the win phrase is planned on the spot, not once the reels have finished swinging.
 *
 * bookEventHandlerMap `reveal` arms it with what this board brings; the last reel's touchdown (stateGame.svelte.ts)
 * fires it, once. A board that is set down without a touchdown fires it from `reveal`, after the spin.
 */
let pending: (() => void) | undefined;

export const rowDown = {
	arm: (answer: () => void) => void (pending = answer),
	fire: () => {
		const answer = pending;
		pending = undefined;
		answer?.();
	},
};
