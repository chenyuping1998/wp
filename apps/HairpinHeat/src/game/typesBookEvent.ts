import type { BetType } from 'rgs-requests';

import type { SymbolName, RawSymbol, GameType, Position } from './types';

type BookEventReveal = {
	index: number;
	type: 'reveal';
	/** board[reel][row], 5 reels x 7 (one padding row above and below); row 1 is the first visible row */
	board: RawSymbol[][];
	paddingPositions: number[];
	/** per reel: 0 = no tease; 1, 2, 3 on the reels after two scatters; [1,2,3,4,5] on a SLASH SPIN */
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
	totalFs: number;
	/** the scatter cells */
	positions: Position[];
	/** FG = BOUNTY HUNT (3 scatters), SFG = SUPER BOUNTY HUNT (4 scatters) */
	bonusType: 'FG' | 'SFG';
};

type BookEventUpdateFreeSpin = {
	index: number;
	type: 'updateFreeSpin';
	/** 1-based spin number */
	amount: number;
	total: number;
};

/** Free game: +2 / +4 from scatters (positions). Super free game: +3 per SLASH SPIN unlock (positions empty). */
type BookEventFreeSpinRetrigger = {
	index: number;
	type: 'freeSpinRetrigger';
	totalFs: number;
	positions: Position[];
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
			/** the sum of the multiplier cells this line actually touches (1 when none) */
			multiplier: number;
			winWithoutMult: number;
			globalMult?: number;
			lineMultiplier: number;
			/** only the multiplier cells this line touches: a car's road only where the line runs over
			 * it, an expanded DUEL / SLASH reel whenever the line crosses it. Added up = lineMultiplier. */
			reelMultipliers: { reel: number; multiplier: number }[];
		};
	}[];
};

/**
 * STRAIGHT DASH: a CAR landed at (reel, row) and drives down to the bottom of its reel. `cells`
 * runs from the landing cell to the bottom cell (the order it drives them; rows include the
 * padding, 1 = top visible row); every one becomes W carrying `multiplier`. Cells above the
 * landing cell are untouched. At most two per board, never with VS / KILL / S.
 */
type BookEventCarReel = {
	index: number;
	type: 'carReel';
	reel: number;
	row: number;
	multiplier: number;
	cells: Position[];
};

/** DUEL (VS) or SLASH (KILL). `expanded` false: nothing is played, the symbol stays small. */
type BookEventDuelReel = {
	index: number;
	type: 'duelReel';
	reel: number;
	symbol: 'VS' | 'KILL';
	/** the winner's multiplier (DUEL); the SLASH multiplier */
	multiplier: number;
	expanded: boolean;
};

/** SUPER BOUNTY HUNT: every cell a car drove this spin adds a point (`added`; `positions` = those
 * cells); the meter shows points % FEATURE_RULES.slashStep (10). */
type BookEventDuelProgress = {
	index: number;
	type: 'duelProgress';
	added: number;
	points: number;
	positions: Position[];
};

/** A SLASH SPIN unlock: the next board is the extra spin with `kills` KILL symbols. */
type BookEventDuelSpin = {
	index: number;
	type: 'duelSpin';
	count: number;
	level: number;
	kills: number;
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
	| BookEventCarReel
	| BookEventDuelReel
	| BookEventDuelProgress
	| BookEventDuelSpin
	| BookEventWincap
	| BookEventFinalWin
	| BookEventSetWin
	| BookEventFreeSpinEnd
	// customised
	| BookEventCreateBonusSnapshot;

export type Bet = BetType<BookEvent>;
export type BookEventOfType<T> = Extract<BookEvent, { type: T }>;
export type BookEventContext = { bookEvents: BookEvent[] };
