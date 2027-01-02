import { REEL_FX_V1, REEL_FX_V1_MS_PER_CELL, reelFxV1SpinOptions } from './reelFxV1';
import { heroPick } from './heroPick.svelte';
import type { RawSymbol, SymbolState } from './types';

// ── cells ───────────────────────────────────────────────────────────────────
//
// Zombie Siege's cells are 4:3, 64 x 48 art pixels (12-26; the borrowed board was 224 x 147). Everything inside
// BoardContainer is drawn in these game units, 3.5 to an art pixel, and the board layout scales the whole housing
// to the screen.
//
// SYMBOL_SIZE is the ROW pitch (cell height): the reel engine, the mask and
// every vertical measure use it. Horizontal measures use SYMBOL_WIDTH.
export const SYMBOL_WIDTH = 224;
export const SYMBOL_HEIGHT = 168;
export const SYMBOL_SIZE = SYMBOL_HEIGHT;

// X of a reel's centre line is SYMBOL_WIDTH * (reel + REEL_PADDING).
export const REEL_PADDING = 0.5;

// Initial board: four visible rows padded top and bottom (six symbols per reel), the same shape every book's
// `reveal.board` has. Event rows are indices into this array: row 1 is the first visible row. SV lands on reel 1
// only, Z on reels 2-5; W is never on the strips (a survivor's shot makes it).
export const INITIAL_BOARD: RawSymbol[][] = [
	[{ name: 'L1' }, { name: 'H3' }, { name: 'SV' }, { name: 'L3' }, { name: 'H1' }, { name: 'L2' }],
	[{ name: 'H1' }, { name: 'L3' }, { name: 'H2' }, { name: 'L2' }, { name: 'L1' }, { name: 'H4' }],
	[{ name: 'H3' }, { name: 'L2' }, { name: 'H4' }, { name: 'L1' }, { name: 'S' }, { name: 'L3' }],
	[{ name: 'L4' }, { name: 'H1' }, { name: 'L4' }, { name: 'Z', look: 'ZC' }, { name: 'L1' }, { name: 'H3' }],
	[{ name: 'L3' }, { name: 'H4' }, { name: 'Z', look: 'ZO' }, { name: 'H3' }, { name: 'L2' }, { name: 'L4' }],
];

export const BOARD_DIMENSIONS = { x: INITIAL_BOARD.length, y: INITIAL_BOARD[0].length - 2 };

export const BOARD_SIZES = {
	width: SYMBOL_WIDTH * BOARD_DIMENSIONS.x,
	height: SYMBOL_HEIGHT * BOARD_DIMENSIONS.y,
};
/** The taped-pipe housing (ui/frame.png, design/cels/build_zombie_game.py): a transparent 320 x 192 art-pixel opening. */
export const BOARD_ART_DOT = SYMBOL_WIDTH / 64;
export const BOARD_FRAME_ART = { width: 348, height: 220, insetX: 14, insetY: 14 };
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

export const REEL_LENGTH = INITIAL_BOARD[0].length;
/** seconds a teased reel spins longer */
export const TEASE_EXTRA = 1.5;
/** turbo keeps most of the tease */
export const TEASE_EXTRA_TURBO = 0.9;

// The reels move as reel FX v1 (wp/tools/reel-fx-v1): a back.in start, stops on a time table, an overshoot that
// springs back. The padding multipliers only carry a teased reel's extra strip.
const paddingFor = (seconds: number, level: 0 | 1) => (seconds * 1000) / REEL_FX_V1_MS_PER_CELL[level] / REEL_LENGTH;
const SPIN_OPTIONS_SHARED = { landOnImpact: true };
export const SPIN_OPTIONS_DEFAULT = {
	...SPIN_OPTIONS_SHARED,
	...reelFxV1SpinOptions(SYMBOL_SIZE, 0),
	reelPaddingMultiplierNormal: 1.2,
	reelPaddingMultiplierAnticipated: paddingFor(REEL_FX_V1.stopGapMs / 1000 + TEASE_EXTRA, 0),
};
export const SPIN_OPTIONS_FAST = {
	...SPIN_OPTIONS_SHARED,
	...reelFxV1SpinOptions(SYMBOL_SIZE, 1),
	reelPaddingMultiplierNormal: 1,
	reelPaddingMultiplierAnticipated: paddingFor(TEASE_EXTRA_TURBO, 1),
};

// ── symbols ─────────────────────────────────────────────────────────────────
//
// The drawn set (sprites/zombieSiege/symbols): 42 x 42 objects on a 60 x 44 card, and whole 60 x 44 tiles
// (W, survivors, zombies). Sizes are multiples of the row pitch, so that 1 art px = BOARD_ART_DOT exactly.
const OBJECT_RATIOS = { width: 42 / 48, height: 42 / 48 };
const TILE_RATIOS = { width: 60 / 48, height: 44 / 48 };
/** the card's share of the cell (width, height) */
export const CARD_FILL = { width: 60 / 64, height: 44 / 48 };
/** which card each object stands on (tiles carry their own) */
export const SYMBOL_CARD: Record<string, string> = {
	H1: 'zsCardHigh', H2: 'zsCardHigh', H3: 'zsCardHigh', H4: 'zsCardHigh',
	L1: 'zsCardLow', L2: 'zsCardLow', L3: 'zsCardLow', L4: 'zsCardLow',
	S: 'zsCardScatter',
	SVSH: 'zsCardSurvivor', SVCH: 'zsCardSurvivor', SVCR: 'zsCardSurvivor',
	ZO: 'zsCardZombie', ZC: 'zsCardZombie', ZJ: 'zsCardZombie',
};
export const TILE_SIZES = { width: TILE_RATIOS.width * SYMBOL_SIZE, height: TILE_RATIOS.height * SYMBOL_SIZE };

const symbolSprite = (assetKey: string, ratios: { width: number; height: number }) => ({
	type: 'sprite' as const,
	assetKey,
	sizeRatios: ratios,
});
const spriteSymbol = (assetKey: string, ratios: { width: number; height: number }) => ({
	static: symbolSprite(assetKey, ratios),
	spin: symbolSprite(assetKey, ratios),
	land: symbolSprite(assetKey, ratios),
	postWinStatic: symbolSprite(assetKey, ratios),
	win: symbolSprite(assetKey, ratios),
});

export const SYMBOL_INFO_MAP = {
	H1: spriteSymbol('zsH1', OBJECT_RATIOS),
	H2: spriteSymbol('zsH2', OBJECT_RATIOS),
	H3: spriteSymbol('zsH3', OBJECT_RATIOS),
	H4: spriteSymbol('zsH4', OBJECT_RATIOS),
	L1: spriteSymbol('zsL1', OBJECT_RATIOS),
	L2: spriteSymbol('zsL2', OBJECT_RATIOS),
	L3: spriteSymbol('zsL3', OBJECT_RATIOS),
	L4: spriteSymbol('zsL4', OBJECT_RATIOS),
	W: spriteSymbol('zsW', TILE_RATIOS),
	S: spriteSymbol('zsS', OBJECT_RATIOS),
	SVSH: spriteSymbol('zsSVSH', TILE_RATIOS),
	SVCH: spriteSymbol('zsSVCH', TILE_RATIOS),
	SVCR: spriteSymbol('zsSVCR', TILE_RATIOS),
	ZO: spriteSymbol('zsZO', TILE_RATIOS),
	ZC: spriteSymbol('zsZC', TILE_RATIOS),
	ZJ: spriteSymbol('zsZJ', TILE_RATIOS),
} as const;

const SURVIVOR_ART = { sheriff: 'SVSH', cheer: 'SVCH', courier: 'SVCR' } as const;
type Drawn = Pick<RawSymbol, 'name' | 'look'>;
/** the art a board symbol is drawn with: a survivor wears the player's pick, a zombie the look it was dealt */
export const artNameOf = (rawSymbol: Drawn): string =>
	rawSymbol.name === 'SV' ? SURVIVOR_ART[heroPick.hero] : rawSymbol.name === 'Z' ? (rawSymbol.look ?? 'ZO') : rawSymbol.name;

/** Symbol info for a cell. */
export const symbolInfoOf = (rawSymbol: Drawn) =>
	SYMBOL_INFO_MAP[artNameOf(rawSymbol) as keyof typeof SYMBOL_INFO_MAP] ?? SYMBOL_INFO_MAP.L1;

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
