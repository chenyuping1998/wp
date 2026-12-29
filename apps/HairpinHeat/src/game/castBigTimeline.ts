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
// 16 drawings: 14 = a quarter drawing between the rest and the hand going up, 15 = one between the crouched last
// drawing and the standing rig (11-27 evening: the hand-back jumped ~15 px and the face changed in one frame)
const WAVE = [0, 14, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 9, 8, 9, 10, 11, 12, 13, 15];
export const CAST_BIG: Partial<Record<CastWho, CastBigSheet>> = {
	driver: {
		key: 'hhCastBigDriver',
		unitsPerPx: 1.9759,
		// in-game overlay 11-27 (qa/review-1127/castcheck): drawing 0 stood 1 px left and 1 px high of the rig at 1920
		fit: { dx: 8, dy: -2, scale: 1 },
		place: 'clip',
		sequence: { 16: WAVE },
		holds: { 16: [5, 3, 3, 8, 3, 4, 3, 10, 3, 6, 3, 6, 3, 6, 3, 6, 4, 7, 4, 6] },
		peakS: 29 / 60,
	},
	rival: {
		key: 'hhCastBigRival',
		unitsPerPx: 2.0356,
		fit: { dx: 19, dy: 0, scale: 1 },
		place: 'clip',
		// 17 drawings: her wave stays on the outer side (r4 <-> r6): waved toward the board the cloth was cut off at the
		// frame edge; the ending plays her start backwards (flag tucked behind her back). 12..16 are the low wave.
		// 18 drawings: 17 = her empty hand coming back from behind her hip (the handle used to vanish on the rest drawing)
		sequence: { 18: [0, 1, 2, 3, 4, 5, 6, 7, 8, 7, 6, 7, 8, 9, 10, 11, 2, 17] },
		holds: { 18: [6, 4, 8, 3, 4, 3, 10, 3, 6, 3, 6, 3, 6, 4, 6, 3, 4, 5] },
		peakS: 28 / 60,
		// portrait free games (board frame) and TITLE CHASE landscape (lap meter): the flag waved in front of her
		low: {
			sequence: { 18: [0, 1, 2, 3, 4, 12, 13, 14, 15, 14, 13, 14, 15, 16, 10, 11, 2, 17] },
			holds: { 18: [6, 4, 8, 3, 4, 3, 8, 3, 6, 3, 6, 3, 6, 4, 6, 3, 4, 5] },
			peakS: 28 / 60,
		},
	},
};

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

// ── 12-09: the drivers' other hand-drawn moves ─────────────────────────────────────────────────────────────────
/**
 * Stone 12-09 (「角色手繪補齊」): besides the big reaction, each figure has a drawn WIN and a drawn TRIGGER move,
 * 8 keys each (new-games/hairpin-heat/art/2026-12-09-cast-moves/, review/keys_for_stone.jpg; drawing 0 = the rig's
 * rest drawing) + one in-between per pair once they are in (14 drawings). The sheets play exactly like CAST_BIG
 * (same placement, fit and hand-back to the rig's idle t = 0).
 *   win      driver: fist pump (a base-game line win of 1x-10x, no car / duel); rival: uppercut (free-game line wins)
 *   trigger  driver: goggles down, fist up, pull down, goggles back up (free games won);
 *            rival: goggles down, clap, goggles back up (free games extended)
 *            `holdAt` is the step the scatter tease holds on (drawing 2: the hand on the goggles, 12-09 B1)
 * fit = the 11-27 overlay-checked fit of the same rig (the rest drawing is the same assembled.png, placed the same way).
 */
export type DrawnMove = 'big' | 'win' | 'trigger';
export type CastDrawnSheet = CastBigSheet & {
	holdAt?: number;
	/** 12-16: the same play order on shorter holds (a base-game win under 1x, cue winShort) */
	short?: { holds: Record<number, readonly number[]> };
};

/** keys only (7: rest, k2..k7) until the in-betweens are in, then 14 (rest, m, k2, m, ... k7, m) */
const WIN_HOLDS = {
	7: [6, 10, 10, 14, 12, 10, 10],
	14: [4, 3, 5, 3, 5, 3, 10, 3, 10, 3, 6, 3, 5, 4],
} as const;
const DRIVER_TRIGGER_HOLDS = {
	7: [6, 12, 12, 18, 12, 12, 12],
	14: [4, 4, 8, 4, 8, 4, 14, 4, 10, 4, 10, 5, 8, 5],
	// 15 drawings: the 14 + drawing 14, the low version's own k3 -> k5 in-between (played only there)
	15: [4, 4, 8, 4, 8, 4, 14, 4, 10, 4, 10, 5, 8, 5],
} as const;
const RIVAL_TRIGGER_HOLDS = {
	7: [6, 12, 12, 10, 14, 12, 12],
	14: [4, 4, 8, 4, 8, 4, 6, 3, 10, 4, 8, 4, 8, 5],
} as const;
/**
 * 12-16 (Stone 「程式小改、用現有圖」, fifth rejection "Poor animations"): a base-game win under 1x (94 % of small
 * wins) used to get only the rig's nod while Sumo Monkey's figure throws a whole-body punch on every win. It now
 * plays the same fist pump, quicker: every drawing in the same order (no new jumps between drawings), the long
 * holds (the fist over the head, the grin) cut 10 -> 6 frames, the others to 3-4. 67 -> 54 frames, 1.12 -> 0.90 s.
 */
const WIN_SHORT_HOLDS = {
	7: [5, 8, 8, 10, 10, 8, 6],
	14: [4, 3, 4, 3, 4, 3, 6, 3, 6, 3, 4, 3, 4, 4],
} as const;
/** the tease holds on drawing k2: step 1 of the keys-only order, step 2 of the full one */
const HOLD_AT_K2 = { 7: 1, 14: 2, 15: 2 } as const;

export const CAST_DRAWN: Partial<Record<CastWho, Partial<Record<DrawnMove, CastDrawnSheet>>>> = {
	driver: {
		...(CAST_BIG.driver ? { big: CAST_BIG.driver } : {}),
		win: {
			key: 'hhCastWinDriver',
			unitsPerPx: 2.2409,
			fit: { dx: 8, dy: -2, scale: 1 },
			place: 'clip',
			holds: WIN_HOLDS,
			peakS: 30 / 60,
			short: { holds: WIN_SHORT_HOLDS },
		},
		trigger: {
			key: 'hhCastTriggerDriver',
			unitsPerPx: 2.1937,
			fit: { dx: 8, dy: -2, scale: 1 },
			place: 'clip',
			holds: DRIVER_TRIGGER_HOLDS,
			sequence: { 15: [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13] },
			peakS: 40 / 60,
			// under a ceiling (portrait: the board's frame right above his head) the fist thrown straight up (k4,
			// +11.5 % over his head) is left out, so he keeps the v3 size: goggles down, then the pull-down fist (k5);
			// with 15 drawings drawing 14 (its own k3 -> k5 in-between, fist at the shoulder) bridges the two
			low: {
				sequence: { 7: [0, 1, 2, 4, 5, 6], 14: [0, 1, 2, 3, 4, 8, 9, 10, 11, 12, 13], 15: [0, 1, 2, 3, 4, 14, 8, 9, 10, 11, 12, 13] },
				holds: { 7: [6, 12, 22, 14, 12, 12], 14: [4, 4, 8, 4, 16, 10, 4, 10, 5, 8, 5], 15: [4, 4, 8, 4, 8, 6, 10, 4, 10, 5, 8, 5] },
				peakS: 40 / 60,
			},
		},
	},
	rival: {
		...(CAST_BIG.rival ? { big: CAST_BIG.rival } : {}),
		win: { key: 'hhCastWinRival', unitsPerPx: 2.1712, fit: { dx: 19, dy: 0, scale: 1 }, place: 'clip', holds: WIN_HOLDS, peakS: 30 / 60 },
		trigger: {
			key: 'hhCastTriggerRival',
			unitsPerPx: 2.1526,
			fit: { dx: 19, dy: 0, scale: 1 },
			place: 'clip',
			holds: RIVAL_TRIGGER_HOLDS,
			peakS: 40 / 60,
		},
	},
};

/** a sheet's play order for `drawings` drawings (and variant) */
export const drawnSequence = (sheet: CastBigSheet, drawings: number, variant: CastBigVariant = 'high'): readonly number[] =>
	(variant === 'low' ? sheet.low?.sequence[drawings] : undefined) ?? sheet.sequence?.[drawings] ?? Array.from({ length: drawings }, (_, i) => i);
/** a sheet's hold table for `drawings` drawings (and variant): one entry per step of drawnSequence */
export const drawnHolds = (sheet: CastBigSheet, drawings: number, variant: CastBigVariant = 'high'): readonly number[] =>
	(variant === 'low' ? sheet.low?.holds[drawings] : undefined) ?? sheet.holds[drawings] ?? drawnSequence(sheet, drawings, variant).map(() => FALLBACK_HOLD);
/** a sheet's short hold table, when it has one that fits its play order */
export const drawnShortHolds = (sheet: CastDrawnSheet, drawings: number, variant: CastBigVariant = 'high'): readonly number[] | null => {
	const holds = sheet.short?.holds[drawings];
	return holds && holds.length === drawnSequence(sheet, drawings, variant).length ? holds : null;
};
/** the step a tease holds on for a trigger sheet of `drawings` drawings */
export const drawnHoldAt = (drawings: number): number => (HOLD_AT_K2 as Record<number, number>)[drawings] ?? Math.min(2, drawings - 1);
