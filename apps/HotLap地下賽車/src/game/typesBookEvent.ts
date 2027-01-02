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
	hostess?: 'roxy' | 'jade';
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

// HOT LAP (2026-12-22 math, proposals/HotLap地下賽車/HOTLAP_數學需求單.md). Rows are padded (visible 1..5).
type Cell = { reel: number; row: number };
// Full Burn (HOT LAP, 2026-12-22): a reel whose five cells are all WILD carries a 2x or 3x for every line through it.
type ReelBurn = { reel: number; value: number };
// Roxy's free spins, after stickyWilds: reels completed by sticky Wilds; the multiplier stays until the feature ends.
type BookEventFullBurn = { index: number; type: 'fullBurn'; reels: ReelBurn[] };

// Exactly two Scatters: their reels hold under the red lights and the others spin once more. `board` is the whole new board.
type BookEventMoonRespin = {
	index: number;
	type: 'moonRespin';
	lockedReels: number[];
	board: RawSymbol[][];
	paddingPositions: number[];
	anticipation: number[];
};

// The hostess acts on a base game spin, after any Moon Respin and before winInfo.
// Roxy: each vine's cells bottom-up, every one turned WILD (Scatters are skipped and not listed).
// Jade: potions on cells; a winning line multiplies by the sum of the potions on its winning positions.
type BookEventHostessAct =
	| { index: number; type: 'hostessAct'; hostess: 'roxy'; vines: { reel: number; cells: Cell[] }[]; fullBurn?: ReelBurn[] }
	| { index: number; type: 'hostessAct'; hostess: 'jade'; potions: (Cell & { value: number })[] };

// Roxy's free spins, before each reveal: every sticky Wild grows into one neighbour. `sticky` is all of them after.
type BookEventVineGrowth = {
	index: number;
	type: 'vineGrowth';
	freeSpin?: FreeSpinProgress;
	seeded?: Cell[];
	grown: { from: Cell; to: Cell }[];
	sticky: Cell[];
};

// Roxy's free spins, after a reveal: Wilds that landed this spin and stick. `sticky` is all of them after.
type BookEventStickyWilds = {
	index: number;
	type: 'stickyWilds';
	added: Cell[];
	sticky: Cell[];
};

// Jade's free spins, after a reveal: potions landing; `total` is the cell's value after (<= 50).
// grid[reel][row - 1] is every visible cell's multiplier (1 = none).
type BookEventPotionDrop = {
	index: number;
	type: 'potionDrop';
	drops: (Cell & { value: number; total: number })[];
	// Overheat: a cell reaching 10x for the first time sprays 2x onto one neighbour, after the drops. `total` is `to` after.
	spills?: { from: Cell; to: Cell; value: number; total: number }[];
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
	// HOT LAP
	| BookEventMoonRespin
	| BookEventHostessAct
	| BookEventVineGrowth
	| BookEventStickyWilds
	| BookEventPotionDrop
	| BookEventFullBurn;

export type Bet = BetType<BookEvent>;
export type BookEventOfType<T> = Extract<BookEvent, { type: T }>;
export type BookEventContext = { bookEvents: BookEvent[] };
