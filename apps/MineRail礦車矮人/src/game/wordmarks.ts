import { FEATURE_NAMES } from './featureRules';

export const WORDMARKS: Record<string, { key: string; aspect: number }> = {
	[FEATURE_NAMES.car]: { key: 'mrWordRailRush', aspect: 380 / 50 },
	[FEATURE_NAMES.duel]: { key: 'mrWordDynamiteDuel', aspect: 380 / 47 },
	[FEATURE_NAMES.extra]: { key: 'mrWordSmelter', aspect: 380 / 52 },
	[FEATURE_NAMES.fg]: { key: 'mrWordLavaDepths', aspect: 380 / 47 },
	[FEATURE_NAMES.sfg]: { key: 'mrWordGemCavern', aspect: 380 / 48 },
	'FREE SPINS': { key: 'mrWordFreeSpins', aspect: 380 / 46 },
	WILD: { key: 'mrWordWild', aspect: 380 / 60 },
};
