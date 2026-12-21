/**
 * Board cells whose hand-drawn frame act (symbolFrameAct.ts) is on screen right now, and the two clocks that let an
 * act survive its cell being moved between the board's two layers (brief 1124F, from Pickle Panic 11-19).
 *
 * Why the move: every symbol here is drawn in the MASKED board layer (SymbolWrap `animating` is false for all of
 * them), and several drawings leave the symbol square — H4's lid 117 px above it, the trophy 43 px above, H5's
 * sparks 64 px below, H3 30 px, VS 10 px below. On the top / bottom row the board mask cut them flat at the window
 * edge, and in the middle rows the card of the cell below (drawn after it) covered the downward ones. While a cell's
 * drawings play, ReelSymbol draws it in the unmasked layer (the one over the whole board) instead.
 *
 * Why the clocks: that move is a new SymbolSprite instance, and the act state lived in the instance — the landing
 * act ran on its own touchdown time, and the idle act's "may start" gate was decided when its window opened.
 * Both are kept here by cell, so the instance in the other layer carries on from the same moment.
 *
 * Keys are "reel:row" (row = the reel symbol's index; a lifted cell is always on a stopped reel).
 */
import { SvelteSet } from 'svelte/reactivity';

export const cellKey = (cell?: { reel: number; row: number }) => (cell ? `${cell.reel}:${cell.row}` : '');

/** cells whose drawings 2..7 are up now (SymbolSprite adds / removes; ReelSymbol lifts them) */
export const liveActCells = new SvelteSet<string>();

/** 12-19 the symbols whose LANDING act is drawn in the unmasked layer; ordinary H/L landings stay under the mask */
export const LIFT_ON_LAND = new Set(['S', 'VS', 'KILL', 'W', 'CAR']);

/** idle acts that passed SymbolSprite's start gate: the shared idle-clock time their window opened, and when that was
 *  decided (performance.now) — honoured for one second only, because the idle clock wraps (every 520 s) */
export const idleActOpened = new Map<string, { opened: number; at: number }>();

/** landing acts: which symbol and the performance.now() of its touchdown */
export const landActStarted = new Map<string, { name: string; kind: 'act' | 'stop' | 'stopFast'; started: number }>();

/**
 * The lifted cell's SHADOW stays inside the board window (1124F follow-up, 11-24).
 *
 * In the masked layer BoardMask cuts every cell's drop shadow (SymbolArt: 1.07x, offset +3/+9) at the window's
 * edges. Lifted into the unmasked layer it was not cut: the moment an act started on the bottom row a dark band
 * appeared over the gold bar under the board (S, KILL, VS, whose art reaches the cell's lower edge; 100-870 px per
 * swap at 1440x900) and vanished when the act ended. While lifted, ReelSymbol puts the board window (left, right
 * and bottom edges; the top is left open, nothing casts upward) in the cell's own frame and SymbolArt masks only
 * the shadow copy with it; the drawing and its edge still leave the window (H4's lid, H5's sparks).
 *
 * Known remainder: inside the board, whether a resting shadow is covered by the card below depends on the order the
 * reel mounted its cells (not top to bottom after a spin; 1124F order probe), so a lifted shadow can appear over the
 * top of the card below for VS / KILL / S (about 50 px at 1440x900). Not clipped: no geometry reproduces that order.
 */
export const ACT_SHADOW_CLIP = 'hh-act-shadow-clip';
/** ReelSymbol provides it (a getter / setter over its own $state.raw); the clip rectangle sets `g` while mounted */
export type ActShadowClip = { g: import('pixi.js').Graphics | null };
