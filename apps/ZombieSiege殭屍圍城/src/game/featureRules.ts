import config from './config';

/**
 * The feature numbers and names the player is told about, in one place. config.ts (generated from the math) carries
 * the grid, lines, pays, costs and max win; the features' own rules live in math-sdk/games/ZombieSiege殭屍圍城/
 * game_config.py and are mirrored here and in modeText.ts MODE_FIGURES: change them together.
 */

/** The game's and the features' names: English and upper case in every language, quoted as {fg} {sfg} {act1} ... */
export const FEATURE_NAMES = {
	/** the game, title case */
	game: 'Zombie Siege',
	/** free spins, 3+ Scatters (bonusType FG, buy `bonus`) */
	fg: 'HOLD TILL DAWN',
	/** the same with sticky WILD already up (bonusType SFG, buy `super_bonus`) */
	sfg: 'BACKUP ARRIVES',
	/** the same with more of them (bonusType MFG, buy `mega_bonus`) */
	mfg: 'ALL-OUT ASSAULT',
	/** the buys in price order (betModeMeta FEATURE_BUYS: bonus / super_bonus / mega_bonus) */
	buy1: 'HOLD TILL DAWN',
	buy2: 'BACKUP ARRIVES',
	buy3: 'ALL-OUT ASSAULT',
	/** the active modes (betModeMeta ACTIVE_MODES) */
	act1: 'RED ALERT',
	act2: 'RESCUE SQUAD',
} as const;

/** the three survivors: looks only, the math never hears which one was picked */
export type HeroId = 'sheriff' | 'cheer' | 'courier';
export const HERO_IDS: readonly HeroId[] = ['sheriff', 'cheer', 'courier'];
export const HERO_NAME: Record<HeroId, string> = { sheriff: 'SHERIFF', cheer: 'CHEER CAPTAIN', courier: 'COURIER' };

export const ZOMBIE_RULES = {
	/** freespin_triggers: 3+ S */
	triggerScatters: 3,
	freeSpins: 10,
	/** W_MAX: a sticky WILD's multiplier before dawn */
	wMax: 10,
	/** DAWN_FACTOR */
	dawnFactor: 2,
} as const;

/** The locale's grouping (20.000 in de), Latin digits. Pure Intl, no Lingui. */
export const formatNumberIn = (lang: string, value: number) =>
	new Intl.NumberFormat(`${lang === 'en' ? 'en-US' : lang}-u-nu-latn`).format(value);

/** Every figure the copy quotes, from config or ZOMBIE_RULES, and the feature names. */
export const featureTextVars = (lang: string) => {
	const rows = config.numRows?.[0] ?? config.numReels;
	return {
		...FEATURE_NAMES,
		grid: `${config.numReels}×${rows}`,
		lines: Object.keys(config.paylines).length,
		max: formatNumberIn(lang, config.betModes.base.max_win),
		fs: ZOMBIE_RULES.freeSpins,
		sc: ZOMBIE_RULES.triggerScatters,
		wMax: ZOMBIE_RULES.wMax,
		dawn: ZOMBIE_RULES.dawnFactor,
	};
};
