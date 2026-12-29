import type { Beat, Beats } from './beat';

/** Dealing, clearing, falling, the round's pauses, the big-win banner. No runtime imports: plain node loads this file. */

/** a new board: the old one drops out of the page from the left, the new one drops in, lowest cell first */
export const SPIN = {
	outFall: [0.2, 0.16, 0.14],
	/** between two reels leaving, and between two cells of a reel */
	outGap: [0.08, 0, 0],
	outRow: [0.025, 0, 0],
	/** the same for the new board. In turbo the whole board comes at once */
	inGap: [0.14, 0, 0],
	inRow: [0.03, 0, 0],
	inFall: [0.26, 0.23, 0.19],
	inBounce: [0.12, 0.05, 0.04],
	/** the board is left alone this long before anything reacts to it */
	settle: [0.19, 0.19, 0.15],
} as const satisfies Beats;

/** scatters: two are down and reels are still to come. It goes by what has landed alone, and a third one changes nothing: a
 *  fourth one opens the other feature */
export const TEASE = {
	/** the first and the second reel that is waited for, and every one after that */
	hold: [1.2, 0.9, 0.75],
	holdMore: [0.95, 0.75, 0.6],
	/** enough of them: they show themselves before the page changes */
	win: [1.2, 0.9, 0.75],
} as const satisfies Beats;

/**
 * The last reel, with the five before it open and itself not: it waits until what has come up over the five can be read, and a
 * breath longer. design/check_show_timing.mjs works that out from the beats of the deal.
 */
export const LAST_REEL = {
	hold: [1.04, 0.8, 0.7],
} as const satisfies Beats;
/** the modes in which every reel opens in every round, as their rules say: nobody has to wait to see it */
export const SURE_MODES: readonly string[] = ['ENDTOEND'];
/**
 * ... and whether it waits. This is told the numbers over the five, which have landed by then, whether the last one was open
 * before the deal, and the mode that is played (its key, in capitals). There is nothing in it of what the last reel brings: it
 * waits as long for nothing as for something. Where something always comes there is nothing to wait for.
 */
export const lastReelWaits = (five: readonly number[], openBefore: boolean, mode: string) => !SURE_MODES.includes(mode) && !openBefore && five.every((number) => number > 0);

export const ROUND = {
	/** after the last cell has settled the finished board stays this much longer: with SPIN.settle half a second in all. Counted from
	 *  that landing (game/restClock.ts): what has been shown meanwhile is not waited for again */
	rest: [0.31, 0.31, 0.3],
	/** a finished amount stays in WIN; when only stools have paid, not as long */
	winHold: [0.4, 0.33, 0.3],
	stoolHold: [0.2, 0.16, 0.14],
} as const satisfies Beats;

/** one step of a chain */
export const CLEAR = {
	/** all that wins lights up together */
	light: [0.7, 0.42, 0.42],
	/** ... and is folded away while the next cells begin to fall. Nobody waits for it (components/WinLeaving.svelte) */
	leaves: [0.17, 0.1, 0.085],
	fall: [0.26, 0.14, 0.12],
	bounce: [0.12, 0.04, 0.03],
	reread: [0.1, 0.04, 0.035],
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
	/** the sheet is folded over to the next title. An amount that has been seen already is not counted again: a fold for every title */
	fold: [0.42, 0.32, 0.27],
} as const satisfies Beats;

/** a share of BIG_WIN.fold: here the fold lies flat, and the title comes down on it */
export const FLAT = 0.3 / 0.42;
/** a tap on the count: whatever is left to fold is folded together */
export const FOLD_ALL = 0.2;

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
	'a win lights up': CLEAR.light,
	'a reel waited for with two scatters down': TEASE.hold,
	'... the third reel and after': TEASE.holdMore,
	'the last reel, the five before it open': LAST_REEL.hold,
	'big win, count': BIG_WIN.count,
	'big win, the next title': BIG_WIN.upgrade,
	'... a fold of the sheet': BIG_WIN.fold,
} satisfies Record<string, Beat>;
