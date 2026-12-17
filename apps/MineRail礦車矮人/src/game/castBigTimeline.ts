/**
 * Side characters' big reaction (the `winBig` cue) as a hand-drawn sequence that stands in for the
 * rig's own `win_big` clip. The mechanism came from Bounty Blade (its ronin / kunoichi had 14-drawing
 * sheets and code effects measured on them); those registrations and effects are gone (brief 1125G).
 *
 * A figure without a registered (or not yet loaded) sheet plays the rig's own `win_big` straight away.
 *
 * To give a figure a drawn sequence later: register a `spriteSheet` asset whose frames are drawn in the
 * RIG's orientation (facing the board the way the rig is drawn, castRig43.CAST_MIRROR) with each
 * frame's `anchor` on the point between the feet on the ground line, and add an entry here. Drawing 0
 * must be the rig's rest drawing; after the last drawing the rig comes back at idle t = 0.
 */
import type { CastWho } from './castRig43';

export const CAST_BIG_FPS = 60;
/**
 * atlas px per art px of every cast sheet (castbig/*, people/*_idle). Round 1 stored 3 (~88 MB of GPU memory);
 * round 2 (12-12, design/cels/round2_cast.py) stores 1 and every sheet of a figure shares one canvas and anchor.
 */
export const CAST_ART_FACTOR = 1;

export type CastBigSheet = {
	/** the spriteSheet's key in the asset registry (loadedAssets) */
	key: string;
	/** skeleton units per atlas px (fit of the rig's rest drawing to drawing 0) */
	unitsPerPx: number;
	/** measured correction after an in-game overlay check: skeleton units on the anchor (x toward the board, y up) and a scale */
	fit: { dx: number; dy: number; scale: number };
	/** 'fit': the drawings' reach counts in the band placement; 'clip': the rig's own extents, the band mask cuts the rest */
	place: 'clip' | 'fit';
	/** frames (at CAST_BIG_FPS) each step of the play order is held, by the number of drawings in the sheet */
	holds: Record<number, readonly number[]>;
	/**
	 * play order (drawing indices), by the number of drawings in the sheet, when it is not simply 0..n-1: a
	 * wave plays its two drawings back and forth without packing them twice. `holds` then has one entry per step.
	 */
	sequence?: Record<number, readonly number[]>;
	/**
	 * seconds from the first drawing to the one that lands the celebration's high point (the raised cap /
	 * flag): a card that times a beat to the reaction (FreeSpinIntro's count slam) uses it as the rig's
	 * `pump` event time
	 */
	peakS: number;
	/**
	 * a LOW variant on the same sheet (its own play order and holds), for a side band with a ceiling right above
	 * the figure: CastSpine places the figure by the rig alone and plays this when the full reaction's top would
	 * not fit under the ceiling at that size (11-27, Stone: keep the v3 size, wave low there). Its drawings never
	 * rise above the rest drawing.
	 */
	low?: { sequence: Record<number, readonly number[]>; holds: Record<number, readonly number[]>; peakS: number };
};
export type CastBigVariant = 'high' | 'low';

/**
 * Hairpin Heat (11-27, review "Poor animations": the rigs' win_big was a fist at the waist): the driver whips his
 * cap off, waves it high twice and puts it back on; the rival pulls a chequered flag from behind her back, waves it
 * high twice and tucks it away (or, under a ceiling, waves it low in front of her: `low`). 16 / 18 drawings (8 keys + in-betweens, new-games/hairpin-heat/art/
 * 2026-11-27-big-reactions/, review video review/big_reactions_1127.mp4); drawing 0 is the rig's own rest drawing.
 * unitsPerPx = 1 / (frames' rig scale × atlas scale) (the rig's skeleton unit is one 1024×1536 layer px);
 * fit.dx = 512 − the rest drawing's boot middle (502 / 493), toward the board (rig −x).
 * Order (review/timing.json): the wave plays r5 → r6 → r5 → r6 on the same drawings; the rival's ending plays her
 * start backwards (flag tucked behind her back, the hand comes back the way it went).
 */
/** round 2 (12-12): 16 drawings of the full reaction then 14 of the low one (its rest is drawing 0) */
const BIG30 = [...Array.from({ length: 16 }, (_, i) => i), 0];
/** keys hold, in-betweens pass on 2–3 frames; the peak (drawing 6, in the air / staff overhead) holds longest */
const BIG30_HOLDS = [5, 3, 9, 3, 4, 2, 15, 3, 6, 3, 9, 3, 7, 3, 3, 7, 5];
const LOW30 = [0, ...Array.from({ length: 14 }, (_, i) => 16 + i), 0];
const LOW30_HOLDS = [5, 3, 9, 3, 5, 3, 14, 3, 7, 3, 7, 3, 6, 3, 7, 5];
/** frames before the low peak (drawing 21) */
const LOW30_PEAK = (5 + 3 + 9 + 3 + 5 + 3) / 60;

export const CAST_BIG: Partial<Record<CastWho, CastBigSheet>> = {
	// Loot Knight 12-05 drawn cels, batch 1 (design/cels/build_cast_cels.py from proposals/.../cels/batch1; keys
	// only, the in-betweens come later and get their own table by drawing count). Drawing 0 = the idle rest.
	// The knight: 0 rest, 1 wind-up, 2 rising, 3 sword up (peak), 4 tilt toward the board, 5 tilt away, 6 lowering.
	driver: {
		key: 'hhCastBigDriver',
		unitsPerPx: 1.9759,
		fit: { dx: 0, dy: 0, scale: 1 },
		place: 'clip',
		// 12 = with the in-betweens (cels/inbetween1, K-big-1..5): 0 R, 1 m, 2 wind-up, 3 m, 4 rising, 5 m, 6 peak,
		// 7 tilt toward, 8 tilt away, 9 m, 10 lowering, 11 m (back to rest). The peak stays on frame 23.
		// 30 = round 2 (12-12): 0..15 the jump cheer (K1 0, K2 crouch 2, K3 take-off 4, K4 in the air 6 = peak,
		// K5 landing 8, K6 sword on shield 10, K7 swing toward the board 12, K8 lowering 15), 16..29 the low version
		sequence: { 7: [0, 1, 2, 3, 4, 5, 4, 5, 6, 0], 12: [0, 1, 2, 3, 4, 5, 6, 7, 8, 7, 8, 9, 10, 11, 0], 30: BIG30 },
		holds: { 7: [6, 12, 5, 16, 7, 7, 6, 6, 12, 6], 12: [4, 3, 9, 3, 2, 2, 16, 7, 7, 6, 6, 4, 8, 4, 6], 30: BIG30_HOLDS },
		peakS: 23 / 60,
		low: { sequence: { 30: LOW30 }, holds: { 30: LOW30_HOLDS }, peakS: LOW30_PEAK },
	},
	// The boss: 0 rest, 1 wind-up, 2 rising, 3 staff up laughing (peak), 4 laugh back, 5 laugh forward, 6 staff down;
	// 7..9 the low version (staff at the chest: wind-up, laugh back, laugh forward).
	rival: {
		key: 'hhCastBigRival',
		unitsPerPx: 2.0356,
		fit: { dx: 0, dy: 0, scale: 1 },
		place: 'clip',
		// 17 = with the in-betweens (B-big-1..5 and B-low-1..2, deliver both sets): the high part as the knight's 12,
		// then 12 m, 13 low wind-up, 14 m, 15 low laugh back, 16 low laugh forward. The peaks stay on frames 23 / 18.
		sequence: { 10: [0, 1, 2, 3, 4, 5, 4, 5, 6, 0], 17: [0, 1, 2, 3, 4, 5, 6, 7, 8, 7, 8, 9, 10, 11, 0], 30: BIG30 },
		holds: { 10: [6, 12, 5, 16, 7, 7, 6, 6, 12, 6], 17: [4, 3, 9, 3, 2, 2, 16, 7, 7, 6, 6, 4, 8, 4, 6], 30: BIG30_HOLDS },
		peakS: 23 / 60,
		low: {
			sequence: { 10: [0, 7, 8, 9, 8, 9, 6, 0], 17: [0, 12, 13, 14, 15, 16, 15, 16, 10, 11, 0], 30: LOW30 },
			holds: { 10: [6, 12, 8, 7, 7, 7, 12, 6], 17: [4, 3, 8, 3, 8, 7, 7, 7, 9, 4, 6], 30: LOW30_HOLDS },
			peakS: 18 / 60,
		},
	},
};

/**
 * Side figures' idle (people/<who>_idle, 4 drawings: rest, breath in, breath out, blink): two slow breaths,
 * then a blink. Brief §0-7: small and slow.
 */
export const CAST_IDLE_4 = { sequence: [0, 1, 0, 2, 0, 1, 0, 2, 0, 3], holds: [20, 24, 16, 24, 20, 24, 16, 24, 40, 6] } as const;
/**
 * Round 2 (12-12), people/<who>_idle with 14 drawings: 0..5 the cape / plume (hair) swaying in a draft on the rest
 * pixels, 6..11 the same breathing in (+1 px above the belt), 12 half shut, 13 shut. Two sway loops (one breathing
 * out, one in), a blink between them.
 */
export const CAST_IDLE = {
	sequence: [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 0, 1, 2, 3, 4, 5, 12, 13, 12, 6, 7, 8, 9, 10, 11],
	holds: [10, 8, 8, 10, 8, 8, 10, 8, 8, 10, 8, 8, 10, 8, 8, 10, 8, 8, 4, 6, 4, 10, 8, 8, 10, 8, 8],
} as const;
/**
 * Mine Rail (12-14), people/driver_idle with 12 drawings (6 keys + 6 in-betweens, a loop: K1 rest, breath, beard and
 * lamp, blink): straight round, keys held a little longer than the in-betweens.
 */
export const CAST_IDLE_12 = {
	sequence: Array.from({ length: 12 }, (_, i) => i),
	holds: [14, 7, 10, 7, 10, 7, 10, 7, 10, 7, 10, 7],
} as const;
export const castIdle = (drawings: number) => (drawings === 12 ? CAST_IDLE_12 : drawings >= 14 ? CAST_IDLE : CAST_IDLE_4);

/** round 2 idle flourish (castbig/<who>_flourish, 15 drawings, keys on the even ones): once every `every` idle cycles */
export const CAST_FLOURISH = {
	every: 2,
	sequence: [...Array.from({ length: 15 }, (_, i) => i), 0],
	// glance (2), the toss (4), the top of the spin held (6), the fall, the catch behind the back held (10), twirl, settle
	holds: [8, 3, 8, 2, 5, 3, 12, 3, 4, 2, 14, 3, 6, 3, 8, 4],
} as const;

/**
 * round 2 lost tease (castbig/<who>_lose 15 + <who>_getup 12): the shock (2, peak 4), deflate, slump, the knee (10),
 * the sigh (12), a short hold (14); getup: look up (2), push up (4), pull the sword out (6), the shield slap (8), rest.
 */
export const CAST_SIGH = {
	lose: { sequence: Array.from({ length: 15 }, (_, i) => i), holds: [3, 2, 6, 2, 10, 3, 5, 3, 5, 3, 7, 3, 12, 3, 18] },
	getup: { sequence: Array.from({ length: 11 }, (_, i) => i + 1), holds: [3, 8, 3, 5, 3, 6, 3, 10, 3, 3, 6] },
} as const;
/** The small-win reaction on castbig/<who>_small: rest, the beat (fist / staff lifted), the follow-through. */
export const CAST_REACT = { sequence: [0, 1, 2, 0], holds: [3, 10, 12, 5] } as const;
/** by drawing count: 6 = with the in-betweens (K/B-small-1..3): rest, m, the beat, m, the follow-through, m */
const CAST_REACT_BY: Record<number, { sequence: readonly number[]; holds: readonly number[] }> = {
	3: CAST_REACT,
	6: { sequence: [0, 1, 2, 3, 4, 5, 0], holds: [2, 2, 8, 3, 10, 3, 4] },
	// round 2: crouch, the sword / staff swings round, the fist pump / slam (drawing 10) holds, the laugh, back
	15: { sequence: [...Array.from({ length: 15 }, (_, i) => i), 0], holds: [4, 2, 7, 2, 4, 2, 5, 2, 5, 2, 14, 3, 8, 3, 6, 4] },
};
export const castReact = (drawings: number) => CAST_REACT_BY[drawings] ?? CAST_REACT;

type Steps = { sequence: readonly number[]; holds: readonly number[] };

/**
 * The reels' spin (`watch`) on castbig/<who>_watch (12-05, "轉輪啟動時騎士的動作不要太短，很像在抽動": the spin used to
 * play the 0.5 s small reaction and cut to the idle on the stop). 4 drawings: rest, m, ready, ready breathing in.
 * `enter` goes into the ready pose, `loop` breathes on it while the reels run, `exit` goes back to rest; a cue that
 * comes while the figure is ready (the stop, a win) plays `exit` first.
 */
export const CAST_WATCH: Record<number, { enter: Steps; loop: Steps; exit: Steps }> = {
	4: {
		enter: { sequence: [0, 1, 2], holds: [3, 6, 0] },
		loop: { sequence: [2, 3], holds: [26, 26] },
		exit: { sequence: [2, 1, 0], holds: [6, 7, 4] },
	},
	// round 2: rest, m, dip (2), m, the wide stance (4), m, settle (6), m, ready A (8), m, m, ready B (11)
	12: {
		enter: { sequence: [0, 1, 2, 3, 4, 5, 6, 7, 8], holds: [2, 2, 5, 2, 3, 2, 5, 3, 0] },
		loop: { sequence: [8, 9, 10, 11, 10, 9], holds: [14, 6, 6, 18, 6, 6] },
		exit: { sequence: [8, 7, 6, 5, 4, 3, 2, 1, 0], holds: [3, 2, 2, 2, 2, 2, 3, 2, 3] },
	},
	3: {
		enter: { sequence: [0, 1], holds: [6, 0] },
		loop: { sequence: [1, 2], holds: [26, 26] },
		exit: { sequence: [1, 0], holds: [10, 4] },
	},
};

/**
 * The dash finish uses the big sheet up to the peak and straight back down.
 * 12 / 17 drawings = with the in-betweens.
 */
const CAST_CHEER: Record<number, Steps> = {
	// round 2: crouch, take-off, the jump (6), landing, the sword swing toward the board (12), down
	30: { sequence: [0, 1, 2, 3, 4, 5, 6, 7, 8, 11, 12, 13, 14, 15, 0], holds: [3, 3, 7, 2, 3, 2, 14, 3, 6, 3, 8, 3, 3, 5, 4] },
	12: { sequence: [0, 1, 2, 3, 4, 5, 6, 10, 11, 0], holds: [3, 3, 7, 2, 2, 2, 18, 9, 5, 5] },
	17: { sequence: [0, 1, 2, 3, 4, 5, 6, 10, 11, 0], holds: [3, 3, 7, 2, 2, 2, 18, 9, 5, 5] },
	7: { sequence: [0, 1, 2, 3, 6, 0], holds: [5, 9, 4, 18, 12, 5] },
	10: { sequence: [0, 1, 2, 3, 6, 0], holds: [5, 9, 4, 18, 12, 5] },
};
export const castCheer = (drawings: number): Steps =>
	CAST_CHEER[drawings] ?? { sequence: Array.from({ length: drawings }, (_, i) => i), holds: Array.from({ length: drawings }, () => 5) };

/** a sheet with a drawing count that has no table yet plays on this even hold */
const FALLBACK_HOLD = 5;

/** The play order for `who` with `drawings` drawings (drawing indices; 0..n-1 unless the sheet sets one). */
export const castBigSequence = (who: CastWho, drawings: number, variant: CastBigVariant = 'high'): readonly number[] =>
	(variant === 'low' ? CAST_BIG[who]?.low?.sequence[drawings] : undefined) ??
	CAST_BIG[who]?.sequence?.[drawings] ??
	Array.from({ length: drawings }, (_, i) => i);

/** The hold table for `who` with `drawings` drawings: one entry per step of castBigSequence. */
export const castBigHolds = (who: CastWho, drawings: number, variant: CastBigVariant = 'high'): readonly number[] =>
	(variant === 'low' ? CAST_BIG[who]?.low?.holds[drawings] : undefined) ??
	CAST_BIG[who]?.holds[drawings] ??
	castBigSequence(who, drawings, variant).map(() => FALLBACK_HOLD);

/** Step of the play order shown `frame` frames after the start; `holds.length` once it is over. */
export const castBigDrawingAt = (holds: readonly number[], frame: number): number => {
	let acc = 0;
	for (let i = 0; i < holds.length; i++) {
		acc += holds[i];
		if (frame < acc) return i;
	}
	return holds.length;
};

/** Whole sequence in seconds. */
export const castBigDuration = (holds: readonly number[]): number => holds.reduce((a, b) => a + b, 0) / CAST_BIG_FPS;
