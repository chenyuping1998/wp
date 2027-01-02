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
	/** free games: the mech standing on the board as this spin lands; null in the base game (it lands as MECH on reel 3) */
	mech: BookMech | null;
};

/** The mech: its top-left cell (row 1 = top visible row), size 1-3, multiplier, cores towards the next growth or rung. */
export type BookMech = { reel: number; row: number; size: number; multiplier: number; charge: number };

/** One walk: path = the top-left cells it goes through (first = where it stands); core = what it absorbs at the end
 *  (null: a plain patrol step); then its state AFTER absorbing. */
export type BookMechStep = { path: Position[]; core: Position | null } & BookMech;

/** Mecha Squad (math-sdk/games/MechaSquad機甲小隊/game_events.py): the mech's whole move on this board. */
type BookEventMechMove = {
	index: number;
	type: 'mechMove';
	steps: BookMechStep[];
	/** the cells it walked over and left: WILD for this spin */
	footprints: Position[];
	/** free spins won by growing (free games) */
	addedSpins: number;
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
	/** FG = CORE RUSH; SFG = TITAN PROTOCOL (starts 2x2, x2); MFG = FINAL FORM (starts 3x3) */
	bonusType: 'FG' | 'SFG' | 'MFG';
	/** the mech the feature starts with */
	mech: BookMech;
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
			/** the mech's multiplier when the run goes through its body, else 1 */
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
	| BookEventMechMove
	| BookEventWincap
	| BookEventFinalWin
	| BookEventSetWin
	| BookEventFreeSpinEnd
	// customised
	| BookEventCreateBonusSnapshot;

export type Bet = BetType<BookEvent>;
export type BookEventOfType<T> = Extract<BookEvent, { type: T }>;
export type BookEventContext = { bookEvents: BookEvent[] };
