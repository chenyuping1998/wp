/**
 * Presentation times in seconds, normal and turbo side by side. Turbo keeps ~0.6-0.8 of the beats a player waits
 * for; spinning and replays run faster. What moves on the music is counted in beats where it is played: the reels in
 * reelBeat.ts, the lines in WinLines, the number and the big win in Win, the houses in HouseStage.
 */
export const REF_TIMING = {
	// ── wins ────────────────────────────────────────────────────────────────
	lines: {
		hold: { normal: 0.45, turbo: 0.2 },
	},
	/** the big-win screen goes */
	bigWin: { close: 0.25 },

	// ── round ───────────────────────────────────────────────────────────────
	roundDelay: {
		hasWin: { normal: 0.4, turbo: 0.28 },
		// turbo no-win was 0 (the reference): the board was gone before it could be read
		// (Stone 2026-11-15) — it now stands half a second
		noWin: { normal: 0.4, turbo: 0.5 },
	},
	/** free games: the board stands this long before the next spin (turbo only; same reason) */
	freeSpinGap: { normal: 0, turbo: 0.45 },
} as const;

type Pair = { normal: number; turbo: number };

/** A normal/turbo pair, in seconds, for the current turbo setting. */
export const pick = (pair: Pair, turbo: boolean) => (turbo ? pair.turbo : pair.normal);
