import type { RawSymbol, SymbolName, SymbolState, BonusCellName } from './types';
import config from './config';
import { TIMING } from './refTiming';

// ── base board: 5 reels x 3 rows (config), 160px cells ─────────────────────
export const SYMBOL_SIZE = 160;
/** reel 0's centre sits half a cell in from the board's left edge */
export const REEL_PADDING = 0.5;

/** 3 visible rows, padded with one symbol top and bottom (the reel engine's layout). */
export const INITIAL_BOARD: RawSymbol[][] = [
	[{ name: 'L1' }, { name: 'H3' }, { name: 'L2' }, { name: 'H1' }, { name: 'L3' }],
	[{ name: 'H1' }, { name: 'H2' }, { name: 'H4' }, { name: 'L1' }, { name: 'H2' }],
	[{ name: 'H3' }, { name: 'L3' }, { name: 'L1' }, { name: 'H3' }, { name: 'L2' }],
	[{ name: 'L2' }, { name: 'H4' }, { name: 'H2' }, { name: 'L2' }, { name: 'H1' }],
	[{ name: 'L3' }, { name: 'L1' }, { name: 'H1' }, { name: 'H4' }, { name: 'L3' }],
];

export const BOARD_DIMENSIONS = { x: config.numReels, y: config.numRows[0] };
if (INITIAL_BOARD.length !== BOARD_DIMENSIONS.x || INITIAL_BOARD[0].length !== BOARD_DIMENSIONS.y + 2) {
	throw new Error('INITIAL_BOARD does not match the maths board');
}

export const BOARD_SIZES = {
	width: SYMBOL_SIZE * BOARD_DIMENSIONS.x,
	height: SYMBOL_SIZE * BOARD_DIMENSIONS.y,
};

/** a book row (0..2, no padding) -> the reel engine's symbol index (1..3) */
export const toReelRow = (row: number) => row + 1;

export const INITIAL_SYMBOL_STATE: SymbolState = 'static';

// ── reel motion, derived from the reference timing ─────────────────────────
// The reel engine (utils-slots) stops reel i after it has travelled
// (reel length + accumulated padding) cells; padding accumulates per reel, so
// the gap between two stops is (padding added per reel) x (ms per cell).
//   ms per cell = 160 / 3.2 = 50
//   stop gap 0.3 s           -> 6 cells per reel  (multiplier 6 / 5 = 1.2)
//   tease gap 1.0 + 0.3 s    -> 26 cells          (5.2)
//   turbo tease 0.7 s        -> 14 cells          (2.8; turbo reels before it land as one block)
// Reel 0 travels 5 + 6 = 11 cells = 0.55 s after the result is in, which with
// the pre-spin already running lands close to the reference's 0.6 s.
const REEL_LENGTH = BOARD_DIMENSIONS.y + 2;
const MS_PER_CELL = SYMBOL_SIZE / TIMING.reel.speed;
const cellsFor = (seconds: number) => Math.round((seconds * 1000) / MS_PER_CELL);
const perReel = (cells: number) => cells / REEL_LENGTH;
export const SPIN_CELLS = {
	normal: cellsFor(TIMING.reel.stopGap),
	tease: cellsFor(TIMING.reel.teaseExtra.normal + TIMING.reel.stopGap),
	teaseTurbo: cellsFor(TIMING.reel.teaseExtra.turbo),
};

const SPIN_OPTIONS_SHARED = {
	reelPreSpinSpeed: TIMING.reel.speed,
	reelSpinSpeed: TIMING.reel.speed,
	reelSpinSpeedBeforeBounce: TIMING.reel.speed,
	reelBounceSizeMulti: TIMING.reel.bounceCells,
	reelBounceBackSpeed: (SYMBOL_SIZE * TIMING.reel.bounceCells) / (TIMING.reel.bounceBack * 1000),
	reelPaddingMultiplierNormal: perReel(SPIN_CELLS.normal),
	reelSpinDelay: 0,
	landOnImpact: true,
};

export const SPIN_OPTIONS_DEFAULT = {
	...SPIN_OPTIONS_SHARED,
	reelPaddingMultiplierAnticipated: perReel(SPIN_CELLS.tease),
};

export const SPIN_OPTIONS_TURBO = {
	...SPIN_OPTIONS_SHARED,
	reelPaddingMultiplierAnticipated: perReel(SPIN_CELLS.teaseTurbo),
};

// ── placeholder art keys (src/game/assets.ts; files from design/make_placeholders.py) ──
export const SYMBOL_KEY: Record<SymbolName, string> = {
	H1: 'ttH1',
	H2: 'ttH2',
	H3: 'ttH3',
	H4: 'ttH4',
	L1: 'ttL1',
	L2: 'ttL2',
	L3: 'ttL3',
	C: 'ttC',
	POT: 'ttPOT',
	W: 'ttW',
	S: 'ttS',
};
/** symbols drawn a little smaller than the cell so the wells show between them */
export const SYMBOL_SCALE = 0.94;

export const UPPER_KEY: Partial<Record<BonusCellName, string>> = {
	COINS: 'ttUpCOINS',
	GOLDS: 'ttUpGOLDS',
	BULLION: 'ttUpBULLION',
	POT: 'ttUpPOT',
	KEY: 'ttUpKEY',
	TELLER: 'ttUpTELLER',
	LEP: 'ttUpTELLER',
};
export const LOWER_KEY: Partial<Record<BonusCellName, string>> = {
	BRONZE: 'ttLoBRONZE',
	SILVER: 'ttLoSILVER',
	GOLD: 'ttLoGOLD',
	POT: 'ttLoPOT',
	TELLER: 'ttLoTELLER',
	EMPTY: 'ttLoEMPTY',
	LOCKED: 'ttLoLOCKED',
};

// ── BONUS board, in its own design units (cell 100) ─────────────────────────
export const BONUS = {
	cell: 100,
	gap: 8,
	cols: config.bonus.reels,
	rows: config.bonus.rows,
	width: 640,
	height: 720,
	/** centre of the RESPINS / TOTAL counters along the top */
	countersY: 32,
	/** centre of the upper row */
	upperY: 128,
	/** top edge of the lower grid (4 rows: 204..628) */
	gridY: 204,
	/** centre of the vault row */
	vaultY: 676,
	vaultH: 72,
};
/** centre of BONUS column c, design units from the board's left edge */
export const bonusColX = (c: number) => BONUS.cell / 2 + c * (BONUS.cell + BONUS.gap);
/** centre of lower-grid row r (1..4, the reveal's numbering) */
export const bonusRowY = (r: number) => BONUS.gridY + BONUS.cell / 2 + (r - 1) * (BONUS.cell + BONUS.gap);

/** The three printing inks and uncoated paper used by the approved woodcut art. */
export const GREY = {
	ink: 0x1c1a18,
	dark: 0x623722,
	mid: 0xb3402d,
	light: 0xd9a23a,
	paper: 0xf2e6c8,
	glow: 0xffd36b,
};
