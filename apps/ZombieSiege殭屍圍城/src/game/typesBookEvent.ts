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
	/** free games: the sticky W over the board as this spin lands (empty in the base game) */
	stickyWilds: BookStickyWild[];
};

/** A sticky W (free games), rows with the padding (1 = top visible row). */
export type BookStickyWild = { reel: number; row: number; multiplier: number };

/** One survivor's shot along its row. targets: Z turned W (free games: new sticky x1); lifted: sticky W +1. */
export type BookShot = { row: number; targets: Position[]; lifted: Position[]; multiplier: number };

/** Zombie Siege (math-sdk/games/ZombieSiege殭屍圍城/game_events.py): every survivor fires, top row first. */
type BookEventSurvivorShot = {
	index: number;
	type: 'survivorShot';
	shots: BookShot[];
	/** the whole sticky set after the shots */
	stickyWilds: BookStickyWild[];
};

/** The last free spin, after the shots: every sticky W doubled (state after). */
type BookEventDawn = {
	index: number;
	type: 'dawn';
	stickyWilds: BookStickyWild[];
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
	/** FG = HOLD TILL DAWN; SFG = BACKUP ARRIVES (300x, 2 sticky x2); MFG = FULL COUNTERATTACK (500x, 3 sticky x2) */
	bonusType: 'FG' | 'SFG' | 'MFG';
	/** the sticky W the feature starts with (SFG / MFG) */
	stickyWilds: BookStickyWild[];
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
			/** the sum of the x2+ W in this line's run (1 when none) */
			multiplier: number;
			winWithoutMult: number;
			globalMult?: number;
			lineMultiplier: number;
		};
	}[];
};

/**
 * Hero Squad (math-sdk/games/HeroSquad英雄小隊/game_events.py). A hero as the math sends it: anchored at
 * (reel, row) (rows include the padding, 1 = top visible row), covering `cells` (game_config.hero_area of its
 * shape and level), every cell W, carrying `multiplier` (1 = WILD only, no plate). No event says which hero
 * the player picked: the base game plays `cells` with the pick, the free games with the shape's owner.
 */
export type BookHero = {
	id: number;
	reel: number;
	row: number;
	shape: 'column' | 'row' | 'cross';
	level: number;
	multiplier: number;
	/** free games: the hero stays and walks one reel left at the start of every spin */
	sticky: boolean;
	cells: Position[];
};

/** A HERO landed (it is on the reveal's board as HERO) and became a new hero. */
type BookEventHeroReel = { index: number; type: 'heroReel' } & BookHero;

/** Free games: a HERO landed at `landed`, inside sticky hero `id`'s area: that hero levelled up (state after). */
type BookEventHeroLevelUp = { index: number; type: 'heroLevelUp'; landed: Position } & BookHero;

/** Free games, after updateFreeSpin and before the reveal: every sticky hero walks one reel left.
 *  `left`: its anchor walked off the board (cells empty); it is gone. */
type BookEventHeroMove = {
	index: number;
	type: 'heroMove';
	heroes: (BookHero & { from: Position; left: boolean })[];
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
	| BookEventSurvivorShot
	| BookEventDawn
	| BookEventWincap
	| BookEventFinalWin
	| BookEventSetWin
	| BookEventFreeSpinEnd
	// customised
	| BookEventCreateBonusSnapshot;

export type Bet = BetType<BookEvent>;
export type BookEventOfType<T> = Extract<BookEvent, { type: T }>;
export type BookEventContext = { bookEvents: BookEvent[] };
