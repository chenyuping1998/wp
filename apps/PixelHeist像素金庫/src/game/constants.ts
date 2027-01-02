import type { RawSymbol, SymbolState } from './types';

// ── cells ───────────────────────────────────────────────────────────────────
//
// Pixel Heist's cells are 4:3, 64 x 48 art pixels (12-26; the borrowed board was 224 x 147). Everything inside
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

// Initial board: four visible rows padded top and bottom (six symbols per reel), the same shape every
// book's `reveal.board` has (Pixel Heist 5x4 ways). Event rows are indices into this array: row 1 is the
// first visible row. V (vault) carries a value in the books; W only on reels 2-4.
export const INITIAL_BOARD: RawSymbol[][] = [
	[{ name: 'L1' }, { name: 'H3' }, { name: 'V', value: 500 }, { name: 'L3' }, { name: 'H1' }, { name: 'L2' }],
	[{ name: 'H1' }, { name: 'L3' }, { name: 'W' }, { name: 'L2' }, { name: 'L1' }, { name: 'H2' }],
	[{ name: 'H3' }, { name: 'L2' }, { name: 'H4' }, { name: 'L1' }, { name: 'V', value: 2500 }, { name: 'L3' }],
	[{ name: 'L4' }, { name: 'H2' }, { name: 'L4' }, { name: 'L3' }, { name: 'L1' }, { name: 'H3' }],
	[{ name: 'L3' }, { name: 'H4' }, { name: 'L1' }, { name: 'H1' }, { name: 'V', value: 200 }, { name: 'L4' }],
];

export const BOARD_DIMENSIONS = { x: INITIAL_BOARD.length, y: INITIAL_BOARD[0].length - 2 };

export const BOARD_SIZES = {
	width: SYMBOL_WIDTH * BOARD_DIMENSIONS.x,
	height: SYMBOL_HEIGHT * BOARD_DIMENSIONS.y,
};
/** The vault housing (ui/frame.png, design/cels/build_heist_game.py framed()): a transparent 320 x 192 art-pixel opening. */
export const BOARD_ART_DOT = SYMBOL_WIDTH / 64;
export const BOARD_FRAME_ART = { width: 346, height: 220, insetX: 13, insetY: 14 };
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

export const CELLS_PER_SECOND = 27;
export const REEL_LENGTH = INITIAL_BOARD[0].length;
export const REEL_STOP_INTERVAL = 0.3;
export const TEASE_EXTRA = 1.5;
/** turbo keeps most of the tease (the reference had none) */
export const TEASE_EXTRA_TURBO = 0.9;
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
	reelPaddingMultiplierAnticipated: paddingFor(TEASE_EXTRA_TURBO),
	reelBounceSizeMulti: 0,
	reelStaggerInTurbo: false,
};

// ── symbols ─────────────────────────────────────────────────────────────────
//
// 12-26 the drawn set (sprites/pixelHeist/symbols): 42 x 42 objects on a 60 x 44 card, and whole 60 x 44 tiles
// (W and the vaults). Sizes are multiples of the row pitch, so that 1 art px = BOARD_ART_DOT exactly.
const OBJECT_RATIOS = { width: 42 / 48, height: 42 / 48 };
const TILE_RATIOS = { width: 60 / 48, height: 44 / 48 };
/** the card's share of the cell (width, height) */
export const CARD_FILL = { width: 60 / 64, height: 44 / 48 };
/** which card each object stands on (tiles carry their own) */
export const SYMBOL_CARD: Record<string, string> = {
	H1: 'phCardHigh', H2: 'phCardDiamond', H3: 'phCardWatch', H4: 'phCardCase',
	L1: 'phCardLow', L2: 'phCardLow', L3: 'phCardLow', L4: 'phCardLow',
};
/** the cash plate drawn into the vault and key tiles (52 x 14 art px, 14 below the centre), in game units */
export const VALUE_PLATE = { width: 44 * BOARD_ART_DOT, height: 11 * BOARD_ART_DOT, y: 14 * BOARD_ART_DOT };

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
	H1: spriteSymbol('phH1', OBJECT_RATIOS),
	H2: spriteSymbol('phH2', OBJECT_RATIOS),
	H3: spriteSymbol('phH3', OBJECT_RATIOS),
	H4: spriteSymbol('phH4', OBJECT_RATIOS),
	L1: spriteSymbol('phL1', OBJECT_RATIOS),
	L2: spriteSymbol('phL2', OBJECT_RATIOS),
	L3: spriteSymbol('phL3', OBJECT_RATIOS),
	L4: spriteSymbol('phL4', OBJECT_RATIOS),
	W: spriteSymbol('phW', TILE_RATIOS),
	V1: spriteSymbol('phV1', TILE_RATIOS),
	V2: spriteSymbol('phV2', TILE_RATIOS),
	V3: spriteSymbol('phV3', TILE_RATIOS),
} as const;

/** A vault's door by its cash (book units, 100 = 1x): steel up to 10x, brass 15-50x, gold 100x and 500x. */
export const vaultArtOf = (value = 0): 'V1' | 'V2' | 'V3' => (value >= 10000 ? 'V3' : value >= 1500 ? 'V2' : 'V1');
/** the art a board symbol is drawn with (only the vault has more than one) */
export const artNameOf = (rawSymbol: { name: string; value?: number }) =>
	rawSymbol.name === 'V' ? vaultArtOf(rawSymbol.value) : rawSymbol.name;

/** Symbol info for a cell. */
export const symbolInfoOf = (rawSymbol: { name: string; value?: number }) =>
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
