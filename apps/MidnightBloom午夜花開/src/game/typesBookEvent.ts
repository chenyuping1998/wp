import type { BetType } from 'rgs-requests';

import type { SymbolName, RawSymbol, GameType, Position } from './types';

// book events shared with scatter game
type FreeSpinProgress = { amount: number; total: number };

type BookEventReveal = {
	freeSpin?: FreeSpinProgress;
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
	hostess?: 'vesper' | 'isolde';
	totalFs: number;
	positions: Position[];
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

// Midnight Bloom (2026-12-20 math, MIDNIGHT_數學需求單.md §6). Rows are padded (visible 1..5).
type Cell = { reel: number; row: number };

// Exactly two Scatters: their reels hold in moonlight and the others spin once more. `board` is the whole new board.
type BookEventMoonRespin = {
	index: number;
	type: 'moonRespin';
	lockedReels: number[];
	board: RawSymbol[][];
	paddingPositions: number[];
	anticipation: number[];
};

// The hostess acts on a base game spin, after any Moon Respin and before winInfo.
// Vesper: each vine's cells bottom-up, every one turned WILD (Scatters are skipped and not listed).
// Isolde: potions on cells; a winning line multiplies by the sum of the potions on its winning positions.
type BookEventHostessAct =
	| { index: number; type: 'hostessAct'; hostess: 'vesper'; vines: { reel: number; cells: Cell[] }[] }
	| { index: number; type: 'hostessAct'; hostess: 'isolde'; potions: (Cell & { value: number })[] };

// Vesper's free spins, before each reveal: every sticky Wild grows into one neighbour. `sticky` is all of them after.
type BookEventVineGrowth = {
	index: number;
	type: 'vineGrowth';
	freeSpin?: FreeSpinProgress;
	seeded?: Cell[];
	grown: { from: Cell; to: Cell }[];
	sticky: Cell[];
};

// Vesper's free spins, after a reveal: Wilds that landed this spin and stick. `sticky` is all of them after.
type BookEventStickyWilds = {
	index: number;
	type: 'stickyWilds';
	added: Cell[];
	sticky: Cell[];
};

// Isolde's free spins, after a reveal: potions landing; `total` is the cell's value after (<= 50).
// grid[reel][row - 1] is every visible cell's multiplier (1 = none).
type BookEventPotionDrop = {
	index: number;
	type: 'potionDrop';
	drops: (Cell & { value: number; total: number })[];
	grid: number[][];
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
	// Midnight Bloom
	| BookEventMoonRespin
	| BookEventHostessAct
	| BookEventVineGrowth
	| BookEventStickyWilds
	| BookEventPotionDrop;

export type Bet = BetType<BookEvent>;
export type BookEventOfType<T> = Extract<BookEvent, { type: T }>;
export type BookEventContext = { bookEvents: BookEvent[] };
