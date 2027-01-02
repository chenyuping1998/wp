import config from './config';

/**
 * The names and figures the player is told about, in one place. config.ts (generated from the math) carries the
 * grid, pays, costs and max win; Hold & Spin's own numbers are mirrored below. Feature names are English and upper
 * case in every language; copy refers to them as {fg} {sfg} {buy3} …, so a rename is this one edit.
 */
export const FEATURE_NAMES = {
	/** the game, title case */
	game: 'Pixel Heist',
	/** 6+ vaults, and the 100x buy (bonusType HS) */
	fg: 'HOLD & SPIN',
	/** the 300x buy (SHS) */
	sfg: 'BIG VAULT',
	/** 12-18 the buys in price order (betModeMeta FEATURE_BUYS: bonus / super_bonus / mega_bonus) */
	buy1: 'HOLD & SPIN',
	buy2: 'BIG VAULT',
	buy3: 'CENTRAL BANK',
	/** 12-18 the active modes (betModeMeta ACTIVE_MODES) */
	act1: 'HOT TARGET',
	act2: 'INSIDE MAN',
} as const;

/**
 * The crew (SPEC §3): three looks for one game. The pick changes who stands beside the board and plays the acts,
 * never the results. `HERO_*` keep the base game's names in code.
 */
export type HeroId = 'hacker' | 'locksmith' | 'demolition';
export const HERO_IDS: readonly HeroId[] = ['hacker', 'locksmith', 'demolition'];
export const HERO_NAME: Record<HeroId, string> = { hacker: 'HACKER', locksmith: 'LOCKSMITH', demolition: 'DEMOLITION' };

/** Hold & Spin's numbers (math-sdk/games/PixelHeist像素金庫/game_config.py) */
export const HOLD_RULES = { trigger: 6, respins: 3, dynamite: 2, grand: 1000, cells: 20 } as const;

/** The locale's grouping (20.000 in de), Latin digits. Pure Intl, no Lingui. */
export const formatNumberIn = (lang: string, value: number) =>
	new Intl.NumberFormat(`${lang === 'en' ? 'en-US' : lang}-u-nu-latn`).format(value);

/** Every figure the copy quotes, from config or HOLD_RULES, and the feature names. */
export const featureTextVars = (lang: string) => ({
	...FEATURE_NAMES,
	grid: `${config.numReels}×${config.numRows[0]}`,
	ways: formatNumberIn(lang, config.numRows.reduce((n, rows) => n * rows, 1)),
	max: formatNumberIn(lang, config.betModes.base.max_win),
	trigger: HOLD_RULES.trigger,
	respins: HOLD_RULES.respins,
	grand: formatNumberIn(lang, HOLD_RULES.grand),
	cells: HOLD_RULES.cells,
});
