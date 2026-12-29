import type config from './config';

export type SymbolName = keyof typeof config.symbols;
export type RawSymbol = { name: SymbolName; wild?: boolean };
export type BetMode = keyof typeof config.betModes;
export type GameType = 'basegame' | 'freegame';

/** `spin` = on its way in or out; `explosion` = cleared, the place is empty until the reel has closed up */
export const SYMBOL_STATES = ['static', 'spin', 'land', 'win', 'postWinStatic', 'explosion'] as const;
export type SymbolState = (typeof SYMBOL_STATES)[number];

export type Position = { reel: number; row: number };
