import { stateBet } from 'state-shared';

/**
 * Presentation timing, in seconds.
 *
 * Every value is the reference timing the approved spec adopts (SPEC §2 and the
 * timing notes it points to). Values marked MEASURED are gaps measured on the
 * reference recordings that no named constant explains; values marked OURS have
 * no reference sample (the rule itself is ours) and are a first choice to be
 * reviewed with the art. Turbo keeps the reference's turbo values, except the
 * two-dynamite tease, which house rule A7 keeps at 0.7 of normal (the reference
 * drops it to 0).
 */
export type Paced = { normal: number; turbo: number };
export const paced = (value: Paced) => (stateBet.isTurbo ? value.turbo : value.normal);
export const ms = (seconds: number) => Math.round(seconds * 1000);

export const TIMING = {
	reel: {
		/** px per ms on a 160px cell (reference reel speed 3200 px/s) */
		speed: 3.2,
		/** spin press to the first stop starting */
		spinToStop: { normal: 0.6, turbo: 0 } as Paced,
		/** gap between reel stops. Not in the reference config; MEASURED on the reference recording (five hands:
		 *  first reel at rest ~1.0 s, last ~2.45 s after the spin starts -> 0.36 a reel); 7 cells = 0.35 s.
		 *  (0.3 was the reference replay tool's guess, used until 2026-11-28.) */
		stopGap: 0.35,
		/** extra spin on each reel after two dynamite (reference 1.0 / turbo 0; house rule A7 keeps 0.7) */
		teaseExtra: { normal: 1.0, turbo: 0.7 } as Paced,
		/** stop rebound: overshoot 0.2 cell at 0.085 s, back at rest at 0.25 s (the reference curve).
		 *  The reel engine reaches the overshoot at full speed (~0.01 s), so the way back takes the
		 *  rest of the curve: 0.24 s (was 0.165 until 2026-11-28, a 0.175 s rebound in all). */
		bounceCells: 0.2,
		bounceBack: 0.24,
	},
	base: {
		stopToNext: { normal: 0.4, turbo: 0.3 } as Paced,
		preLineWait: { normal: 0.4, turbo: 0.3 } as Paced,
		symbolAnim: 1.0,
		closeScoreAndLine: 0.7,
		coinFlip: 0.5,
		sackForecast: 1.0,
		/** an ore board that pays nothing */
		coinNoWinTail: 0.2,
		/** One base hand overlaps its beats; the constants above keep their lengths and these place
		 *  them (all from the reels coming to rest). MEASURED against the reference's per-hand cycles
		 *  (1,000 reference hands, medians by kind; seven recorded hands frame by frame):
		 *   - the ores turn at once; the sack's forecast runs from the moment the ores show their
		 *     faces (half way through the turn), or, with no ore on the board, ends 0.25 s after the
		 *     reels rest (it starts 0.75 s before them);
		 *   - line wins start preLineWait after the last of those beats; an ore prize with no line win
		 *     starts orePrizeAfterFlip after the turn (recorded hand: the turn ends, the prize is said 0.25 s later);
		 *   - each presentation is symbolAnim: the score and the lines show closeScoreAndLine, then the
		 *     winning cells keep their frames postPlayAnimationForScoreLine (recorded hand: lines and
		 *     "50" 16.05-16.75 s, frames to 17.1 s); the next hand may start when it ends, and never
		 *     sooner than stopToNext after the rest. */
		postPlayAnimationForScoreLine: 0.3,
		sackForecastAtTurnFraction: 0.5,
		sackForecastLeadNoOres: 0.75,
		orePrizeAfterFlip: 0.2,
	},
	spark: {
		/** the board holds with two dynamite glowing */
		hold: 1.2,
		/** the comet's arc to the target cell */
		fly: 0.4,
		/** the dynamite pops in: scale keys [t, scale], alpha 0 -> 1 over fadeIn */
		pop: 0.5,
		popKeys: [
			[0, 0.1],
			[0.133, 1.3],
			[0.25, 0.9],
			[0.35, 1.15],
			[0.433, 0.98],
			[0.5, 1.0],
		] as [number, number][],
		popFadeIn: 0.133,
	},
	entry: {
		/** third dynamite lands -> glow ends */
		glow: 3.5,
		toPanel: 0.7,
		/** Out has a 0.77 s invisible tail; with this gap the board alone shows
		 * for about 0.9 s before the filmed scene crossfades in. */
		panelToTransition: 0.13,
	},
	panel: {
		in: 1.67,
		out: 1.67,
		/** Auto START from spawn: finish the 1.67 s in, then count down 3 s.
		 * The visible part of out adds about 0.9 s. START skips the wait. */
		autoStart: 4.67,
		/** Settlement loop before auto BACK: in 1.67 + this + the out until the film covers it
		 *  (about 0.85) is the recorded ~5.3-5.4 s on screen. BACK skips the wait. */
		settlementLoop: 2.7,
		/** MEASURED (two reference recordings): the board stands still 1.3 s after the big win (or the flash)
		 *  has gone before the settlement panel comes in */
		settlementDelay: 1.3,
		/** The return film starts 0.55 s into the panel's out (as the panel shrinks away; the
		 *  recorded film starts as the panel vanishes) and fades in over it: the out has
		 *  this long left. Big win gone -> base board ~9.7 s (recorded ~9.85). */
		returnUnderPanelOut: 1.12,
	},
	transition: {
		toBonus: 6.5,
		toBonusSwitch: 3.25,
		/** the BONUS board and its first round start this far into the transition (MEASURED 4.3) */
		toBonusFirstRound: 4.3,
		toBase: 3.77,
		toBaseSwitch: 1.5,
		/** Into the BONUS, staged like the reference film (one camera move: launch, the camera
		 *  following, white, the destination pulled back into view). Seconds into the 6.5. */
		entry: {
			/** the film cuts in over the board (the reference cuts in about 0.2 s) and, once the
			 *  vault plate has pulled back to the game's own, fades to reveal the board */
			film: [[0, 0], [0.25, 1], [4.0, 1], [4.5, 0]] as [number, number][],
			/** the miner's fuse is lit, he points and the spark leaves it, into the tunnel */
			fuseLit: 0.2,
			pointAt: 0.3,
			throwAt: 0.9,
			sparkIn: 1.9,
			/** camera zoom on the mine as it follows the spark in */
			pushIn: [[0, 1.06], [0.9, 1.12], [1.9, 1.55], [2.55, 1.85], [3.25, 2.05]] as [number, number][],
			tunnelGlow: [[1.75, 0], [2.0, 0.6], [2.35, 0.4], [2.55, 1], [2.7, 0]] as [number, number][],
			blastAt: 2.55,
			blastGrow: 0.7,
			shake: [[2.5, 0], [2.6, 0.022], [3.2, 0.008], [3.6, 0]] as [number, number][],
			/** white: full from 3.05 to 3.45 (the swap is at 3.25), gone as the first round starts */
			white: [[2.7, 0], [3.05, 1], [3.45, 1], [4.2, 0]] as [number, number][],
			/** the vault plate pulls back from this zoom to the game's own (1) */
			pullBackFrom: 1.75,
			pullBack: 1.15,
			smokeClear: 1.4,
		},
		/** Back to the mine (3.77, the swap at 1.5 under the white) */
		exit: {
			film: [[0, 0], [0.3, 1], [3.2, 1], [3.3, 0]] as [number, number][],
			pushInTo: 1.85,
			white: [[1.0, 0], [1.35, 1], [1.7, 1], [2.15, 0]] as [number, number][],
			pullBackFrom: 1.45,
			pullBack: 1.1,
			/** the paper fog rolling over the film and clearing onto the base board */
			fog: [[2.9, 0], [3.2, 0.92], [3.45, 0.92], [3.77, 0]] as [number, number][],
		},
	},
	bonus: {
		/** wait before round 1 (MEASURED: a first round with a drop is ~6 s) */
		firstRoundLead: 0.95,
		upperOut: 0.4,
		upperSwitch: 0.2,
		upperIn: 0.95,
		dim: 0.45,
		stopToNext: { normal: 0.4, turbo: 0.2 } as Paced,
		/** MEASURED (recorded rounds, frame by frame): the upper row runs 1.55 s; the lower grid's
		 *  open cells start spinning lowerSpinFrom after it stops and stop lowerSpinAfterUpper after
		 *  it, the last column last (the columns that bring nothing
		 *  dim dimAfterUpper after it); the round ends lowerSettle after the stop (a coin's rebound),
		 *  and the next round's row starts stopToNext + roundRemainder later. An empty round is
		 *  1.55 + 1.85 + 0.45 + 0.4 + 0.15 = 4.4 s, as recorded. */
		lowerSpinFrom: 0.5,
		lowerSpinAfterUpper: 1.85,
		dimAfterUpper: 0.35,
		lowerSettle: 0.45,
		roundRemainder: 0.15,
		keyFly: 0.85,
		/** MEASURED: a key round is +3.2 s, 0.85 of it the flight */
		unlock: 2.35,
		/** MEASURED (recorded drop rounds): a coin arrives by its cell stopping on a blank coin
		 *  (with the rebound), then the upper icon gives its multiplier down in giveBeam and the
		 *  number shows. Columns stop lowerStopStagger apart (OURS). */
		lowerStopStagger: 0.07,
		giveBeam: 0.3,
		coinRebound: { normal: 0.5, turbo: 0.25 } as Paced,
		giveMultSpacing: { normal: 0.1, turbo: 0.05 } as Paced,
		/** a silver or gold coin turns from copper after landing (61 frames) */
		coinUpgrade: 1.0,
		dropSettle: 0.3,
		potShow: 1.6,
		potFlySpacing: 0.1,
		potFly: 0.4,
		potCollect: 0.5,
		potWait: 0.5,
		potShowMult: 0.33,
		/** MEASURED: a 5-coin pot round is +4.2 s */
		potTail: 0.47,
		/** OURS: the teller drops into her cell like a sack */
		collectorLand: 1.6,
		collectorCollect: 1.5,
		/** OURS: inside collectorCollect, the coins leave this long after the beat starts, on her
		 *  palm's `throw` (the teller's gaze clip, started this far before its throw at 0.62) */
		collectorReach: 0.2,
		vaultOpen: 1.0,
		/** OURS: a vault adds its column */
		vaultCollect: 1.0,
		/** last round stops -> its tail (stopToNext + roundRemainder) -> the board stands endHold
		 *  -> the screen goes white over endFlash and the big win opens out of that white
		 *  (recorded BONUS ends: the count is already running while the screen is white) */
		endHold: 1.0,
		endFlash: 0.5,
		endFlashOut: 0.35,
	},
	/** This game's beats (SPEC §2, the reference recordings; OURS where the spec has no figure).
	 *  Turbo keeps every highlight at 0.6-0.8 of normal (house rule A7). */
	yacht: {
		/** a scatter pair slides one row down before the respin (SPEC: SC move 1.0 s) */
		scatterMove: { normal: 1.0, turbo: 0.7 } as Paced,
		/** the respin's cells: the first stops this long after the move, the rest stopGap a reel apart */
		respinFirstStop: { normal: 0.6, turbo: 0.3 } as Paced,
		/** the card hook: the pair glows, the card drops in (1.0), the board holds (1.0) (SPEC) */
		hookHold: { normal: 0.6, turbo: 0.45 } as Paced,
		hookDrop: { normal: 1.0, turbo: 0.75 } as Paced,
		hookAfter: { normal: 1.0, turbo: 0.7 } as Paced,
		/** the trigger glow before the feature's panel (SPEC: SC glow / transform ~2.2 s) */
		triggerGlow: { normal: 2.2, turbo: 1.6 } as Paced,
		/** the balloon pick: the player has countdown seconds to pop the first one (SPEC 10 s;
		 *  autoplay / replay / a resumed round wait autoCountdown), then the rest pop pickGap apart,
		 *  each prize showing reveal; the START panel follows afterPicks later */
		balloonCountdown: 10,
		balloonAutoCountdown: 1.2,
		balloonPickGap: { normal: 0.9, turbo: 0.65 } as Paced,
		balloonReveal: 0.6,
		/** last balloon -> START panel (SPEC §2.2: ~6.6 s, turbo 4.7): the unpicked balloons drift off and the
		 *  prizes won line up one by one in the middle. With only END picked there is nothing to show: short hold. */
		balloonAfterPicks: { normal: 6.6, turbo: 4.7 } as Paced,
		balloonAfterEndOnly: { normal: 1.2, turbo: 0.8 } as Paced,
		balloonSummaryLead: 0.9,
		balloonSummaryGap: 0.5,
		/** FREE GAME: one guest collected (SPEC ~1.2 s a guest); a tier-4 guest gets a spotlight
		 *  hold first (SPEC 0.6 s); the total then multiplies (level, hosts) and lands */
		collectPerGuest: { normal: 1.2, turbo: 0.85 } as Paced,
		collectFly: { normal: 0.7, turbo: 0.5 } as Paced,
		collectTier4Hold: { normal: 0.6, turbo: 0.45 } as Paced,
		collectMultiply: { normal: 0.8, turbo: 0.6 } as Paced,
		collectLand: { normal: 0.6, turbo: 0.45 } as Paced,
		/** the specials (SPEC: spotlight scan ~4.45 s, fireworks ~3.81 s; reel-in OURS 1.6 s) */
		spotlight: { normal: 4.45, turbo: 3.3 } as Paced,
		fireworks: { normal: 3.81, turbo: 2.8 } as Paced,
		reelIn: { normal: 1.6, turbo: 1.2 } as Paced,
		/** a cell turns into a guest over flip (SPEC 0.2 s), after a 0.3 s pre-glow */
		cellPreGlow: 0.3,
		cellFlip: 0.2,
		/** the host ladder: x2 small, x3 medium, x10 the screen shakes and the game pauses */
		levelUp: { 2: { normal: 1.0, turbo: 0.75 }, 3: { normal: 1.5, turbo: 1.1 }, 10: { normal: 2.6, turbo: 2.0 } } as Record<number, Paced>,
		/** a FREE GAME spin with nothing to say still stands this long after the reels rest */
		fgSpinTail: { normal: 0.4, turbo: 0.73 } as Paced, // the empty FREE GAME spin: 2.74 s / turbo 1.28 s (SPEC §2.3)
		/** FREE GAME lines stay lit longer than the base game's: a line-win spin is 4.44 s (SPEC §2.3) */
		fgLineHold: { normal: 0.73, turbo: 0.3 } as Paced,
		/** the last spin / round stands this long before the screen fades to the settlement (SPEC 1.5 s fade) */
		featureEndHold: 1.5,
		/** BONUS: the seats spin with the round and stop a column at a time (SPEC: a no-drop round 3.57 s) */
		bonusSpinFirstStop: { normal: 1.6, turbo: 0.9 } as Paced,
		bonusStopGap: { normal: 0.18, turbo: 0.1 } as Paced,
		bonusSettle: { normal: 0.45, turbo: 0.3 } as Paced,
		bonusRoundGap: { normal: 0.9, turbo: 0.45 } as Paced,
		seatDrop: { normal: 0.5, turbo: 0.35 } as Paced,
		/** the champagne tower: it builds (towerBuild), pours or topples; a success holds 0.5 s more (SPEC) */
		towerBuild: { normal: 2.4, turbo: 1.7 } as Paced,
		towerSuccessHold: { normal: 0.5, turbo: 0.4 } as Paced,
		/** a full column: the three guests walk into the booth one after another, the booth counts up */
		boothFly: { normal: 0.8, turbo: 0.6 } as Paced,
		boothGap: { normal: 0.7, turbo: 0.5 } as Paced,
		boothHold: { normal: 1.6, turbo: 1.1 } as Paced,
	},
	bigWin: {
		/** seconds to count through each tier, BIG / SUPER / MEGA / EPIC, from zero */
		run: [2, 2, 3, 3],
		/** hold on the final figure, by the tier the count ends in */
		hold: [1, 1, 2, 2],
		end: 0.67,
	},
};
