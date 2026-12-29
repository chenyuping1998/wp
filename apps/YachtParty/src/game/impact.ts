import { stateBet } from 'state-shared';

import { fx, fxId } from './stateFx.svelte';
import { keyed } from './clock.svelte';

/**
 * The housing taking a hit (polish 2026-12-04, after Sumo Monkey's frame kick and Wild Alchemy's reel
 * dust). Every reel stop knocks the whole base housing - frame and reels together, never the symbols
 * against the frame - a few px down and lets it settle, and a puff of grit comes off that reel's floor
 * (ReelDust.svelte). Bigger hits: a scatter landing, the host's card reaching its cell, the feature
 * trigger; on the BONUS board, a guest dropping into a seat (small) and a booth opening (big).
 *
 * Pure presentation inside the existing beats: nothing here waits or is waited on. The kick is one
 * sided (down, then back, never above its rest): the portrait cast is clipped at the top edge
 * of the housing (or the BONUS board) and goes down with it (Game.svelte castKick), so no gap opens under them.
 */
export const KICK = {
	reelStop: 1,
	scatter: 1.6,
	/** the third scatter of a kind down (the trigger's own landing) */
	scatterThird: 2.1,
	/** the host's flying card reaching its cell */
	cardHit: 2.2,
	trigger: 2.6,
	bonusCoin: 0.6,
	bonusOpen: 2.2,
	/** a reel dropping in on the entry reveal */
	entryReel: 0.8,
} as const;

/** main-layout units of travel per unit of strength (about 3.5 px at 1440 x 900, 2 px at 390 x 844) */
const KICK_UNITS = 4.2;
/** the curve, as a fraction of the drop against the hit's progress: down at once, back, a small settle */
const KICK_SHAPE: [number, number][] = [[0, 0], [0.12, 1], [0.42, 0.16], [0.56, 0.3], [0.78, 0.05], [1, 0]];
const kickSeconds = (strength: number) => (strength > 1.4 ? 0.4 : 0.26);

/** House rule A7: in turbo a plain reel stop is smaller; the expectation beats keep 0.75 of their hit. */
const TURBO_PLAIN = 0.6;
const TURBO_HIGHLIGHT = 0.75;

/**
 * Knock the housing. A weaker hit never cuts a stronger one short (what is left of the one playing
 * wins), so the five reels landing together in turbo or on a slam stop are one kick, not five.
 */
export const kick = (strength: number, highlight = strength > 1.4) => {
	const s = strength * (stateBet.isTurbo ? (highlight ? TURBO_HIGHLIGHT : TURBO_PLAIN) : 1);
	const now = performance.now();
	const cur = fx.kick;
	if (cur) {
		const p = (now - cur.start) / 1000 / kickSeconds(cur.strength);
		if (p < 1 && cur.strength * (1 - p) > s) return;
	}
	fx.kick = { start: now, strength: s };
};

/** the housing's downward offset now, main-layout units (0 at rest) */
export const kickOffset = (now: number) => {
	const k = fx.kick;
	if (!k) return 0;
	const p = (now - k.start) / 1000 / kickSeconds(k.strength);
	if (p <= 0 || p >= 1) return 0;
	return KICK_UNITS * k.strength * keyed(KICK_SHAPE, p);
};

/** seconds a dust puff lives */
export const DUST_S = 0.42;

/** grit off reel `reel`'s floor; `size` 1 = a plain reel stop */
export const dust = (reel: number, size = 1) => {
	const now = performance.now();
	const s = size * (stateBet.isTurbo ? 0.8 : 1);
	fx.dust = [...fx.dust.filter((d) => now - d.start < DUST_S * 1000), { id: fxId(), reel, start: now, size: s }];
};

/**
 * The entry reveal (EntryReveal.svelte, ReelMotion.svelte): a paper flash, grit falling from the
 * top, and the five reels dropping in left to right, each landing with its own dust and a small kick.
 * Seconds from the START press. The board takes a spin at any time: a reel that is moving is never
 * held back by the reveal.
 */
export const ENTRY = {
	total: 1.1,
	flash: [[0, 0.7], [0.06, 0.7], [0.24, 0]] as [number, number][],
	reelFirst: 0.14,
	reelGap: 0.1,
	/** the fall from above the window, then the rebound */
	fall: 0.26,
	settle: 0.16,
	/** the host's small nod as the reels come down */
	castAt: 0.35,
};
/** when reel `reel` lands, seconds from START */
export const entryLanding = (reel: number) => ENTRY.reelFirst + reel * ENTRY.reelGap + ENTRY.fall;

/** reel `reel`'s offset (board units, negative = above its place) at `now` during the reveal. `height`: the
 *  travel, the window's height plus the strip's padding cell below it (or that cell shows in the top row). */
export const entryDrop = (reel: number, now: number, height: number) => {
	const e = fx.entry;
	if (!e) return 0;
	const t = (now - e.start) / 1000 - (ENTRY.reelFirst + reel * ENTRY.reelGap);
	if (t >= ENTRY.fall + ENTRY.settle) return 0;
	if (t <= 0) return -height * 1.15;
	if (t < ENTRY.fall) {
		const u = t / ENTRY.fall;
		return -height * 1.15 * (1 - u * u);
	}
	// the rebound, as a reel stop's: a little past its seat and back
	const u = (t - ENTRY.fall) / ENTRY.settle;
	return height * 0.035 * Math.sin(Math.PI * u) * (1 - u);
};
