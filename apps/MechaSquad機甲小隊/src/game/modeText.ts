/**
 * One translated line per mode for the feature menu, its confirm dialog and the active ticker.
 * The figures mirror the math (math-sdk/games/MechaSquad機甲小隊/game_config.py): change them together.
 */
type T = (key: never, vars?: Record<string, string | number>) => string;

export const MODE_FIGURES = {
	/** free spins (FS_START) */
	fs: 10,
	/** scramble: free games about this many times as often as base (1/78 against 1/330) */
	scrambleX: 4,
	/** FG_KINDS: the mech's size and multiplier at the start */
	sfg: { k: 2, m: 2 },
	mfg: { k: 3, m: 1 },
};

const F = MODE_FIGURES;
export const MODE_TEXT: Record<string, (t: T) => string> = {
	SCRAMBLE: (t) => t('activeSumScramble' as never, { n: F.scrambleX }),
	HANGAR: (t) => t('activeSumHangar' as never),
	BONUS: (t) => t('buySumFg' as never, { fs: F.fs }),
	SUPER_BONUS: (t) => `${t('buySumFg' as never, { fs: F.fs })} ${t('buySumStart' as never, F.sfg)}`,
	MEGA_BONUS: (t) => `${t('buySumFg' as never, { fs: F.fs })} ${t('buySumStart' as never, F.mfg)}`,
};
