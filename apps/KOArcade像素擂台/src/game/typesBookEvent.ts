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
	/** FG = SURVIVAL (3+ scatters, bonus), SFG = SUPER SURVIVAL (super_bonus: the multiplier starts at x5) */
	bonusType: 'FG' | 'SFG';
	/** the first opponent (0), its full hp, the starting multiplier */
	opponent: number;
	hp: number;
	multiplier: number;
};

type BookEventUpdateFreeSpin = {
	index: number;
	type: 'updateFreeSpin';
	/** 1-based spin number */
	amount: number;
	total: number;
};

/** Free games: +2 / +4 from scatters (positions). */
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
			/** the free games' global multiplier this spin pays at (1 in the base game) */
			multiplier: number;
			winWithoutMult: number;
			globalMult?: number;
			lineMultiplier: number;
		};
	}[];
};

/**
 * Hero Squad's hero shape, kept as HeroStage's internal description of a hit's cells (KO Arcade sends no heroes:
 * a super move's hit is drawn as a level-2 column / row hero, which is exactly a whole reel / row).
 */
export type BookHero = {
	id: number;
	reel: number;
	row: number;
	shape: 'column' | 'row' | 'cross';
	level: number;
	multiplier: number;
	sticky: boolean;
	cells: Position[];
};

/**
 * KO Arcade (math-sdk/games/KOArcade像素擂台/game_events.py). Rows include the padding: row 1 is the top visible
 * row. No event says which fighter the player picked: the frontend plays every move with its pick.
 */
export type SuperHit = { kind: 'column' | 'row'; index: number; cells: Position[] };

/** The super move, after the reveal: every cell of every hit is W for this spin's lines. */
type BookEventSuperMove = { index: number; type: 'superMove'; hits: SuperHit[]; /** one-spin super modes only (12-21): multiplies the whole spin, 1 = none */ multiplier?: number };

/** Free games, after the spin's setTotalWin: one punch per winning line (2 when its run holds a W). */
type BookEventDamage = {
	index: number;
	type: 'damage';
	lines: { lineIndex: number; amount: number }[];
	total: number;
	opponent: number;
	hpBefore: number;
	hpAfter: number;
};

/** Opponent `opponent` went down: +spinsAdded, the multiplier climbs (paying from the NEXT spin). */
type BookEventKo = {
	index: number;
	type: 'ko';
	opponent: number;
	kos: number;
	newOpponent: number;
	newHp: number;
	/** the new opponent is past the boss */
	challenger: boolean;
	multiplier: number;
	spinsAdded: number;
	totalFs: number;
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
	| BookEventSuperMove
	| BookEventDamage
	| BookEventKo
	| BookEventWincap
	| BookEventFinalWin
	| BookEventSetWin
	| BookEventFreeSpinEnd
	// customised
	| BookEventCreateBonusSnapshot;

export type Bet = BetType<BookEvent>;
export type BookEventOfType<T> = Extract<BookEvent, { type: T }>;
export type BookEventContext = { bookEvents: BookEvent[] };
