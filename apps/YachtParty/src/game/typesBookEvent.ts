import type { BetType } from 'rgs-requests';

import type { RawSymbol, BonusCell, GameType, Position } from './types';

/**
 * Book events, as this game's maths writes them (new-games contract EVENTS.md).
 * Base / FREE GAME boards are 5 x 3, rows 0..2 with no padding row; the BONUS reveal
 * is 5 x 4 (rows 0..2 seats, row 3 the booth row). Amounts are x100 of the bet.
 */
type E<T extends string, F> = { index: number; type: T } & F;
type Guest = Position & { multiplier: number };

export type BookEventReveal = E<
	'reveal',
	{
		board: (RawSymbol | BonusCell)[][];
		paddingPositions: number[];
		anticipation: number[];
		gameType: GameType;
	}
>;
/** a line, the FREE GAME collect (symbol "W", meta.wildCollect) or a BONUS booth (meta.bonusCell) */
export type WinEntry = {
	symbol: string;
	kind: number;
	win: number;
	positions: Position[];
	meta: {
		lineIndex?: number;
		multiplier?: number;
		winWithoutMult?: number;
		globalMult?: number;
		lineMultiplier?: number;
		wildCollect?: boolean;
		levelMultiplier?: number;
		wilds?: number;
		guestMultipliers?: number[];
		bonusCell?: boolean;
	};
};
export type ScatterMove = Position & { toRow: number; symbol: 'S1' | 'S2' };
export type BookEventScatterRespin = E<'scatterRespin', { respin: number; moves: ScatterMove[] }>;
export type BookEventCardHook = E<'cardHook', { reel: number; row: number; fromSymbol: string; toSymbol: 'S1' | 'S2' }>;
export type BookEventWinInfo = E<'winInfo', { totalWin: number; wins: WinEntry[] }>;
export type BookEventSetWin = E<'setWin', { amount: number; winLevel: number }>;
export type BookEventSetTotalWin = E<'setTotalWin', { amount: number }>;
export type BookEventFinalWin = E<'finalWin', { amount: number }>;
export type BookEventWincap = E<'wincap', { amount: number }>;
export type BookEventFreeSpinTrigger = E<'freeSpinTrigger', { totalFs: number; positions: Position[]; bonusType: 'FREE' | 'BONUS' }>;
export type BookEventFreeSpinEnd = E<'freeSpinEnd', { amount: number; winLevel: number }>;

// ── FREE GAME ──
export type BalloonPrize = 'wildPlus' | 'guestPlus' | 'freeSpinsPlus2' | 'level2' | 'reelIn' | 'end';
export type BookEventBalloonPick = E<'balloonPick', { prizes: BalloonPrize[] }>;
export type BookEventFreeSpinRetrigger = E<'freeSpinRetrigger', { totalFs: number }>;
export type BookEventLevelUp = E<'levelUp', { wilds: number; multiplier: number }>;
export type BookEventUpdateFreeSpin = E<'updateFreeSpin', { amount: number; total: number }>;
/** the reel's three symbols before / after, by name (the books write plain names here) */
export type BookEventReelIn = E<'reelIn', { reel: number; fromSymbols: (string | RawSymbol)[]; toSymbols: (string | RawSymbol)[] }>;
export type ChangedCell = Position & { fromSymbol: string; multiplier: number };
export type BookEventSpotlight = E<'spotlight', { cells: ChangedCell[] }>;
export type BookEventFireworks = E<'fireworks', { cells: ChangedCell[] }>;
export type BookEventWildCollect = E<'wildCollect', { wilds: Position[]; guests: Guest[]; levelMultiplier: number; win: number }>;

// ── BONUS ──
export type BookEventBonusRespins = E<'bonusRespins', { respins: number }>;
export type BookEventSeatDrop = E<'seatDrop', { guests: Guest[] }>;
export type BookEventChampagneTower = E<'champagneTower', { reel: number; success: boolean; guests: Guest[]; booth?: number }>;
export type BookEventBoothCollect = E<'boothCollect', { reel: number; guests: Guest[]; booth: number }>;

/** client-only: rebuilds a resumed round (utils.ts convertTorResumableBet) */
export type BookEventCreateBonusSnapshot = E<'createBonusSnapshot', { bookEvents: BookEvent[] }>;

export type BookEvent =
	| BookEventReveal
	| BookEventScatterRespin
	| BookEventCardHook
	| BookEventWinInfo
	| BookEventSetWin
	| BookEventSetTotalWin
	| BookEventFinalWin
	| BookEventWincap
	| BookEventFreeSpinTrigger
	| BookEventFreeSpinEnd
	| BookEventBalloonPick
	| BookEventFreeSpinRetrigger
	| BookEventLevelUp
	| BookEventUpdateFreeSpin
	| BookEventReelIn
	| BookEventSpotlight
	| BookEventFireworks
	| BookEventWildCollect
	| BookEventBonusRespins
	| BookEventSeatDrop
	| BookEventChampagneTower
	| BookEventBoothCollect
	| BookEventCreateBonusSnapshot;

/** every event type the published books contain (design/check_book_events.mjs compares) */
export const BOOK_EVENT_TYPES = [
	'reveal',
	'scatterRespin',
	'cardHook',
	'winInfo',
	'setWin',
	'setTotalWin',
	'finalWin',
	'wincap',
	'freeSpinTrigger',
	'freeSpinEnd',
	'balloonPick',
	'freeSpinRetrigger',
	'levelUp',
	'updateFreeSpin',
	'reelIn',
	'spotlight',
	'fireworks',
	'wildCollect',
	'bonusRespins',
	'seatDrop',
	'champagneTower',
	'boothCollect',
] as const;

export type Bet = BetType<BookEvent>;
export type BookEventOfType<T> = Extract<BookEvent, { type: T }>;
export type BookEventContext = { bookEvents: BookEvent[] };
