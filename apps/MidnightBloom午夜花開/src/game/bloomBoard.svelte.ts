import { stateGame } from './stateGame.svelte';
import type { RawSymbol } from './types';

/**
 * What the Midnight Bloom features leave on the board (2026-12-20 math, MIDNIGHT_數學需求單.md §3-§4), drawn by
 * BloomBoardLayer.svelte over the reels. Rows are PADDED rows as the books give them (visible rows 1..5).
 *
 *   locked     reels held in moonlight for the Moon Respin (moonRespin.lockedReels)
 *   vines      Vesper's climbing vines this spin: cells bottom-up, `at` = when the climb started (ms)
 *   spreads    Vesper's free spins: one vine segment per grown cell, from -> to, `at` = when it grew
 *   sticky     Vesper's free spins: every sticky Wild ("reel,row")
 *   potions    Isolde: the multiplier on each cell ("reel,row" -> value) once landed; `falls` those in the air
 *   spinning   free spins: the reels are turning, so the layer draws the sticky Wilds itself over them
 */
/** pacing shared by the handlers and BloomBoardLayer (ms; turbo runs them at 0.55) */
export const CAST_RELEASE_MS = 460;
export const SEED_FLIGHT_MS = 390;
export const VINE_CELL_MS = 170;
export const VINE_STAGGER_MS = 260;
export const SPREAD_MS = 420;
export const POTION_STAGGER_MS = 190;
export const POTION_FALL_MS = 360;

export type CastPoint = { x: number; y: number };
export type CastOrigin = CastPoint & { at: number };
export type BloomCast = { hostess: "vesper" | "isolde"; at: number; speed: number; releaseAt: number | null };
export type Cell = { reel: number; row: number };
export const cellKey = (c: Cell) => `${c.reel},${c.row}`;
export const parseKey = (k: string): Cell => {
	const [reel, row] = k.split(',').map(Number);
	return { reel, row };
};

// Sample the live Spine attachment at release, in the main layout's coordinates.
let readPropTip: (() => CastPoint) | undefined;
export const getCastOrigin = () => readPropTip?.();
export const trackCastOrigin = (read: () => CastPoint) => {
	readPropTip = read;
	return () => { if (readPropTip === read) readPropTip = undefined; };
};

export const bloomBoard = $state({
	cast: null as BloomCast | null,
	locked: [] as number[],
	lockedAt: 0,
	lockFadeAt: 0,
	vines: [] as { reel: number; cells: Cell[]; at: number; from?: CastOrigin }[],
	vineFadeAt: 0,
	spreads: [] as { from: Cell; to: Cell; at: number }[],
	sticky: [] as string[],
	stickyAt: {} as Record<string, number>,
	potions: {} as Record<string, number>,
	/** potions in the air: drawn falling from `at`, landing POTION_FALL_MS later */
	falls: [] as { key: string; value: number; at: number; from?: CastOrigin }[],
	spinning: false,
});

// The fixed Wild replaces the reel's pixels at this position. The reel
// mask and the overlay use this same predicate, including during pre-spin.
export const needsStickyWildOverlay = ({ reel, row }: Cell) => {
	const state = stateGame.board[reel]?.reelState;
	return bloomBoard.spinning || state?.motion !== 'stopped' || state?.symbols[row]?.rawSymbol.name !== 'W';
};

/** every cell of the board back to clean (a new round, or the free spins end) */
export const clearBloomBoard = () => {
	bloomBoard.cast = null;
	bloomBoard.locked = [];
	bloomBoard.lockFadeAt = 0;
	bloomBoard.vines = [];
	bloomBoard.vineFadeAt = 0;
	bloomBoard.spreads = [];
	bloomBoard.sticky = [];
	bloomBoard.stickyAt = {};
	bloomBoard.potions = {};
	bloomBoard.falls = [];
	bloomBoard.spinning = false;
};

/** the cell's symbol becomes a Wild on the reel itself (the vine reached it; the maths already counts it) */
export const setCellWild = (cell: Cell) => {
	const reel = stateGame.board[cell.reel];
	if (!reel) return;
	const raw = reel.reelState.symbols.map((s) => s.rawSymbol) as RawSymbol[];
	if (!raw[cell.row] || raw[cell.row].name === 'W') return;
	raw[cell.row] = { name: 'W', wild: true } as RawSymbol;
	reel.setSymbolsWithRawSymbols(raw);
};

/** the potion multiplier text the layer prints, and the bottle art for it */
export const potionArt = (value: number) => (value >= 5 ? 'bloomPotion5' : value >= 3 ? 'bloomPotion3' : 'bloomPotion2');
