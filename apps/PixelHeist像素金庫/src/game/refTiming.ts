/**
 * Presentation times in seconds, normal and turbo side by side. Turbo keeps ~0.6-0.8 of the beats a player waits
 * for (score preview, big-win climb); spinning and replays run faster. Reel cadence and the tease are in constants.ts;
 * the vault room's own beats are in HoldSpinStage.
 */
export const REF_TIMING = {
	// ── score preview (SPEC §0 ④): the frame lights up once the reels stop ──
	scorePreview: { normal: 1.7, turbo: 1.4 },

	// ── wins ────────────────────────────────────────────────────────────────
	lines: {
		/** a line grows across the board */
		grow: { normal: 0.45, turbo: 0.22 },
		hold: { normal: 0.45, turbo: 0.2 },
		/** a second symbol's lines start this much later */
		nextSymbol: { normal: 0.3, turbo: 0.15 },
	},
	/** 10x-25x: the number in the middle of the board */
	boardNumber: { count: 1.5, hold: 0.7, turboCount: 1.1, turboHold: 0.5 },
	/** >= 25x: each big-win level, the final hold, the close */
	bigWin: { level: 3.0, hold: 1.0, close: 0.25, turboLevel: 2.2, turboHold: 0.8 },

	// ── HOLD & SPIN ──────────────────────────────────────────────
	enter: { flash: 1.0, },

	// ── round ───────────────────────────────────────────────────────────────
	roundDelay: {
		hasWin: { normal: 0.4, turbo: 0.28 },
		// turbo no-win was 0 (the reference): the board was gone before it could be read
		// (Stone 2026-11-15) — it now stands half a second
		noWin: { normal: 0.4, turbo: 0.5 },
	},
	/** HOLD & SPIN: the board stands this long before the next respin (turbo only; same reason) */
	freeSpinGap: { normal: 0, turbo: 0.45 },
} as const;

type Pair = { normal: number; turbo: number };

/** A normal/turbo pair, in seconds, for the current turbo setting. */
export const pick = (pair: Pair, turbo: boolean) => (turbo ? pair.turbo : pair.normal);
