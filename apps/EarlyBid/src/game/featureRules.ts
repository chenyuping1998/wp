import config from './config';

/**
 * The numbers the player is told about, all read from the maths config (design/sync_math_config.py). No figure of the
 * rules is typed into a component or a translation.
 */
const FEATURE = config.feature;

export const FEATURE_RULES = {
	scattersReserve: FEATURE.scattersReserve,
	scattersSale: FEATURE.scattersSale,
	reserveSpins: FEATURE.reserveSpins,
	reserveTarget: FEATURE.reserveTarget,
	saleTarget: FEATURE.saleTarget,
	/** paddles already up when WHITE GLOVE SALE opens */
	saleOpen: FEATURE.saleOpen,
	/** the sale ends here at the latest, 20 lines or not */
	saleMaxSteps: FEATURE.saleMaxSteps,
	digitMax: FEATURE.digitMax,
	/** WARM ROOM: free spins come at least this many times as often (SPEC section 2, held by the maths on the published table) */
	warmTimes: 5,
} as const;

/** The locale's grouping (20.000 in de), Latin digits. */
export const formatNumberIn = (lang: string, value: number) =>
	new Intl.NumberFormat(`${lang === 'en' ? 'en-US' : lang}-u-nu-latn`).format(value);

/** what the copy's {placeholders} are filled with */
export const featureTextVars = (lang: string) => ({
	grid: `${config.numReels}×${config.numRows[0]}`,
	lines: Object.keys(config.paylines).length,
	max: formatNumberIn(lang, config.betModes.base.max_win),
	spins: FEATURE.reserveSpins,
	target: FEATURE.saleTarget,
});

/** the sale's texts: there `{lines}` is the winning lines it runs for, not the number of pay lines */
export const saleTextVars = (lang: string) => ({ ...featureTextVars(lang), lines: FEATURE.saleTarget, steps: FEATURE.saleMaxSteps });
