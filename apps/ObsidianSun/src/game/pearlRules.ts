import config from './config';

// Tulip bulb (M) values for the player-facing texts (rules, pay table, buy menu,
// feature cards), read from the maths export (math-sdk obsidian_sun PEARL_VALUES
// via design/sync_math_config.mjs) — never typed in. Any number of bulbs can sit
// on a board; their values add up.
const values = config.pearls.values as number[];
// math v2 (2026-11-24): Super Free Spins draw from the same value table as Free Spins
// (free_pearls); what changes is the reels, which carry about twice as many bulbs
// (super_fs_reels). superValues/superMin stay exported so callers read one source.
const superValues = values;
export const pearlRules = {
	values,
	superValues,
	min: Math.min(...values),
	max: Math.max(...values),
	superMin: Math.min(...superValues),
};
