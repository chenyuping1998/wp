/**
 * One translated line per mode for the feature menu, its confirm dialog and the active ticker.
 * The figures mirror the math (math-sdk/games/PixelHeist像素金庫/game_config.py + reweight.py SPINS).
 */
type T = (key: never, vars?: Record<string, string | number>) => string;

export const MODE_FIGURES = {
	/** RESPINS */
	respins: 3,
	/** heat: Hold & Spin about this many times as often as base (reweight SPINS: 1/290 vs 1/78 = 3.7, said as about 4) */
	heatX: 4,
	/** inside: Hold & Spin about once in this many spins (reweight SPINS 1/24) */
	insideEvery: 24,
	/** lowest vault value of the SHS / MHS tables (VALUES) */
	shsFrom: 3,
	mhsFrom: 5,
};

const F = MODE_FIGURES;
export const MODE_TEXT: Record<string, (t: T) => string> = {
	HEAT: (t) => t('activeSumHeat' as never, { n: F.heatX }),
	INSIDE: (t) => t('activeSumInside' as never, { n: F.insideEvery }),
	BONUS: (t) => t('buySumHs' as never, { r: F.respins }),
	SUPER_BONUS: (t) => t('buySumRich' as never, { v: F.shsFrom }),
	MEGA_BONUS: (t) => t('buySumRich' as never, { v: F.mhsFrom }),
};
