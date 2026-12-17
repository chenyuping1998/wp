import config from './config';

/**
 * The feature numbers and names the player is told about, in one place.
 *
 * config.ts (generated from the math) carries the grid, lines, pays, costs and
 * max win, but not the features' own rules. Those live in
 * math-sdk/games/LootKnight像素地城/game_config.py (rewritten 2026-12-04 with Hairpin's rules;
 * Hairpin's constant names below map to FS_START, FG_RETRIGGER, KEY_STEP, CHEST_SPINS, MAX_CHESTS,
 * FIRST_KILLS, MULTIPLIERS, DUEL_MIN, KILL_HI there) (was hairpin_heat: FS_START, FG_RETRIGGER,
 * DUEL_STEP, DUEL_ADD_FS, MAX_KILLS, MAX_DUEL_SPINS, MULTIPLIERS, MULT_KILL_HI
 * and its >= 4 KILL switch in game_executables.py, the CAR1 / CAR2 layouts,
 * buy_car's min_cells) and are mirrored here: copy that quotes a
 * number reads it from this table, so a math change is one edit, not a hunt
 * through strings.
 */

/**
 * The game's and the features' names (Loot Knight 2026-12-04, proposals/LootKnight像素地城/LOOTKNIGHT_機制與數學.md §6;
 * was Hairpin Heat's, Stone 2026-11-23). English and
 * upper case in every language; copy refers to them as {car} {duel} {extra}
 * {fg} {sfg} {game}, so a rename is this one edit. Internal identifiers keep
 * the source game's words (volley / duel / slash / bounty), which the player
 * never sees.
 */
export const FEATURE_NAMES = {
	/** the game, title case */
	game: 'Loot Knight',
	/** a Racing Car drives down its reel and lays a WILD road (event carReel, symbol CAR, buy_car) */
	car: 'DASH STRIKE',
	/** the red car and the blue car side by side (event duelReel, symbol VS, buy_vs) */
	duel: 'BOSS BATTLE',
	/** TITLE CHASE's extra spin when the lap meter fills (event duelSpin, symbol KILL) */
	extra: 'CHEST SPIN',
	/** free spins, 3 Scatters (bonusType FG, buy `bonus`) */
	fg: 'DEEP DUNGEON',
	/** super free spins, 4 Scatters (bonusType SFG, buy `super_bonus`) */
	sfg: 'BOSS LAIR',
} as const;

export const FEATURE_RULES = {
	/** scatters for GREEN FLAG / TITLE CHASE */
	triggerScatters: 3,
	superTriggerScatters: 4,
	freeSpins: 10,
	/** GREEN FLAG: scatters on a free spin -> extra spins */
	retrigger: { 2: 2, 3: 4 } as Record<number, number>,
	/** TITLE CHASE: cells driven per EXTRA LAP (DUEL_STEP), spins added per unlock, at most this many EXTRA LAPs */
	slashStep: 10,
	slashSpins: 3,
	maxSlashSpins: 4,
	/** EXTRA LAP symbols (KILL) on the n-th EXTRA LAP: n + 1 */
	firstSlashKills: 2,
	/** Racing Cars: at most one per reel, at most this many on a board (layouts CAR1 / CAR2) */
	maxCars: 2,
	/** buy_car: this many cars (force_layout CAR2), each covering at least `buyCarCells` cells (min_cells) */
	buyCars: 2,
	buyCarCells: 3,
	/** buy_vs: this many WHEEL TO WHEEL symbols (force_layout VS2) */
	buyDuels: 2,
	/**
	 * Every multiplier a Racing Car, a WHEEL TO WHEEL car or an EXTRA LAP reel can show, and nothing in
	 * between (no x3, no x11-x14): math game_config.py MULTIPLIERS (line 64).
	 */
	multipliers: [2, 4, 5, 6, 7, 8, 9, 10, 15, 20, 25, 50, 75, 100, 200],
	/**
	 * A WHEEL TO WHEEL car's multiplier never goes below x5 (Stone 2026-11-26: 「理論上強度是一般賽車圖騰<對決」;
	 * math game_config.py DUEL_MIN / from_x5, every mode). The losing car's plate (duelPick.ts
	 * LOSER_MULTIPLIER_WEIGHTS) draws from the same values.
	 */
	duelMultipliers: [5, 6, 7, 8, 9, 10, 15, 20, 25, 50, 75, 100, 200],
	/**
	 * An EXTRA LAP board with `fromKills` or more EXTRA LAP symbols (the 3rd and 4th EXTRA LAP of a
	 * TITLE CHASE: 4 and 5 symbols) draws every multiplier from a smaller table: math
	 * game_executables.py draw_plan (lines 88-89: `duel_hi` when the board holds >= 4 KILL) and
	 * game_config.py MULT_KILL_HI (line 127; these are its keys). Mirrored by hand; the copy quotes it
	 * through featureTextVars, and new-games/hairpin-heat/qa/1123e/tools/rules_vs_books.cjs fails when this
	 * stops matching game_config.py / game_executables.py or a dev book.
	 * (The wincap path's MULTS_WINCAP would draw x100 / x200 there instead, game_config.py:155; no
	 * published wincap book reaches a 3rd EXTRA LAP — re-check if the math is re-run.)
	 */
	killHi: { fromKills: 4, multipliers: [2, 4, 5, 6, 7, 8, 9, 10] },
} as const;

/** The locale's grouping (20.000 in de), Latin digits. Pure Intl, no Lingui. */
export const formatNumberIn = (lang: string, value: number) =>
	new Intl.NumberFormat(`${lang === 'en' ? 'en-US' : lang}-u-nu-latn`).format(value);

/** Every figure the copy quotes, from config or FEATURE_RULES, and the feature names. */
export const featureTextVars = (lang: string) => {
	const rows = config.numRows?.[0] ?? config.numReels;
	const mults = FEATURE_RULES.multipliers;
	const [sc2, sc3] = Object.keys(FEATURE_RULES.retrigger).map(Number);
	return {
		...FEATURE_NAMES,
		grid: `${config.numReels}×${rows}`,
		lines: Object.keys(config.paylines).length,
		max: formatNumberIn(lang, config.betModes.base.max_win),
		fs: FEATURE_RULES.freeSpins,
		sc: FEATURE_RULES.triggerScatters,
		ssc: FEATURE_RULES.superTriggerScatters,
		/** scatters on a free spin for the smaller / larger retrigger, and the spins they add */
		sc2,
		sc3,
		re2: FEATURE_RULES.retrigger[sc2],
		re3: FEATURE_RULES.retrigger[sc3],
		step: FEATURE_RULES.slashStep,
		plus: FEATURE_RULES.slashSpins,
		maxSlash: FEATURE_RULES.maxSlashSpins,
		kills: FEATURE_RULES.firstSlashKills,
		maxKills: FEATURE_RULES.firstSlashKills + FEATURE_RULES.maxSlashSpins - 1,
		maxCars: FEATURE_RULES.maxCars,
		buyCars: FEATURE_RULES.buyCars,
		buyCarCells: FEATURE_RULES.buyCarCells,
		buyDuels: FEATURE_RULES.buyDuels,
		multMin: mults[0],
		multMax: mults[mults.length - 1],
		duelMultMin: FEATURE_RULES.duelMultipliers[0],
		/** EXTRA LAP symbols from which the smaller table applies, and which EXTRA LAP of a feature that is (kills = n + 1) */
		hiKills: FEATURE_RULES.killHi.fromKills,
		hiLap: FEATURE_RULES.killHi.fromKills - FEATURE_RULES.firstSlashKills + 1,
	};
};

/** Every multiplier value in the language's list style ("×2, ×4, …"); the rules quote the exact set, never a range. */
export const multiplierList = (lang: string, values: readonly number[]) => {
	const sep = lang === 'zh' || lang === 'ja' ? '、' : lang === 'ar' ? '، ' : ', ';
	return values.map((value) => `×${formatNumberIn(lang, value)}`).join(sep);
};
