import type { Beat, Beats } from './beat';

/** Dealing, clearing, falling, the round's pauses, the big-win banner. No runtime imports: plain node loads this file. */

/** a new board: the old one drops out of the page from the left, the new one drops in, lowest cell first */
export const SPIN = {
	outFall: [0.2, 0.16, 0.14],
	/** between two reels leaving, and between two cells of a reel */
	outGap: [0.07, 0, 0],
	outRow: [0.02, 0, 0],
	/** the same for the new board. In turbo the whole board comes at once */
	inGap: [0.11, 0, 0],
	inRow: [0.03, 0, 0],
	inFall: [0.26, 0.23, 0.19],
	inBounce: [0.12, 0.05, 0.04],
	/** the board is left alone this long before anything reacts to it. No reel is ever held back: there is no scatter */
	settle: [0.19, 0.19, 0.15],
} as const satisfies Beats;

export const ROUND = {
	/** after the last cell has settled the finished board stays this much longer: with SPIN.settle half a second in all */
	rest: [0.31, 0.31, 0.3],
	/** a finished amount stays in WIN */
	winHold: [0.4, 0.33, 0.3],
} as const satisfies Beats;

/** one clearing */
export const CLEAR = {
	/** the group lights up and its beast's favourite with it */
	light: [0.7, 0.42, 0.42],
	/** every cell of the group jumps off the board ... */
	gather: [0.14, 0.07, 0.05],
	/** ... and flies: the first one, up to the last one's landing */
	fly: [0.4, 0.2, 0.15],
	/** from the hit to the board falling */
	hitLead: [0.2, 0.1, 0.08],
	fall: [0.26, 0.14, 0.12],
	bounce: [0.12, 0.04, 0.03],
	reread: [0.1, 0.04, 0.035],
	/** every further beast hit in the same clearing; from the fourth beast or the fourth clearing on, the fast one */
	volley: [0.42, 0, 0],
	volleyFast: [0.21, 0, 0],
} as const satisfies Beats;

/** seconds until the big-win banner hides what is behind it */
export const BANNER_COVERS = 0.25;
/** the big-win banner: one count, a jump for every title it climbs, a hold */
export const BIG_WIN = {
	count: [3, 2.1, 1.8],
	upgrade: [1.4, 1, 0.84],
	hold: [2, 1.4, 1.2],
	/** MEGA and up */
	holdTop: [3, 2.1, 1.8],
} as const satisfies Beats;

/**
 * A chain of clearings gets faster: [column to read, factor]. It goes by the number of the clearing alone, never by what
 * is coming, so a replay runs the same and a quick clearing never means a short chain.
 */
export const chainPace = (clearing: number, tier: 0 | 1 | 2): readonly [column: 0 | 1 | 2, factor: number] => {
	if (clearing >= 6) return [2, 1];
	if (tier) return [tier, 1];
	return clearing >= 4 ? [1, 1] : clearing >= 2 ? [0, 0.8] : [0, 1];
};

/** beats a player waits through without knowing the answer: never under 0.6x of normal (design/check_show_timing.mjs) */
export const BOARD_SUSPENSE = {
	'a group lights up': CLEAR.light,
	'big win, count': BIG_WIN.count,
	'big win, the next title': BIG_WIN.upgrade,
} satisfies Record<string, Beat>;
