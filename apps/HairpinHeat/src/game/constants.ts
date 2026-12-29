import type { RawSymbol, SymbolState } from './types';
import { CAR_STAGE } from './carTimeline';

// ── cells ───────────────────────────────────────────────────────────────────
//
// Bounty Blade's cells are 3:2, wider than tall (SPEC §1 開工問卷: desktop cell
// 224 x 147, board 1120 x 735). Everything inside BoardContainer is drawn in
// these game units and the board layout scales the whole housing to the
// screen. src/game/duelTimeline.ts (DUEL_REEL) draws one expanded reel in the
// same 224 x 735 frame, so the two must change together.
//
// SYMBOL_SIZE is the ROW pitch (cell height): the reel engine, the mask and
// every vertical measure use it. Horizontal measures use SYMBOL_WIDTH.
export const SYMBOL_WIDTH = 224;
export const SYMBOL_HEIGHT = 147;
export const SYMBOL_SIZE = SYMBOL_HEIGHT;

// X of a reel's centre line is SYMBOL_WIDTH * (reel + REEL_PADDING).
export const REEL_PADDING = 0.5;

// Initial board: five visible rows padded top and bottom (seven symbols per
// reel), the same shape every book's `reveal.board` has. Event rows are
// indices into this array: row 1 is the first visible row.
export const INITIAL_BOARD: RawSymbol[][] = [
	[{ name: 'L1' }, { name: 'H3' }, { name: 'L4' }, { name: 'L3' }, { name: 'H1' }, { name: 'L2' }, { name: 'H5' }],
	[{ name: 'H1' }, { name: 'L3' }, { name: 'H4' }, { name: 'L2' }, { name: 'L1' }, { name: 'H2' }, { name: 'L4' }],
	[{ name: 'H3' }, { name: 'L2' }, { name: 'H5' }, { name: 'L1' }, { name: 'H4' }, { name: 'L3' }, { name: 'L1' }],
	[{ name: 'L4' }, { name: 'H2' }, { name: 'L4' }, { name: 'L3' }, { name: 'L1' }, { name: 'H3' }, { name: 'L2' }],
	[{ name: 'L3' }, { name: 'H4' }, { name: 'L1' }, { name: 'H1' }, { name: 'L2' }, { name: 'H5' }, { name: 'L3' }],
];

export const BOARD_DIMENSIONS = { x: INITIAL_BOARD.length, y: INITIAL_BOARD[0].length - 2 };

/** BoardFrame / cornerLogo / hudLayout / Cast: the frame art (hud/board_frame_1120x735.png
 * drawn at 1/1.5) is 1223.3 x 833.3 board units round the 1120 x 735 board. */
export const FRAME_INK_W = 1835 / 1.5 / 1120;
export const FRAME_INK_H = 1250 / 1.5 / 735;
export const BOARD_SIZES = {
	width: SYMBOL_WIDTH * BOARD_DIMENSIONS.x,
	height: SYMBOL_HEIGHT * BOARD_DIMENSIONS.y,
};

/** Visible row (1-based, book rows) -> y of the cell centre inside the board. */
export const rowCenterY = (row: number) => (row - 0.5) * SYMBOL_HEIGHT;
/** Reel -> x of the cell centre inside the board. */
export const reelCenterX = (reel: number) => (reel + REEL_PADDING) * SYMBOL_WIDTH;

export const BACKGROUND_RATIO = 1672 / 941;
export const PORTRAIT_BACKGROUND_RATIO = 1242 / 2208;
const PORTRAIT_RATIO = 800 / 1422;
const LANDSCAPE_RATIO = 1600 / 900;
const DESKTOP_RATIO = 1422 / 800;

const DESKTOP_HEIGHT = 800;
const LANDSCAPE_HEIGHT = 900;
const PORTRAIT_HEIGHT = 1422;
export const DESKTOP_MAIN_SIZES = { width: DESKTOP_HEIGHT * DESKTOP_RATIO, height: DESKTOP_HEIGHT };
export const LANDSCAPE_MAIN_SIZES = {
	width: LANDSCAPE_HEIGHT * LANDSCAPE_RATIO,
	height: LANDSCAPE_HEIGHT,
};
export const PORTRAIT_MAIN_SIZES = {
	width: PORTRAIT_HEIGHT * PORTRAIT_RATIO,
	height: PORTRAIT_HEIGHT,
};

export const INITIAL_SYMBOL_STATE: SymbolState = 'static';

// ── reel timing (SPEC §2.1; Stone 2026-12-14 「轉輪動態像相撲猴那樣」) ─────────────
//
// Sumo Monkey's spin, transcribed in cells and seconds (its cells are 140 px, these 147; measured on Sumo v51 in
// new-games/hairpin-heat/qa/reel-1214): the reels start one after another REEL_START_STAGGER_MS apart, each winds
// up first (backIn: lifts ~0.6 cell) at PRESPIN_CELLS_PER_SECOND, then runs at CELLS_PER_SECOND; the last stretch
// into the stop (from `reelLength x multiplier` cells out) runs at APPROACH_CELLS_PER_SECOND, and the stop
// overshoots BOUNCE_CELLS and settles back (sineOut, createBountyReel) — it was the reference's kick, a full cell
// past and 0.22 of a cell back up. One reel lands every REEL_STOP_INTERVAL: each scrolls `reelLength x
// reelPaddingMultiplierNormal` more cells than the one before it (6 cells at 30 cells/s = Sumo's 6 cells).
// Before 12-14 (SPEC §2.1 v0): all five together, first stop ~1.0 s, then every 0.3 s.
// A teased reel (two scatters down) still scrolls TEASE_EXTRA more, one reel at a time (house-rules A6).
// Turbo: everything lands together, as in Sumo's base game; a teased reel still spins TEASE_EXTRA_TURBO longer
// (house-rules A7, 2026-11-15).
export const CELLS_PER_SECOND = 30;
const PRESPIN_CELLS_PER_SECOND = 20;
const APPROACH_CELLS_PER_SECOND = 20;
const BOUNCE_CELLS = 0.12;
const BOUNCE_BACK_CELLS_PER_SECOND = 1.57;
const TURBO_CELLS_PER_SECOND = 35.7;
const TURBO_BOUNCE_CELLS = 0.05;
const TURBO_BOUNCE_BACK_CELLS_PER_SECOND = 1.07;
export const REEL_START_STAGGER_MS = 100;
export const REEL_LENGTH = INITIAL_BOARD[0].length;
export const REEL_STOP_INTERVAL = 0.2;
export const TEASE_EXTRA = 1.5;
/** turbo keeps most of the tease (the reference had none) */
export const TEASE_EXTRA_TURBO = 0.9;
/**
 * Travel added to reel 1 (seconds of strip; createBountyReel; the later reels inherit it). It was -0.12 to land
 * reel 1 near the reference's 1.0 s. 12-14: Sumo v51 lands reel 1 at 1.19-1.26 s and reel 5 at 1.99-2.02 s; at 0
 * this board landed 1.34-1.35 / 2.13 s (one more cell per strip than Sumo's), so -0.1.
 */
export const FIRST_STOP_LEAD = -0.1;

const pxPerMs = (cellsPerSecond: number) => (SYMBOL_HEIGHT * cellsPerSecond) / 1000;
const paddingFor = (seconds: number, cellsPerSecond = CELLS_PER_SECOND) => (seconds * cellsPerSecond) / REEL_LENGTH;
export const SPIN_OPTIONS_DEFAULT = {
	reelPreSpinSpeed: pxPerMs(PRESPIN_CELLS_PER_SECOND),
	reelSpinSpeed: pxPerMs(CELLS_PER_SECOND),
	reelSpinSpeedBeforeBounce: pxPerMs(APPROACH_CELLS_PER_SECOND),
	reelBounceBackSpeed: pxPerMs(BOUNCE_BACK_CELLS_PER_SECOND),
	reelPaddingMultiplierNormal: paddingFor(REEL_STOP_INTERVAL),
	reelPaddingMultiplierAnticipated: paddingFor(REEL_STOP_INTERVAL + TEASE_EXTRA),
	reelSpinDelay: REEL_START_STAGGER_MS,
	reelBounceSizeMulti: BOUNCE_CELLS,
	landOnImpact: true,
};
export const SPIN_OPTIONS_FAST = {
	...SPIN_OPTIONS_DEFAULT,
	reelPreSpinSpeed: pxPerMs(TURBO_CELLS_PER_SECOND),
	reelSpinSpeed: pxPerMs(TURBO_CELLS_PER_SECOND),
	reelSpinSpeedBeforeBounce: pxPerMs(TURBO_CELLS_PER_SECOND),
	reelBounceBackSpeed: pxPerMs(TURBO_BOUNCE_BACK_CELLS_PER_SECOND),
	reelPaddingMultiplierNormal: 0,
	// the scatter tease keeps a slow stop in turbo too (house-rules A7, 2026-11-15)
	reelPaddingMultiplierAnticipated: paddingFor(TEASE_EXTRA_TURBO, TURBO_CELLS_PER_SECOND),
	reelBounceSizeMulti: TURBO_BOUNCE_CELLS,
	reelStaggerInTurbo: false,
};

// ── symbols ─────────────────────────────────────────────────────────────────
//
// The art is square (384 px canvas) inside a 3:2 cell, drawn by cell HEIGHT.
// Picked art (H1, H4, W, FIRE, VS, S) fills ~80-95% of its canvas, so 1.12 of
// the row pitch puts its ink at about the cell height. The low tags are drawn
// with a 60% ink box on purpose: low symbols recede.
// Review 2026-11-18 ("Low quality assets"): every symbol now stands on a framed
// card (SymbolCard.svelte, design/build_cards_1118.py) drawn at CARD_FILL of the
// cell; the object art is drawn inside the card's opening, the feature symbols
// a little larger so they break the frame.
/** 12-11 core redraw (review 4, "Low quality assets"; art new-games/hairpin-heat/art/2026-12-11-core-batch): every
 *  symbol is re-cut to fill 92 % of its 384 canvas on its longest side, and each gets its own size so its ink on the
 *  board is the size of the approved full-board mock (review/full_all.jpg): high symbols ~185 x 116 board units
 *  (bigger, breaking the card), letters on their pit board the same box, specials ~224 x 153. Values = canvas side in
 *  row pitches (tools/export_symbols.py -> work/export/symbol_ratios.json). */
const sq = (r: number) => ({ width: r, height: r });
const RATIOS = {
	H1: sq(1.2915),
	H2: sq(1.2909),
	H3: sq(1.3163),
	H4: sq(1.3044),
	H5: sq(1.3685),
	// 12-14 (house-rules C7, Stone「小圖騰可以不用那麼動那麼醒目」): bare letters, no pit board. All four the same ink
	// height, 55 % of the row pitch, drawn at 70 % of their canvas so the win drawings have room inside WIDE 512
	// (art 2026-12-14-board-simplify, tools/bare_letters.py -> work/export/letter_ratio.json)
	L1: sq(0.8272),
	L2: sq(0.8272),
	L3: sq(0.8272),
	L4: sq(0.8272),
	S: sq(1.1304),
	VS: sq(1.1304),
	KILL: sq(1.1509),
	W: sq(1.3251),
} as const;
/** SCATTER stands on no card (house-rules C6: its outline is the starburst + trophy + ribbon, never a square). */
const SCATTER_RATIOS = RATIOS.S;
/** the landed car: 1.2 cell heights tall, its picture's own aspect (carTimeline.ts CAR_STAGE) */
const CAR_RATIOS = { width: CAR_STAGE.height * CAR_STAGE.aspect, height: CAR_STAGE.height };
/** the card back's share of the cell (width, height) */
export const CARD_FILL = { width: 0.965, height: 0.95 };
/** W's card IS the road (card_W = fx/road_tile at card size): drawn over the whole cell, edge to edge, so a
 *  natural W and the road a car lays (CarRun: road_tile per cell, full cell) are one road with one kerb and
 *  no board showing between stacked cells (brief 1123C addendum 1) */
export const CARD_FILL_BY_NAME: Record<string, { width: number; height: number }> = { W: { width: 1, height: 1 } };
/** which card back each symbol stands on */
export const SYMBOL_CARD: Record<string, string> = {
	H1: 'bbCardH1', H2: 'bbCardH2', H3: 'bbCardH3', H4: 'bbCardH4', H5: 'bbCardH5',
	L1: 'bbCardL', L2: 'bbCardL', L3: 'bbCardL', L4: 'bbCardL',
	// 12-11: the duel badge stands on its own red card, the extra-lap wreath on the cream one
	VS: 'bbCardVS', KILL: 'bbCardSP', W: 'bbCardW',
	// S stands on no card (house-rules C6; brief 1123C addendum 2): straight on the board's paper
	// CAR stands on no card: the car itself overhangs its cell (1.2 cells tall, brief 1123A)
};

const symbolSprite = (assetKey: string, ratios: { width: number; height: number }) => ({
	type: 'sprite' as const,
	assetKey,
	sizeRatios: ratios,
});

// Static PNG art only: every state renders the same sprite, the win emphasis
// is drawn by the component layer (SymbolWinAnim).
const spriteSymbol = (assetKey: string, ratios: { width: number; height: number }) => ({
	static: symbolSprite(assetKey, ratios),
	spin: symbolSprite(assetKey, ratios),
	land: symbolSprite(assetKey, ratios),
	postWinStatic: symbolSprite(assetKey, ratios),
	win: symbolSprite(assetKey, ratios),
});

export const SYMBOL_INFO_MAP = {
	H1: spriteSymbol('bbH1', RATIOS.H1),
	H2: spriteSymbol('bbH2', RATIOS.H2),
	H3: spriteSymbol('bbH3', RATIOS.H3),
	H4: spriteSymbol('bbH4', RATIOS.H4),
	H5: spriteSymbol('bbH5', RATIOS.H5),
	L1: spriteSymbol('bbL1', RATIOS.L1),
	L2: spriteSymbol('bbL2', RATIOS.L2),
	L3: spriteSymbol('bbL3', RATIOS.L3),
	L4: spriteSymbol('bbL4', RATIOS.L4),
	W: spriteSymbol('bbW', RATIOS.W),
	// the hand-drawn car's drawing 00 (car_rest.png = car_launch_00; CarRun takes it over unchanged)
	CAR: spriteSymbol('hhCarRest', CAR_RATIOS),
	VS: spriteSymbol('bbVS', RATIOS.VS),
	KILL: spriteSymbol('bbKILL', RATIOS.KILL),
	S: spriteSymbol('bbS', SCATTER_RATIOS),
} as const;

/** Symbol info for a cell. */
export const symbolInfoOf = (rawSymbol: { name: string }) =>
	SYMBOL_INFO_MAP[rawSymbol.name as keyof typeof SYMBOL_INFO_MAP] ?? SYMBOL_INFO_MAP.L1;

export const SCATTER_LAND_SOUND_MAP = {
	1: 'sfx_scatter_stop_1',
	2: 'sfx_scatter_stop_2',
	3: 'sfx_scatter_stop_3',
	4: 'sfx_scatter_stop_4',
	5: 'sfx_scatter_stop_5',
} as const;

/**
 * Win presentation tiers (SPEC §2.7), in multiples of the stake. Book amounts
 * are hundredths of the bet, hence the *_UNITS copies.
 *   < 10x            lines only
 *   10x - 25x        a big number counts up in the middle of the board
 *   25x / 50x / 100x BIG / SUPER / MEGA (setWin.winLevel 2 / 3 / 4)
 */
export const BOARD_NUMBER_MULTIPLE = 10;
export const BIG_WIN_MULTIPLE = 25;
export const BIG_WIN_UNITS = BIG_WIN_MULTIPLE * 100;
export const BIG_WIN_LEVELS = [25, 50, 100] as const;

/** Score preview (SPEC §0 ④): board win >= 100x burns the frame, >= 500x harder. */
export const SCORE_PREVIEW_MULTIPLES = [100, 500] as const;

export const zIndexes = {
	background: {
		backdrop: -3,
		normal: -2,
		feature: -1,
	},
};
