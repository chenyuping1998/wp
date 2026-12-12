import type { RawSymbol, SymbolState } from './types';

// 6 reels x 5 rows (Stone: 5列6行). 588 x 490px with 98px cells.
export const SYMBOL_SIZE = 98;

export const REEL_PADDING = 0.53;

// Initial board — 5 visible rows padded top and bottom (7 symbols per reel).
// Only ever seen before the first spin, so no symbol appears eight times among
// the visible 30: a pay-anywhere board that pays on load would play its win
// animation against a round that never happened.
export const INITIAL_BOARD: RawSymbol[][] = [
	[
		{ name: 'L1' },
		{ name: 'H3' },
		{ name: 'L4' },
		{ name: 'L2' },
		{ name: 'H1' },
		{ name: 'L3' },
		{ name: 'H2' },
	],
	[
		{ name: 'H1' },
		{ name: 'L2' },
		{ name: 'H4' },
		{ name: 'L1' },
		{ name: 'L3' },
		{ name: 'H2' },
		{ name: 'L5' },
	],
	[
		{ name: 'L3' },
		{ name: 'H1' },
		{ name: 'L1' },
		{ name: 'L5' },
		{ name: 'L4' },
		{ name: 'L2' },
		{ name: 'H4' },
	],
	[
		{ name: 'L4' },
		{ name: 'L3' },
		{ name: 'H2' },
		{ name: 'L4' },
		{ name: 'S' },
		{ name: 'H1' },
		{ name: 'L1' },
	],
	[
		{ name: 'H2' },
		{ name: 'L4' },
		{ name: 'L5' },
		{ name: 'L1' },
		{ name: 'H4' },
		{ name: 'L3' },
		{ name: 'L2' },
	],
	[
		{ name: 'L1' },
		{ name: 'H4' },
		{ name: 'L2' },
		{ name: 'H2' },
		{ name: 'L1' },
		{ name: 'H3' },
		{ name: 'H1' },
	],
];

export const BOARD_DIMENSIONS = {
	x: INITIAL_BOARD.length,
	y: INITIAL_BOARD[0].length - 2,
};

export const BOARD_SIZES = {
	width: SYMBOL_SIZE * BOARD_DIMENSIONS.x,
	height: SYMBOL_SIZE * BOARD_DIMENSIONS.y,
};

const PORTRAIT_RATIO = 800 / 1422;
const LANDSCAPE_RATIO = 1600 / 900;
const DESKTOP_RATIO = 1422 / 800;

const DESKTOP_HEIGHT = 800;
const LANDSCAPE_HEIGHT = 900;
const PORTRAIT_HEIGHT = 1422;
export const DESKTOP_MAIN_SIZES = {
	width: DESKTOP_HEIGHT * DESKTOP_RATIO,
	height: DESKTOP_HEIGHT,
};
export const LANDSCAPE_MAIN_SIZES = {
	width: LANDSCAPE_HEIGHT * LANDSCAPE_RATIO,
	height: LANDSCAPE_HEIGHT,
};
export const PORTRAIT_MAIN_SIZES = {
	width: PORTRAIT_HEIGHT * PORTRAIT_RATIO,
	height: PORTRAIT_HEIGHT,
};

export const INITIAL_SYMBOL_STATE: SymbolState = 'static';

// High symbols are a size up on low ones (MEDUSA_美術需求單 §4). The Aegis
// deliberately overflows its cell: it is what the player is hunting.
const HIGH_SYMBOL_SIZE = 0.95; // framed v3 tiles: their idle act must stay inside the cell (check_symbol_idle)
const LOW_SYMBOL_SIZE = 0.84;
const SPECIAL_SYMBOL_SIZE = 1.05; // Dragon Gate: its sway must stay inside the cell

// ---------------------------------------------------------------------------
// Cascading (tumble) motion
//
// The board drops in rather than spinning columns, so the shared reel is
// createReelForCascading and these are CascadingReelSpinOptions. Speeds are
// px/ms, intervals ms.
//
// reelFallInDelay is multiplied by (accumulatedPadding / reelLength - 1) inside
// the shared reel, and the padding accumulates left to right, so this value sets
// the slope of the left-to-right reveal rather than a fixed per-reel gap.
// ---------------------------------------------------------------------------
const CASCADE_SHARED = {
	reelPaddingMultiplierNormal: 1.2,
	reelPaddingMultiplierAnticipated: 8,
	symbolFallInBounceSizeMulti: 0.08,
};

// Normal speed follows 天使奧丁's GameConfig.NormalTimeParameter and its recorded first board
// (SPEC §2.1; 22 recorded spins): new symbols come in left to right 0.15 s a reel
// (reelFallInDelay x 1.2: the shared reel scales it by the padding accumulated across the
// reels), bottom first, and land with an overshoot that settles over 0.2 s; old symbols leave
// left to right, 0.03 s a cell, bottom first. The reference starts a reel's new symbols while
// the later reels are still emptying (new board ~0.72 s after SPIN, a pearl in reel 1 struck at
// ~1.0 s, each reel to the right 0.15 s later, all at rest ~1.9 s); the shared reel waits for
// the whole board to empty and drops each symbol 6.5 rows from above, so the old board leaves
// 0.04 s a reel and the new symbols fall faster (3.0 units/ms, ~0.16 s in view, as there) to
// keep that clock. Cells land 40 ms apart (reference 80).
export const SPIN_OPTIONS_DEFAULT = {
	...CASCADE_SHARED,
	symbolFallInSpeed: 3.0,
	symbolFallInInterval: 40,
	symbolFallInBounceSpeed: 0.059,
	symbolFallInBounceSizeMulti: 0.12,
	symbolFallOutSpeed: 3.0,
	symbolFallOutInterval: 30,
	reelFallInLeadMs: 0,
	reelFallInDelay: 125,
	reelFallOutDelay: 40,
};

// A teasing reel drops slower than a normal one, so the extra padding reads as
// suspense rather than just more symbols going past at the same speed.
export const SPIN_OPTIONS_ANTICIPATED = {
	...CASCADE_SHARED,
	symbolFallInSpeed: 0.95,
	symbolFallInInterval: 44,
	symbolFallInBounceSpeed: 0.2,
	symbolFallOutSpeed: 2.25,
	symbolFallOutInterval: 27,
	reelFallInLeadMs: 60,
	reelFallInDelay: 110,
	reelFallOutDelay: 55,
};

// Turbo (GoO Quick/Turbo): no reel or row stagger, the whole reel drops as one
// block at 0.47 cell/f and lands together, overshooting 0.15 cell; one spin
// about 0.6 s (GoO 0.70 s, of which 0.15 s is an empty board hiding latency).
export const SPIN_OPTIONS_FAST = {
	...CASCADE_SHARED,
	symbolFallInSpeed: 2.76,
	symbolFallInInterval: 0,
	symbolFallInBounceSpeed: 0.088,
	symbolFallInBounceSizeMulti: 0.15,
	symbolFallOutSpeed: 4.5,
	symbolFallOutInterval: 0,
	reelFallInDelay: 0,
	reelFallOutDelay: 0,
};

export const SPIN_OPTIONS_FAST_FREEGAME = {
	...CASCADE_SHARED,
	symbolFallInSpeed: 2.5,
	symbolFallInInterval: 22,
	symbolFallInBounceSpeed: 0.45,
	symbolFallOutSpeed: 3.4,
	symbolFallOutInterval: 17,
	reelFallInDelay: 42,
	reelFallOutDelay: 31,
};

// Turbo 2 (uiTheme.turboTiers = 2): the board drops another quarter faster and
// animationTimeline applies 0.8 to cascade time. Medusa's throw is not sped up again —
// the multiplier has to stay readable at every speed (MEDUSA_動畫需求單 §5).
const TURBO2_SPEED = 1.25;
export const turbo2Options = <T extends Record<string, number>>(options: T): T => ({
	...options,
	symbolFallInSpeed: options.symbolFallInSpeed * TURBO2_SPEED,
	symbolFallOutSpeed: options.symbolFallOutSpeed * TURBO2_SPEED,
	symbolFallInBounceSpeed: options.symbolFallInBounceSpeed * TURBO2_SPEED,
	symbolFallInInterval: options.symbolFallInInterval / TURBO2_SPEED,
	symbolFallOutInterval: options.symbolFallOutInterval / TURBO2_SPEED,
	reelFallInDelay: options.reelFallInDelay / TURBO2_SPEED,
	reelFallOutDelay: options.reelFallOutDelay / TURBO2_SPEED,
});

// App animation durations live in animationTimeline.ts (one clock for all cells).

// Beat between a chain ending and the board being spinnable again. A tumble
// round ends on a non-event (the last refill simply does not pay), so without a
// pause the final board is gone before the player has read it.
export const ROUND_END_HOLD_MS = 620;
export const ROUND_END_HOLD_MS_FAST = 300;

// ---------------------------------------------------------------------------
// Medusa's throw (SPEC 3, MEDUSA_動畫需求單 §2)
//
// After the chain ends Medusa may throw one or more multipliers. They only count
// when the spin had a tumble win; a throw on a spin without one shatters. In the
// free game an applied throw joins the running total, which then multiplies the
// spin.
// ---------------------------------------------------------------------------

/** Pocket watch tier, one metal per band: green 2–5, blue 8–10, violet 15–50, crimson 100, gold 250+. */
export const watchTier = (value: number) => (value >= 250 ? 5 : value >= 100 ? 4 : value >= 15 ? 3 : value >= 8 ? 2 : 1);
export const orbKeyFor = (value: number) => `watchT${watchTier(value)}` as const;

/** Running-total plate brightness steps (three plate levels in the art brief). */
/** Free-game TOTAL plate heat, 0–4 (天使奧丁 TOTAL MULTIPLIER: four steps, each
 * breathing faster). Our watches run to ×500, so the steps sit at 10/25/50/100. */
export const totalPlateLevel = (total: number) => (total >= 100 ? 4 : total >= 50 ? 3 : total >= 25 ? 2 : total >= 10 ? 1 : 0);
/** Breath period per plate level, seconds (Odin FX_Multiplier_1–4: 1.02/0.68/0.52/0.32). */
export const TOTAL_PLATE_BREATH_S = [0, 1.02, 0.68, 0.52, 0.32] as const;

/** The gaze colour — reserved for Medusa's eyes and her orbs. */
export const GAZE_COLOR = 0xb8ff5a;
/** A hypnotised symbol's wash (SymbolWinAnim): pale lavender, the theme's reserved violet family. */
/** winning symbols wash toward sea foam before the tide takes them (was the hypno lavender) */
export const HYPNO_TINT = 0xc5d4ed;
/** the tide whirl that winds over a winning symbol, and the FG portal arms */
export const TIDE_TEAL = 0x1c4489;

// The board's own cell colour, used anywhere an opaque occluder is needed.
// Deep teal rather than white: a pale board reads badly under 36 symbols.
export const BOARD_CELL_COLOR = 0xb8b1a4;

export const zIndexes = {
	background: {
		backdrop: -3,
		normal: -2,
		feature: -1,
	},
};

const explosion = {
	type: 'spine',
	assetKey: 'explosion',
	animationName: 'explosion',
	sizeRatios: { width: 1, height: 1 },
};

// Every state is the same PNG; the win state is animated programmatically by
// SymbolWinAnim rather than by a per-symbol Spine, so it keeps working for
// whatever art is dropped in next.
// H1-H4 v3 are framed tiles drawn for a 124x112 cell (art 1320x1190 incl. a 25 px clear
// margin); the board cell is square, so keep their aspect: full width, shorter height.
const HIGH_TILE_ASPECT = 1190 / 1320;
const HIGH_RATIOS = { width: HIGH_SYMBOL_SIZE, height: HIGH_SYMBOL_SIZE * HIGH_TILE_ASPECT };
// 11-19: the lows are framed tiles too (design/art1112/low_tiles.py, same 512x462 tile as the highs)
const LOW_RATIOS = HIGH_RATIOS;
const SPECIAL_RATIOS = {
	width: SPECIAL_SYMBOL_SIZE,
	height: SPECIAL_SYMBOL_SIZE,
};

const symbolSprite = (assetKey: string, ratios: { width: number; height: number }) => ({
	type: 'sprite' as const,
	assetKey,
	sizeRatios: ratios,
});

const mixedSymbol = (spriteAssetKey: string, ratios: { width: number; height: number }) => ({
	explosion,
	static: symbolSprite(spriteAssetKey, ratios),
	spin: symbolSprite(spriteAssetKey, ratios),
	land: symbolSprite(spriteAssetKey, ratios),
	postWinStatic: symbolSprite(spriteAssetKey, ratios),
	win: symbolSprite(spriteAssetKey, ratios),
});

export const SYMBOL_INFO_MAP = {
	H1: mixedSymbol('mgH1', HIGH_RATIOS),
	H2: mixedSymbol('mgH2', HIGH_RATIOS),
	H3: mixedSymbol('mgH3', HIGH_RATIOS),
	H4: mixedSymbol('mgH4', HIGH_RATIOS),
	L1: mixedSymbol('mgL1', LOW_RATIOS),
	L2: mixedSymbol('mgL2', LOW_RATIOS),
	L3: mixedSymbol('mgL3', LOW_RATIOS),
	L4: mixedSymbol('mgL4', LOW_RATIOS),
	L5: mixedSymbol('mgL5', LOW_RATIOS),
	// a pearl is drawn by MedusaThrow (tier pearl + value); this blank pearl is only
	// what shows while it passes through a spinning reel
	M: mixedSymbol('mgOrbPurple', LOW_RATIOS),
	// the win state's own art is s_open.png (same box), but while S has a hand-drawn frame act (game/symbolFrameAct.ts)
	// SymbolWinAnim plays the act instead — its peak drawing is the open stone — and ends on the shut stone, so
	// s_open.png is only a fallback for an S without drawings
	S: { ...mixedSymbol('mgS', SPECIAL_RATIOS), win: symbolSprite('mgSOpen', SPECIAL_RATIOS) },
} as const;

// Dragon Gate landing chime, pitched up per gate already on the board. The board can
// hold more than five, so the ladder is clamped at its top step.
export const SCATTER_LAND_SOUND_MAP = {
	1: 'sfx_scatter_stop_1',
	2: 'sfx_scatter_stop_2',
	3: 'sfx_scatter_stop_3',
	4: 'sfx_scatter_stop_4',
	5: 'sfx_scatter_stop_5',
} as const;
