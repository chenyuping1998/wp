import { type SpinningReelSymbolState } from 'utils-slots';

/** Base-game symbol names (config.symbols): H1-H4, L1-L3, C (unflipped ore), POT (sack WILD), W (flipped ore WILD, wins only), S (dynamite). */
export type SymbolName = 'H1' | 'H2' | 'H3' | 'H4' | 'L1' | 'L2' | 'L3' | 'C' | 'POT' | 'W' | 'S';

export type RawSymbol = {
	name: SymbolName;
	multiplier?: number;
	scatter?: boolean;
	wild?: boolean;
};

/** BONUS cells. Upper row: COINS / GOLDS / BULLION / POT / KEY / TELLER; lower grid: BRONZE / SILVER / GOLD / POT / TELLER / EMPTY / LOCKED. */
export type BonusCellName =
	| 'COINS'
	| 'GOLDS'
	| 'BULLION'
	| 'POT'
	| 'KEY'
	| 'TELLER'
	| 'LEP'
	| 'BRONZE'
	| 'SILVER'
	| 'GOLD'
	| 'EMPTY'
	| 'LOCKED';
export type BonusCell = {
	name: BonusCellName;
	multiplier?: number;
	/** presentation only (never from the maths): when the cell appears (ms timestamp) */
	at?: number;
	/** a coin lands blank (its cell's reel stopping) and shows its multiplier from this moment,
	 *  when the upper icon has given it down */
	numberAt?: number;
	/** a silver / gold coin shows copper until this moment, then turns */
	upgradeAt?: number;
	/** a sack or the teller counting up as coins arrive: the value from each moment on */
	steps?: { at: number; value: number }[];
	/** pop when it appears */
	pop?: boolean;
};

export type BetMode = 'base' | 'buy_coin' | 'bonus' | 'bonus_plus';
export type GameType = 'basegame' | 'freegame';

export const SYMBOL_STATES = ['static', 'spin', 'land', 'win', 'postWinStatic'] as const;
export type SymbolState = SpinningReelSymbolState | (typeof SYMBOL_STATES)[number];

/** A board cell. Book events use row 0..2; reel symbols carry one padding symbol on each end (see toReelRow). */
export type Position = { reel: number; row: number };
