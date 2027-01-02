/**
 * One translated line per mode for the feature menu, its confirm dialog and the active ticker.
 * The figures mirror the math (math-sdk/games/BrickHogs三隻小豬/game_config.py): change them together.
 */
type T = (key: never, vars?: Record<string, string | number>) => string;

export const MODE_FIGURES = {
	/** free spins (FS_START) */
	fs: 10,
	/** wolf_tracks: free games about this many times as often as base (1/65 against 1/250) */
	tracksX: 4,
	/** FG_KINDS: brick houses and the multiplier at the start */
	fg: { k: 1, m: 2 },
	sfg: { k: 3, m: 3 },
	mfg: { k: 4, m: 3 },
};

const F = MODE_FIGURES;
export const MODE_TEXT: Record<string, (t: T) => string> = {
	WOLF_TRACKS: (t) => t('activeSumTracks' as never, { n: F.tracksX }),
	BUILDING_DAY: (t) => t('activeSumBuilding' as never),
	BONUS: (t) => `${t('buySumFg' as never, { fs: F.fs })} ${t('buySumStart' as never, F.fg)}`,
	SUPER_BONUS: (t) => `${t('buySumFg' as never, { fs: F.fs })} ${t('buySumStart' as never, F.sfg)}`,
	MEGA_BONUS: (t) => `${t('buySumFg' as never, { fs: F.fs })} ${t('buySumStart' as never, F.mfg)}`,
};
