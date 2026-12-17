import config from './config';

/**
 * The free-game numbers the player is told about, in one place.
 *
 * Read from config.feature, which design/sync_math_config.py writes from
 * math-sdk/games/tan_lines/game_config.py (SPEC §1): 5 visible Lifeguard Tower
 * cells open 6 free spins at ×1; every converted WILD cell is a point; every
 * 12 points step the multiplier up the ladder and add 3 spins. The buys open
 * further up (QUALIFIER at ×1, ROUND OF 16 one step up, SEMIFINAL three) with
 * the points of the steps below already collected; DRAW draws its opening step
 * (drawOdds, % per step). Copy that quotes these numbers reads them from here,
 * so a maths change is one sync, not a hunt through strings.
 */
type FeatureConfig = {
	triggerCells: number;
	freeSpins: number;
	pointsPerStep: number;
	spinsPerStep: number;
	ladder: number[];
	buyStartStep: Record<string, number>;
	drawOdds: Record<string, number>;
};
const FEATURE = (config as unknown as { feature: FeatureConfig }).feature;

export const FEATURE_RULES = {
	/** visible Scatter (Lifeguard Tower) cells that open the free game */
	triggerCells: FEATURE.triggerCells,
	freeSpins: FEATURE.freeSpins,
	pointsPerStep: FEATURE.pointsPerStep,
	spinsPerStep: FEATURE.spinsPerStep,
	/** the multiplier ladder, from the starting ×1 */
	ladder: FEATURE.ladder,
	/** the ladder step each fixed-start buy opens on (math mode name -> step index) */
	buyStartStep: FEATURE.buyStartStep,
	/** DRAW: % chance of each opening step (step index as a string -> %) */
	drawOdds: FEATURE.drawOdds,
} as const;

/** How the free game opens on ladder step `step`: the multiplier, the spins and the points already collected. */
export const startAt = (step: number) => ({
	mult: FEATURE_RULES.ladder[step],
	spins: FEATURE_RULES.freeSpins + FEATURE_RULES.spinsPerStep * step,
	points: FEATURE_RULES.pointsPerStep * step,
});

/** DRAW's opening steps with their chances, lowest step first; % rounded to whole numbers for the copy */
export const drawSteps = () =>
	Object.entries(FEATURE_RULES.drawOdds)
		.map(([step, pct]) => ({ step: Number(step), pct: Math.round(pct), ...startAt(Number(step)) }))
		.sort((a, b) => a.step - b.step);

/** largest merged block edge: the grid's own height */
export const MAX_BLOCK = config.numRows?.[0] ?? config.numReels;

/** The locale's grouping (20.000 in de), Latin digits. Pure Intl — no Lingui. */
export const formatNumberIn = (lang: string, value: number) =>
	new Intl.NumberFormat(`${lang === 'en' ? 'en-US' : lang}-u-nu-latn`).format(value);

/** A whole-number percentage in the locale's own form (30 %, %30), Latin digits. */
export const percentIn = (lang: string, pct: number) =>
	new Intl.NumberFormat(`${lang === 'en' ? 'en-US' : lang}-u-nu-latn`, { style: 'percent', maximumFractionDigits: 0 }).format(pct / 100);

/**
 * Placeholder values for the translated copy in game/i18nText.ts (buy menu,
 * buy confirm, loading tips). Every figure comes from config or FEATURE_RULES.
 * In Arabic the ×-ladder is wrapped in a left-to-right isolate (U+2066…U+2069)
 * so "×2, ×3, ×5" keeps its reading order inside the right-to-left sentence
 * (verified in the buy confirm dialog, 2026-11-11).
 */
export const featureTextVars = (lang: string) => {
	const ltr = (text: string) => (lang === 'ar' ? `\u2066${text}\u2069` : text);
	// Arabic keeps the Latin comma: the Arabic comma is a right-to-left letter
	// class and would re-order the figures inside the left-to-right isolate.
	const sep = lang === 'zh' || lang === 'ja' ? '、' : ', ';
	const rows = config.numRows?.[0] ?? config.numReels;
	return {
		grid: `${config.numReels}×${rows}`,
		lines: Object.keys(config.paylines).length,
		max: formatNumberIn(lang, config.betModes.base.max_win),
		cells: FEATURE_RULES.triggerCells,
		fs: FEATURE_RULES.freeSpins,
		pts: FEATURE_RULES.pointsPerStep,
		plus: FEATURE_RULES.spinsPerStep,
		m0: FEATURE_RULES.ladder[0],
		/** the steps above the starting ×1, as a list: ×2, ×3, ×5, ×8, ×12 */
		ladderSteps: ltr(FEATURE_RULES.ladder.slice(1).map((m) => `×${m}`).join(sep)),
		/** the whole climb, as a sequence: ×1 → ×2 → … → ×12 */
		ladderClimb: ltr(FEATURE_RULES.ladder.map((m) => `×${m}`).join(' → ')),
		/** DRAW's opening steps and their chances: ×1 30%, ×2 30%, … ×12 2% (the locale's percent form) */
		drawOdds: ltr(drawSteps().map((d) => `×${d.mult} ${percentIn(lang, d.pct)}`).join(sep)),
		/** DRAW's best opening: ×12 with 21 spins and 60 points collected */
		drawTop: drawSteps().at(-1)!.mult,
		drawTopFs: drawSteps().at(-1)!.spins,
	};
};
