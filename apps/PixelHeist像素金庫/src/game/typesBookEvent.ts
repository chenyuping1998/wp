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
			/** ways: how many ways this symbol pays */
			ways: number;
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
	| BookEventFreeSpinTrigger
	| BookEventFreeSpinRetrigger
	| BookEventUpdateFreeSpin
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
