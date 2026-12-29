import type { RawSymbol, SymbolState } from './types';

/** Six reels of four rows, no padding rows. Everything inside BoardContainer derives from this one number. */
export const SYMBOL_SIZE = 115;

/** what stands on the page before the first spin: nothing that pays, no bread, no jam, no scatter */
export const INITIAL_BOARD: RawSymbol[][] = [
	[{ name: 'L3' }, { name: 'H1' }, { name: 'L5' }, { name: 'H4' }],
	[{ name: 'H2' }, { name: 'L1' }, { name: 'H5' }, { name: 'L4' }],
	[{ name: 'L2' }, { name: 'H3' }, { name: 'L3' }, { name: 'H1' }],
	[{ name: 'H4' }, { name: 'L5' }, { name: 'H2' }, { name: 'L1' }],
	[{ name: 'L4' }, { name: 'H5' }, { name: 'L2' }, { name: 'H3' }],
	[{ name: 'H1' }, { name: 'L3' }, { name: 'H4' }, { name: 'L5' }],
];
export const BOARD_DIMENSIONS = { x: INITIAL_BOARD.length, y: INITIAL_BOARD[0].length };
export const BOARD_SIZES = { width: SYMBOL_SIZE * BOARD_DIMENSIONS.x, height: SYMBOL_SIZE * BOARD_DIMENSIONS.y };

export const INITIAL_SYMBOL_STATE: SymbolState = 'static';

export const zIndexes = { background: { backdrop: -3, normal: -2, feature: -1 } };

/** Size on the board, as a share of the cell */
const spriteSymbol = (assetKey: string, size: number) => {
	const state = { type: 'sprite' as const, assetKey, sizeRatios: { width: size, height: size } };
	return { static: state, spin: state, land: state, postWinStatic: state, sinking: state, win: state } satisfies Record<Exclude<SymbolState, 'explosion'>, typeof state>;
};
export const SYMBOL_INFO_MAP = {
	H1: spriteSymbol('lkH1', 1),
	H2: spriteSymbol('lkH2', 1),
	H3: spriteSymbol('lkH3', 1),
	H4: spriteSymbol('lkH4', 1),
	H5: spriteSymbol('lkH5', 1),
	L1: spriteSymbol('lkL1', 1),
	L2: spriteSymbol('lkL2', 1),
	L3: spriteSymbol('lkL3', 1),
	L4: spriteSymbol('lkL4', 1),
	L5: spriteSymbol('lkL5', 1),
	/** the part, the bag of screws, the instructions */
	B: spriteSymbol('lkB', 1),
	J: spriteSymbol('lkJ', 1),
	S: spriteSymbol('lkS', 1),
} as const;
/** a bag that has burst: torn, nothing in it, no number on it. Its lower seam is as wide as the full bag's and lies where that one lies, so the
 *  two pictures are the same size: 0.92 of a cell from flap to flap, as the large symbols beside it */
export const EMPTY_BAG = spriteSymbol('lkJam_burst', 1);
export const symbolInfoOf = (rawSymbol: { name: string; spent?: boolean }) => (rawSymbol.spent ? EMPTY_BAG : SYMBOL_INFO_MAP[rawSymbol.name as keyof typeof SYMBOL_INFO_MAP]);

/**
 * Where the number of a part or a bag stands on its picture: shares of the cell, from its middle. Measured on every drawing of the act, not only
 * on the resting picture. The door is clean from -0.28 to 0.20 across where its act pulls it in the furthest, between its hinges and its knob, and
 * from -0.21 to 0.23 down between two streaks of its grain; the label of the bag, which nothing bends, from -0.23 to 0.23 and from -0.02 to 0.25.
 */
export const VALUE_FIELD: Partial<Record<string, { x?: number; y: number; size: number; width: number }>> = {
	B: { x: -0.02, y: 0.01, size: 0.54, width: 0.44 },
	J: { y: 0.117, size: 0.28, width: 0.38 },
};

/**
 * What counts as a BIG win, in multiples of the bet: the BIG WIN banner's threshold (maths winLevel 2). Everything that
 * reacts to "this one is big" reads this number. Book totals are in hundredths of the bet.
 */
export const BIG_WIN_MULTIPLE = 25;
export const BIG_WIN_UNITS = BIG_WIN_MULTIPLE * 100;
