/**
 * Side characters' big reaction (the `winBig` cue): a hand-drawn sequence that
 * stands in for the rig's own `win_big` clip (2026-11-15, approved review
 * video new-games/bounty-blade/art/2026-11-15-orders/review/big_reactions_15.mp4).
 *
 * The drawings (static/assets/cast43/bigwin/<who>_win_big.{json,webp}) are in
 * RIG orientation (looking toward rig +x, like the rigs) and every frame's
 * `anchor` is the point between the feet on the ground line. They are drawn in
 * the rig's own mirrored view (CastSpine.svelte), the anchor on skeleton (0, 0).
 * Drawing 0 is the rig's rest drawing; after the last drawing the rig comes back
 * at idle t = 0 (the 15th drawing of the review video is the rig itself).
 *
 * Atlas coordinates below are atlas px relative to the anchor, x toward rig +x
 * (toward the board once mirrored), y UP.
 */
import type { CastWho } from './castRig43';

export const CAST_BIG_FPS = 60;

/**
 * Placement (2026-11-15). 'fit' counts the drawings' reach in the band placement,
 * 'clip' keeps the rig's own extents and lets the band mask cut the reach.
 * - ronin, 'fit': the redrawn reaction (round E2: the blade goes UP) is never
 *   wider than his rest pose, so this costs no size; it only makes the raised
 *   sword count against the height limits (nothing above him is covered).
 * - kunoichi, 'clip' (Stone, round E): counting her throw would shrink her 26 %;
 *   she keeps her size, the arm is cut at the frame edge and the kunai only
 *   glints there (no room to fly).
 */
export const CAST_BIG_PLACE: Record<CastWho, 'clip' | 'fit'> = { ronin: 'fit', kunoichi: 'clip' };

/** Skeleton units per atlas px (fit of the rig's rest drawing to drawing 0). */
export const CAST_BIG_UNITS_PER_PX: Record<CastWho, number> = { ronin: 2.572, kunoichi: 2.02 }; // kunoichi atlas exported at 0.75 (2.525 × 0.6 / 0.75) so 1920 does not upscale it

/**
 * Measured correction after the in-game overlay check (rig idle t = 0 vs drawing 0,
 * qa/1115e/overlay): skeleton units added to the anchor (y up) and a scale factor.
 */
export const CAST_BIG_FIT: Record<CastWho, { dx: number; dy: number; scale: number }> = {
	ronin: { dx: 0, dy: 0, scale: 1 },
	// 1920x1080: drawing 0 stood 1 px toward the screen edge and its head 3 px high
	kunoichi: { dx: 2.3, dy: 0, scale: 0.995 },
};

/**
 * Frames (at CAST_BIG_FPS) each drawing is held, by the number of drawings in the
 * atlas (never hard-code the count elsewhere). After the last hold the rig is back.
 * ronin: hands to the hilt, one-stroke draw straight up, sword raised, salute
 * (hold), flick down, sheathe (~1.40 s);
 * kunoichi: head snap, wind-up, throw, follow-through, fresh kunai, spin, rest (~1.30 s).
 */
export const CAST_BIG_HOLD: Record<CastWho, Record<number, readonly number[]>> = {
	// round E2: a long anticipation on "hands on the hilt" (2), the draw itself
	// (3, 4) one frame each under the draw flash, the salute (8) held
	ronin: { 14: [10, 4, 12, 1, 1, 2, 3, 2, 24, 3, 8, 4, 6, 4] },
	kunoichi: { 14: [8, 4, 6, 4, 8, 2, 3, 2, 8, 4, 6, 4, 14, 5] },
};
/** a sheet with a drawing count that has no table yet plays on this even hold */
const FALLBACK_HOLD = 5;

/** The hold table for `who` with `drawings` drawings. */
export const castBigHolds = (who: CastWho, drawings: number): readonly number[] =>
	CAST_BIG_HOLD[who][drawings] ?? Array.from({ length: drawings }, () => FALLBACK_HOLD);

/** Index of the drawing shown `frame` frames after the start; `holds.length` once it is over. */
export const castBigDrawingAt = (holds: readonly number[], frame: number): number => {
	let acc = 0;
	for (let i = 0; i < holds.length; i++) {
		acc += holds[i];
		if (frame < acc) return i;
	}
	return holds.length;
};

/** Frame on which drawing `index` first shows. */
export const castBigFrameOf = (holds: readonly number[], index: number): number => holds.slice(0, index).reduce((a, b) => a + b, 0);

/** Whole sequence in seconds. */
export const castBigDuration = (holds: readonly number[]): number => holds.reduce((a, b) => a + b, 0) / CAST_BIG_FPS;

/**
 * Code effects, never drawn into the art; measured on the 14-drawing sheets and
 * applied only to a sheet with that many drawings. Everything stays inside the
 * side band (CastSpine.svelte clamps to the band's inner edge).
 */
export type CastBigDraw = {
	kind: 'draw';
	/**
	 * The draw as one stroke: a steel-white crescent along the blade tip's path
	 * from the scabbard mouth at the hip, bowing toward the board, up to the tip
	 * of the raised sword (atlas px, y up; a smooth curve through these points,
	 * the first one is the scabbard mouth on the "hands on the hilt" drawing).
	 */
	path: readonly (readonly [number, number])[];
	/** share of the path drawn while each drawing shows (the head follows the tip) */
	grow: Record<number, number>;
	/** the swing's centre (atlas px): the crescent's body trails on the far side of the path from it */
	pivot: readonly [number, number];
	/** widest part of the crescent, atlas px */
	width: number;
	/** full while the arc is drawing; fades over fadeFrames from the first frame of drawing `fadeFrom` */
	fadeFrom: number;
	fadeFrames: number;
	/**
	 * white flash on the scabbard mouth / hilt from the first frame of `drawing`,
	 * an ellipse (radii atlas px) big enough to hide the two draw drawings, kept in the band
	 */
	flash: { drawing: number; frames: number; centre: readonly [number, number]; rx: number; ry: number };
	/** a sparkle on the blade tip when the salute lands */
	glint: { drawing: number; frames: number; at: readonly [number, number]; radius: number };
};
export type CastBigKunai = {
	kind: 'kunai';
	/** drawing where the arm is straight out and the hand open */
	release: number;
	/** the open hand (atlas px, y up): the kunai leaves from here */
	hand: readonly [number, number];
	/** flight time in frames (~0.15 s) and the drop over the flight (atlas px) */
	flightFrames: number;
	drop: number;
	/** kunai length (ring and ribbon included) matching the kunai drawn in her hand, atlas px */
	length: number;
	/** the glint where it vanishes, at the band's inner edge: frames and radius (atlas px) */
	glintFrames: number;
	glintRadius: number;
};
export type CastBigFx = CastBigDraw | CastBigKunai;

export const CAST_BIG_FX: Record<CastWho, { drawings: number; fx: CastBigFx }> = {
	ronin: {
		drawings: 14,
		// measured on the round-E2 sheet: scabbard mouth on drawing 2, blade tips on
		// drawings 4 (blade vertical at the chest), 5 (beside the hat), 6 (raised), 8 (salute)
		fx: {
			kind: 'draw',
			path: [
				[37, 285],
				[68, 360],
				[57, 445],
				[40, 559],
				[3, 599],
			],
			grow: { 3: 0.45, 4: 0.5, 5: 0.75, 6: 1 },
			pivot: [-15, 420],
			width: 20,
			fadeFrom: 7,
			fadeFrames: 14,
			flash: { drawing: 3, frames: 3, centre: [28, 335], rx: 135, ry: 190 },
			glint: { drawing: 8, frames: 10, at: [6, 586], radius: 24 },
		},
	},
	kunoichi: {
		drawings: 14,
		// atlas px of the 0.75 export (the 0.6 values × 1.25)
		fx: { kind: 'kunai', release: 6, hand: [256, 528], flightFrames: 9, drop: 12.5, length: 87.5, glintFrames: 10, glintRadius: 25 },
	},
};

/** The effect for a sheet of `drawings` drawings, or null when the sheet is not the measured one. */
export const castBigFx = (who: CastWho, drawings: number): CastBigFx | null =>
	CAST_BIG_FX[who].drawings === drawings ? CAST_BIG_FX[who].fx : null;
