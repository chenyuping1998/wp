import type { BetType } from 'rgs-requests';

import type { SymbolName, RawSymbol, GameType, Position } from './types';
import type { RoundView } from './roundView';

/**
 * The maths' events. Amounts are hundredths of the base bet. `board[reel][row]`: 6 reels from the left, 4 rows, row 0 is
 * the top one, no padding rows. What each event does to the table is written once, in game/roundView.ts.
 *
 * `lake`: the number over every reel right after the event, six of them. 0 = nothing has come up; 1 in LEAVE IT UP = up from
 * an earlier spin, no bread in this one; in TALLER THAN THE DOOR the sizes so far.
 */
export type FeatureKey = 'hold' | 'big';
type Amount<T extends string> = { index: number; type: T; amount: number };

type BookEventReveal = {
	index: number;
	type: 'reveal';
	board: RawSymbol[][];
	gameType: GameType;
	/** 1, 2, 3 ... on every reel after the one that brings the second scatter, 0 before it and in a feature. It goes by the
	 *  reels at the left alone */
	anticipation: number[];
	lake: number[];
};

// ── the board ────────────────────────────────────────────────────────────────────────────────────────────────────
/** `kind` reels in a row from the first, `ways` = its counts multiplied. `positions`: only the cells on those reels */
export type WaysWin = { symbol: SymbolName; kind: number; ways: number; win: number; positions: Position[] };
/** one step of a chain; `totalWin` is this step alone, not capped */
type BookEventWinInfo = { index: number; type: 'winInfo'; totalWin: number; wins: WaysWin[] };
/** what this spin has won so far, capped */
type BookEventUpdateTumbleWin = Amount<'updateTumbleWin'>;
/** `explodingSymbols`: every cell of every symbol that has won, on all reels. `newSymbols[reel]` enter on top of what is left
 *  of that reel, listed from the top down */
type BookEventTumbleBoard = { index: number; type: 'tumbleBoard'; explodingSymbols: Position[]; newSymbols: RawSymbol[][]; lake: number[] };

// ── the lake ─────────────────────────────────────────────────────────────────────────────────────────────────────
/** nothing pays and there is a gap: on `reels` every ordinary symbol goes under and new ones come in. Once a spin at most */
type BookEventLakeStir = { index: number; type: 'lakeStir'; reels: number[]; explodingSymbols: Position[]; newSymbols: RawSymbol[][]; lake: number[] };
/** `value`: what the jar adds. `hits`: the slices it reaches, `value` = the slice's number after this jar */
export type JamJar = { reel: number; row: number; value: number; hits: { reel: number; row: number; value: number }[] };
/** all jars at once, when the board has come to rest. A jar that reaches nothing has no hits and stays shut */
type BookEventJamBurst = { index: number; type: 'jamBurst'; jars: JamJar[]; lake: number[] };
/** TALLER THAN THE DOOR, every spin: how much each reel has grown, the six sizes, their product */
type BookEventBacksGrow = { index: number; type: 'backsGrow'; added: number[]; lake: number[]; product: number };
export type LakeSegment = { from: number; to: number; values: number[]; product: number; amount: number };
/** what the lake pays, not capped. In TALLER THAN THE DOOR once, at the end */
type BookEventLakePay = { index: number; type: 'lakePay'; amount: number; segments: LakeSegment[] };

// ── the features ─────────────────────────────────────────────────────────────────────────────────────────────────
type BookEventFreeSpinTrigger = {
	index: number;
	type: 'freeSpinTrigger';
	feature: FeatureKey;
	totalFs: number;
	/** `buy`: the spin before it only shows the scatters, and pays nothing */
	source: 'scatter' | 'buy';
	/** the scatters */
	positions: Position[];
	/** what is up when it begins, 1 or 0: nothing, three reels (bought LEAVE IT UP), all six (TALLER THAN THE DOOR) */
	lake: number[];
};
/** `amount` = the number of the spin that starts now, from 1 */
type BookEventUpdateFreeSpin = { index: number; type: 'updateFreeSpin'; amount: number; total: number };
/** `amount` = what the feature alone has won, capped */
type BookEventFreeSpinEnd = { index: number; type: 'freeSpinEnd'; amount: number; winLevel: number };

// ── the money ────────────────────────────────────────────────────────────────────────────────────────────────────
/** winLevel: 1 regular, 2 to 5 from 25 / 50 / 100 / 200 times the bet. Sent only by a spin that has won */
type BookEventSetWin = { index: number; type: 'setWin'; amount: number; winLevel: number };
type BookEventSetTotalWin = Amount<'setTotalWin'>;
type BookEventFinalWin = Amount<'finalWin'>;
/** the cap has been reached. It comes BEFORE setWin, and nothing new is dealt after it */
type BookEventWincap = Amount<'wincap'>;

// customised: the table of a resumed or replayed round up to the first event it plays (game/utils.ts)
type BookEventCreateBonusSnapshot = { index: number; type: 'createBonusSnapshot'; view: RoundView };

export type BookEvent =
	| BookEventReveal
	| BookEventWinInfo
	| BookEventUpdateTumbleWin
	| BookEventTumbleBoard
	| BookEventLakeStir
	| BookEventJamBurst
	| BookEventBacksGrow
	| BookEventLakePay
	| BookEventFreeSpinTrigger
	| BookEventUpdateFreeSpin
	| BookEventFreeSpinEnd
	| BookEventSetWin
	| BookEventSetTotalWin
	| BookEventFinalWin
	| BookEventWincap
	| BookEventCreateBonusSnapshot;

export type Bet = BetType<BookEvent>;
export type BookEventOfType<T> = Extract<BookEvent, { type: T }>;
export type BookEventContext = { bookEvents: BookEvent[] };
/** a part of the handler map, typed by the events it takes (game/handlers/*.ts) */
export type HandlersOf<T extends BookEvent['type']> = { [K in T]: (bookEvent: BookEventOfType<K>, context: BookEventContext) => Promise<void> };
