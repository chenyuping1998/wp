import type { BetType } from 'rgs-requests';

import type { SymbolName, RawSymbol, GameType, Position } from './types';
import type { RoundView } from './roundView';

/**
 * The maths' events. Amounts are hundredths of the base bet. `board[reel][row]`: 7 reels from the left, 5 rows, row 0 is
 * the top one, no padding rows. What each event does to the table is written once, in game/roundView.ts.
 *
 * Beast slots: 0 DRAGON (L2), 1 HARE (L1), 2 CAT (M2), 3 SNAIL (M1), 4 LION (H1), 5 OWL (H2). 4 and 5 are the bosses.
 * Internal names the player never reads: feature "season" = HEAD COUNT, "gold" = GILT TRIP, `strikeOut` = STRUCK OUT.
 */
export type Slot = 0 | 1 | 2 | 3 | 4 | 5;
export type FeatureKey = 'season' | 'gold';
type Amount<T extends string> = { index: number; type: T; amount: number };

type BookEventReveal = {
	index: number;
	type: 'reveal';
	board: RawSymbol[][];
	gameType: GameType;
	/** always seven zeros: this board has no scatter to wait for */
	anticipation: number[];
};

// ── the board ────────────────────────────────────────────────────────────────────────────────────────────────────
/** one group of 5 or more joined cells; `win` is multiplied, `meta.winWithoutMult` is not */
export type ClusterWin = {
	symbol: SymbolName;
	clusterSize: number;
	win: number;
	positions: Position[];
	meta: { globalMult: number; winWithoutMult: number };
};
/** not capped */
type BookEventWinInfo = { index: number; type: 'winInfo'; totalWin: number; wins: ClusterWin[] };
/** what this spin has won so far, multiplied and capped (prizes from beasts are in it, bosses are not) */
type BookEventUpdateTumbleWin = Amount<'updateTumbleWin'>;
/** `newSymbols[reel]` enter on top of what is left of that reel, listed from the top down */
type BookEventTumbleBoard = { index: number; type: 'tumbleBoard'; explodingSymbols: Position[]; newSymbols: RawSymbol[][] };

// ── the beasts ───────────────────────────────────────────────────────────────────────────────────────────────────
/** all six before a paid spin and at the start of HEAD COUNT, one when a new beast takes a dead one's place */
type BookEventBeastSpawn = { index: number; type: 'beastSpawn'; beasts: { slot: Slot; symbol: SymbolName; hp: number; maxHp: number }[] };
export type BeastHit = { slot: Slot; symbol: SymbolName; damage: number; hp: number };
/** only beasts whose health changed, in slot order, one entry each */
type BookEventBeastDamage = { index: number; type: 'beastDamage'; hits: BeastHit[] };
/** the quill crosses out a beast that was hit just now and had 30 or less left. Slots 0 to 3, one per clearing at most */
type BookEventStrikeOut = { index: number; type: 'strikeOut'; slot: Slot; symbol: SymbolName; damage: number; hp: 0 };
type RewardOf<R extends string, More = object> = { index: number; type: 'beastReward'; slot: Slot; symbol: SymbolName; reward: R } & More;
/** paid in the order the beasts fell, once the board has nothing left to clear */
type BookEventBeastReward =
	| RewardOf<'wild' | 'bigWild' | 'symbols', { toSymbol: SymbolName; positions: Position[] }>
	| RewardOf<'prize', { prize: number; prizeWithoutMult: number }>
	| RewardOf<'addSpins', { spins: number }>
	| RewardOf<FeatureKey>;
/** never multiplied, not capped, and no updateTumbleWin follows it: `prize` goes into WIN from here */
type BookEventBossPrize = { index: number; type: 'bossPrize'; boss: 'LION' | 'OWL'; slot: 4 | 5; damage: number; stage: 1 | 2 | 3 | 4; prize: number };

// ── the features ─────────────────────────────────────────────────────────────────────────────────────────────────
type BookEventFreeSpinTrigger = {
	index: number;
	type: 'freeSpinTrigger';
	totalFs: number;
	feature: FeatureKey;
	startMult: number;
	/** HEAD COUNT: what each beast adds to the multiplier */
	perKill: number;
	source: 'snail' | 'buy';
	positions: Position[];
};
/** `amount` = the number of the spin that starts now, from 1 */
type BookEventUpdateFreeSpin = { index: number; type: 'updateFreeSpin'; amount: number; total: number };
type BookEventFreeSpinRetrigger = { index: number; type: 'freeSpinRetrigger'; totalFs: number; added: number };
type BookEventUpdateGlobalMult = { index: number; type: 'updateGlobalMult'; globalMult: number };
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
	| BookEventBeastSpawn
	| BookEventBeastDamage
	| BookEventStrikeOut
	| BookEventBeastReward
	| BookEventBossPrize
	| BookEventFreeSpinTrigger
	| BookEventUpdateFreeSpin
	| BookEventFreeSpinRetrigger
	| BookEventUpdateGlobalMult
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
