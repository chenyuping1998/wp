import { BOOK_AMOUNT_MULTIPLIER } from 'constants-shared/bet';

import config from './config';
import { BIG_WIN } from './showTiming';

/**
 * Win levels, as the maths gives them (setWin.winLevel): from 25x, 50x, 100x, 200x the bet. Under 25x there is no banner.
 * The sixth is ours: the cap.
 *
 * One banner climbs: a MEGA WIN opens as BIG WIN and its title changes as the count passes 50x and 100x (Win.svelte), so
 * the time a level takes is one count and a jump for every further title (game/timing/board.ts BIG_WIN).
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

/** seconds of counting */
export const countSeconds = (top: WinLevelData, tier: 0 | 1 | 2) => BIG_WIN.count[tier] + BIG_WIN.upgrade[tier] * Math.max(0, top.steps - 1);
/**
 * The amount on the banner after `time` seconds of counting. Every title gets its own time, however far apart the amounts
 * are: BIG WIN the whole of BIG_WIN.count, each further one BIG_WIN.upgrade. MAX WIN stands on the last amount alone, so
 * the title before it has its time too and runs away towards the cap.
 */
export const countAt = (time: number, target: number, top: WinLevelData, tier: 0 | 1 | 2) => {
	const total = countSeconds(top, tier);
	const climbed = Object.values(winLevelMap).filter((data) => data.level > 2 && data.level <= Math.min(5, top.level));
	const marks = [[0, 0], ...climbed.map((data, i) => [BIG_WIN.count[tier] + BIG_WIN.upgrade[tier] * i, data.from * BOOK_AMOUNT_MULTIPLIER]), [total, target]];
	const next = marks.findIndex(([at]) => time < at);
	if (next < 0) return target;
	const [[from, a], [to, b]] = [marks[Math.max(0, next - 1)], marks[next]];
	const u = Math.max(0, (time - from) / (to - from));
	const last = next === marks.length - 1;
	return Math.round(a + (b - a) * (last && top.alias === 'max' ? u ** 2.4 : last ? 1 - (1 - u) ** 2 : next === 1 ? u ** 1.3 : u));
};
export const holdSeconds = (top: WinLevelData, tier: 0 | 1 | 2) => (top.level >= 4 ? BIG_WIN.holdTop : BIG_WIN.hold)[tier];
