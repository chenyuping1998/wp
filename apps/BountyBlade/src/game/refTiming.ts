/**
 * Every presentation time constant outside the DUEL (which lives in
 * duelTimeline.ts), in seconds, from SPEC §2 and design/FRONTEND_BRIEF_1114.md.
 * Normal and turbo values side by side. The reference speeds the whole
 * presentation up 2.0-2.65x in turbo; Stone (2026-11-15) overrode that for the
 * beats a player waits for: "turbo should still perform what the player is
 * waiting for, not just speed everything up" (house-rules A7). So the score
 * preview, the multiplier slam / flip, the throws, the DUEL and the big-win
 * climb keep ~0.6-0.8 of their normal length; spinning and replays stay fast.
 *
 * Reel stop cadence and the scatter tease are in constants.ts (they set the
 * reel engine's padding).
 */
export const REF_TIMING = {
	// ── VOLLEY (fireReel), relative to all reels stopped ─────────────────────
	volley: {
		/** the FIRE cell grows into the whole reel */
		expandAt: { normal: 0.2, turbo: 0.1 },
		expand: { normal: 0.25, turbo: 0.12 },
		/** flame frame round the reel, after the expand started */
		frameAt: { normal: 0.6, turbo: 0.25 },
		/** the multiplier slams in this long after the reel expanded */
		multiplierAt: { normal: 1.37, turbo: 0.95 },
		/** first throw after the multiplier */
		firstThrow: { normal: 1.0, turbo: 0.6 },
		/** one throw every */
		throwEvery: { normal: 0.4, turbo: 0.3 },
		/** knife flight, part of throwEvery */
		flight: { normal: 0.26, turbo: 0.2 },
		/** lines are drawn this long after the last throw */
		linesAfter: { normal: 0.4, turbo: 0.2 },
	},

	// ── SLASH (duelReel KILL) ───────────────────────────────────────────────
	slash: {
		/** the first KILL reel grows this long after the reels stop */
		expandAt: { normal: 0.4, turbo: 0.2 },
		expand: { normal: 0.22, turbo: 0.11 },
		/** the multiplier flips up from below, after the reel expanded */
		multiplierAt: { normal: 2.42, turbo: 1.7 },
		flip: { normal: 0.3, turbo: 0.24 },
		/** the next KILL starts this long after the multiplier */
		next: { normal: 0.56, turbo: 0.28 },
	},

	// ── DUEL (duelReel VS): swirl first, then duelTimeline.ts (turbo: turboSpeed) ──
	duel: {
		swirl: 0.2,
		/** the reference runs it 2.65x; Stone 2026-11-15: "turbo DUEL a little slower" */
		turboSpeed: 1.8,
		/** two DUELs: a short gap between them */
		gap: { normal: 0.2, turbo: 0.08 },
	},

	// ── a landed FIRE / VS / KILL is shown off before its reel expands (Stone 2026-11-16) ──
	specialReveal: { normal: 0.75, turbo: 0.6 },

	// ── score preview (SPEC §0 ④): the frame burns before any reel feature ──
	scorePreview: { normal: 1.7, turbo: 1.4 },

	// ── wins ────────────────────────────────────────────────────────────────
	lines: {
		/** a line grows across the board */
		grow: { normal: 0.45, turbo: 0.22 },
		/** the amount sits on the line, then the volley ends */
		hold: { normal: 0.45, turbo: 0.2 },
		/** a second symbol's lines start this much later */
		nextSymbol: { normal: 0.3, turbo: 0.15 },
	},
	/** 10x-25x: the number in the middle of the board */
	boardNumber: { count: 1.5, hold: 0.7, turboCount: 1.1, turboHold: 0.5 },
	/** >= 25x: each big-win level, the final hold, the close */
	bigWin: { level: 3.0, hold: 1.0, close: 0.25, turboLevel: 2.2, turboHold: 0.8 },

	// ── free games (SPEC §2.6) ──────────────────────────────────────────────
	enter: { flash: 1.0, fly: 0.6, transition: 1.2 },
	retriggerFly: 0.7,
	/** SLASH SPIN unlock, relative to the board's win presentation end */
	unlock: { panelIn: 0.4, hold: 2.0, panelOut: 0.4, counter: 0.4, fireLine: 0.8 },
	/** each of the six meter pips counting down */
	meterPip: 0.55,

	// ── round ───────────────────────────────────────────────────────────────
	roundDelay: {
		hasWin: { normal: 0.4, turbo: 0.28 },
		// turbo no-win was 0 (the reference): the board was gone before it could be read
		// (Stone 2026-11-15) — it now stands half a second
		noWin: { normal: 0.4, turbo: 0.5 },
	},
	/** free games: the landed board stands this long before the next free spin (turbo only; same reason) */
	freeSpinGap: { normal: 0, turbo: 0.45 },
} as const;

type Pair = { normal: number; turbo: number };

/** A normal/turbo pair, in seconds, for the current turbo setting. */
export const pick = (pair: Pair, turbo: boolean) => (turbo ? pair.turbo : pair.normal);
