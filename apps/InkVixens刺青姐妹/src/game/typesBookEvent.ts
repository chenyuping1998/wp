import type { BetType } from 'rgs-requests';

import type { SymbolName, RawSymbol, GameType, Position } from './types';

// book events shared with scatter game
type BookEventReveal = {
	index: number;
	type: 'reveal';
	board: RawSymbol[][];
	paddingPositions: number[];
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

type BookEventFreeSpinTrigger = {
	index: number;
	type: 'freeSpinTrigger';
	hostess?: 'sable' | 'ruby';
	totalFs: number;
	positions: Position[];
	// the back piece the feature opens with (feature menu entries can start with finished panels)
	inked: number;
	level: number;
	painted: { from: SymbolName; to: SymbolName }[];
};

type BookEventUpdateFreeSpin = {
	index: number;
	type: 'updateFreeSpin';
	amount: number;
	total: number;
};

type BookEventFreeSpinRetrigger = {
	index: number;
	type: 'freeSpinRetrigger';
	totalFs: number;
	positions: Position[];
};

type BookEventUpdateGlobalMult = {
	index: number;
	type: 'updateGlobalMult';
	globalMult: number;
};

type BookEventSetWin = {
	index: number;
	type: 'setWin';
	amount: number;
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
		win: number;
		positions: Position[];
		// Lines: src/calculations/lines.py. globalMult is the free-spin wheel's
		// held value (1 in the base game).
		meta: {
			lineIndex: number;
			multiplier: number;
			winWithoutMult: number;
			globalMult: number;
			lineMultiplier: number;
		};
	}[];
};

// Ink Vixens (2027-01-02 math, INKVIXENS_SPEC.md). Rows are padded (visible 1..5).
type Cell = { reel: number; row: number };

// Exactly two Scatters: their reels hold and the others spin once more. `board` is the whole new board.
type BookEventMoonRespin = {
	index: number;
	type: 'moonRespin';
	lockedReels: number[];
	board: RawSymbol[][];
	paddingPositions: number[];
	anticipation: number[];
};

// The artist's move, before winInfo: on some base game spins (after any respin) and on every free spin.
// Sable: one unbroken line of neighbouring cells in drawing order, every one turned WILD (never a Scatter).
// Ruby: every `from` symbol in view is recoloured into `to`. The list can be empty.
type BookEventHostessAct =
	| { index: number; type: 'hostessAct'; hostess: 'sable'; line: Cell[] }
	| { index: number; type: 'hostessAct'; hostess: 'ruby'; fills: { from: SymbolName; to: SymbolName; cells: Cell[] }[] };

// Free spins, after a paying spin: the back piece moves on one segment per winning line.
// `painted` is what this step added (Ruby's permanent recolours); `multiplier` applies from the next spin.
type BookEventTattooProgress = {
	index: number;
	type: 'tattooProgress';
	inked: number;
	level: number;
	painted: { from: SymbolName; to: SymbolName }[];
	multiplier: number;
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
	| BookEventFreeSpinRetrigger
	| BookEventUpdateFreeSpin
	| BookEventUpdateGlobalMult
	| BookEventWincap
	| BookEventCreateBonusSnapshot
	| BookEventFinalWin
	| BookEventSetWin
	| BookEventFreeSpinEnd
	// Ink Vixens
	| BookEventMoonRespin
	| BookEventHostessAct
	| BookEventTattooProgress;

export type Bet = BetType<BookEvent>;
export type BookEventOfType<T> = Extract<BookEvent, { type: T }>;
export type BookEventContext = { bookEvents: BookEvent[] };
