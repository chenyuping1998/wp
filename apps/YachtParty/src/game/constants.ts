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

// ── reel motion: Sumo Monkey's (Stone 2026-12-14 「轉輪動態像相撲猴那樣」) ─────────────
// Sumo's main reels (apps/SumoMonkey constants SPIN_OPTIONS_DEFAULT / SPIN_OPTIONS_FAST, 140 px cells), ported in
// cells (SUMO scales its px/ms to our 160 px cells):
//   - the reels start one after another, 100 ms apart (the engine's pre-spin: reelSpinDelay x reel index), each
//     winding up first (the engine's backIn) at 20 cells/s, then running at 30 cells/s (the reference's 20);
//   - each eases into its stop at 20 cells/s over its last REEL_SETTLE_CELLS (= the base padding, 6) cells and
//     thuds 0.12 of a cell past it, back in 76 ms (the reference: 0.2 of a cell in 0.24 s);
//   - stops 6 cells = 0.2 s apart (the engine adds the padding per reel; the reference: 0.35 s).
//   Turbo: 35.7 cells/s, into the stop at 28.6, a 0.05-cell thud back in 47 ms; the reels land as one block (the
//   engine's turbo, as Sumo's base game).
// Kept ours: the tease lengths (the reference's, SPEC §2: a teased reel 2.3 s after the one before it, turbo 1.6 s,
// house rule A7), and the respin board's / BONUS board's own little reels (RespinCells, BonusBoard, refTiming
// reel.stopGap), slower on purpose as Sumo's own hold-and-spin.
// The engine (utils-slots createReelForSpinning) stops reel i after (reel length + accumulated padding) cells;
// the last REEL_SETTLE_CELLS + bounce run at reelSpinSpeedBeforeBounce, the rest at reelSpinSpeed.
const SUMO = (pxPerMs: number) => (pxPerMs / 140) * SYMBOL_SIZE;
const REEL_LENGTH = BOARD_DIMENSIONS.y + 2;
const perReel = (cells: number) => cells / REEL_LENGTH;
const REEL_SPIN = { normal: SUMO(4.2), turbo: SUMO(5) };
const REEL_SETTLE = { normal: SUMO(2.8), turbo: SUMO(4) };
const REEL_BOUNCE = { normal: 0.12, turbo: 0.05 };
const REEL_BOUNCE_BACK = { normal: SUMO(0.22), turbo: SUMO(0.15) };
/** the cells a reel adds to the one before it: Sumo's padding (multiplier 1 on its 6-cell reel) */
const REEL_SETTLE_CELLS = 6;
/** at full run speed: cells for `seconds` */
const cellsFor = (seconds: number, speed: number) => Math.round((seconds * 1000 * speed) / SYMBOL_SIZE);
export const SPIN_CELLS = {
	normal: REEL_SETTLE_CELLS,
	tease: cellsFor(TIMING.reel.teaseExtra.normal + TIMING.reel.stopGap, REEL_SPIN.normal),
	teaseTurbo: cellsFor(TIMING.reel.teaseExtra.turbo, REEL_SPIN.turbo),
};
/** reel 0's run after the result is in (s): placed (1 + its padding + reel length) cells up, it runs down to the
 *  base padding's mark at full speed (1 + reel length cells) and eases the last REEL_SETTLE_CELLS and the thud in
 *  (bookEventHandlerMap spinReels holds the stop on it) */
export const REEL0_TRAVEL_S =
	((1 + REEL_LENGTH) * SYMBOL_SIZE) / REEL_SPIN.normal / 1000 +
	((REEL_SETTLE_CELLS + REEL_BOUNCE.normal) * SYMBOL_SIZE) / REEL_SETTLE.normal / 1000;

const SPIN_OPTIONS_SHARED = {
	reelPaddingMultiplierNormal: perReel(SPIN_CELLS.normal),
	reelSpinDelay: 100,
	landOnImpact: true,
};

export const SPIN_OPTIONS_DEFAULT = {
	...SPIN_OPTIONS_SHARED,
	reelPreSpinSpeed: SUMO(2.8),
	reelSpinSpeed: REEL_SPIN.normal,
	reelSpinSpeedBeforeBounce: REEL_SETTLE.normal,
	reelBounceSizeMulti: REEL_BOUNCE.normal,
	reelBounceBackSpeed: REEL_BOUNCE_BACK.normal,
	reelPaddingMultiplierAnticipated: perReel(SPIN_CELLS.tease),
};

export const SPIN_OPTIONS_TURBO = {
	...SPIN_OPTIONS_SHARED,
	reelPreSpinSpeed: SUMO(5),
	reelSpinSpeed: REEL_SPIN.turbo,
	reelSpinSpeedBeforeBounce: REEL_SETTLE.turbo,
	reelBounceSizeMulti: REEL_BOUNCE.turbo,
	reelBounceBackSpeed: REEL_BOUNCE_BACK.turbo,
	reelPaddingMultiplierAnticipated: perReel(SPIN_CELLS.teaseTurbo),
};

// ── symbol art keys (src/game/assets.ts; symbols batch A, design/install_symbols_a.py) ──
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
/** 12-23: the cards lost their rope rings and were enlarged about their centre by this (design/strip_rope_rings.py
 *  CARD / INNER, the same two numbers); anything measured on the ringed drawings (SymbolIdle's sparkle paths) is
 *  multiplied by it */
export const CARD_ART_ZOOM = 477 / 436;
/** the rope ring a WINNING card gets back (ypCardRing: the ring every card wore until 12-23, taken off the
 *  drawings), as a share of the symbol's size: 1.06 reaches the cell's pitch and the ring's opening (436 of 512)
 *  lies on the enlarged card's ink line. At rest no card has a ring (house rule C7: the lit frame only on a win). */
export const WIN_FRAME_SCALE = 1.06;
/** the cards that wore the ring (the premiums, the royals, the guest: symbol NAMES, the guest is the bare `F`);
 *  scatters, the WILD, seats and the booth never did and get none */
export const RINGED_CARD = /^([HL]\d|F)$/;

/** a guest's look, 1..4, from her multiplier (EVENTS.md: FREE GAME 2-10 / 15-25 / 50-200 / 500-5000,
 *  BONUS 1-2 / 3-5 / 8-10 / 20-50; config.fgTiers / config.bonus.tiers) */
export const guestTier = (multiplier: number | undefined, bonus = false) => {
	const tiers = bonus ? config.bonus.tiers : config.fgTiers;
	const i = tiers.findIndex((t) => t.includes(multiplier ?? 0));
	return i < 0 ? 1 : i + 1;
};
/** FREE GAME guest values as the maths draws them on the strips (math-sdk game_config.py FG_MULTS, natural
 *  FREE GAME; weights, not probabilities). Used only to dress the guests rolling past on a spinning FREE GAME
 *  reel with a real value, the way the reference's spinning reels show their prize symbols' tags (clip 03): with no
 *  value they all showed the plain base-game guest, so the top tier never rolled past (2026-12-06). */
const FG_STRIP_MULTS: [number, number][] = [
	[2, 700], [5, 130], [10, 7], [15, 4.5], [20, 3], [25, 2.5], [50, 2.5], [100, 1], [200, 0.4], [500, 6.3], [5000, 0.04],
];
const FG_STRIP_TOTAL = FG_STRIP_MULTS.reduce((s, [, w]) => s + w, 0);
export const drawStripGuestMult = () => {
	let u = Math.random() * FG_STRIP_TOTAL;
	for (const [m, w] of FG_STRIP_MULTS) if ((u -= w) < 0) return m;
	return 2;
};
/** how far a cell stands out of its cell (Stone 2026-12-06, qa/2026-12-06-anticipation): scatters 1.2x at rest
 *  (the reference's CHANCE overflows its cell), FREE GAME guests 1.06x at tier 3 and 1.18x at tier 4 */
export const SCATTER_REST_SCALE = 1.2;
export const SCATTER_GROW_MS = 250;
const TIER_PRESENCE = [1, 1, 1, 1.06, 1.18];
export const presenceScale = (s: { name: string; multiplier?: number }, moving: boolean) => {
	if (s.name === 'S1' || s.name === 'S2') return moving ? 1 : SCATTER_REST_SCALE;
	if (s.name === 'F' && s.multiplier) return TIER_PRESENCE[guestTier(s.multiplier)] ?? 1;
	return 1;
};
/** the guest's tile: her tier's, or the plain base-game guest (no value) */
export const guestKey = (multiplier: number | undefined, bonus = false) => (multiplier ? `ypF${guestTier(multiplier, bonus)}` : 'ypF0');
/** her value plaque (coral, teal, gold, big gold by tier) and the reply card she sends the host when collected:
 *  heart, card, coupe, ring (SPEC: the reply flies, she stays) - symbols batch A, design/install_symbols_a.py */
export const plaqueKey = (multiplier: number | undefined, bonus = false) => `ypPlaque${guestTier(multiplier, bonus)}`;
export const replyKey = (multiplier: number | undefined, bonus = false) => ['ypFlyHeart', 'ypFlyCard', 'ypFlyCoupe', 'ypFlyRing'][guestTier(multiplier, bonus) - 1];
/** plaque width over the tile, and how far its bottom hangs below the tile's (build_symbols.py board mock: 46 / 70, +4 / 70) */
export const PLAQUE = { width: 46 / 70, drop: 4 / 70 };

// ── BONUS board, in its own design units: three seat rows and the booth row under them ──
export const BONUS = {
	cell: 112,
	/** between columns: the seats sit side by side inside the painted board's rope (ypUiBonusBack at BONUS_PLATE) */
	gap: 6,
	/** between seat rows: rows of chairs, room for each guest's plaque under her tile */
	rowGap: 34,
	cols: config.bonus.reels,
	seats: config.bonus.seats,
	width: 640,
	height: 720,
	/** centre of the RESPINS / TOTAL counters along the top (ypUiHeader inside the rope) */
	countersY: 58,
	/** top edge of the seat rows */
	gridY: 138,
	/** extra gap above the booth row: the booths stand on the painted board's coral floor (centre 650) */
	boothGap: 18,
};
/** the painted BONUS board's corner scale (ypUiBonusBack nine-slice): rope about as thick as the base housing's,
 *  its coral floor band 630-699 under the booths, navy from 25 px in */
export const BONUS_PLATE = 0.8;
/** centre of BONUS column c, design units from the board's left edge */
export const bonusColX = (c: number) => (BONUS.width - (BONUS.cols * BONUS.cell + (BONUS.cols - 1) * BONUS.gap)) / 2 + BONUS.cell / 2 + c * (BONUS.cell + BONUS.gap);
/** centre of BONUS row r (0..2 seats, 3 the booth row: the reveal's numbering) */
export const bonusRowY = (r: number) =>
	BONUS.gridY + BONUS.cell / 2 + r * (BONUS.cell + BONUS.rowGap) + (r >= BONUS.seats ? BONUS.boothGap : 0);
/** a spinning BONUS seat: a little reel of these tiles running down through its card, blurred along the run
 *  (BonusBoard.svelte; BonusSpinWarm.svelte draws the same once under the transition's wall, 12-15) */
export const SEAT_STRIP_KEYS = ['ypSEAT', 'ypF1', 'ypSEAT', 'ypF2', 'ypSEAT', 'ypF3', 'ypSEAT', 'ypF4'];
export const SEAT_SPIN_BLUR = { strengthX: 0, strengthY: 14, quality: 3, kernelSize: 9 };

/** Greybox inks (house rule D5: the interim build shows no colour; the S2 Riviera palette arrives with the art). */
/** what a win or a tease dims the losing cards and the wells by (Stone 12-23, qa/audit-1223/decide/5_dim.jpg: a
 *  neutral grey 0x707070 turned the sand paper khaki; this leans navy, the letter cards' own colour) */
export const DIM_TINT = 0x3d4c85;
export const GREY = {
	// the Riviera palette (SPEC §3 S2, 12-06; the greybox names kept so every use keeps its role): ink = deep navy,
	// dark = a lighter navy, mid = sea teal, light = sand, paper = poster white, glow = sun yellow
	ink: 0x1d2f4f,
	dark: 0x2b4268,
	mid: 0x1f8a8c,
	light: 0xf2dcb0,
	paper: 0xfbf8f0,
	glow: 0xf4c04a,
};
