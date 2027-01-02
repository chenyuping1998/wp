import config from './config';

/**
 * The feature numbers and names the player is told about, in one place. config.ts (generated from the math) carries
 * the grid, lines, pays, costs and max win; the features' own rules live in math-sdk/games/MechaSquad機甲小隊/
 * game_config.py and are mirrored here and in modeText.ts MODE_FIGURES: change them together.
 */

/** The game's and the features' names: English and upper case in every language, quoted as {fg} {sfg} {act1} ... */
export const FEATURE_NAMES = {
	/** the game, title case */
	game: 'Mecha Squad',
	/** free spins, 3+ Scatters (bonusType FG, buy `bonus`) */
	fg: 'CORE RUSH',
	/** the same with a 2x2 mech at x2 (bonusType SFG, buy `super_bonus`) */
	sfg: 'TITAN PROTOCOL',
	/** the same with a 3x3 mech (bonusType MFG, buy `mega_bonus`) */
	mfg: 'FINAL FORM',
	/** the buys in price order (betModeMeta FEATURE_BUYS: bonus / super_bonus / mega_bonus) */
	buy1: 'CORE RUSH',
	buy2: 'TITAN PROTOCOL',
	buy3: 'FINAL FORM',
	/** the active modes (betModeMeta ACTIVE_MODES) */
	act1: 'SCRAMBLE',
	act2: 'OPEN HANGAR',
} as const;

/** the three pilots: looks only, the math never hears which one was picked */
export type HeroId = 'striker' | 'scout' | 'mechanic';
export const HERO_IDS: readonly HeroId[] = ['striker', 'scout', 'mechanic'];
export const HERO_NAME: Record<HeroId, string> = { striker: 'STRIKER', scout: 'SCOUT', mechanic: 'MECHANIC' };

export const MECH_RULES = {
	/** freespin_triggers: 3+ S */
	triggerScatters: 3,
	/** FS_START */
	freeSpins: 10,
	/** GROW_SPINS: a free spin for each size-up */
	growSpins: 1,
	/** CORES_NEEDED: 1x1 to 2x2, 2x2 to 3x3, one step of the ladder at 3x3 */
	coresNeeded: [1, 3, 2],
	/** LADDER */
	ladder: [1, 2, 3, 5, 8, 10, 15, 20, 25, 50, 100],
} as const;

/** The locale's grouping (20.000 in de), Latin digits. Pure Intl, no Lingui. */
export const formatNumberIn = (lang: string, value: number) =>
	new Intl.NumberFormat(`${lang === 'en' ? 'en-US' : lang}-u-nu-latn`).format(value);

/** Every figure the copy quotes, from config or MECH_RULES, and the feature names. */
export const featureTextVars = (lang: string) => {
	const rows = config.numRows?.[0] ?? config.numReels;
	return {
		...FEATURE_NAMES,
		grid: `${config.numReels}×${rows}`,
		lines: Object.keys(config.paylines).length,
		max: formatNumberIn(lang, config.betModes.base.max_win),
		fs: MECH_RULES.freeSpins,
		sc: MECH_RULES.triggerScatters,
	};
};
