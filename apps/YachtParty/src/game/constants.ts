import type { RawSymbol, SymbolName, SymbolState } from './types';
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

// ── greybox placeholder art keys (src/game/assets.ts; files from design/make_placeholders.py) ──
export const SYMBOL_KEY: Record<SymbolName, string> = {
	H1: 'ypH1',
	H2: 'ypH2',
	H3: 'ypH3',
	H4: 'ypH4',
	L1: 'ypL1',
	L2: 'ypL2',
	L3: 'ypL3',
	L4: 'ypL4',
	L5: 'ypL5',
	F: 'ypF0',
	S1: 'ypS1',
	S2: 'ypS2',
	W: 'ypW',
};
/** symbols drawn a little smaller than the cell so the wells show between them */
export const SYMBOL_SCALE = 0.94;

/** a guest's look, 1..4, from her multiplier (EVENTS.md: FREE GAME 2-10 / 15-25 / 50-200 / 500-5000,
 *  BONUS 1-2 / 3-5 / 8-10 / 20-50; config.fgTiers / config.bonus.tiers) */
export const guestTier = (multiplier: number | undefined, bonus = false) => {
	const tiers = bonus ? config.bonus.tiers : config.fgTiers;
	const i = tiers.findIndex((t) => t.includes(multiplier ?? 0));
	return i < 0 ? 1 : i + 1;
};
/** the guest's tile: her tier's, or the plain base-game guest (no value) */
export const guestKey = (multiplier: number | undefined, bonus = false) => (multiplier ? `ypF${guestTier(multiplier, bonus)}` : 'ypF0');

// ── BONUS board, in its own design units: three seat rows and the booth row under them ──
export const BONUS = {
	cell: 112,
	gap: 10,
	cols: config.bonus.reels,
	seats: config.bonus.seats,
	width: 640,
	height: 720,
	/** centre of the RESPINS / TOTAL counters along the top */
	countersY: 40,
	/** top edge of the seat rows */
	gridY: 96,
	/** extra gap above the booth row */
	boothGap: 26,
};
/** centre of BONUS column c, design units from the board's left edge */
export const bonusColX = (c: number) => (BONUS.width - (BONUS.cols * BONUS.cell + (BONUS.cols - 1) * BONUS.gap)) / 2 + BONUS.cell / 2 + c * (BONUS.cell + BONUS.gap);
/** centre of BONUS row r (0..2 seats, 3 the booth row: the reveal's numbering) */
export const bonusRowY = (r: number) =>
	BONUS.gridY + BONUS.cell / 2 + r * (BONUS.cell + BONUS.gap) + (r >= BONUS.seats ? BONUS.boothGap : 0);

/** Greybox inks (house rule D5: the interim build shows no colour; the S2 Riviera palette arrives with the art). */
export const GREY = {
	ink: 0x1a1a1a,
	dark: 0x414141,
	mid: 0x606060,
	light: 0xa7a7a7,
	paper: 0xe6e6e6,
	glow: 0xd4d4d4,
};
