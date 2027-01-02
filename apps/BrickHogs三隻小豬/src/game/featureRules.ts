import config from './config';

/**
 * The feature numbers and names the player is told about, in one place. config.ts (generated from the math) carries
 * the grid, lines, pays, costs and max win; the features' own rules live in math-sdk/games/BrickHogs三隻小豬/
 * game_config.py and are mirrored here and in modeText.ts MODE_FIGURES: change them together.
 */

/** The game's and the features' names: English and upper case in every language, quoted as {fg} {sfg} {act1} ... */
export const FEATURE_NAMES = {
	/** the game, title case */
	game: 'Brick Hogs',
	/** free spins, 3+ Scatters (bonusType FG, buy `bonus`) */
	fg: 'STRAW NIGHT',
	/** the same with three brick houses at x3 (bonusType SFG, buy `super_bonus`) */
	sfg: 'BRICK NIGHT',
	/** the same with four brick houses at x3 (bonusType MFG, buy `mega_bonus`) */
	mfg: 'WOLF MOON',
	/** the buys in price order (betModeMeta FEATURE_BUYS: bonus / super_bonus / mega_bonus) */
	buy1: 'STRAW NIGHT',
	buy2: 'BRICK NIGHT',
	buy3: 'WOLF MOON',
	/** the active modes (betModeMeta ACTIVE_MODES) */
	act1: 'WOLF TRACKS',
	act2: 'BUILDING DAY',
} as const;

/** the three pigs: looks only, the math never hears which one was picked */
export type HeroId = 'dozy' | 'quill' | 'mason';
export const HERO_IDS: readonly HeroId[] = ['dozy', 'quill', 'mason'];
export const HERO_NAME: Record<HeroId, string> = { dozy: 'DOZY', quill: 'QUILL', mason: 'MASON' };

export const HOUSE_RULES = {
	/** freespin_triggers: 3+ S */
	triggerScatters: 3,
	/** FS_START */
	freeSpins: 10,
	/** BASE_BLOWS: the wolf's breaths after one base spin */
	baseBlows: 3,
	/** BLOW_EVERY: in the free games he blows after every so many spins */
	blowEvery: 2,
	/** LADDER */
	ladder: [1, 2, 3, 5, 8, 10, 15, 20, 25, 50, 100],
} as const;

/** The locale's grouping (20.000 in de), Latin digits. Pure Intl, no Lingui. */
export const formatNumberIn = (lang: string, value: number) =>
	new Intl.NumberFormat(`${lang === 'en' ? 'en-US' : lang}-u-nu-latn`).format(value);

/** Every figure the copy quotes, from config or HOUSE_RULES, and the feature names. */
export const featureTextVars = (lang: string) => {
	const rows = config.numRows?.[0] ?? config.numReels;
	return {
		...FEATURE_NAMES,
		grid: `${config.numReels}×${rows}`,
		lines: Object.keys(config.paylines).length,
		max: formatNumberIn(lang, config.betModes.base.max_win),
		fs: HOUSE_RULES.freeSpins,
		sc: HOUSE_RULES.triggerScatters,
	};
};
