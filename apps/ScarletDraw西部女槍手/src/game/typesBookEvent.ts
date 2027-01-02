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
	hostess?: 'scarlett' | 'delilah';
	totalFs: number;
	positions: Position[];
	/** the collect multiplier the cylinder starts at */
	multiplier?: number;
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

// Scarlet Draw (2027-01-01 math, SCARLET_SPEC.md §6). Rows are padded (visible 1..5).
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

type PricedCell = Cell & { value: number }; // value: hundredths of the base stake

// Hired Gun, on a base game spin after any High Noon Respin: she nails up posters and lands on `arrival` as a Wild.
type BookEventHostessAct = {
	index: number;
	type: 'hostessAct';
	hostess: 'scarlett' | 'delilah';
	posters: PricedCell[];
	arrival: Cell;
};

// Every heroine on the board collects every poster, before the lines pay.
// amount = face x collectors x drawMultiplier x levelMultiplier. `cylinder` (free spins) is the state AFTER it.
type BookEventBountyCollect = {
	index: number;
	type: 'bountyCollect';
	hostess: 'scarlett' | 'delilah';
	collectors: Cell[];
	posters: PricedCell[];
	face: number;
	drawMultiplier: number;
	levelMultiplier: number;
	amount: number;
	cylinder?: { bullets: number; multiplier: number; levelsUp: number };
};

// Delilah, after she collected: the held cells stay, every other cell spins again and the new board is scored too.
type BookEventSecondShot = {
	index: number;
	type: 'secondShot';
	held: Cell[];
	board: RawSymbol[][];
	paddingPositions: number[];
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
	// Scarlet Draw
	| BookEventMoonRespin
	| BookEventHostessAct
	| BookEventBountyCollect
	| BookEventSecondShot;

export type Bet = BetType<BookEvent>;
export type BookEventOfType<T> = Extract<BookEvent, { type: T }>;
export type BookEventContext = { bookEvents: BookEvent[] };
