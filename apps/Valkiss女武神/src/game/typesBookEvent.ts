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
	hostess?: 'sigrun' | 'freya';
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

// VALKISS (2026-12-22 math, proposals/Valkiss女武神/VALKISS_數學需求單.md). Rows are padded (visible 1..5).
type Cell = { reel: number; row: number };
// Shield Wall: three or more side-by-side shields in one row, reels from..to inclusive; each of them counts 1x more.
export type ShieldWall = { row: number; from: number; to: number };

// Exactly two Scatters: their reels hold in the gate's light and the others spin once more. `board` is the whole new board.
type BookEventMoonRespin = {
	index: number;
	type: 'moonRespin';
	lockedReels: number[];
	board: RawSymbol[][];
	paddingPositions: number[];
	anticipation: number[];
};

// The hostess acts on a base game spin, after any Moon Respin and before winInfo.
// Sigrun: each spear's cells left to right, every one turned WILD (Scatters are skipped and not listed).
// Freya: shields on cells; a winning line multiplies by the sum of the shields on its winning positions.
type BookEventHostessAct =
	| { index: number; type: 'hostessAct'; hostess: 'sigrun'; spears: { row: number; cells: Cell[] }[] }
	| { index: number; type: 'hostessAct'; hostess: 'freya'; potions: (Cell & { value: number })[]; walls?: ShieldWall[] };

// Sigrun's free spins, before a reveal: a spear may add 1 or 2 sticky Wilds to one row, left to right. `sticky` is all after.
type BookEventVineGrowth = {
	index: number;
	type: 'vineGrowth';
	freeSpin?: FreeSpinProgress;
	seeded?: Cell[];
	row?: number;
	grown: Cell[];
	sticky: Cell[];
};

// Sigrun's free spins, after a reveal: Wilds that landed this spin and stick. `sticky` is all of them after.
type BookEventStickyWilds = {
	index: number;
	type: 'stickyWilds';
	added: Cell[];
	sticky: Cell[];
};

// Freya's free spins, after a reveal: shields landing; `total` is the shield's own value after (<= 50), without the
// wall's +1x. grid[reel][row - 1] is every visible cell's multiplier (1 = none) WITH the wall's +1x.
type BookEventPotionDrop = {
	index: number;
	type: 'potionDrop';
	drops: (Cell & { value: number; total: number })[];
	walls?: ShieldWall[];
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
	// VALKISS
	| BookEventMoonRespin
	| BookEventHostessAct
	| BookEventVineGrowth
	| BookEventStickyWilds
	| BookEventPotionDrop;

export type Bet = BetType<BookEvent>;
export type BookEventOfType<T> = Extract<BookEvent, { type: T }>;
export type BookEventContext = { bookEvents: BookEvent[] };
