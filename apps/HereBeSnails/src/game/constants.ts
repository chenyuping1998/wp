import type { RawSymbol, SymbolState } from './types';

/** Seven reels of five rows, no padding rows. Everything inside BoardContainer derives from this one number. */
export const SYMBOL_SIZE = 115;

/** what stands on the page before the first spin: no group, no WILD */
export const INITIAL_BOARD: RawSymbol[][] = [
	[{ name: 'H2' }, { name: 'L1' }, { name: 'M2' }, { name: 'L2' }, { name: 'M1' }],
	[{ name: 'L2' }, { name: 'M1' }, { name: 'H1' }, { name: 'L1' }, { name: 'M2' }],
	[{ name: 'M2' }, { name: 'L2' }, { name: 'L1' }, { name: 'H2' }, { name: 'L2' }],
	[{ name: 'L1' }, { name: 'H1' }, { name: 'L2' }, { name: 'M1' }, { name: 'L1' }],
	[{ name: 'L2' }, { name: 'M2' }, { name: 'H2' }, { name: 'L1' }, { name: 'H1' }],
	[{ name: 'M1' }, { name: 'L1' }, { name: 'M1' }, { name: 'L2' }, { name: 'M2' }],
	[{ name: 'L2' }, { name: 'H2' }, { name: 'L1' }, { name: 'M2' }, { name: 'L2' }],
];
export const BOARD_DIMENSIONS = { x: INITIAL_BOARD.length, y: INITIAL_BOARD[0].length };
export const BOARD_SIZES = { width: SYMBOL_SIZE * BOARD_DIMENSIONS.x, height: SYMBOL_SIZE * BOARD_DIMENSIONS.y };

export const INITIAL_SYMBOL_STATE: SymbolState = 'static';

export const zIndexes = { background: { backdrop: -3, normal: -2, feature: -1 } };

/**
 * Size on the board, as a share of the cell. The pictures come cut out, each with its own ink size on the canvas (H 92 %,
 * M 86 %, L 78 %), so the tiers already differ; the WILD is a whole panel and fills its cell.
 */
const spriteSymbol = (assetKey: string, size: number) => {
	const state = { type: 'sprite' as const, assetKey, sizeRatios: { width: size, height: size } };
	return { static: state, spin: state, land: state, postWinStatic: state, win: state };
};
export const SYMBOL_INFO_MAP = {
	H1: spriteSymbol('maH1', 1),
	H2: spriteSymbol('maH2', 1),
	M1: spriteSymbol('maM1', 1),
	M2: spriteSymbol('maM2', 1),
	L1: spriteSymbol('maL1', 1),
	L2: spriteSymbol('maL2', 1),
	W: spriteSymbol('maW', 1.02),
} as const;
export const symbolInfoOf = (rawSymbol: { name: string }) => SYMBOL_INFO_MAP[rawSymbol.name as keyof typeof SYMBOL_INFO_MAP];

/**
 * What counts as a BIG win, in multiples of the bet: the BIG WIN banner's threshold (maths winLevel 2). Everything that
 * reacts to "this one is big" reads this number. Book totals are in hundredths of the bet.
 */
export const BIG_WIN_MULTIPLE = 25;
export const BIG_WIN_UNITS = BIG_WIN_MULTIPLE * 100;
