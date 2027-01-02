import { REEL_FX_V1, REEL_FX_V1_MS_PER_CELL, reelFxV1SpinOptions } from './reelFxV1';
import { heroPick } from './heroPick.svelte';
import type { HeroId } from './featureRules';
import type { RawSymbol, SymbolState } from './types';

// ── cells ───────────────────────────────────────────────────────────────────
//
// Mecha Squad's cells are 64 x 42 art pixels on a 5 x 5 board. Everything inside BoardContainer is drawn in these
// game units, 3.5 to an art pixel, and the board layout scales the whole housing to the screen.
//
// SYMBOL_SIZE is the ROW pitch (cell height): the reel engine, the mask and
// every vertical measure use it. Horizontal measures use SYMBOL_WIDTH.
export const SYMBOL_WIDTH = 224;
export const SYMBOL_HEIGHT = 147;
export const SYMBOL_SIZE = SYMBOL_HEIGHT;

// X of a reel's centre line is SYMBOL_WIDTH * (reel + REEL_PADDING).
export const REEL_PADDING = 0.5;

// Initial board: five visible rows padded top and bottom (seven symbols per reel), the same shape every book's
// `reveal.board` has. Event rows are indices into this array: row 1 is the first visible row. MECH lands on reel 3
// only; W is never on the strips (the mech's footprints make it).
export const INITIAL_BOARD: RawSymbol[][] = [
	[{ name: 'L1' }, { name: 'H3' }, { name: 'L4' }, { name: 'H5' }, { name: 'H1' }, { name: 'L2' }, { name: 'L3' }],
	[{ name: 'H1' }, { name: 'L3' }, { name: 'H2' }, { name: 'L2' }, { name: 'CORE' }, { name: 'H4' }, { name: 'L1' }],
	[{ name: 'H3' }, { name: 'L2' }, { name: 'H4' }, { name: 'MECH' }, { name: 'L1' }, { name: 'L3' }, { name: 'H5' }],
	[{ name: 'L4' }, { name: 'H1' }, { name: 'CORE' }, { name: 'L4' }, { name: 'H2' }, { name: 'H3' }, { name: 'L2' }],
	[{ name: 'L3' }, { name: 'H4' }, { name: 'L2' }, { name: 'H5' }, { name: 'S' }, { name: 'L1' }, { name: 'H1' }],
];

export const BOARD_DIMENSIONS = { x: INITIAL_BOARD.length, y: INITIAL_BOARD[0].length - 2 };

export const BOARD_SIZES = {
	width: SYMBOL_WIDTH * BOARD_DIMENSIONS.x,
	height: SYMBOL_HEIGHT * BOARD_DIMENSIONS.y,
};
/** The gantry housing (ui/frame.png, design/cels/build_mecha_game.py): a transparent 320 x 210 art-pixel opening. */
export const BOARD_ART_DOT = SYMBOL_WIDTH / 64;
export const BOARD_FRAME_ART = { width: 358, height: 250, insetX: 19, insetY: 20 };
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
// The drawn set (sprites/mechaSquad/symbols): every picture on a whole 64 x 42 cell, objects over a 62 x 40 card.
const CELL_RATIOS = { width: 64 / 42, height: 1 };
/** the card's share of the cell (width, height) */
export const CARD_FILL = { width: 62 / 64, height: 40 / 42 };
/** which card each object stands on (W is a whole plate of its own) */
export const SYMBOL_CARD: Record<string, string> = {
	H1: 'msCardHigh', H2: 'msCardHigh', H3: 'msCardHigh', H4: 'msCardHigh', H5: 'msCardHigh',
	L1: 'msCardLow', L2: 'msCardLow', L3: 'msCardLow', L4: 'msCardLow',
	S: 'msCardScatter',
	CORE: 'msCardCore',
	R1: 'msCardCore', F1: 'msCardCore', T1: 'msCardCore',
};

const spriteSymbol = (assetKey: string) => {
	const sprite = { type: 'sprite' as const, assetKey, sizeRatios: CELL_RATIOS };
	return { static: sprite, spin: sprite, land: sprite, postWinStatic: sprite, win: sprite };
};

export const SYMBOL_INFO_MAP = {
	H1: spriteSymbol('msH1'),
	H2: spriteSymbol('msH2'),
	H3: spriteSymbol('msH3'),
	H4: spriteSymbol('msH4'),
	H5: spriteSymbol('msH5'),
	L1: spriteSymbol('msL1'),
	L2: spriteSymbol('msL2'),
	L3: spriteSymbol('msL3'),
	L4: spriteSymbol('msL4'),
	W: spriteSymbol('msW'),
	S: spriteSymbol('msS'),
	CORE: spriteSymbol('msCORE'),
	R1: spriteSymbol('msR1'),
	F1: spriteSymbol('msF1'),
	T1: spriteSymbol('msT1'),
} as const;

/** each pilot's robot: R the rhino, F the falcon, T the tortoise (mechSheets.ts bodies R1 R2 ... and TI for all three) */
export const ROBOT: Record<HeroId, 'R' | 'F' | 'T'> = { striker: 'R', scout: 'F', mechanic: 'T' };
type Drawn = Pick<RawSymbol, 'name'>;
/** the art a board symbol is drawn with: MECH is the picked pilot's robot */
export const artNameOf = (rawSymbol: Drawn): string => (rawSymbol.name === 'MECH' ? `${ROBOT[heroPick.hero]}1` : rawSymbol.name);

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
