import { stateBet } from 'state-shared';

/**
 * Presentation timing, in seconds.
 *
 * Every value is the reference timing the approved spec adopts (SPEC §2 and the
 * timing notes it points to). Values marked MEASURED are gaps measured on the
 * reference recordings that no named constant explains; values marked OURS have
 * no reference sample (the rule itself is ours) and are a first choice to be
 * reviewed with the art. Turbo keeps the reference's turbo values, except the
 * two-scatter tease, which house rule A7 keeps at 0.7 of normal (the reference
 * drops it to 0).
 */
export type Paced = { normal: number; turbo: number };
export const paced = (value: Paced) => (stateBet.isTurbo ? value.turbo : value.normal);
export const ms = (seconds: number) => Math.round(seconds * 1000);

export const TIMING = {
	reel: {
		// 2026-12-14 (Stone 「轉輪動態像相撲猴那樣」): the main reels (base game and FREE GAME) run Sumo Monkey's profile
		// instead (constants.ts SPIN_OPTIONS_*: staggered start, 30 cells/s, eased stop, a short thud, stops 0.2 s
		// apart). From here they keep the tease lengths (teaseExtra + stopGap = 2.3 s a teased reel); spinToStop is
		// only a floor now: at Sumo's speeds the first reel lands 1.13 s after the press and the last 1.94 s (measured
		// 12-14 in the dev build; Sumo's own film: about 1.3 s, then 0.2 s a reel), so spinReels never waits for it.
		// speed, bounceCells and bounceBack below are the reference's reels, kept for the record; stopGap and
		// bounceBack still pace the respin board's own little reels (respinReveal).
		/** px per ms on a 160px cell (reference reel speed 3200 px/s) */
		speed: 3.2,
		/** spin press to the first stop starting */
		spinToStop: { normal: 0.6, turbo: 0 } as Paced,
		/** gap between reel stops. Not in the reference config; MEASURED on the reference recording (five hands:
		 *  first reel at rest ~1.0 s, last ~2.45 s after the spin starts -> 0.36 a reel); 7 cells = 0.35 s.
		 *  (0.3 was the reference replay tool's guess, used until 2026-11-28.) */
		stopGap: 0.35,
		/** extra spin on each reel after two scatters of a kind. Reference ForecastReelStopInterval 2.5 s,
		 *  MEASURED 2.3 s between teased stops on the recording (SPEC §2) -> 2.3 - stopGap 0.35 = 1.95.
		 *  Turbo: the reference drops it; house rule A7 keeps 0.7 of the normal gap (1.6 s, reels land as
		 *  one block before it). Was 1.0 / 0.7 until 2026-12-06 (Tunnel Teller's value, a port slip).
		 *  Cost: 0.25 teased reels per base spin (books, 2026-12-06) -> about +24 s per 100 spins. */
		teaseExtra: { normal: 1.95, turbo: 1.6 } as Paced,
		/** the same tease on a respin board, whose cells stop on their own clock (respinReveal): a teased reel stops
		 *  this + stopGap after the reel before it, i.e. 2.3 s / turbo 1.6 s apart, the reel engine's own teased gaps
		 *  (SPIN_CELLS.tease / teaseTurbo; in turbo the engine adds no stop gap). Turbo was 1.6 + 0.35 = 1.95 until
		 *  2026-12-07. */
		respinTeaseExtra: { normal: 1.95, turbo: 1.25 } as Paced,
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
		/** From the reels coming to rest (MEASURED on the reference recordings):
		 *   - line wins start preLineWait after the rest;
		 *   - each presentation is symbolAnim: the score and the lines show closeScoreAndLine, then the
		 *     winning cells keep their frames postPlayAnimationForScoreLine (recorded hand: lines and
		 *     "50" 16.05-16.75 s, frames to 17.1 s); the next hand may start when it ends, and never
		 *     sooner than stopToNext after the rest. */
		postPlayAnimationForScoreLine: 0.3,
	},
	spark: {
		/** the card hook's scatter pops in: scale keys [t, scale], alpha 0 -> 1 over popFadeIn (Symbol.svelte) */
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
		/** Into a feature the same way (2026-12-07): the film starts 0.55 s into the START panel's out and cuts in over
		 *  it, instead of after the whole 1.67 s out. START -> first spin 6.0 -> 4.85 s (SPEC §2.2 ~4.4); the rest is
		 *  the film itself (toBonusFirstRound, its sound transition_in is cut to the film's 6.5 s). */
		entryUnderPanelOut: 1.12,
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
			 *  feature plate has pulled back to the game's own, fades to reveal the board */
			film: [[0, 0], [0.25, 1], [4.0, 1], [4.5, 0]] as [number, number][],
			/** the host raises his hand, points, and the rocket leaves it toward the feature plate */
			rocketLit: 0.2,
			pointAt: 0.3,
			throwAt: 0.9,
			sparkIn: 1.9,
			/** camera zoom on the base plate as it follows the rocket in */
			pushIn: [[0, 1.06], [0.9, 1.12], [1.9, 1.55], [2.55, 1.85], [3.25, 2.05]] as [number, number][],
			launchGlow: [[1.75, 0], [2.0, 0.6], [2.35, 0.4], [2.55, 1], [2.7, 0]] as [number, number][],
			blastAt: 2.55,
			blastGrow: 0.7,
			shake: [[2.5, 0], [2.6, 0.022], [3.2, 0.008], [3.6, 0]] as [number, number][],
			/** white: full from 3.05 to 3.45 (the swap is at 3.25), gone as the first round starts */
			white: [[2.7, 0], [3.05, 1], [3.45, 1], [4.2, 0]] as [number, number][],
			/** the feature plate pulls back from this zoom to the game's own (1) */
			pullBackFrom: 1.75,
			pullBack: 1.15,
			smokeClear: 1.4,
		},
		/** Back to the base plate (3.77, the swap at 1.5 under the white) */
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
		/** the last round's tail -> the screen goes white over endFlash and the big win opens out of that white
		 *  (recorded BONUS ends: the count is already running while the screen is white) */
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
		/** ...and in its second half the scatters change (SPEC §2.2): each love letter turns edge-on and back as a
		 *  balloon, each invitation turns once round as itself, growing, with a gold burst (triggerCardTurn), starting as
		 *  the host's card lands on the middle one (his release 0.62 + hookDrop), the others triggerMorphStagger after
		 *  it, each over triggerMorphFlip. The invitations then fly into the middle of the board and burst
		 *  (triggerTicketFly) as the BONUS panel comes in. */
		triggerMorphAt: { normal: 1.62, turbo: 1.2 } as Paced,
		triggerMorphStagger: { normal: 0.07, turbo: 0.05 } as Paced,
		triggerMorphFlip: { normal: 0.24, turbo: 0.18 } as Paced,
		triggerTicketFly: { normal: 0.45, turbo: 0.32 } as Paced,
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
		/** the specials (SPEC: spotlight scan ~4.45 s, fireworks ~3.81 s). Before either, the hosts on the board glow
		 *  specialOmen (SPEC §0: the host's cell lights 0.3 s first), so the beat is omen + scan. */
		specialOmen: { normal: 0.3, turbo: 0.21 } as Paced,
		spotlight: { normal: 4.45, turbo: 3.3 } as Paced,
		fireworks: { normal: 3.81, turbo: 2.8 } as Paced,
		/** the reel-in (OURS): reelInOmen of the reel's rope frame lighting and the line dropping in over it, then the
		 *  reel spins and lands 0.7 of the way through the rest; reelIn is the whole beat (1.6 / 1.2 until 2026-12-07,
		 *  with no omen) */
		reelInOmen: { normal: 0.6, turbo: 0.42 } as Paced,
		reelIn: { normal: 2.0, turbo: 1.4 } as Paced,
		/** a cell turns into a guest over flip (SPEC 0.2 s), after a 0.3 s pre-glow */
		cellPreGlow: 0.3,
		cellFlip: 0.2,
		/** the host ladder (SPEC §0): the ladder's next step charges (levelCharge: it pulses and glows), the captain's
		 *  cork pops as the charge ends and lands on the step (CORK_FLIGHT 0.3), and the step lights with the stamp.
		 *  levelUp is the beat from the end of the charge: x2 small, x3 medium, x10 the screen shakes (levelShake) and
		 *  the game pauses. Whole beat = charge + levelUp: 1.4 / 1.9 / 3.0 s (turbo 1.03 / 1.38 / 2.28). */
		levelCharge: { normal: 0.4, turbo: 0.28 } as Paced,
		levelUp: { 2: { normal: 1.0, turbo: 0.75 }, 3: { normal: 1.5, turbo: 1.1 }, 10: { normal: 2.6, turbo: 2.0 } } as Record<number, Paced>,
		levelShake: 0.6,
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
		/** the first round's seats start spinning this long after the transition hands over (its film is fading off the
		 *  board then); 0.6 until 2026-12-07 */
		bonusFirstRoundWait: { normal: 0.2, turbo: 0.15 } as Paced,
		seatDrop: { normal: 0.5, turbo: 0.35 } as Paced,
		/** the champagne tower: it builds (towerBuild), pours or topples; either way it then holds 0.5 s more (SPEC:
		 *  success / fail stay 0.5 s). The stack is up at towerStackUp; the drawn act (pour, or each glass's spill)
		 *  runs from there at towerActSpeed, the top glass tipping off towerSpillLead (act time) after it: the toppling
		 *  starts at towerStackUp + towerSpillLead / towerActSpeed = 1.21 / 0.80 s, with its sound (BonusBoard.svelte) */
		towerBuild: { normal: 2.4, turbo: 1.7 } as Paced,
		towerStackUp: { normal: 1.15, turbo: 0.75 } as Paced,
		towerActSpeed: { normal: 1, turbo: 1.2 } as Paced,
		towerSpillLead: 0.06,
		towerSuccessHold: { normal: 0.5, turbo: 0.4 } as Paced,
		towerFailHold: { normal: 0.5, turbo: 0.4 } as Paced,
		/** a full column (SPEC: 9.4 s for a round that fills one): the column and its booth light up and the rest of the
		 *  board dims (boothLit), then the three reply cards fly into the booth boothGap apart (each over boothFly), the
		 *  booth counting up as each arrives, and the filled booth holds (boothHold). 0.5 + 0.9 + 0.7 + 0.9 = 3.0 s;
		 *  the devBook bonusTower round that fills a column measures about 9.4 s reveal to next reveal (it was 3.8 s:
		 *  10.1 s). Turbo about 0.7. */
		boothLit: { normal: 0.5, turbo: 0.35 } as Paced,
		boothFly: { normal: 0.7, turbo: 0.5 } as Paced,
		boothGap: { normal: 0.45, turbo: 0.32 } as Paced,
		boothHold: { normal: 0.9, turbo: 0.63 } as Paced,
		/** booth_collect.m4a swells to its loudest this far in (measured 2026-12-07): it plays once a table, starting
		 *  this long before the last card lands in the booth (each card has its own booth_card_N, boothCardLead) */
		boothCuePeak: 0.8,
		/** booth_card_1-3 land this far in (their loudest 5 ms at 0.016 / 0.048 / 0.006 s on the decoded files,
		 *  2026-12-08): each card's cue starts that long before the card lands */
		boothCardLead: 0.02,

		// ── anticipation B (2026-12-07, OURS) ──
		/** the respin track (scatterRespin): the frame and lamps fade in / out over this; it adds no time to the hand */
		respinTrackFade: 0.25,
		/** the card hook: the board stands still this long after the lines (music ducked) before the host moves */
		hookHush: { normal: 0.4, turbo: 0.3 } as Paced,
		/** ...and the symbol the card replaces is knocked off its cell (spinning, shrinking) over this before the
		 *  scatter pops in; inside hookAfter, so the hand is no longer for it */
		hookKnock: { normal: 0.25, turbo: 0.2 } as Paced,
		/** the invitations' trigger change: each card turns once round (from edge-on, |cos|, so its lettering never
		 *  mirrors) growing to triggerCardGrow, with a gold burst as it comes square; then the flight to the middle */
		triggerCardTurn: { normal: 0.36, turbo: 0.26 } as Paced,
		triggerCardGrow: 1.3,
		/** a FREE GAME spin that ends with a tier-3 / tier-4 guest and no collect: the board dims, a pool of light
		 *  holds on her (plaqueMissHold), her plaque drifts up and fades (plaqueMissFloat, starting with the hold) */
		plaqueMissHold: { normal: 0.6, turbo: 0.45 } as Paced,
		plaqueMissFloat: { normal: 0.7, turbo: 0.5 } as Paced,
		/** the host ladder's dots: a light flies from a host as he lands to the next dot (dotFly) */
		dotFly: { normal: 0.45, turbo: 0.32 } as Paced,
		/** BONUS: a column with two seated keeps its empty seat spinning to the last, seatLastExtra after the last
		 *  ordinary column, each further such column seatLastGap after the one before (in column order) */
		seatLastExtra: { normal: 0.5, turbo: 0.35 } as Paced,
		seatLastGap: { normal: 0.25, turbo: 0.18 } as Paced,
		/** its gold frame fades out over this when no one sits there */
		seatFrameFade: 0.25,
	},
	bigWin: {
		/** seconds to count through each tier, BIG / SUPER / MEGA / EPIC, from zero */
		run: [2, 2, 3, 3],
		/** hold on the final figure, by the tier the count ends in */
		hold: [1, 1, 2, 2],
		end: 0.67,
	},
};
