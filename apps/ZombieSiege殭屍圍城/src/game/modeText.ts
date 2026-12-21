/**
 * One translated line per mode for the feature menu, its confirm dialog and the active ticker.
 * The figures mirror the math (math-sdk/games/ZombieSiege殭屍圍城/game_config.py): change them together.
 */
type T = (key: never, vars?: Record<string, string | number>) => string;

export const MODE_FIGURES = {
	/** free spins (FS_START) */
	fs: 10,
	/** alarm: free games about this many times as often as base (reweight SPINS: 1/380 vs 1/75) */
	alarmX: 5,
	/** rescue: SHOT_MULT */
	rescueMult: 2,
	/** FG_KINDS: sticky W at the start, and their multiplier */
	sfg: { k: 2, m: 2 },
	mfg: { k: 3, m: 2 },
};

const F = MODE_FIGURES;
export const MODE_TEXT: Record<string, (t: T) => string> = {
	ALARM: (t) => t('activeSumAlarm' as never, { n: F.alarmX }),
	RESCUE: (t) => t('activeSumRescue' as never, { n: F.rescueMult }),
	BONUS: (t) => t('buySumFg' as never, { fs: F.fs }),
	SUPER_BONUS: (t) => `${t('buySumFg' as never, { fs: F.fs })} ${t('buySumStart' as never, F.sfg)}`,
	MEGA_BONUS: (t) => `${t('buySumFg' as never, { fs: F.fs })} ${t('buySumStart' as never, F.mfg)}`,
};
