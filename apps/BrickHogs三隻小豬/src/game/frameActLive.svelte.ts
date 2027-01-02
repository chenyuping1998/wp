import { SvelteSet } from 'svelte/reactivity';

export const cellKey = (cell?: { reel: number; row: number }) => (cell ? `${cell.reel}:${cell.row}` : '');

/** cells whose drawings 2..7 are up now (SymbolSprite adds / removes; ReelSymbol lifts them) */
export const liveActCells = new SvelteSet<string>();

/** idle acts that passed SymbolSprite's start gate: the shared idle-clock time their window opened, and when that was
 *  decided (performance.now) — honoured for one second only, because the idle clock wraps (every 520 s) */
export const idleActOpened = new Map<string, { opened: number; at: number }>();

/** landing acts: which symbol and the performance.now() of its touchdown */
export const landActStarted = new Map<string, { name: string; act: string; started: number; pace: number }>();
