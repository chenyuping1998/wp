import { BOOK_AMOUNT_MULTIPLIER } from 'constants-shared/bet';

import config from './config';
import { BIG_WIN } from './showTiming';

/**
 * Win levels, as the maths gives them (setWin.winLevel): from 25x, 50x, 100x, 200x the bet. Under 25x there is no banner.
 * The sixth is ours: a level 5 that reaches the cap.
 *
 * One banner climbs: a MEGA WIN opens as BIG WIN and its title changes as the count passes 50x and 100x (Win.svelte), so
 * the time a level takes is its number of steps (game/showTiming.ts BIG_WIN).
 */
const level = <N extends number, A extends string>(n: N, alias: A, from: number) => ({
	level: n,
	alias,
	type: n > 1 ? ('big' as const) : ('small' as const),
	/** bet multiple this title starts at */
	from,
	/** how many titles the count climbs through */
	steps: Math.max(0, n - 1),
});

export const winLevelMap = {
	1: level(1, 'zero', 0),
	2: level(2, 'big', 25),
	3: level(3, 'superwin', 50),
	4: level(4, 'mega', 100),
	5: level(5, 'epic', 200),
	6: level(6, 'max', config.betModes.base.max_win),
} as const;

export type WinLevelMap = typeof winLevelMap;
export type WinLevel = keyof typeof winLevelMap;
export type WinLevelData = WinLevelMap[WinLevel];
export type WinLevelAlias = WinLevelData['alias'];

/** the maths' win cap, in bet multiples (the same in every mode) */
export const MAX_WIN_MULTIPLE = config.betModes.base.max_win;

/** A level 5 win that reaches the cap is MAX WIN. The maths only sends 1 to 5. */
export const withMaxWin = (winLevelData: WinLevelData, bookEventAmount: number): WinLevelData =>
	winLevelData?.level === 5 && bookEventAmount / BOOK_AMOUNT_MULTIPLIER >= MAX_WIN_MULTIPLE ? winLevelMap[6] : winLevelData;

/** the title for an amount on its way up */
export const levelAt = (amount: number, top: WinLevelData): WinLevelData => {
	const multiple = amount / BOOK_AMOUNT_MULTIPLIER;
	const levels = Object.values(winLevelMap).filter((data) => data.level > 1 && data.level <= top.level) as WinLevelData[];
	return levels.reduce((best, data) => (multiple >= data.from ? data : best), levels[0] ?? top);
};

/** seconds of counting: a step per title, never over the ceiling */
export const countSeconds = (top: WinLevelData, tier: 0 | 1 | 2) =>
	Math.min(BIG_WIN.max[tier], BIG_WIN.perTier[tier] * Math.max(1, Math.min(4, top.steps)));
