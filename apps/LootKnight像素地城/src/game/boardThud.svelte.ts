/**
 * The board takes the weight of the last reel, and of a teased one: down two art dots, one, a dot of rebound, still.
 * Whole dots only, a few frames each - the board is pixel art, and half a dot of drift reads as blur, not as weight.
 * Ordinary stops move nothing but their own strip (12-25: the row must build to one hit, not shake five times).
 */
const STEPS = {
	reel: [
		{ ms: 50, dots: 2 },
		{ ms: 42, dots: 1 },
		{ ms: 50, dots: -1 },
	],
	/** the amounts of a line win are stamped on it */
	stamp: [{ ms: 58, dots: 1 }],
} as const;

let dots = $state(0);
let raf = 0;

export const boardThud = {
	/** offset of the board, art dots (down is positive) */
	get dots() {
		return dots;
	},
	hit(weight: keyof typeof STEPS = 'reel') {
		cancelAnimationFrame(raf);
		const from = performance.now();
		const step = () => {
			let left = performance.now() - from;
			const now = STEPS[weight].find((part) => (left -= part.ms) < 0);
			dots = now?.dots ?? 0;
			if (now) raf = requestAnimationFrame(step);
		};
		step();
	},
};
