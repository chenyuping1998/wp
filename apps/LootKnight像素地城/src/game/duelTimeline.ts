/**
 * DUEL reel presentation: one timeline for both endings.
 *
 * Seconds are measured from the moment the VS symbol starts to expand. The
 * shape follows the reference game's timing (expand, multipliers at +0.4 s,
 * white flash at +1.2 s, winner portrait near +2.9 s); the drawings are our
 * own: four 15-drawing actions exported by
 * new-games/bounty-blade/art/2026-11-13-duel-frames/review/export_duel_assets.py
 * into the source game's duel art folder (not shipped here; DuelReel is a road placeholder, 1123C) (2x game size, every frame anchored
 * on the planted foot / base point of the figure).
 *
 * Verified against the offline render (review/build_duel.py) that Stone
 * approved on 2026-11-14; change both together.
 */

export const DUEL_FPS = 60;

/** One reel at 1x: five 3:2 cells. The stage art is 2x. */
export const DUEL_REEL = { width: 224, height: 735, artScale: 0.5 } as const;

export const DUEL_TIME = {
	/** the cell grows into the whole reel */
	expand: 0.22,
	/** both multipliers slam in (the lower one 0.08 s later) */
	multipliers: 0.4,
	multiplierStagger: 0.08,
	multiplierPunch: 0.22,
	/** reel-wide white flash: hides the cut from the close-ups to the full figures */
	flash: 1.2,
	flashIn: 0.03,
	flashOut: 0.12,
	/** the winner's strike starts (the loser stands on drawing 1 until the cut) */
	strike: 1.25,
	/** the loser's multiplier fades from the cut */
	loserMultiplierFade: 0.25,
	/** after the fall the loser sinks out of his half */
	loserSink: 0.3,
	/** frames between the end of the fall and the winner portrait */
	portraitDelayFrames: 20,
	/** the winner portrait slides up over the whole reel */
	portraitIn: 0.18,
	portraitMultiplierDelay: 0.05,
	portraitMultiplierPunch: 0.3,
	/** how long the portrait holds before lines are drawn */
	portraitHold: 1.9,
	/** second flash and shake on the cut */
	cutFlash: 0.05,
	cutShake: 0.25,
	/** slash arc and cut line, in frames */
	slashFrames: 16,
} as const;

/** Frames (at DUEL_FPS) each drawing is held; the 15th drawing holds until the action ends. */
export const DUEL_STRIKE_HOLD = [5, 3, 3, 2, 2, 2, 2, 2, 2, 2, 2, 2, 16, 5] as const;
export const DUEL_FALL_HOLD = [9, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 6] as const;

/** Frames after the strike starts when the blade is free (drawing index 8): the cut. */
export const DUEL_CUT_FRAME = DUEL_STRIKE_HOLD.slice(0, 8).reduce((a, b) => a + b, 0);

/** The camera follows this share of the lunge, so only the blade breaks the reel frame. */
export const DUEL_TRACK = 0.75;

/** Where the figures stand inside their half of the reel (fractions of the half). */
export const DUEL_STAGE = {
	groundY: 0.95,
	/** overshoot of the landing drawing (drawing index 12): px at 2x, decay frames, frequency */
	overshoot: { px: 10, decay: 3.0, omega: 0.9 },
	/** stand-off close-ups: shear amplitude, shear period (s), breathing amplitude, period (s) */
	sway: { shear: 0.01, shearPeriod: 2.0, breathe: 0.004, breathePeriod: 2.6 },
} as const;

/** Index of the drawing shown `frame` frames after an action started. */
export const duelDrawingAt = (holds: readonly number[], frame: number): number => {
	let acc = 0;
	for (let i = 0; i < holds.length; i++) {
		acc += holds[i];
		if (frame < acc) return i;
	}
	return holds.length;
};

export type DuelWinner = 'top' | 'bottom';

/** top = the ronin wins (he strikes, the rival falls); bottom = the rival wins. */
export const DUEL_ACTIONS: Record<DuelWinner, { strike: string; fall: string; portrait: string }> = {
	top: { strike: 'ronin_strike', fall: 'rival_falls', portrait: 'victory_ronin' },
	bottom: { strike: 'rival_strike', fall: 'ronin_falls', portrait: 'victory_rival' },
};

/** Total length of the presentation in seconds, for the event handler to await. */
export const duelDuration = (): number => {
	const fall = DUEL_FALL_HOLD.reduce((a, b) => a + b, 0);
	const cut = DUEL_TIME.strike + DUEL_CUT_FRAME / DUEL_FPS;
	return cut + (fall + DUEL_TIME.portraitDelayFrames) / DUEL_FPS + DUEL_TIME.portraitHold;
};

/**
 * 12-02 整輪化 (Stone 問答「混合」: 對決＝兩位車手上下對峙, like the source's two figures). The race of
 * 1123D gives way to the two drivers: the driver (red side) in the top half, the rival (blue) in the bottom
 * half, each on a panel of its colour, from the expand to the decision; at the decision (the v8 freeze,
 * flash, shake and flag are kept, and nothing before it says who wins) the winner plays its hand-drawn big
 * reaction (castbig: cap raised / flag waved) and grows to fill the reel while the loser greys and slides out
 * of its half; before the handler's end the winner fades to the WILD road under the plate, so the lines read.
 * Every beat stays on duelTimeline's clock (duelDuration unchanged). Dev only: `?duel=cars` = the v8 race.
 */
export const DUEL_PEOPLE = {
	/** figures slide into their halves while the reel grows */
	enter: 0.3,
	/** height in the half / in the whole reel (share of it); ground line inset (units) */
	halfHeight: 0.84,
	/** in their halves the figures stand left of centre (share of the reel width) so each half's plate, top right,
	 *  never covers a face (portrait 12-02: the x15 plate sat on the driver's head); the winner centres as it grows */
	halfShift: 0.1,
	/** 0.84 (not 0.93): the raised cap / flag stays inside the reel (12-02 film: cut by the top edge at 0.93) */
	fullHeight: 0.84,
	groundInset: 6,
	/** winner grows / loser leaves, seconds after the decision (+ start delay): first both act in their halves
	 *  (the winner's big reaction, the loser's hand-drawn reaction: castbig/<who>_lose, art/2026-12-02-duel-lose),
	 *  then the loser greys out of its half while the winner takes the reel, ready before the result beat */
	growDelay: 0.75,
	grow: 0.45,
	/** the loser's drawings 1.. of castbig/<who>_lose (0 = rest), frames at 60 fps from the decision, by drawing
	 *  count; the last drawing holds. 9 = with the in-betweens (K/B-lose-1..4): m, shock, m, stagger, m, deflated, m */
	// 15 = round 2 (drawings 1..14: shock, its peak, deflate, slump, the knee, the sigh, the last held)
	loseHolds: { 5: [8, 8, 10], 9: [3, 6, 3, 6, 3, 8, 3], 15: [2, 3, 2, 6, 2, 3, 2, 3, 2, 5, 2, 6, 2, 30] } as Record<number, readonly number[]>,
	/** round 2 duel attack (castbig/<who>_duel, 16 drawings, the hit on drawing 8): steps from the wind-up; the
	 *  first nine end exactly at the decision, the rest land into the victory pose (15), held */
	attackHolds: [3, 2, 3, 2, 3, 2, 4, 2, 2, 5, 2, 4, 2, 4, 2, 2] as readonly number[],
	loserTint: 0x7a7f88,
	/** the winner gives the reel back to the WILD road this long before the handler's end */
	fadeBefore: 0.4,
	fade: 0.3,
	/** half panels: colours and alpha over the road */
	panelAlpha: 0.62,
	/** tension between the flash and the decision: x jitter (units) */
	jitter: 1.6,
	/** breathing: scale.y amplitude and period. Loot Knight 12-05: 0 — a fractional y scale makes uneven pixel rows (brief §0-1); the idle breath is drawn */
	breathe: { amp: 0, period: 2.4 },
} as const;

/**
 * Loot Knight 12-05 (user: 對決的動畫效果拿動畫庫的資源來做): pixel effects from wp/library/pixelfx, packed by
 * design/build_duel_fx.py at 15 fps. `size` = art pixels of the effect per art pixel of the figure (the effects
 * are made for ~40 px characters, ours are 145), always a whole number so the pixels stay square and even.
 * Times are duel seconds from the decision (negative = before it).
 */
export const DUEL_FX = {
	fps: 15,
	/** both stances, from the slide-in to the decision: the knight's holy shield, the boss's curse */
	aura: { from: 0.3, alpha: 0.55, fadeOut: 0.1, size: 2 },
	/** the clash: a heavy cleave whose impact frame (5 at 15 fps) lands on the decision, over the seam */
	clash: { impactFrame: 5, size: 2, anchor: { x: 0.56, y: 0.78 } },
	/** the loser: the boss goes up in a puff, the knight takes a blunt hit (chest height, art px above the feet) */
	loser: { at: 0.05, size: 3, chest: 70 },
	/** the winner, behind it once it starts to take the reel, looping until the next spin: the knight's sunburst
	 *  behind his chest; the boss's eclipse corona behind his head (12-05: was a one-shot dark explosion) */
	winner: { size: 2, chest: 75, alpha: 0.85 },
	winnerBoss: { size: 1.5, chest: 112, alpha: 0.9 },
} as const;

/** false only in the dev build with ?duel=cars */
export const duelPeopleOn = (): boolean => {
	if (!import.meta.env.DEV || typeof window === 'undefined') return true;
	return new URLSearchParams(window.location.search).get('duel') !== 'cars';
};
