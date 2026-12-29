import type config from './config';

export type SymbolName = keyof typeof config.symbols;
/** `value`: the number a slice of bread (B) or a jar of jam (J) carries; nothing else has one */
/** `spent`: a bag of screws that has burst. It lies there empty until the board leaves */
export type RawSymbol = { name: SymbolName; value?: number; scatter?: boolean; spent?: boolean };
export type BetMode = keyof typeof config.betModes;
export type GameType = 'basegame' | 'freegame';

/** `spin` = on its way in or out; `sinking` = going under when the lake moves; `explosion` = gone, the place is empty until the
 *  reel has closed up */
export const SYMBOL_STATES = ['static', 'spin', 'land', 'win', 'postWinStatic', 'sinking', 'explosion'] as const;
export type SymbolState = (typeof SYMBOL_STATES)[number];

export type Position = { reel: number; row: number };
