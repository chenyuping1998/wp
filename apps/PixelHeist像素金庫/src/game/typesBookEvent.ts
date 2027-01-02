import type { BetType } from 'rgs-requests';

import type { SymbolName, RawSymbol, GameType, Position } from './types';

type BookEventReveal = {
	index: number;
	type: 'reveal';
	/** board[reel][row], 5 reels x 7 (one padding row above and below); row 1 is the first visible row */
	board: RawSymbol[][];
	paddingPositions: number[];
	/** per reel: 0 = no tease; 1, 2, 3 on the reels after the tease starts */
	anticipation: number[];
	gameType: GameType;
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
			/** ways: how many ways this symbol pays */
			ways: number;
			multiplier: number;
			winWithoutMult: number;
			globalMult?: number;
			lineMultiplier: number;
		};
	}[];
};

/** A cell of the Hold & Spin board (rows with the padding, 1 = top visible row); value in book units. */
export type BookHoldCell = { reel: number; row: number; name: 'V' | 'D' | 'K' | 'A'; value: number };

/**
 * Pixel Heist (math-sdk/games/PixelHeist像素金庫/game_events.py). 6+ V trigger Hold & Spin: HS (natural / 100x),
 * SHS (300x BIG VAULT), MHS (500x CENTRAL BANK). The vaults lock with their values; respins = 3.
 */
type BookEventHoldSpinTrigger = {
	index: number;
	type: 'holdSpinTrigger';
	bonusType: 'HS' | 'SHS' | 'MHS';
	vaults: { reel: number; row: number; value: number }[];
	respins: number;
};

/** One respin. Order of play: landings -> each dynamite (reading order) -> every key collects -> reset. */
export type BookRespin = {
	spin: number;
	/** the new cells as they landed (V with its face value; D, K, A with 0) */
	landed: BookHoldCell[];
	/** each dynamite and the row cells it doubled, values right after that blast */
	dynamite: { reel: number; row: number; cells: { reel: number; row: number; value: number }[] }[];
	/** every key on the board, in reading order, its value right after it collected */
	keys: { reel: number; row: number; value: number }[];
	/** a V or A landed: the respins went back to 3 */
	reset: boolean;
	respinsLeft: number;
	/** the board's sum after the respin */
	total: number;
};
type BookEventRespin = { index: number; type: 'respin' } & BookRespin;

export type BookHoldEnd = {
	cells: BookHoldCell[];
	/** all 20 cells filled */
	grand: boolean;
	grandValue: number;
	/** the feature's pay (capped) */
	amount: number;
};
type BookEventHoldSpinEnd = { index: number; type: 'holdSpinEnd' } & BookHoldEnd;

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
	| BookEventHoldSpinTrigger
	| BookEventRespin
	| BookEventHoldSpinEnd
	| BookEventWincap
	| BookEventFinalWin
	| BookEventSetWin
	| BookEventFreeSpinEnd
	// customised
	| BookEventCreateBonusSnapshot;

export type Bet = BetType<BookEvent>;
export type BookEventOfType<T> = Extract<BookEvent, { type: T }>;
export type BookEventContext = { bookEvents: BookEvent[] };
