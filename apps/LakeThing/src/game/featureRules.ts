import config from './config';

/**
 * The numbers the player is told about, all read from the maths config (design/sync_math_config.py). No figure of the
 * rules is typed into a component or a translation.
 */
const FEATURE = config.feature;
const { features, scatters } = FEATURE;

/** The locale's grouping (20.000 in de), Latin digits. */
export const formatNumberIn = (lang: string, value: number) =>
	new Intl.NumberFormat(`${lang === 'en' ? 'en-US' : lang}-u-nu-latn`).format(value);

export type FeatureMode = 'holdstill' | 'thisbig' | 'endtoend' | 'evenbigger';
export const openingOf = (mode: FeatureMode) => features[mode];

/** what a mode's one-line description is filled with */
export const modeVars = (mode: string) => {
	const feature = features[mode as FeatureMode] as { spins: number; open: number; least?: number } | undefined;
	return {
		times: (FEATURE.timesAsOften as Record<string, number>)[mode] ?? 1,
		...(feature ? { spins: feature.spins, open: feature.open, least: feature.least ?? 0 } : {}),
	};
};

/** what the copy's {placeholders} are filled with */
export const featureTextVars = (lang: string) => ({
	grid: `${config.numReels}×${config.numRows[0]}`,
	reels: config.numReels,
	rows: config.numRows[0],
	ways: formatNumberIn(lang, FEATURE.maxWays),
	n: FEATURE.minReels,
	breadLow: FEATURE.bread[0],
	breadHigh: FEATURE.bread[1],
	jamLow: FEATURE.jam[0],
	jamHigh: FEATURE.jam[1],
	jars: FEATURE.maxJars,
	log: new Intl.NumberFormat(`${lang === 'en' ? 'en-US' : lang}-u-nu-latn`, { minimumFractionDigits: 1 }).format(FEATURE.logShare),
	hold: scatters.hold,
	big: scatters.big,
	holdSpins: features.natural_hold.spins,
	bigSpins: features.natural_big.spins,
	max: formatNumberIn(lang, config.betModes.base.max_win),
});
