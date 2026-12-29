import type { RawSymbol, SymbolState } from './types';
import { REEL } from './showTiming';
import { showTier } from './showClock';

/**
 * The board is a hard 5 x 4 window with no padding rows, and a row of five seats of the same size stands on top of it.
 * Everything inside BoardContainer derives from this one number.
 */
export const SYMBOL_SIZE = 115;
/** height of the row of seats above the reels */
export const SEAT_ROW = SYMBOL_SIZE;
/** a raised paddle: its face as a share of the seat and how high its middle stands (its bidder looks over the top edge), and
 *  the same two while the numbers are multiplied, when they fill their seats */
export const SEAT_PADDLE = { face: 0.54, y: 0.39, readFace: 0.7, readY: 0.487 };

// X of a reel's centre line is SYMBOL_SIZE * (reel + REEL_PADDING); rows are centred at (row + 0.5) * SYMBOL_SIZE.
export const REEL_PADDING = 0.5;

/** what stands on the table before the first spin: no paddle, no scatter, no line win */
export const INITIAL_BOARD: RawSymbol[][] = [
	[{ name: 'H2' }, { name: 'L1' }, { name: 'H5' }, { name: 'L3' }],
	[{ name: 'L4' }, { name: 'H1' }, { name: 'L2' }, { name: 'H4' }],
	[{ name: 'H3' }, { name: 'L3' }, { name: 'H1' }, { name: 'L1' }],
	[{ name: 'L2' }, { name: 'H5' }, { name: 'L4' }, { name: 'H2' }],
	[{ name: 'H4' }, { name: 'L1' }, { name: 'H3' }, { name: 'L2' }],
];

export const BOARD_DIMENSIONS = { x: INITIAL_BOARD.length, y: INITIAL_BOARD[0].length };

/** the reels alone */
export const BOARD_SIZES = {
	width: SYMBOL_SIZE * BOARD_DIMENSIONS.x,
	height: SYMBOL_SIZE * BOARD_DIMENSIONS.y,
};
/** the reels and the seats: what the frame goes round. Inside BoardContainer it spans y -SEAT_ROW .. BOARD_SIZES.height */
export const HOUSING = { width: BOARD_SIZES.width, height: BOARD_SIZES.height + SEAT_ROW };

export const BACKGROUND_RATIO = 1920 / 1080;
export const PORTRAIT_BACKGROUND_RATIO = 1080 / 1920;
const PORTRAIT_RATIO = 800 / 1422;
const LANDSCAPE_RATIO = 1600 / 900;
const DESKTOP_RATIO = 1422 / 800;

const DESKTOP_HEIGHT = 800;
const LANDSCAPE_HEIGHT = 900;
const PORTRAIT_HEIGHT = 1422;
export const DESKTOP_MAIN_SIZES = { width: DESKTOP_HEIGHT * DESKTOP_RATIO, height: DESKTOP_HEIGHT };
export const LANDSCAPE_MAIN_SIZES = { width: LANDSCAPE_HEIGHT * LANDSCAPE_RATIO, height: LANDSCAPE_HEIGHT };
export const PORTRAIT_MAIN_SIZES = { width: PORTRAIT_HEIGHT * PORTRAIT_RATIO, height: PORTRAIT_HEIGHT };

export const HIGH_SYMBOLS = ['H1', 'H2', 'H3', 'H4', 'H5'];

export const INITIAL_SYMBOL_STATE: SymbolState = 'static';

/** The reels' numbers for the tier in force (game/showTiming.ts). Read by every reel at the start of each move. */
export const spinOptions = () => {
	const tier = showTier();
	const cellsPerSecond = REEL.speed[tier];
	const speed = (SYMBOL_SIZE * cellsPerSecond) / 1000;
	const cells = (secondsOfTravel: number) => Math.max(1, Math.round(secondsOfTravel * cellsPerSecond));
	const interval = cells(REEL.stopInterval[tier]) / BOARD_DIMENSIONS.y;
	const tease = cells(REEL.teaseLead[tier] + REEL.teaseHold[tier]) / BOARD_DIMENSIONS.y;
	return {
		reelPreSpinSpeed: speed,
		reelSpinSpeed: speed,
		reelSpinSpeedBeforeBounce: speed,
		reelBounceBackSpeed: speed,
		/** the reel runs this far past its place and comes back: cells, and seconds for the way back */
		reelBounceSizeMulti: [0.15, 0.12, 0.1][tier],
		reelPaddingMultiplierNormal: interval,
		reelPaddingMultiplierAnticipated: interval + tease,
		reelSpinDelay: REEL.startStagger[tier] * 1000,
		landOnImpact: true,
		// the reels stop one after the other in turbo as well, only closer together
		reelStaggerInTurbo: true,
	};
};
export const BOUNCE_BACK_MS = [170, 130, 100] as const;

export const MOTION_BLUR_VELOCITY = 31;

export const zIndexes = {
	background: {
		backdrop: -3,
		normal: -2,
		feature: -1,
	},
};

/**
 * Size on the board, as a share of the cell. The pictures come cut out, their ink 88-92 % of a 512 canvas, and stand on
 * the cell painting of their tier (game/symbolCards.ts). The letters step back (house rule C7); WILD, PADDLE and the
 * catalogue are what a player looks for and fill their cell.
 */
const HIGH = 0.98;
const LOW = 0.86;
const SPECIAL = 1.02;

const spriteSymbol = (assetKey: string, size: number) => {
	const state = { type: 'sprite' as const, assetKey, sizeRatios: { width: size, height: size } };
	return { static: state, spin: state, land: state, postWinStatic: state, win: state };
};

export const SYMBOL_INFO_MAP = {
	H1: spriteSymbol('swH1', HIGH),
	H2: spriteSymbol('swH2', HIGH),
	H3: spriteSymbol('swH3', HIGH),
	H4: spriteSymbol('swH4', HIGH),
	H5: spriteSymbol('swH5', HIGH),
	L1: spriteSymbol('swL1', LOW),
	L2: spriteSymbol('swL2', LOW),
	L3: spriteSymbol('swL3', LOW),
	L4: spriteSymbol('swL4', LOW),
	W: spriteSymbol('swW', SPECIAL),
	P: spriteSymbol('swP', SPECIAL),
	S: spriteSymbol('swS', SPECIAL),
} as const;

export const symbolInfoOf = (rawSymbol: { name: string }) => SYMBOL_INFO_MAP[rawSymbol.name as keyof typeof SYMBOL_INFO_MAP];

/**
 * What counts as a BIG win, in multiples of the stake: the BIG WIN banner threshold (math winLevel 2). Everything that
 * reacts to "this one is big" reads this number, not its own copy. Book totals are in hundredths of the bet.
 */
export const BIG_WIN_MULTIPLE = 25;
export const BIG_WIN_UNITS = BIG_WIN_MULTIPLE * 100;
