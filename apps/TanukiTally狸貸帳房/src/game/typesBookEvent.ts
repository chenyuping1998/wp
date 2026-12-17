import type { BetType } from 'rgs-requests';

import type { RawSymbol, BonusCell, GameType, Position } from './types';

/**
 * Book events, as math-sdk/games/TunnelTeller/game_events.py writes them.
 * Base rows are 0..2 with no padding row; the BONUS reveal is 6 x 5 with row 0
 * the upper row and rows 1..4 the lower grid. Amounts are x100 of the bet.
 */
type E<T extends string, F> = { index: number; type: T } & F;

export type BookEventReveal = E<
	'reveal',
	{
		board: (RawSymbol | BonusCell)[][];
		paddingPositions: number[];
		anticipation: number[];
		gameType: GameType;
	}
>;
export type CoinFlip = { reel: number; row: number; type: 'wild' | 'multiplier' | 'key'; multiplier?: number };
export type BookEventCoinReveal = E<'coinReveal', { coins: CoinFlip[] }>;
/** sack = 1 + coins + 2 x keys (Tanuki Tally) */
export type BookEventPotMultiplier = E<'potMultiplier', { pots: (Position & { multiplier: number })[]; coins: number; keys?: number }>;
export type BookEventCloverKey = E<'cloverKey', { reel: number; row: number; fromSymbol: string; toSymbol: 'S' }>;

/** one line, the ore prize (symbol "C", meta.coinPrize) or, in the BONUS, one cell / one vault (positions []) */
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
		potMultipliers?: (Position & { multiplier: number })[];
		coinPrize?: boolean;
		coinMultipliers?: (Position & { multiplier: number })[];
		bonusCell?: boolean;
		vaultReel?: number;
		walkReel?: number;
		capped?: boolean;
	};
};
export type BookEventWinInfo = E<'winInfo', { totalWin: number; wins: WinEntry[] }>;
export type BookEventSetWin = E<'setWin', { amount: number; winLevel: number }>;
export type BookEventSetTotalWin = E<'setTotalWin', { amount: number }>;
export type BookEventFinalWin = E<'finalWin', { amount: number }>;
export type BookEventWincap = E<'wincap', { amount: number }>;
export type BookEventFreeSpinTrigger = E<'freeSpinTrigger', { totalFs: number; positions: Position[]; bonusType?: string }>;
export type BookEventFreeSpinEnd = E<'freeSpinEnd', { amount: number; winLevel: number }>;

export type BookEventBonusRespins = E<'bonusRespins', { respins: number; totalMultiplier: number }>;
export type BookEventBonusUnlock = E<'bonusUnlock', { keys: Position[]; positions: Position[] }>;
export type BonusCoin = Position & { multiplier: number; coin: 'bronze' | 'silver' | 'gold'; fromReel: number };
export type BookEventBonusDrop = E<'bonusDrop', { coins: BonusCoin[] }>;
export type BookEventBonusCollect = E<
	'bonusCollect',
	{ pot: Position & { fromReel: number }; collected: (Position & { multiplier: number })[]; multiplier: number }
>;
/**
 * The Teller (Tanuki Tally): she lands in the first empty cell of her column, steps out onto
 * the walkway under the grid (walkReel) and walks one column per round, bouncing at the ends;
 * each round she adds the column she stands on (its cells, plus its vault when open).
 */
export type BookEventBonusCollector =
	| E<'bonusCollector', { action: 'land'; position: Position; fromReel: number; multiplier: number; walkReel: number }>
	| E<'bonusCollector', { action: 'move'; from: number; to: number }>
	| E<
			'bonusCollector',
			{
				action: 'collect';
				walkReel: number;
				collected: (Position & { multiplier: number })[];
				vault: number | null;
				added: number;
				multiplier: number;
				totalMultiplier: number;
			}
	  >;
export type BookEventBonusVault =
	| E<'bonusVault', { action: 'open'; vaults: { reel: number }[] }>
	| E<'bonusVault', { action: 'collect'; vaults: { reel: number; added: number; multiplier: number }[]; totalMultiplier: number }>;

/** client-only: rebuilds a resumed round (utils.ts convertTorResumableBet) */
export type BookEventCreateBonusSnapshot = E<'createBonusSnapshot', { bookEvents: BookEvent[] }>;

export type BookEvent =
	| BookEventReveal
	| BookEventCoinReveal
	| BookEventPotMultiplier
	| BookEventCloverKey
	| BookEventWinInfo
	| BookEventSetWin
	| BookEventSetTotalWin
	| BookEventFinalWin
	| BookEventWincap
	| BookEventFreeSpinTrigger
	| BookEventFreeSpinEnd
	| BookEventBonusRespins
	| BookEventBonusUnlock
	| BookEventBonusDrop
	| BookEventBonusCollect
	| BookEventBonusCollector
	| BookEventBonusVault
	| BookEventCreateBonusSnapshot;

/** every event type the published books contain (design/check_book_events.mjs compares) */
export const BOOK_EVENT_TYPES = [
	'reveal',
	'coinReveal',
	'potMultiplier',
	'cloverKey',
	'winInfo',
	'setWin',
	'setTotalWin',
	'finalWin',
	'wincap',
	'freeSpinTrigger',
	'freeSpinEnd',
	'bonusRespins',
	'bonusUnlock',
	'bonusDrop',
	'bonusCollect',
	'bonusCollector',
	'bonusVault',
] as const;

export type Bet = BetType<BookEvent>;
export type BookEventOfType<T> = Extract<BookEvent, { type: T }>;
export type BookEventContext = { bookEvents: BookEvent[] };
