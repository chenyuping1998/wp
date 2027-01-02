/**
 * What symbolLandMotion.ts and symbolWinMotion.ts are written with: how a symbol's drawing is moved as one picture.
 * Offsets are fractions of the cell's height (147 board units), times are ms on the act's own clock. Every shape here
 * is 0 outside its two moments, so a motion made of them leaves the resting pose and comes back to it without a jump.
 * No imports: the node gates load it as it is.
 */
export type Pose = { dx: number; dy: number; rotation: number; scaleX: number; scaleY: number };
export type SymbolMotion = { frame: (t: number) => Pose };

export const REST_POSE: Pose = { dx: 0, dy: 0, rotation: 0, scaleX: 1, scaleY: 1 };
export const pose = (over: Partial<Pose>): Pose => ({ ...REST_POSE, ...over });

/** 0 until `from`, 1 from `to` on, soft at both ends */
export const ramp = (t: number, from: number, to: number) => {
	const x = Math.max(0, Math.min(1, (t - from) / (to - from)));
	return x * x * (3 - 2 * x);
};
/** up to 1 half way between two moments and back */
export const hump = (t: number, from: number, to: number) => {
	const x = (t - from) / (to - from);
	return x <= 0 || x >= 1 ? 0 : Math.sin(Math.PI * x) ** 2;
};
/** a leap: off the ground fast, hangs, comes down fast */
export const arc = (t: number, from: number, to: number) => {
	const x = (t - from) / (to - from);
	return x <= 0 || x >= 1 ? 0 : 4 * x * (1 - x);
};
/** an even shake that swells and dies between two moments */
export const shake = (t: number, from: number, to: number, period: number) => Math.sin((2 * Math.PI * (t - from)) / period) * hump(t, from, to);
/** a swing set off at `from` that dies away and has stopped at `to` */
export const ring = (t: number, from: number, to: number, period: number) => {
	const x = (t - from) / (to - from);
	return x <= 0 || x >= 1 ? 0 : Math.sin((2 * Math.PI * (t - from)) / period) * (1 - x) ** 2;
};
/** a blow: all of it within a quarter of `len`, then a quarter as far the other way, then still */
export const thud = (t: number, at: number, len = 230) => {
	const x = (t - at) / len;
	if (x <= 0 || x >= 1) return 0;
	return x < 0.55 ? Math.sin(Math.PI * (x / 0.55) ** 0.8) : -0.25 * Math.sin((Math.PI * (x - 0.55)) / 0.45);
};

/** pressed flat by `k` (below 0: stretched) with its foot, `foot` cells under the middle, staying where it is */
export const press = (k: number, foot: number) => ({ scaleX: 1 + 0.6 * k, scaleY: 1 - k, dy: k * foot });
/** turned by `r` about a point `py` cells under the middle (above it: below 0) */
export const about = (r: number, py: number) => ({ rotation: r, dx: py * Math.sin(r), dy: py * (1 - Math.cos(r)) });

/** where the drawn objects stand, cells under the middle (SYMBOL_INFO_MAP sizes): premiums, gems, feature symbols */
export const FOOT = { high: 0.38, gem: 0.28, feature: 0.46 };
