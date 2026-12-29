import type { Paced } from './refTiming';

/**
 * The anticipation round (2026-12-08, Stone's choices in new-games/tunnel-teller/anticipation-1208/PROPOSALS.md,
 * 「Stone 12-08 決定」, and its mock/*.jpg). Every value here is OURS: no reference sample, a first choice to be
 * reviewed. refTiming.ts (the reference's own timing) is not changed by this round.
 *
 * Time added to a round: the RESPINS rescue (B1, 3 x rescueStep) and, from v21 (Stone 12-08), the pause before the
 * payout of a hand that turned an ore to ×10 or more (B3, bigOrePayDelay). Every other beat here plays inside a beat
 * that already exists (the upper row's stop, giveMultipliers' wait, the ores' turn, the tease's slow stops).
 * Turbo keeps each highlight at 0.75 of its length (house rule A7).
 */
export const ANTICIPATION = {
	// ── A1: a big pile (silver GOLDS x10-30, gold BULLION x50) in the BONUS upper row ──
	/** the pile's names in the upper row */
	bigPiles: ['GOLDS', 'BULLION'] as string[],
	/** the gold frame coming on as the row comes to rest (seconds) */
	pileFrameIn: 0.12,
	/** the light sweeping across the pile once it is framed; columns 0.05 s apart, inside the row's stop */
	pileSweep: 0.3,
	pileSweepStagger: 0.05,
	/** a big pile that really drops: its multiplier falls slowly and lands heavily (inside giveMultipliers' own
	 *  wait, giveBeam + coinRebound: 0.8 s normal, 0.55 s turbo) */
	pileFall: { normal: 0.55, turbo: 0.42 } as Paced,
	/** the board's hit as it lands (impact.ts kick strength, a highlight) */
	pileKick: 1.8,
	/** the red stamp ring with xN over the coin it lands on (seconds on screen); its xN lifts off after
	 *  pileStampText as the coin's own figure pops up inside the ring */
	pileStamp: 0.75,
	pileStampText: 0.32,

	// ── B1: the RESPINS countdown ──
	/** rescued at 1 or 0 left: the three lamps light one by one this far apart (the only added time: 3 steps) */
	rescueStep: { normal: 0.1, turbo: 0.075 } as Paced,
	/** the sparks after the third lamp (drawn only, nothing waits on it) */
	rescueTail: 0.4,
	/** the dark lamps' one blink as the last respin (0 left) starts */
	lastSpinBlink: 0.45,
	/** the board's small hit on the third lamp */
	rescueKick: 1.2,

	// ── B3: an ore turning xN, N >= bigOreFrom ──
	bigOreFrom: 10,
	/** the ore hangs nearly edge-on this long before its face shows (inside the turn: hand.flipEnd is not moved) */
	bigOrePause: { normal: 0.12, turbo: 0.09 } as Paced,
	/** v21 (Stone 12-08, the mock's pause): on a hand with a ×10+ ore the payout (the line wins, the ore prize, the
	 *  bar's counter: bookEventHandlerMap winInfo) starts this much later, so the plate's stamp (bigOreStamp) is over
	 *  before the pill shows. Adds this to every such hand; hands without a ×10+ ore keep their timing.
	 *  v22 (Stone 12-09): only hands whose ore prize is said on its own (no line win); with line wins the payout already
	 *  starts preLineWait after the turn, past the stamp, and keeps its v20 time. */
	bigOrePayDelay: { normal: 0.12, turbo: 0.09 } as Paced,
	/** where in its turn the ore hangs (0.5 = edge-on, the face shows from 0.5) */
	bigOreHangAt: 0.44,
	/** the value plate's stamp from the moment the face shows: [seconds, scale]; slams down at bigOreSlam (when
	 *  ore_big_reveal hits and the gold rays flare). v21: settles by 0.43 s (was 0.48) so that it is over before the
	 *  payout: the face shows coinFlip/2 + bigOrePause after the turn starts (0.37 s), the payout of an ore-only hand
	 *  at coinFlip + bigOrePayDelay + orePrizeAfterFlip (0.82 s); 0.37 + 0.43 = 0.80 s (turbo, keys x0.75: 0.66 / 0.79 s) */
	bigOreStamp: [
		[0, 1.7],
		[0.09, 1.22],
		[0.15, 1.34],
		[0.2, 1.3],
		[0.3, 1.3],
		[0.43, 1],
	] as [number, number][],
	bigOreSlam: 0.09,
} as const;

/** turbo keeps a highlight at this share of its length (house rule A7: 0.6-0.8) */
export const TURBO_HIGHLIGHT_PACE = 0.75;
