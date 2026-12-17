import type { BetType } from 'rgs-requests';
import type { RawSymbol, Position, SymbolName, GameType } from './types';

// Mirrors math-sdk/games/LaserShrimp雷射蝦/events.mjs. Amounts are in book
// units: 100 = 1× the base bet.
type E<T extends string, P = {}> = { index: number; type: T } & P;

export type AmmoKind = 'standard' | 'echo' | 'pierce' | 'split' | 'arc' | 'sonar' | 'magnet' | 'overload';
export type LaserHit = Position & {
	// The cell's multiplier after this hit (×2, ×4 Wild, ×8, ×16).
	multiplier: number;
	// The symbol on the cell after this hit ('W' from the second hit on).
	symbol: SymbolName;
	// Held for the rest of the free game.
	locked: boolean;
	released?: Position;
};
export type LaserShot = LaserHit & { kind?: AmmoKind; extra?: LaserHit[] };

export type LineWin = {
	symbol: SymbolName;
	win: number;
	positions: Position[];
	meta: { lineIndex: number; multiplier: number; winWithoutMult: number };
};

export type BookEvent =
	| E<'reveal', { board: RawSymbol[][]; paddingPositions: number[]; anticipation: number[]; gameType: GameType }>
	| E<'laserShots', { energy: Position[]; echo: boolean; shots: LaserShot[] }>
	| E<'winInfo', { totalWin: number; wins: LineWin[] }>
	| E<'setWin', { amount: number; winLevel: number }>
	| E<'setTotalWin', { amount: number }>
	| E<'wincap', { amount: number }>
	| E<'freeSpinTrigger', { totalFs: number; positions: Position[] }>
	| E<'updateFreeSpin', { amount: number; total: number }>
	| E<'beaconCollect', { positions: Position[]; bank: number }>
	| E<'freeSpinRetrigger', { totalFs: number; positions: Position[] }>
	| E<'freeSpinEnd', { amount: number; winLevel: number }>
	| E<'finalWin', { amount: number }>
	| E<'createBonusSnapshot', { bookEvents: BookEvent[] }>;

export type Bet = BetType<BookEvent>;
export type BookEventOfType<T> = Extract<BookEvent, { type: T }>;
export type BookEventContext = { bookEvents: BookEvent[] };
