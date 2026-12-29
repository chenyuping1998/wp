import config from './config';

/**
 * The numbers the player is told about, all read from the maths config (design/sync_math_config.py). No figure of the
 * rules is typed into a component or a translation.
 */
const FEATURE = config.feature;
const { features, rewards } = FEATURE;

/** The locale's grouping (20.000 in de), Latin digits. */
export const formatNumberIn = (lang: string, value: number) =>
	new Intl.NumberFormat(`${lang === 'en' ? 'en-US' : lang}-u-nu-latn`).format(value);

/** health at the start of a spin, by beast: a switch's own where it has one, full otherwise */
const healthIn = (mode: string) => {
	const hp = (FEATURE.startHp as Record<string, readonly number[]>)[mode] ?? FEATURE.beasts.map((beast) => beast.hp);
	return Object.fromEntries(FEATURE.beasts.map((beast, slot) => [beast.name.toLowerCase(), hp[slot]])) as Record<string, number>;
};
/** 2–3; kept left to right inside an Arabic line, where the dash would turn the two round */
export const rangeIn = (lang: string, [low, high]: readonly number[]) => {
	const text = `${formatNumberIn(lang, low)}\u2013${formatNumberIn(lang, high)}`;
	return lang === 'ar' ? `\u2066${text}\u2069` : text;
};
const spinsFrom = (beast: string) => rewards.season.find((reward) => reward.beast === beast)?.addSpins ?? 0;

export type FeatureMode = 'headcount' | 'gilt' | 'royalheadcount' | 'royalgilt';
export const openingOf = (mode: FeatureMode) => features[mode];

/** what a mode's one-line description is filled with */
export const modeVars = (mode: string) => {
	const feature = features[mode as FeatureMode] as { spins: number; mult: number; per_kill: number } | undefined;
	return {
		...healthIn(mode),
		snailFull: healthIn('base').snail,
		times: (FEATURE.timesAsOften as Record<string, number>)[mode] ?? 1,
		...(feature ? { spins: feature.spins, mult: feature.mult, perKill: feature.per_kill } : {}),
	};
};

/** what the copy's {placeholders} are filled with */
export const featureTextVars = (lang: string) => ({
	grid: `${config.numReels}×${config.numRows[0]}`,
	reels: config.numReels,
	rows: config.numRows[0],
	n: FEATURE.minCluster,
	hit: FEATURE.damagePerSymbol,
	strike: FEATURE.strikeOutMaxHp,
	boss: healthIn('base').lion,
	seasonSpins: features.naturalSeason.spins,
	seasonMult: features.naturalSeason.mult,
	seasonKill: features.naturalSeason.per_kill,
	royalKill: features.royalheadcount.per_kill,
	again: rangeIn(lang, rewards.basegame.find((reward) => reward.beast === 'SNAIL')?.prize ?? []),
	goldSpins: features.naturalGold.spins,
	goldMult: features.naturalGold.mult,
	catSpins: spinsFrom('CAT'),
	snailSpins: spinsFrom('SNAIL'),
	maxSpins: FEATURE.maxSpins,
	max: formatNumberIn(lang, config.betModes.base.max_win),
});
export const BOSS_STAGES = FEATURE.bossStages;
