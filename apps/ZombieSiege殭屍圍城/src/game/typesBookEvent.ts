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
	/** free games: the sticky W over the board as this spin lands (empty in the base game) */
	stickyWilds: BookStickyWild[];
};

/** A sticky W (free games), rows with the padding (1 = top visible row). */
export type BookStickyWild = { reel: number; row: number; multiplier: number };

/** One survivor's shot along its row. targets: Z turned W (free games: new sticky x1); lifted: sticky W +1. */
export type BookShot = { row: number; targets: Position[]; lifted: Position[]; multiplier: number };

/** Zombie Siege (math-sdk/games/ZombieSiege殭屍圍城/game_events.py): every survivor fires, top row first. */
type BookEventSurvivorShot = {
	index: number;
	type: 'survivorShot';
	shots: BookShot[];
	/** the whole sticky set after the shots */
	stickyWilds: BookStickyWild[];
};

/** The last free spin, after the shots: every sticky W doubled (state after). */
type BookEventDawn = {
	index: number;
	type: 'dawn';
	stickyWilds: BookStickyWild[];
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
	/** FG = HOLD TILL DAWN; SFG = BACKUP ARRIVES (300x, 2 sticky x2); MFG = ALL-OUT ASSAULT (500x, 3 sticky x2) */
	bonusType: 'FG' | 'SFG' | 'MFG';
	/** the sticky W the feature starts with (SFG / MFG) */
	stickyWilds: BookStickyWild[];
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
			/** the sum of the x2+ W in this line's run (1 when none) */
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
	| BookEventSurvivorShot
	| BookEventDawn
	| BookEventWincap
	| BookEventFinalWin
	| BookEventSetWin
	| BookEventFreeSpinEnd
	// customised
	| BookEventCreateBonusSnapshot;

export type Bet = BetType<BookEvent>;
export type BookEventOfType<T> = Extract<BookEvent, { type: T }>;
export type BookEventContext = { bookEvents: BookEvent[] };
