/**
 * Board cells whose drawn act (symbolFrameAct.ts) is on screen right now, and what lets an act survive its symbol being
 * moved to another component (brief 1124F, from Pickle Panic 11-19).
 *
 * Why it moves: the board is drawn in a MASKED layer (BoardMask), and the drawings leave the symbol's square: the
 * gate's fires, the chest's lid, the cork. On the edge rows the mask would cut them flat, and in the middle rows the
 * card of the next cell covers them. While a cell's idle, its win, or the landing of a feature symbol plays, ReelSymbol
 * draws it in the unmasked layer over the whole board instead. That is a new SymbolSprite, so what an act needs to go
 * on from the same moment is kept here.
 */
import { SvelteSet } from 'svelte/reactivity';

import type { ActKind } from './symbolFrameAct';

/** "reel:row" (row = the reel symbol's index) */
export const cellKey = (cell?: { reel: number; row: number }) => (cell ? `${cell.reel}:${cell.row}` : '');

/** cells drawn over the board now (SymbolSprite adds and removes, ReelSymbol lifts them) */
export const liveActCells = new SvelteSet<string>();

/** the symbols whose LANDING is drawn in the unmasked layer. The ordinary ones land on every stop: moving every cell of
 *  the board between its layers on every stop left an empty cell (12-19, user screenshot) */
export const LIFT_ON_LAND = new Set(['S', 'VS', 'KILL', 'W', 'CAR']);

/** idle acts that passed SymbolSprite's start gate, by cell: the shared idle-clock time their window opened, and when
 *  that was decided (performance.now), honoured for two seconds only: the idle clock wraps (every 520 s) */
export const idleActOpened = new Map<string, { opened: number; at: number }>();

/** landing acts by reel symbol (its `id`): how it is played and the performance.now() of its touchdown. 12-25: by cell
 *  before; by symbol the act also stays with it when the strip starts to move again before it is over */
export const landActStarted = new WeakMap<object, { kind: ActKind; started: number }>();

/**
 * The lifted cell's SHADOW stays inside the board window (1124F follow-up, 11-24). In the masked layer BoardMask cuts
 * every cell's drop shadow at the window's edges; lifted, a dark band appeared over the frame under the bottom row the
 * moment an act started, and vanished when it ended. While a cell is lifted, ReelSymbol puts the board window (left,
 * right and bottom edges; nothing casts upward) in the cell's own frame and SymbolArt masks only the shadow with it.
 */
export const ACT_SHADOW_CLIP = 'hh-act-shadow-clip';
/** ReelSymbol provides it (a getter / setter over its own $state.raw); the clip rectangle sets `g` while mounted */
export type ActShadowClip = { g: import('pixi.js').Graphics | null };
