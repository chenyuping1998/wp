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

export const BOARD_SIZES = {
	width: SYMBOL_WIDTH * BOARD_DIMENSIONS.x,
	height: SYMBOL_HEIGHT * BOARD_DIMENSIONS.y,
};
/** The camp stone housing has a transparent 320 × 210 art-pixel board opening. */
export const BOARD_ART_DOT = SYMBOL_WIDTH / 64;
export const BOARD_FRAME_ART = { width: 350, height: 238, insetX: 15, insetY: 14 };
export const FRAME_INK_W = (BOARD_FRAME_ART.width * BOARD_ART_DOT) / BOARD_SIZES.width;
export const FRAME_INK_H = (BOARD_FRAME_ART.height * BOARD_ART_DOT) / BOARD_SIZES.height;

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

// ── reel timing (SPEC §2.1) ─────────────────────────────────────────────────
//
// All five reels start together; the first stops about 1.0 s in, then one
// every 0.3 s left to right. The engine's stop cadence comes from padding:
// each reel scrolls `reelLength x reelPaddingMultiplierNormal` more cells than
// the one before it, at CELLS_PER_SECOND. A teased reel (two scatters down)
// scrolls 1.5 s more, one reel at a time. Turbo: everything lands together
// about 0.4 s in; a teased reel still spins TEASE_EXTRA_TURBO longer (2026-11-15).
export const CELLS_PER_SECOND = 27;
export const REEL_LENGTH = INITIAL_BOARD[0].length;
export const REEL_STOP_INTERVAL = 0.3;
export const TEASE_EXTRA = 1.5;
/** turbo keeps most of the tease (the reference had none) */
export const TEASE_EXTRA_TURBO = 0.9;
/**
 * Travel added to reel 1 (seconds of strip) so the first stop lands near 1.0 s
 * after the press (createBountyReel). Negative: the padding alone landed reel 1
 * at 1.33 s (headless CDP, qa/1114 play_books.mjs, 2026-11-14).
 */
export const FIRST_STOP_LEAD = -0.12;

const REEL_SPEED = (SYMBOL_HEIGHT * CELLS_PER_SECOND) / 1000;
const paddingFor = (seconds: number) => (seconds * CELLS_PER_SECOND) / REEL_LENGTH;
export const SPIN_OPTIONS_DEFAULT = {
	reelPreSpinSpeed: REEL_SPEED,
	reelSpinSpeed: REEL_SPEED,
	reelSpinSpeedBeforeBounce: REEL_SPEED,
	reelBounceBackSpeed: REEL_SPEED,
	reelPaddingMultiplierNormal: paddingFor(REEL_STOP_INTERVAL),
	reelPaddingMultiplierAnticipated: paddingFor(REEL_STOP_INTERVAL + TEASE_EXTRA),
	reelSpinDelay: 0,
	reelBounceSizeMulti: 1,
	landOnImpact: true,
};
export const SPIN_OPTIONS_FAST = {
	...SPIN_OPTIONS_DEFAULT,
	reelPaddingMultiplierNormal: 0,
	// the scatter tease keeps a slow stop in turbo too (house-rules A7, 2026-11-15)
	reelPaddingMultiplierAnticipated: paddingFor(TEASE_EXTRA_TURBO),
	reelBounceSizeMulti: 0,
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
const CARD_RATIOS = { width: 0.86, height: 0.86 };
const LOW_RATIOS = { width: 0.74, height: 0.74 };
const SPECIAL_RATIOS = { width: 1.04, height: 1.04 };
/** SCATTER stands on no card (house-rules C6: its outline is the starburst + trophy + ribbon, never a square).
 *  The art fills its canvas top to bottom (ink rows 6..377 of 384), so 1.04 of the row pitch keeps the ribbon's
 *  bottom inside the board mask on the bottom row (1.08 clipped ~3 px of it); sideways it has room to spare. */
const SCATTER_RATIOS = { width: 1.04, height: 1.04 };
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
	VS: 'bbCardSP', KILL: 'bbCardSP', W: 'bbCardW',
	// 12-20 上機回饋: S gets its own eye-catching card (magenta with a gold rim; it used to stand on the bare board)
	S: 'bbCardS',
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
	H1: spriteSymbol('bbH1', CARD_RATIOS),
	H2: spriteSymbol('bbH2', CARD_RATIOS),
	H3: spriteSymbol('bbH3', CARD_RATIOS),
	H4: spriteSymbol('bbH4', CARD_RATIOS),
	H5: spriteSymbol('bbH5', CARD_RATIOS),
	L1: spriteSymbol('bbL1', LOW_RATIOS),
	L2: spriteSymbol('bbL2', LOW_RATIOS),
	L3: spriteSymbol('bbL3', LOW_RATIOS),
	L4: spriteSymbol('bbL4', LOW_RATIOS),
	W: spriteSymbol('bbW', SPECIAL_RATIOS),
	// the hand-drawn car's drawing 00 (car_rest.png = car_launch_00; CarRun takes it over unchanged)
	CAR: spriteSymbol('hhCarRest', CAR_RATIOS),
	// Hero Squad: one HERO symbol; until each hero's head is drawn it shows the knight (SPEC §3-2)
	HERO: spriteSymbol('hhCarRest', CAR_RATIOS),
	VS: spriteSymbol('bbVS', SPECIAL_RATIOS),
	KILL: spriteSymbol('bbKILL', SPECIAL_RATIOS),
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
