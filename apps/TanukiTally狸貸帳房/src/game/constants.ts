import type { RawSymbol, SymbolName, SymbolState, BonusCellName } from './types';
import { spraySpinOptions } from 'utils-slots';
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

// Use Loot Knight's reel motion on Tanuki's cell size. Anticipated reels still
// travel extra padding: a regular stop gap plus Tanuki's two-dynamite hold.
const spinOptions = (turbo: boolean) => {
	const options = spraySpinOptions(SYMBOL_SIZE, turbo ? 1 : 0);
	const msPerCell = SYMBOL_SIZE / options.reelSpinSpeed;
	const reelLength = BOARD_DIMENSIONS.y + 2;
	const gap = options.reelStopSchedule.gapMs;
	const teaseMs = 1000 * (turbo ? TIMING.reel.teaseExtra.turbo : TIMING.reel.teaseExtra.normal);
	return {
		...options,
		reelPaddingMultiplierNormal: Math.round(gap / msPerCell) / reelLength,
		reelPaddingMultiplierAnticipated: Math.round((gap + teaseMs) / msPerCell) / reelLength,
		landOnImpact: true,
	};
};

export const SPIN_OPTIONS_DEFAULT = spinOptions(false);
export const SPIN_OPTIONS_TURBO = spinOptions(true);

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
	/** the walking Teller's feet line: the walkway along the vaults' top edge (Tanuki Tally) */
	walkY: 628,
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
