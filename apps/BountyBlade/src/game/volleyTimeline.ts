/**
 * VOLLEY reel presentation (the kunoichi throws, each throw turns one cell into a WILD).
 *
 * Seconds are measured from the moment the FIRE cell starts to grow into the whole
 * reel. The shape follows the reference game's timing (flame frame, multiplier 1.37 s
 * after the reel expanded, first throw 1.0 s after the multiplier, one throw every
 * 0.4 s, lines 0.4 s after the last throw); the drawings are our own, exported by
 * new-games/bounty-blade/art/2026-11-14-full-order/review/export_volley_assets.py into
 * static/assets/sprites/bountyBlade/volley (every frame anchored on the middle of the
 * base of the body; `meta.scale` already brings a standing figure to 441 px at 1x).
 *
 * `volley_in` has 8 key drawings today and 15 once the in-betweens are delivered:
 * the hold table is chosen by the number of frames in the sheet, never hard-code 8.
 */

export const VOLLEY_FPS = 60;

export const VOLLEY_TIME = {
	/** the cell grows into the whole reel */
	expand: 0.2,
	/** flame frame around the reel */
	flameFrame: 0.6,
	/** multiplier slams in on its plate (turbo 0.95); the fans open on the same beat */
	multiplier: 1.37,
	multiplierPunch: 0.22,
	/** first throw after the multiplier (turbo: 0.6) */
	firstThrow: 1.0,
	/** one throw every (turbo 0.3) */
	throwEvery: 0.4,
	/** the blade is in the air this long, then the cell bursts and shows WILD */
	flight: 0.1,
	burst: 0.18,
	/** lines are drawn this long after the last throw */
	afterLast: 0.4,
	/** she folds back to the crossed-fans drawing and holds it until the next spin */
	out: 0.4,
} as const;

// Turbo keeps the volley's beats readable (house-rules A7, Stone 2026-11-15: "turbo should still
// perform what the player waits for"): the reference's 0.52 / 0.4 / 0.2 s became 0.95 / 0.6 / 0.3 s.
export const VOLLEY_TIME_TURBO = { ...VOLLEY_TIME, multiplier: 0.95, firstThrow: 0.6, throwEvery: 0.3, flight: 0.08, burst: 0.14, afterLast: 0.3, out: 0.3 } as const;

/**
 * Entrance: frames (at VOLLEY_FPS) each drawing is held, last drawing holds until the first throw.
 * 8 drawings: kneel, rising, hands at holsters, blades drawn, reaching again, fans out (the
 * multiplier lands on this one), fans crossed, ready stance.
 */
export const VOLLEY_IN_HOLD_8 = [20, 12, 14, 14, 12, 12, 26] as const; // drawing 6 starts at 1.40 s
/** 15 drawings (key, in-between, key ...): the same beats, in-betweens take a third of each step. */
export const VOLLEY_IN_HOLD_15 = [16, 4, 8, 4, 10, 4, 10, 4, 8, 4, 8, 4, 22, 4] as const;

/** In turbo the entrance is played 1.45x faster (the fans-out drawing still lands by the 0.95 s multiplier). */
export const VOLLEY_TURBO_RATE = 1.45;

/**
 * One throw: drawing 0 is the ready stance (identical in `throw_right` and `throw_left`), then
 * drawings 1-3, then drawing 0 again. `hold` = frames of drawings 1, 2, 3. The blade leaves the
 * hand when drawing `release` appears: start the throw `lead` frames before the throw time
 * (volleyThrowAt) so that every blade leaves on the beat. Throws alternate right, left, right ...
 * `hand` = where the blade leaves, relative to the figure's anchor, px at 1x (measured on the
 * drawings; the right hand is on the viewer's left).
 */
export const VOLLEY_THROW = {
	right: { hold: [2, 4, 6], release: 1, lead: 0, hand: { x: -102, y: -260 } },
	left: { hold: [3, 3, 6], release: 2, lead: 3, hand: { x: 109, y: -177 } },
} as const;
/** She leans into each throw: px at 1x toward the target side, decays over `frames`. */
export const VOLLEY_THROW_LEAN = { px: 5, frames: 12 } as const;

export const VOLLEY_STAGE = {
	/** ground line inside the reel (fraction of the reel height) */
	groundY: 0.86,
	/** multiplier plate centre (fraction of the reel height); the number sits on the plate, never on the figure */
	multiplierY: 0.13,
	/** idle on the ready stance: breathing scale amplitude and period */
	breathe: { amount: 0.006, period: 2.0 },
	/** projectile sprite: fx/kunai_side.png (points right), drawn 78 px long at 1x */
	bladeLength: 78,
	/** burst on the cell: fx/impact_star.png scales 0.4 -> 1.15 -> 0 with 3-5 fx/splinter_*.png flying out */
	impactScale: [0.4, 1.15] as const,
} as const;

/** Drawing index of the entrance at `frame` frames after the reel expanded. */
export function volleyInDrawingAt(frame: number, drawings: number, rate = 1): number {
	const hold = drawings >= 15 ? VOLLEY_IN_HOLD_15 : VOLLEY_IN_HOLD_8;
	let f = frame * rate;
	for (let i = 0; i < hold.length && i < drawings - 1; i++) {
		if (f < hold[i]) return i;
		f -= hold[i];
	}
	return drawings - 1;
}

/** Drawing index (0-3) of a throw at `frame` frames after the animation started. */
export function volleyThrowDrawingAt(frame: number, side: 'right' | 'left'): number {
	let f = frame;
	const hold = VOLLEY_THROW[side].hold;
	for (let i = 0; i < hold.length; i++) {
		if (f < hold[i]) return i + 1;
		f -= hold[i];
	}
	return 0;
}

/** Seconds from the reel's expansion to the moment throw `index` (0-based) leaves the hand. */
export function volleyThrowAt(index: number, turbo = false): number {
	const t = turbo ? VOLLEY_TIME_TURBO : VOLLEY_TIME;
	return t.expand + t.multiplier + t.firstThrow + index * t.throwEvery;
}

/** Whole presentation of one VOLLEY reel with `throws` throws, up to the moment lines may be drawn. */
export function volleyDuration(throws: number, turbo = false): number {
	const t = turbo ? VOLLEY_TIME_TURBO : VOLLEY_TIME;
	return volleyThrowAt(Math.max(0, throws - 1), turbo) + t.flight + t.afterLast;
}
