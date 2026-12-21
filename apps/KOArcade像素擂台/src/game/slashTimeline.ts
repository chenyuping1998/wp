/**
 * SLASH reel presentation (SLASH SPIN: the doors open, one cut, the multiplier turns up).
 *
 * Seconds are measured from the moment the KILL cell starts to grow into the whole reel
 * (0.4 s after the reels stopped). The beats follow the reference game's timing: the
 * multiplier turns up from below 2.42 s after the reel grew (turbo 1.21 s), the next
 * SLASH reel starts 0.56 s after that (turbo 0.28 s), one reel is over at about 3.2 s.
 * The source game's stills are not shipped here (SlashReel is a road + finish-line placeholder, 1123C); the staging numbers
 * below are the ones of new-games/bounty-blade/art/2026-11-14-full-order/review/
 * build_slash_stage.py (picture: review/slash_stage.jpg). Change both together.
 */

export const SLASH_REEL = { width: 224, height: 735 } as const;

export const SLASH_TIME = {
	/** the cell grows into the whole reel: doors closed, the ronin's back rises from below */
	expand: 0.22,
	roninRise: 0.25,
	/** doors slide apart (ease-out) */
	doorsOpen: 0.45,
	doorsDuration: 0.5,
	/** the seated man notices: swap to the startled drawing with a 4 px jolt */
	startled: 1.15,
	startledJolt: 0.12,
	/** the cut: ronin swaps to the drawn-blade drawing, white flash, slash arc, reel shake */
	cut: 1.55,
	flashIn: 0.03,
	flashOut: 0.14,
	slashArc: 0.22,
	shake: 0.25,
	/** the seated man swaps to the slumped drawing under the flash */
	beaten: 1.63,
	beatenDrop: 0.2,
	/** multiplier plate turns up from below */
	multiplier: 2.42,
	multiplierFlip: 0.3,
	/** the next SLASH reel starts this long after this reel's multiplier */
	next: 0.56,
	/** the reel is done (lines may be drawn after the last reel) */
	end: 3.2,
} as const;

/** Turbo plays the whole reel at 1.4x (house-rules A7; the reference's 2x rushed the flip): multiplier at ~1.73 s. */
export const SLASH_TURBO_RATE = 1.4;

/**
 * Staging inside the reel. Scales are for 1x (the reel is 224x735); x / y are fractions of the
 * reel. Everything is clipped by the reel except nothing: the blade is clipped too.
 */
export const SLASH_STAGE = {
	/** room.jpg (948x1659): cover by height, centred */
	room: { scale: 735 / 1659, x: 0.5 },
	/** door_left / door_right (447x1504): full reel height; closed = inner edges meet at the centre; open = each slid out by half the reel */
	door: { scale: 735 / 1504 },
	/** boss_calm / boss_startled / boss_beaten: bottom centre of the picture at this point */
	boss: { scale: 0.3, x: 0.5, baseY: 0.615 },
	/** ronin_back_wait (500x875): a foreground back view, feet below the reel */
	roninWait: { scale: 0.31, x: 0.5, baseY: 1.06 },
	/** ronin_back_cut (1074x790) */
	roninCut: { scale: 0.31, x: 0.47, baseY: 1.06 },
	/** multiplier plate (hud/tag_plate.png) centre; the number sits on the plate */
	multiplier: { y: 0.2, plateWidth: 190 },
	/** slash arc: from / to as fractions of the reel, white with a vermilion edge */
	arc: { from: { x: 0.08, y: 0.66 }, to: { x: 0.94, y: 0.36 } },
	/** odd reels are mirrored so that five reels do not look stamped */
	mirrorOddReels: true,
} as const;

/** Seconds (from the first reel's growth) at which SLASH reel `index` (0-based, left to right) starts. */
export function slashStartAt(index: number, turbo = false): number {
	const rate = turbo ? SLASH_TURBO_RATE : 1;
	return (index * (SLASH_TIME.multiplier + SLASH_TIME.next)) / rate;
}

/** Whole presentation of `reels` SLASH reels, up to the moment lines may be drawn. */
export function slashDuration(reels: number, turbo = false): number {
	const rate = turbo ? SLASH_TURBO_RATE : 1;
	return slashStartAt(Math.max(0, reels - 1), turbo) + SLASH_TIME.end / rate;
}

/**
 * 12-02 整輪化 (Stone 問答「混合」: 額外一圈＝女車手整輪揮旗). The car crossing the line gives way to the
 * driver of the scene standing over the whole reel (the rival in the free games, where the extra spin
 * happens; the driver elsewhere): she plays her hand-drawn big reaction (castbig) so that its peak lands on
 * the cut (flash, sweep, shake, confetti, flag), and fades before the plate so the WILD road reads.
 * Every beat keeps SLASH_TIME. Dev only: `?lap=car` = the v8 car.
 */
export const SLASH_PEOPLE = {
	/** 0.84: the flag at its peak stays inside the reel (as DUEL_PEOPLE.fullHeight) */
	height: 0.84,
	groundInset: 6,
	/** slides up into the reel with the expand */
	rise: 0.3,
	/** fades out ending this long after the plate starts (the WILD lettering comes up under her) */
	fadeStart: -0.15,
	fade: 0.25,
	breathe: { amp: 0.012, period: 2.4 },
} as const;

/** false only in the dev build with ?lap=car */
export const slashPeopleOn = (): boolean => {
	if (!import.meta.env.DEV || typeof window === 'undefined') return true;
	return new URLSearchParams(window.location.search).get('lap') !== 'car';
};
