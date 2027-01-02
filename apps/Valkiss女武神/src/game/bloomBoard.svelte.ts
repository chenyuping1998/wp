import { stateGame } from './stateGame.svelte';
import type { RawSymbol } from './types';
import type { ShieldWall } from './typesBookEvent';
import config from './config';

/**
 * What the VALKISS features leave on the board (2026-12-22 math, VALKISS_數學需求單.md), drawn by
 * BloomBoardLayer.svelte over the reels. Rows are PADDED rows as the books give them (visible rows 1..5).
 *
 * The state keeps some of the maths' event names (potions = shields).
 *   locked     reels held in the gate's light for the Gate Respin (moonRespin.lockedReels)
 *   spears     spears through a row: cells left to right, `at` = when the point enters the row (ms)
 *   sticky     Sigrun's free spins: every sticky Wild ("reel,row")
 *   potions    Freya: the shield value on each cell ("reel,row" -> value) once landed, without the wall's +1x
 *   falls      shields in the air
 *   walls      Shield Walls standing now; `wallAt` = when each closed
 *   spinning   free spins: the reels are turning, so the layer draws the sticky Wilds itself over them
 */
/** pacing shared by the handlers and BloomBoardLayer (ms; turbo runs them at 0.55) */
export const CAST_RELEASE_MS = 460;
export const SEED_FLIGHT_MS = 390;
/** the spear crosses one cell */
export const SPEAR_CELL_MS = 74;
export const SPEAR_STAGGER_MS = 420;
/** the slit opens at the row's end before the point comes out */
export const SPEAR_SLIT_MS = 190;
export const POTION_STAGGER_MS = 190;
export const POTION_FALL_MS = 420;
export const WALL_MS = 460;

export type CastPoint = { x: number; y: number };
export type CastOrigin = CastPoint & { at: number };
export type BloomCast = { hostess: "sigrun" | "freya"; at: number; speed: number; releaseAt: number | null };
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
	spears: [] as { row: number; reach: number; cells: Cell[]; at: number; from?: CastOrigin }[],
	spearFadeAt: 0,
	sticky: [] as string[],
	stickyAt: {} as Record<string, number>,
	potions: {} as Record<string, number>,
	/** potions in the air: drawn falling from `at`, landing POTION_FALL_MS later */
	falls: [] as { key: string; value: number; at: number; from?: CastOrigin }[],
	walls: [] as ShieldWall[],
	wallAt: {} as Record<string, number>,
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
	bloomBoard.spears = [];
	bloomBoard.spearFadeAt = 0;
	bloomBoard.sticky = [];
	bloomBoard.stickyAt = {};
	bloomBoard.potions = {};
	bloomBoard.falls = [];
	bloomBoard.walls = [];
	bloomBoard.wallAt = {};
	bloomBoard.spinning = false;
};

/** the cell's symbol becomes a Wild on the reel itself (the spear went through it; the maths already counts it) */
export const setCellWild = (cell: Cell) => {
	const reel = stateGame.board[cell.reel];
	if (!reel) return;
	const raw = reel.reelState.symbols.map((s) => s.rawSymbol) as RawSymbol[];
	if (!raw[cell.row] || raw[cell.row].name === 'W') return;
	raw[cell.row] = { name: 'W', wild: true } as RawSymbol;
	reel.setSymbolsWithRawSymbols(raw);
};

const wallKey = (w: ShieldWall) => `${w.row}:${w.from}-${w.to}`;
/** the walls standing now; returns the ones that are new or longer than before */
export const setWalls = (walls: ShieldWall[]) => {
	const now = performance.now();
	const fresh = walls.filter((w) => !(wallKey(w) in bloomBoard.wallAt));
	const wallAt: Record<string, number> = {};
	for (const w of walls) wallAt[wallKey(w)] = bloomBoard.wallAt[wallKey(w)] ?? now;
	bloomBoard.wallAt = wallAt;
	bloomBoard.walls = walls;
	return fresh;
};
export const wallSince = (w: ShieldWall) => bloomBoard.wallAt[wallKey(w)] ?? 0;
/** what a cell multiplies by: its shield, plus the wall's bonus when it stands in one */
export const shieldValue = (cell: Cell) => {
	const value = bloomBoard.potions[cellKey(cell)] ?? 0;
	const inWall = bloomBoard.walls.some((w) => w.row === cell.row && cell.reel >= w.from && cell.reel <= w.to);
	return value + (inWall ? config.wallBonus : 0);
};

/** the shield art for a multiplier */
export const potionArt = (value: number) => (value >= 5 ? 'bloomPotion5' : value >= 3 ? 'bloomPotion3' : 'bloomPotion2');
