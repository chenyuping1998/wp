import config from './config';

/**
 * The feature numbers the player is told about, in one place.
 *
 * config.ts (generated from the math) carries the grid, lines, pays, costs and
 * max win, but not the features' own rules. Those live in
 * math-sdk/games/bounty_blade/game_config.py (FS_START, FG_RETRIGGER,
 * DUEL_STEP, DUEL_ADD_FS, MAX_KILLS, MAX_DUEL_SPINS, MULTIPLIERS, MAX_THROWS)
 * and are mirrored here: copy that quotes a number reads it from this table,
 * so a math change is one edit, not a hunt through strings.
 */
export const FEATURE_RULES = {
	/** scatters for BOUNTY HUNT / SUPER BOUNTY HUNT */
	triggerScatters: 3,
	superTriggerScatters: 4,
	freeSpins: 10,
	/** BOUNTY HUNT: scatters on a free spin -> extra spins */
	retrigger: { 2: 2, 3: 4 } as Record<number, number>,
	/** SUPER BOUNTY HUNT: WILDs per SLASH SPIN, spins added per unlock, at most this many SLASH SPINs */
	slashStep: 6,
	slashSpins: 3,
	maxSlashSpins: 4,
	/** SLASH symbols on the n-th SLASH SPIN: n + 1 */
	firstSlashKills: 2,
	maxThrows: 6,
	multipliers: [2, 4, 5, 6, 7, 8, 9, 10, 15, 20, 25, 50, 75, 100, 200],
} as const;

/** The locale's grouping (20.000 in de), Latin digits. Pure Intl, no Lingui. */
export const formatNumberIn = (lang: string, value: number) =>
	new Intl.NumberFormat(`${lang === 'en' ? 'en-US' : lang}-u-nu-latn`).format(value);

/** Every figure the copy quotes, from config or FEATURE_RULES. */
export const featureTextVars = (lang: string) => {
	const rows = config.numRows?.[0] ?? config.numReels;
	const mults = FEATURE_RULES.multipliers;
	return {
		grid: `${config.numReels}×${rows}`,
		lines: Object.keys(config.paylines).length,
		max: formatNumberIn(lang, config.betModes.base.max_win),
		fs: FEATURE_RULES.freeSpins,
		sc: FEATURE_RULES.triggerScatters,
		ssc: FEATURE_RULES.superTriggerScatters,
		re2: FEATURE_RULES.retrigger[2],
		re3: FEATURE_RULES.retrigger[3],
		step: FEATURE_RULES.slashStep,
		plus: FEATURE_RULES.slashSpins,
		maxSlash: FEATURE_RULES.maxSlashSpins,
		kills: FEATURE_RULES.firstSlashKills,
		maxKills: FEATURE_RULES.firstSlashKills + FEATURE_RULES.maxSlashSpins - 1,
		throws: FEATURE_RULES.maxThrows,
		multMin: mults[0],
		multMax: mults[mults.length - 1],
	};
};
