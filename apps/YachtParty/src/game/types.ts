import { type SpinningReelSymbolState } from 'utils-slots';

/**
 * Reel symbols (config.symbols, EVENTS.md): H1-H4 the highs, L1-L5 the royals, F a guest
 * (valued in the FREE GAME), S1 the love letter (FREE GAME scatter), S2 the VIP card
 * (BONUS scatter), W the host (FREE GAME wild).
 */
export type SymbolName = 'H1' | 'H2' | 'H3' | 'H4' | 'L1' | 'L2' | 'L3' | 'L4' | 'L5' | 'F' | 'S1' | 'S2' | 'W';

export type RawSymbol = {
	name: SymbolName;
	multiplier?: number;
	scatter?: boolean;
	wild?: boolean;
};

/** BONUS cells: rows 0..2 are seats (a guest F or EMPTY), row 3 the booth row (BOOTH or EMPTY). */
export type BonusCellName = 'F' | 'BOOTH' | 'EMPTY';
export type BonusCell = {
	name: BonusCellName;
	multiplier?: number;
	/** presentation only (never from the maths): when the cell appears (ms timestamp) */
	at?: number;
	/** a booth counting up as guests arrive: the value from each moment on */
	steps?: { at: number; value: number }[];
	/** pop when it appears */
	pop?: boolean;
};

export type BetMode = 'base' | 'ante' | 'buy_fg' | 'buy_bonus' | 'buy_fg_deluxe';
export type GameType = 'basegame' | 'freegame';
/** which feature a freegame belongs to (freeSpinTrigger.bonusType) */
export type Feature = 'FREE' | 'BONUS';

export const SYMBOL_STATES = ['static', 'spin', 'land', 'win', 'postWinStatic'] as const;
export type SymbolState = SpinningReelSymbolState | (typeof SYMBOL_STATES)[number];

/** A board cell. Book events use row 0..2; reel symbols carry one padding symbol on each end (see toReelRow). */
export type Position = { reel: number; row: number };
