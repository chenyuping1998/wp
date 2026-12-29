import type { BetType } from 'rgs-requests';

import type { SymbolName, RawSymbol, GameType, Position } from './types';
import type { RoundView } from './roundView';

/**
 * The math's events (new-games/early-bid/MATH_READY_MINI.md). Amounts are hundredths of the base bet; row 0 is the top row
 * and there are no padding rows. A digit of 0 means "not open": it is data, it is never drawn.
 */
type BookEventReveal = {
	index: number;
	type: 'reveal';
	/** board[reel][row], 5 x 4 */
	board: RawSymbol[][];
	/** 1, 2, 3... on the reels after the second scatter, else 0 */
	anticipation: number[];
	gameType: GameType;
};

export type RaisedPaddle = { reel: number; row: number; digit: number; kind: 'open' | 'raise' };
/** paddles go up as soon as they are on the table, win or not; their cells are WILD from here on */
type BookEventPaddleRaise = { index: number; type: 'paddleRaise'; paddles: RaisedPaddle[]; digits: number[] };

type BookEventWinInfo = {
	index: number;
	type: 'winInfo';
	/** before the multiplier */
	totalWin: number;
	wins: { symbol: SymbolName; kind: number; win: number; positions: Position[]; meta: { lineIndex: number } }[];
};
/** the line wins of this spin (or of the whole sale) so far, before the multiplier */
type BookEventUpdateTumbleWin = { index: number; type: 'updateTumbleWin'; amount: number };
/** the bottom row leaves, the board moves down one, this row enters at row 0 */
type BookEventRowPush = { index: number; type: 'rowPush'; newRow: RawSymbol[] };
/** the spin won, somebody is up, the swan is not: does she wake? */
type BookEventSwanCall = { index: number; type: 'swanCall'; woke: boolean; digit: number; digits: number[] };
/** the gavel. `amount` is the plain product and can be over the cap (bookOrder.settledAmount) */
type BookEventBidRead = {
	index: number;
	type: 'bidRead';
	digits: number[];
	length: number;
	value: number;
	lineWin: number;
	amount: number;
};

type BookEventSetWin = {
	index: number;
	type: 'setWin';
	amount: number;
	/** 1 regular, 2 BIG, 3 SUPER, 4 MEGA, 5 EPIC (bet multiples 25 / 50 / 100 / 200) */
	winLevel: number;
};
type BookEventSetTotalWin = { index: number; type: 'setTotalWin'; amount: number };
type BookEventFinalWin = { index: number; type: 'finalWin'; amount: number };
type BookEventWincap = { index: number; type: 'wincap'; amount: number };

type BookEventFreeSpinTrigger = {
	index: number;
	type: 'freeSpinTrigger';
	/** 0 for WHITE GLOVE SALE: it is one continuous session, never written as a number of spins */
	totalFs: number;
	/** on the OPENING board of the spin (roundView.cellsNow) */
	positions: Position[];
	feature: 'reserve' | 'glove';
	/** the lowest digit a paddle can show when the feature starts */
	reserveStart: number;
};
/** `amount` = free spins already played (0 on the first) */
type BookEventUpdateFreeSpin = { index: number; type: 'updateFreeSpin'; amount: number; total: number };
type BookEventFreeSpinRetrigger = { index: number; type: 'freeSpinRetrigger'; totalFs: number; positions: Position[] };
type BookEventFreeSpinEnd = { index: number; type: 'freeSpinEnd'; amount: number; winLevel: number };

/** paddles counted towards the next number that leaves; can pass the target inside one spin */
type BookEventReserveCount = { index: number; type: 'reserveCount'; count: number; target: number };
/** the lowest digit is `reserve` from now on */
type BookEventReserveUp = { index: number; type: 'reserveUp'; reserve: number; count: number; target: number };
/** WHITE GLOVE SALE opens, two paddles already up; its one reveal follows */
type BookEventSaleStart = { index: number; type: 'saleStart'; target: number; digits: number[]; reserveStart: number };
type BookEventSaleCount = { index: number; type: 'saleCount'; count: number; target: number; added: number };

// customised: the table of a resumed or replayed round up to the first event it plays (game/utils.ts)
type BookEventCreateBonusSnapshot = { index: number; type: 'createBonusSnapshot'; view: RoundView };

export type BookEvent =
	| BookEventReveal
	| BookEventPaddleRaise
	| BookEventWinInfo
	| BookEventUpdateTumbleWin
	| BookEventRowPush
	| BookEventSwanCall
	| BookEventBidRead
	| BookEventSetWin
	| BookEventSetTotalWin
	| BookEventFinalWin
	| BookEventWincap
	| BookEventFreeSpinTrigger
	| BookEventUpdateFreeSpin
	| BookEventFreeSpinRetrigger
	| BookEventFreeSpinEnd
	| BookEventReserveCount
	| BookEventReserveUp
	| BookEventSaleStart
	| BookEventSaleCount
	| BookEventCreateBonusSnapshot;

export type Bet = BetType<BookEvent>;
export type BookEventOfType<T> = Extract<BookEvent, { type: T }>;
export type BookEventContext = { bookEvents: BookEvent[] };
