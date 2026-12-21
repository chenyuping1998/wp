import type { CnSfxName } from '../components/Sound.svelte';

/**
 * Hero Squad 12-12 (音效對拍): the side hero's drawings that make a sound, so each lands on the frame that shows
 * it. Read off the delivered sheets (castbig/<hero>_<sheet>, contact sheets 12-12):
 *
 *   skill        the wind-up drawing (knight lifts the sword 2, mage raises the staff 3, archer draws 4); the
 *                release (7) is HeroStage's own launch, timed to stateGame.castSkillRelease
 *   winSmall     7: the fist pump / staff tap / bow flick at its height
 *   winBig       2: the crouch, 7: everything raised overhead
 *   winBigLow    2: the crouch, 4: the forward thrust (nothing raised: little room above)
 *   watch        5: the guard comes up (armour, robe, bow)
 *   sighKneel    3: the miss lands (the sigh), 10: the knee hits the ground (dust + squash)
 *
 * Keys are PixelFigure's sheet names; values are drawing indices into that sheet.
 */
type Cue = { name: CnSfxName; volume: number };
type Sheet = 'celebrate' | 'winSmall' | 'winBig' | 'winBigLow' | 'watch' | 'sighKneel' | 'standup' | 'flourish';
type HeroId = 'knight' | 'mage' | 'archer';

const WINDUP: Record<HeroId, number> = { knight: 2, mage: 3, archer: 4 };
const IDLE_WEAPON_BEATS: Record<HeroId, readonly [move: number, settle: number]> = {
	knight: [6, 8], // toss and catch
	mage: [4, 12], // spin and plant the staff
	archer: [4, 10], // draw and tap the arrow
};

const cuesFor = (hero: HeroId): Partial<Record<Sheet, Record<number, Cue>>> => {
	const move = (volume: number): Cue => ({ name: `hero_weapon_move_${hero}`, volume });
	const settle = (volume: number): Cue => ({ name: `hero_weapon_set_${hero}`, volume });
	const [idleMove, idleSettle] = IDLE_WEAPON_BEATS[hero];
	return {
		celebrate: { [WINDUP[hero]]: move(0.72) },
		winSmall: { 4: move(0.64), 7: { name: `hero_flourish_${hero}`, volume: 0.72 }, 12: settle(0.4) },
		winBig: {
			2: { name: `hero_crouch_${hero}`, volume: 0.6 },
			5: move(0.7),
			7: { name: `hero_flourish_big_${hero}`, volume: 0.85 },
			12: settle(0.45),
		},
		winBigLow: {
			2: { name: `hero_crouch_${hero}`, volume: 0.6 },
			4: { name: `hero_flourish_big_${hero}`, volume: 0.85 },
			8: move(0.55),
			12: settle(0.42),
		},
		watch: { 5: move(0.46) },
		sighKneel: {
			3: { name: 'cast_sigh', volume: 0.55 },
			10: { name: `hero_crouch_${hero}`, volume: 0.5 },
		},
		standup: { 4: move(0.38), 8: settle(0.4) },
		flourish: {
			[idleMove]: move(0.36),
			[idleSettle]: settle(0.42),
		},
	};
};

export const HERO_FIGURE_CUES: Record<HeroId, Partial<Record<string, Record<number, Cue>>>> = {
	knight: cuesFor('knight'),
	mage: cuesFor('mage'),
	archer: cuesFor('archer'),
};
