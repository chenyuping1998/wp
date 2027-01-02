
export const isFullTier = (magnitude: number | undefined) => (magnitude ?? 2) >= 2;

/** Overall strength of the neon column, 0..1. */
export const tierIntensity = (magnitude: number | undefined) => (isFullTier(magnitude) ? 1 : 0.45);

/**
 * Sine period of the column pulse in ms — SMALLER IS FASTER.
 *
 * Drops with reel index so the tease gets more urgent as it walks right, and the
 * low tier runs slower than the full tier at every reel. Both of those are
 * asserted by the gate; an earlier version of this had the period RISING with
 * reel index, so tension fell away exactly as the payoff approached, and nothing
 * caught it.
 */
export const pulseRateMs = (reelIndex: number, magnitude: number | undefined) =>
	(165 - reelIndex * 16) * (isFullTier(magnitude) ? 1 : 1.35);

/**
 * How much the symbols on the teasing reel are lifted out of the board:
 * `scale` multiplies their size, `bloom` is the alpha of an additive copy of
 * their own art.
 *
 * Deliberately small. This runs on symbols that are BLURRED AND SCROLLING, and
 * the reel is already framed by a lit column — the job is to make the reel feel
 * closer to the player, not to make individual symbols legible mid-spin. Above
 * about 1.1 they start clipping into the neighbouring column, which reads as a
 * bug rather than as emphasis.
 */
export const symbolFocus = (magnitude: number | undefined) =>
	isFullTier(magnitude) ? { scale: 1.075, bloom: 0.18 } : { scale: 1.035, bloom: 0.08 };

/**
 * The beam behind the teasing column: a shaft of light that travels DOWN the
 * reel and repeats, so the column reads as being lit from somewhere rather than
 * as a static wash. `t` is ms since the tease started.
 *
 * Returns the beam's centre as a fraction of board height (0 = top rail, 1 =
 * bottom rail) and its alpha. The travel period shortens with the tier, which
 * is the same escalation the pulse carries and the gate checks it too.
 */
export const beamAt = (t: number, magnitude: number | undefined) => {
	const period = isFullTier(magnitude) ? 900 : 1400;
	const u = (t % period) / period;
	return {
		/** 0..1 down the board */
		y: u,
		/** brightest in the middle of the travel, gone at the ends */
		alpha: Math.sin(Math.PI * u) * (isFullTier(magnitude) ? 0.5 : 0.22),
		/** the shaft narrows as it accelerates away */
		height: 0.42 - 0.14 * u,
	};
};
