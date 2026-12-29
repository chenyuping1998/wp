import { FEATURE_RULES } from './featureRules';
import { BOARD_DIMENSIONS } from './constants';

/**
 * 12-09 B2 (Stone approved, mock new-games/hairpin-heat/qa/opt-1209/anticipation/mock/B2_super_chance.jpg): the
 * SUPER chance. A base-game reel teased with exactly FEATURE_RULES.superTriggerScatters - 1 (3) SCATTERs already on
 * the reels to its left is chasing the one that turns the free games into SUPER free games: its tease frame is the
 * gold chequered kerb (flameFrame.ts `chequer`) and the tease bed revs higher (SUPER_TEASE.rate) while it spins.
 * Two scatters chasing the third, a reel teased with four already down (nothing more to win), a free spin (three
 * there add spins, not SUPER) and a SLASH SPIN keep the ordinary frame and sound. No time is added.
 *
 * Counted from the reveal's board (bookEventHandlerMap `reveal`), not from the landed symbols: the reels stop one
 * at a time and the book's `anticipation` is the order of the teased reels (0,0,1,2,3), not a scatter count.
 */
export const SUPER_TEASE = {
	/** playbackRate of the tease bed (reel_tension) while a SUPER-chance reel spins: ~ +4 semitones */
	rate: 1.26,
	/** the bed glides to it (WebAudio setTargetAtTime time constant, s) */
	glide: 0.12,
} as const;

export const stateSuperChance = $state({
	/** per reel: this reel's tease (if it is teased) is a SUPER chance */
	reels: Array.from({ length: BOARD_DIMENSIONS.x }, () => false) as boolean[],
});

/** Visible rows are 1..BOARD_DIMENSIONS.y (0 and y + 1 are the padding rows the board lands with). */
export const superChanceReels = (
	board: { name: string }[][],
	anticipation: number[],
	{ basegame, slash }: { basegame: boolean; slash: boolean },
) => {
	let before = 0;
	return board.map((reel, i) => {
		const chase = basegame && !slash && (anticipation[i] ?? 0) > 0 && before === FEATURE_RULES.superTriggerScatters - 1;
		before += reel.slice(1, BOARD_DIMENSIONS.y + 1).filter((cell) => cell.name === 'S').length;
		return chase;
	});
};
