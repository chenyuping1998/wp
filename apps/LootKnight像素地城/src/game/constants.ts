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

/** The native 350×238 housing shares the 3.5 board units per pixel used by the cards. */
export const BOARD_ART_DOT = 3.5;
/** the housing the layout counts with; the frame's drawing reaches `margin` past it all round (its clasps, crest and lock) */
export const BOARD_FRAME_ART = { width: 350, height: 238, insetX: 15, insetY: 14, margin: 14 };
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
// 12-26: ONE dot grid. The art is 42 dots square and a cell 42 dots high (constants: SYMBOL_HEIGHT = 42 * BOARD_ART_DOT),
// so every symbol is drawn at exactly 1, and its cell (64 x 42 dots) at 1 too. They used to be drawn at 0.86, 0.74 and 1.04
// of that and the cell at 0.965 x 0.95: four sizes of pixel next to one another on one board.
const ON_GRID = { width: 1, height: 1 };
/** the landed car: 1.2 cell heights tall, its picture's own aspect (carTimeline.ts CAR_STAGE) */
const CAR_RATIOS = { width: CAR_STAGE.height * CAR_STAGE.aspect, height: CAR_STAGE.height };
/** which cell each symbol stands in (design/build_board.py; card_W = the road a knight lays, fx/road_tile) */
export const SYMBOL_CARD: Record<string, string> = {
	H1: 'lkCellHigh', H2: 'lkCellHigh', H3: 'lkCellHigh', H4: 'lkCellHigh', H5: 'lkCellHigh',
	L1: 'lkCellLow', L2: 'lkCellLow', L3: 'lkCellLow', L4: 'lkCellLow',
	VS: 'lkCellSpecial', KILL: 'lkCellSpecial', S: 'lkCellSpecial', W: 'bbCardW',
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
	H1: spriteSymbol('bbH1', ON_GRID),
	H2: spriteSymbol('bbH2', ON_GRID),
	H3: spriteSymbol('bbH3', ON_GRID),
	H4: spriteSymbol('bbH4', ON_GRID),
	H5: spriteSymbol('bbH5', ON_GRID),
	L1: spriteSymbol('bbL1', ON_GRID),
	L2: spriteSymbol('bbL2', ON_GRID),
	L3: spriteSymbol('bbL3', ON_GRID),
	L4: spriteSymbol('bbL4', ON_GRID),
	W: spriteSymbol('bbW', ON_GRID),
	// the hand-drawn car's drawing 00 (car_rest.png = car_launch_00; CarRun takes it over unchanged)
	CAR: spriteSymbol('hhCarRest', CAR_RATIOS),
	VS: spriteSymbol('bbVS', ON_GRID),
	KILL: spriteSymbol('bbKILL', ON_GRID),
	S: spriteSymbol('bbS', ON_GRID),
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
