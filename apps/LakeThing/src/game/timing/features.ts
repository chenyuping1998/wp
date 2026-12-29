import type { Beat, Beats } from './beat';

/** The way in and out of a feature. No runtime imports: plain node loads this file. */
export const FEATURE = {
	/** the cover closes over the whole screen; it only stays while what is under it changes */
	cover: [0.7, 0.56, 0.48],
	hold: [0.1, 0.08, 0.07],
	open: [0.7, 0.56, 0.48],
	/** the card that explains the feature goes on by itself after this */
	card: [4, 3.4, 2.8],
	firstSpin: [0.5, 0.4, 0.3],
	/** the feature's total: the count (a win of 25x and up takes BIG_WIN's), then it stays */
	totalCount: [1.8, 1.45, 1.15],
	totalHold: [3, 2.5, 2],
	/** TALLER THAN THE DOOR has just been counted: only what the round had won besides is added */
	totalTop: [0.5, 0.4, 0.32],
} as const satisfies Beats;

/** a page that is wider than high, once the card is gone: the neighbour goes from her place on it to the one beside the board. FEATURE.firstSpin runs meanwhile */
export const GOES_BACK = [0.28, 0.23, 0.18] as const satisfies Beat;

/**
 * An upright page, once the card is gone: the neighbour comes in from the left behind the low wall, the board held up, and puts it down on the
 * rail. FEATURE.firstSpin runs meanwhile and nothing waits for this: the board is down before the reels go.
 */
export const COMES_IN = {
	walk: [0.34, 0.27, 0.2],
	down: [0.1, 0.08, 0.07],
	/** the knock goes through her */
	rests: [0.26, 0.22, 0.18],
} as const satisfies Beats;
/** `now` seconds after the card has gone. `away`: how much of her way there is still to go; `up`: how high the board is, of its lift; `knock`: 1 as it
 *  touches the rail, 0 before and after */
export const comesIn = (now: number, tier: 0 | 1 | 2) => {
	const [walk, down, rests] = [COMES_IN.walk[tier], COMES_IN.down[tier], COMES_IN.rests[tier]];
	const part = (from: number, length: number) => Math.min(1, Math.max(0, (now - from) / length));
	const touches = walk + down;
	return { away: (1 - part(0, walk)) ** 2, up: 1 - part(walk, down) ** 2, knock: now < touches ? 0 : 1 - part(touches, rests) };
};

/** The cover: eight folds, two at a time. Four beats, each beginning this much after the one before it; together FEATURE.cover */
export const FOLDS = {
	beat: [0.22, 0.2, 0.16],
	gap: [0.16, 0.12, 0.107],
} as const satisfies Beats;
export const FOLD_BEATS = 4;
