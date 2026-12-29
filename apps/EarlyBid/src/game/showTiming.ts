/**
 * Every beat of the show, in one table (SPEC section 7; research/patent-and-reference.md sections 2-3).
 *
 * `[normal, turbo, super turbo]`, in SECONDS. Import-free on purpose: design/check_show_timing.mjs loads this file in
 * plain node and holds two rules on it:
 *
 *   1. a beat that carries suspense (SUSPENSE below) never drops under 0.6x of its normal length in either turbo tier;
 *   2. no beat depends on the digit. Nothing in here, and no function in seatShow.svelte.ts that picks a beat, takes a
 *      digit: a 9 and a 1 are on the table for exactly the same time, so the length of the wait never gives it away.
 *
 * The running code reads these through game/showClock.ts, which picks the column.
 */
export type Beat = readonly [normal: number, turbo: number, superTurbo: number];

const total = (...beats: Beat[]): Beat => [0, 1, 2].map((tier) => +beats.reduce((sum, beat) => sum + beat[tier], 0).toFixed(3)) as unknown as Beat;

// ── reels ────────────────────────────────────────────────────────────────────────────────────────────────────────
export const REEL = {
	/** cells per second */
	speed: [20, 25, 30],
	/** gap between two reels starting / stopping */
	startStagger: [0.05, 0, 0],
	stopInterval: [0.1, 0.05, 0.03],
	/** travel of the first reel once the book is in, in cells */
	firstStopCells: [8, 7, 6],
	/** the board is left alone this long after the last reel before anything reacts to it */
	settle: [0.18, 0.12, 0.08],
	/** a scatter tease adds this much to each reel it holds: the light comes on, the look, the release */
	teaseLead: [0.5, 0.4, 0.3],
	teaseHold: [1.1, 0.88, 0.7],
} as const satisfies Record<string, Beat>;

// ── the seats (one paddle) ───────────────────────────────────────────────────────────────────────────────────────
/** the first digit of a row that starts at the swan's seat */
export const SEAT_FIRST = {
	stamp: [0.25, 0.2, 0.16],
	raise: [0.35, 0.28, 0.22],
	hold: [0.35, 0.28, 0.22],
	flip: [0.18, 0.16, 0.14],
	read: [0.45, 0.35, 0.28],
	relight: [0.25, 0.2, 0.16],
} as const satisfies Record<string, Beat>;

/** the second digit in a row */
export const SEAT_SECOND = {
	stamp: [0.25, 0.2, 0.16],
	/** the digits already up light again, so the eye reads the row from the left */
	reread: [0.3, 0.24, 0.19],
	raise: [0.4, 0.32, 0.25],
	hold: [0.75, 0.6, 0.47],
	flip: [0.2, 0.17, 0.14],
	join: [0.45, 0.36, 0.28],
	read: [0.45, 0.36, 0.28],
	relight: [0.25, 0.2, 0.16],
} as const satisfies Record<string, Beat>;

/** the third and later */
export const SEAT_THIRD = {
	stamp: [0.25, 0.2, 0.16],
	reread: [0.5, 0.4, 0.32],
	raise: [0.7, 0.56, 0.44],
	hold: [1.3, 1.04, 0.82],
	flip: [0.35, 0.28, 0.22],
	slam: [0.35, 0.28, 0.22],
	join: [0.5, 0.4, 0.32],
	read: [0.8, 0.64, 0.5],
	relight: [0.25, 0.2, 0.16],
} as const satisfies Record<string, Beat>;
/** the fourth and the fifth hold this much longer */
export const SEAT_FOURTH_HOLD: Beat = [0.5, 0.4, 0.32];

/** a paddle that does not count (a seat before it is still closed) */
export const SEAT_VOID = {
	raise: [0.3, 0.24, 0.19],
	flip: [0.18, 0.16, 0.14],
	read: [0.25, 0.2, 0.16],
} as const satisfies Record<string, Beat>;

/** a paddle on a seat that is already up: +1 */
export const SEAT_PLUS = {
	lift: [0.25, 0.2, 0.16],
	flip: [0.18, 0.16, 0.14],
	read: [0.3, 0.24, 0.19],
} as const satisfies Record<string, Beat>;

/** taking the paddles down before a new spin */
export const SEAT_DOWN: Beat = [0.22, 0.18, 0.14];

// ── the swan ─────────────────────────────────────────────────────────────────────────────────────────────────────
export const SWAN = {
	/** the room goes quiet, everyone turns to her */
	hush: [0.3, 0.24, 0.19],
	/** the wait. The same whether she wakes or not */
	wait: [0.8, 0.64, 0.5],
	startle: [0.35, 0.28, 0.22],
	raise: [0.35, 0.28, 0.22],
	flip: [0.18, 0.16, 0.14],
	/** her number stands in the close-up before the box goes home */
	show: [0.3, 0.24, 0.19],
	/** per digit, left to right */
	light: [0.25, 0.2, 0.16],
	read: [0.6, 0.48, 0.38],
	sleepOn: [0.5, 0.4, 0.31],
	/** the box goes back to the row with her asleep in it */
	home: [0.24, 0.2, 0.16],
} as const satisfies Record<string, Beat>;

// ── the gavel ────────────────────────────────────────────────────────────────────────────────────────────────────
export const GAVEL = {
	show: [0.35, 0.28, 0.22],
	raise: [0.25, 0.2, 0.16],
	strike: [0.12, 0.12, 0.1],
	read: [0.5, 0.4, 0.32],
	/** three digits and more */
	readBig: [1.0, 0.8, 0.63],
	out: [0.2, 0.16, 0.13],
} as const satisfies Record<string, Beat>;

// ── wins and the push ────────────────────────────────────────────────────────────────────────────────────────────
export const LINES = {
	delay: [0.12, 0.1, 0.08],
	group: [0.97, 0.8, 0.64],
	/** a sum that stays readable after the lines go */
	after: [0.05, 0.04, 0.03],
} as const satisfies Record<string, Beat>;

export const PUSH = {
	hop: [0.25, 0.2, 0.12],
	pause: [0.03, 0.02, 0],
	fall: [0.5, 0.25, 0.22],
	reelGap: [0.05, 0, 0],
	/** the new row is on the table this long before it is judged */
	after: [0.5, 0.3, 0.2],
	/** a step of the sale that did not win: the board just moves on */
	quickFall: [0.28, 0.2, 0.16],
	quickAfter: [0.16, 0.12, 0.09],
} as const satisfies Record<string, Beat>;

// ── free spins ───────────────────────────────────────────────────────────────────────────────────────────────────
export const FEATURE = {
	scatterLight: [1.5, 1.2, 0.95],
	/** the doors: close, stand closed, open */
	doorsShut: [0.5, 0.4, 0.4],
	doorsHold: [0.45, 0.36, 0.3],
	doorsOpen: [0.7, 0.6, 0.55],
	/** the entry card goes on by itself after this */
	card: [4.0, 3.4, 2.8],
	beforeFirstSpin: [0.5, 0.4, 0.3],
	betweenSpins: [0.35, 0.22, 0.14],
	retrigger: [1.6, 1.3, 1.05],
	/** a number leaves the reserve board */
	reserveUp: [1.25, 1.0, 0.8],
	/** GOING... with one or two lines left */
	going: [1.0, 0.8, 0.65],
	saleClosed: [0.7, 0.56, 0.45],
} as const satisfies Record<string, Beat>;

export const ROUND = {
	/** autoplay's gap to the next spin */
	gapWin: [0.5, 0.3, 0.2],
	gapNoWin: [0.3, 0.12, 0.05],
	/** a finished amount stays on the board */
	winHold: [0.45, 0.32, 0.22],
} as const satisfies Record<string, Beat>;

/** the big-win title: seconds to reach BIG, SUPER, MEGA, EPIC (counting on top of each other), never over 15 s */
export const BIG_WIN = {
	perTier: [1.8, 1.45, 1.15],
	hold: [1.0, 0.8, 0.65],
	max: [15, 12, 10],
} as const satisfies Record<string, Beat>;

// ── what design/check_show_timing.mjs reads ──────────────────────────────────────────────────────────────────────
/** the beats a player waits through without knowing the answer: 0.6x of normal at the very least, in both turbo tiers */
export const SUSPENSE: Record<string, Beat> = {
	'reel tease, lead': REEL.teaseLead,
	'reel tease, hold': REEL.teaseHold,
	'first digit, hold': SEAT_FIRST.hold,
	'second digit, hold': SEAT_SECOND.hold,
	'third digit, hold': SEAT_THIRD.hold,
	'fourth digit, extra hold': SEAT_FOURTH_HOLD,
	'swan, hush': SWAN.hush,
	'swan, wait': SWAN.wait,
	'gavel, before the strike': total(GAVEL.show, GAVEL.raise),
	'scatters, light': FEATURE.scatterLight,
	'going': FEATURE.going,
};

/** the whole of each seat beat, for the notes and the checks */
export const SEAT_TOTALS: Record<string, Beat> = {
	first: total(...Object.values(SEAT_FIRST)),
	second: total(...Object.values(SEAT_SECOND)),
	third: total(...Object.values(SEAT_THIRD)),
	void: total(...Object.values(SEAT_VOID)),
	plus: total(...Object.values(SEAT_PLUS)),
};
