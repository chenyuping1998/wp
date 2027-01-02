import type { BetType } from 'rgs-requests';

import type { SymbolName, RawSymbol, GameType, Position } from './types';

type BookEventReveal = {
	index: number;
	type: 'reveal';
	/** board[reel][row], 5 reels x 7 (one padding row above and below); row 1 is the first visible row */
	board: RawSymbol[][];
	paddingPositions: number[];
	/** per reel: 0 = no tease; 1, 2, 3 on the reels after two scatters */
	anticipation: number[];
	gameType: GameType;
	/** the houses standing on the board as this spin lands, and the board's multiplier */
	houses: BookHouse[];
	multiplier: number;
	/** the base game: the other cells spin again after the wolf blew */
	respin: boolean;
};

/** a house on a cell (row 1 = top visible row): 1 straw, 2 wood, 3 brick. The cell is WILD while it stands. */
export type BookHouse = { reel: number; row: number; tier: number };
/** `from` 0: a new house, else one tier up; `chimney`: on a brick house, the multiplier climbs to `multiplier` */
export type BookHouseBuilt = BookHouse & { from: number; chimney: boolean; multiplier: number };

/** Brick Hogs (math-sdk/games/BrickHogs三隻小豬/game_events.py) */
type BookEventHouseBuild = { index: number; type: 'houseBuild'; built: BookHouseBuilt[] };
type BookEventWolfBlow = {
	index: number;
	type: 'wolfBlow';
	/** which breath of this spin / feature, from 1 */
	puff: number;
	fallen: Position[];
	/** what is left standing, and the multiplier after it */
	houses: BookHouse[];
	multiplier: number;
};

type BookEventSetTotalWin = {
	index: number;
	type: 'setTotalWin';
	amount: number;
};

type BookEventFinalWin = {
	index: number;
	type: 'finalWin';
	amount: number;
};

type BookEventFreeSpinTrigger = {
	index: number;
	type: 'freeSpinTrigger';
	totalFs: number;
	/** the scatter cells */
	positions: Position[];
	/** FG = STRAW NIGHT; SFG = BRICK NIGHT; MFG = WOLF MOON */
	bonusType: 'FG' | 'SFG' | 'MFG';
	/** the brick houses and the multiplier the feature starts with */
	houses: BookHouse[];
	multiplier: number;
};

type BookEventUpdateFreeSpin = {
	index: number;
	type: 'updateFreeSpin';
	/** 1-based spin number */
	amount: number;
	total: number;
};

type BookEventSetWin = {
	index: number;
	type: 'setWin';
	amount: number;
	/** 1 regular, 2 BIG >= 25x, 3 SUPER >= 50x, 4 MEGA >= 100x */
	winLevel: number;
};

type BookEventFreeSpinEnd = {
	index: number;
	type: 'freeSpinEnd';
	amount: number;
	winLevel: number;
};

type BookEventWinInfo = {
	index: number;
	type: 'winInfo';
	totalWin: number;
	wins: {
		symbol: SymbolName;
		kind: number;
		/** book units, already multiplied */
		win: number;
		positions: Position[];
		meta: {
			lineIndex: number;
			/** the board's multiplier */
			multiplier: number;
			winWithoutMult: number;
			globalMult?: number;
			lineMultiplier: number;
		};
	}[];
};

type BookEventWincap = {
	index: number;
	type: 'wincap';
	amount: number;
};

// customised
type BookEventCreateBonusSnapshot = {
	index: number;
	type: 'createBonusSnapshot';
	bookEvents: BookEvent[];
};

export type BookEvent =
	| BookEventReveal
	| BookEventWinInfo
	| BookEventSetTotalWin
	| BookEventFreeSpinTrigger
	| BookEventUpdateFreeSpin
	| BookEventHouseBuild
	| BookEventWolfBlow
	| BookEventWincap
	| BookEventFinalWin
	| BookEventSetWin
	| BookEventFreeSpinEnd
	// customised
	| BookEventCreateBonusSnapshot;

export type Bet = BetType<BookEvent>;
export type BookEventOfType<T> = Extract<BookEvent, { type: T }>;
export type BookEventContext = { bookEvents: BookEvent[] };
