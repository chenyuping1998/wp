import { type SpinningReelSymbolState } from 'utils-slots';
import type config from './config';

export type SymbolName = keyof typeof config.symbols;
export type RawSymbol = {
	name: SymbolName;
	scatter?: boolean;
	wild?: boolean;
};
export type BetMode = keyof typeof config.betModes;
export type GameType = 'basegame' | 'freegame';
/** the strips the reels blur through; `sale` has no A K Q J */
export type StripName = keyof typeof config.paddingReels;

export const SYMBOL_STATES = ['static', 'spin', 'land', 'win', 'postWinStatic', 'explosion'] as const;

export type SymbolState = SpinningReelSymbolState | (typeof SYMBOL_STATES)[number];

export type Position = {
	reel: number;
	row: number;
};
