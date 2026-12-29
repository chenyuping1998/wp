import type { Beat, Beats } from './beat';

/** The multiplier plate, a gilded page, the way in and out of a feature. No runtime imports: plain node loads this file. */

export const MULT = {
	/** HEAD COUNT: the plate is stamped with the new number before the beast pays */
	stamp: [0.4, 0.28, 0.24],
	/** it nods at a win (not waited for) */
	pulse: [0.24, 0.18, 0.15],
} as const satisfies Beats;

/** shares of a beat: the print of MULT.stamp is down and the number changes; the plate of GILT.double is edge on */
export const STAMP_AT = 0.5;
export const TURN_AT = 0.36;

/** GILT TRIP: the raw sum first, then the multiplier flies in, then what it makes */
export const GILT = {
	pop: [0.16, 0.1, 0.08],
	raw: [0.5, 0.35, 0.3],
	grow: [0.3, 0.21, 0.18],
	fly: [0.45, 0.315, 0.27],
	slam: [0.2, 0.14, 0.12],
	merge: [0.35, 0.245, 0.21],
	read: [0.5, 0.35, 0.3],
	/** the next page's multiplier, while the boards change (not waited for) */
	double: [0.5, 0.35, 0.3],
} as const satisfies Beats;

export const FEATURE = {
	/** the page turns over the whole screen, and goes on over it: it only stays while what is under it changes */
	cover: [0.7, 0.56, 0.48],
	hold: [0.1, 0.08, 0.07],
	open: [0.7, 0.56, 0.48],
	/** the card that explains the feature goes on by itself after this */
	card: [4, 3.4, 2.8],
	firstSpin: [0.5, 0.4, 0.3],
	/** the feature's total: the count (a win of 25x and up takes BIG_WIN's), then it stays */
	totalCount: [1.8, 1.45, 1.15],
	totalHold: [3, 2.5, 2],
} as const satisfies Beats;

export const FEATURE_SUSPENSE = {
	'the multiplier is stamped': MULT.stamp,
	'a gilded page, the raw sum': GILT.raw,
	'... the multiplier grows': GILT.grow,
	'... it flies': GILT.fly,
	'... it lands': GILT.slam,
	'... it merges': GILT.merge,
	'... the product is read': GILT.read,
	'the next multiplier': GILT.double,
} satisfies Record<string, Beat>;
