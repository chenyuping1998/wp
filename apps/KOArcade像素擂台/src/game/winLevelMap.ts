import { BOOK_AMOUNT_MULTIPLIER } from 'constants-shared/bet';
import { SECOND } from 'constants-shared/time';

// Four levels from the math (game_config.get_win_level, SPEC §2.7), bet multiples:
//
//     level 1   < 25x      lines (10x-25x: the number on the board, client side)
//     level 2   25-50x     BIG WIN
//     level 3   50-100x    SUPER WIN
//     level 4   >= 100x    MEGA WIN
//     max       = cap      MAX WIN (frontend-only: the wincap event)
//
// Each big-win level runs 3.0 s (REF_TIMING.bigWin); presentDuration is kept
// for the shared count-up helpers.
const BANNER_PRESENT = 3 * SECOND;

export const winLevelMap = {
	1: {
		level: 1,
		alias: 'zero',
		type: 'small',
		text: null,
		presentDuration: 0,
		sound: { sfx: undefined, bgm: undefined },
		animation: undefined,
	},
	2: {
		level: 2,
		alias: 'big',
		type: 'big',
		text: 'BIG WIN',
		presentDuration: BANNER_PRESENT,
		sound: { sfx: 'sfx_winlevel_big', bgm: 'bgm_winlevel_big' },
		animation: { intro: 'big_win_intro', idle: 'big_win_idle', outro: 'big_win_exit' },
	},
	3: {
		level: 3,
		alias: 'superwin',
		type: 'big',
		text: 'SUPER WIN',
		presentDuration: BANNER_PRESENT,
		sound: { sfx: 'sfx_winlevel_superwin', bgm: 'bgm_winlevel_superwin' },
		animation: { intro: 'super_win_intro', idle: 'super_win_idle', outro: 'super_win_exit' },
	},
	4: {
		level: 4,
		alias: 'mega',
		type: 'big',
		text: 'MEGA WIN',
		presentDuration: BANNER_PRESENT,
		sound: { sfx: 'sfx_winlevel_mega', bgm: 'bgm_winlevel_mega' },
		animation: { intro: 'mega_win_intro', idle: 'mega_win_idle', outro: 'mega_win_exit' },
	},
	max: {
		level: 5,
		alias: 'max',
		type: 'big',
		text: 'MAX WIN',
		presentDuration: BANNER_PRESENT,
		sound: { sfx: 'sfx_winlevel_max', bgm: 'bgm_winlevel_max' },
		animation: { intro: 'max_win_intro', idle: 'max_win_idle', outro: 'max_win_exit' },
	},
} as const;

export type WinLevelMap = typeof winLevelMap;
export type WinLevel = keyof typeof winLevelMap;
export type WinLevelData = WinLevelMap[WinLevel];
export type WinLevelAlias = WinLevelData['alias'];

import config from './config';

/** The max-win cap in bet multiples (the highest config.betModes[*].max_win; the one-spin super modes cap lower and
 * end on the book's own wincap event). */
export const MAX_WIN_MULTIPLE = config.betModes.base.max_win;

/** A MEGA win that reaches the cap is MAX WIN (the math only emits 1-4). */
export const withMaxWin = (winLevelData: WinLevelData, bookEventAmount: number): WinLevelData =>
	winLevelData?.level === 4 && bookEventAmount / BOOK_AMOUNT_MULTIPLIER >= MAX_WIN_MULTIPLE
		? winLevelMap.max
		: winLevelData;
