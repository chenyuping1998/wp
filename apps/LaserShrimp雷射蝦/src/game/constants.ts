import type { RawSymbol, SymbolState } from './types';

// 6 reels × 4 rows. Cells are 132 wide × 116 tall → a 792 × 464 window, which
// keeps the salvage bezel's wide opening close to its painted proportions.
// SYMBOL_SIZE is the reel pitch (cell height); symbols are drawn square at it.
export const SYMBOL_SIZE = 116;
export const CELL_W = 132;

export const REEL_PADDING = 0.5;

// Visible rows padded with one symbol above and below. Only seen before the
// first spin; arranged so no line pays on load.
const r = (name: RawSymbol['name']): RawSymbol => (name === 'S' ? { name, scatter: true } : { name });
export const INITIAL_BOARD: RawSymbol[][] = [
	['L1', 'H3', 'L2', 'H2', 'L1', 'H1'],
	['H2', 'L1', 'H3', 'H1', 'E', 'L2'],
	['H3', 'H2', 'H1', 'L1', 'H3', 'L1'],
	['L2', 'L1', 'H2', 'S', 'H1', 'H3'],
	['H1', 'H1', 'L2', 'H3', 'L2', 'H2'],
	['L1', 'H2', 'H3', 'S', 'L1', 'L2'],
].map((reel) => reel.map((name) => r(name as RawSymbol['name'])));

export const BOARD_DIMENSIONS = { x: INITIAL_BOARD.length, y: INITIAL_BOARD[0].length - 2 };

export const BOARD_SIZES = {
	width: CELL_W * BOARD_DIMENSIONS.x,
	height: SYMBOL_SIZE * BOARD_DIMENSIONS.y,
};

// The painted frame extends past the reel window on all sides.
const bezelPad = { x: 14, y: 10 };
const bezelMargin = { x: 93, y: 107 };
const bezelScale = (BOARD_SIZES.height + 2 * bezelPad.y) / (928 - 2 * bezelMargin.y);
export const BOARD_BEZEL = {
	pad: bezelPad,
	margin: bezelMargin,
	scale: bezelScale,
	overhang: {
		x: bezelPad.x + bezelMargin.x * bezelScale,
		y: bezelPad.y + bezelMargin.y * bezelScale,
	},
};

export const INITIAL_SYMBOL_STATE: SymbolState = 'static';

const SPIN_OPTIONS_SHARED = {
	reelBounceBackSpeed: 0.15,
	reelSpinSpeedBeforeBounce: 4,
	reelPaddingMultiplierNormal: 1.2,
	reelPaddingMultiplierAnticipated: 10,
	reelSpinDelay: 120,
};

export const SPIN_OPTIONS_DEFAULT = {
	...SPIN_OPTIONS_SHARED,
	reelPreSpinSpeed: 2,
	reelSpinSpeed: 3,
	reelBounceSizeMulti: 0.26,
};

export const SPIN_OPTIONS_FAST = {
	...SPIN_OPTIONS_SHARED,
	reelPreSpinSpeed: 5,
	reelSpinSpeed: 5,
	reelBounceSizeMulti: 0.05,
};

// Free spins keep each stop readable under turbo: locked Wilds and lasers are
// the feature, and they need the board to settle reel by reel.
export const SPIN_OPTIONS_TURBO_FREEGAME = {
	...SPIN_OPTIONS_SHARED,
	reelPreSpinSpeed: 3.2,
	reelSpinSpeed: 4.6,
	reelSpinSpeedBeforeBounce: 5.5,
	reelBounceBackSpeed: 0.2,
	reelSpinDelay: 80,
	reelBounceSizeMulti: 0.16,
};

const TURBO2_SPEED = 1.55;
export const turbo2Options = <T extends Record<string, number>>(options: T): T => ({
	...options,
	reelPreSpinSpeed: options.reelPreSpinSpeed * TURBO2_SPEED,
	reelSpinSpeed: options.reelSpinSpeed * TURBO2_SPEED,
	reelSpinSpeedBeforeBounce: options.reelSpinSpeedBeforeBounce * 1.35,
	reelBounceBackSpeed: options.reelBounceBackSpeed * 1.35,
	reelSpinDelay: options.reelSpinDelay * .61,
});

// Beat between the last event and the spin button coming back.
export const ROUND_END_HOLD_MS = 420;
export const ROUND_END_HOLD_MS_FAST = 180;
export const ROUND_END_HOLD_MS_TURBO2 = 85;

export const zIndexes = {
	background: { backdrop: -3, normal: -2, feature: -1 },
};

// Art files under static/assets/game-art, by engine symbol name.
export const SYMBOL_ART = {
	H1: 'crystal',
	H2: 'coil',
	H3: 'shell',
	L1: 'capsule',
	L2: 'coral',
	E: 'energy',
	S: 'beacon',
	W: 'wild',
} as const;

// Fraction of the cell each symbol's art fills. Specials sit slightly proud.
export const SYMBOL_SCALE: Record<keyof typeof SYMBOL_ART, number> = {
	H1: 0.96,
	H2: 0.94,
	H3: 0.94,
	L1: 0.86,
	L2: 0.86,
	E: 1.0,
	S: 1.02,
	W: 1.02,
};

export const SCATTER_LAND_SOUND_MAP = {
	1: 'sfx_scatter_stop_1',
	2: 'sfx_scatter_stop_2',
	3: 'sfx_scatter_stop_3',
	4: 'sfx_scatter_stop_4',
	5: 'sfx_scatter_stop_5',
} as const;
