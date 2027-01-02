import { clearImpacts } from './impact.svelte';
import { stateGame } from './stateGame.svelte';
import type { RawSymbol, SymbolName } from './types';

/**
 * What the Scarlet Draw features leave on the board (2027-01-01 math, proposals/ScarletDraw西部女槍手/SCARLET_SPEC.md
 * §4-§6), drawn by ShowdownLayer.svelte over the reels. Rows are PADDED rows as the books give them (visible 1..5).
 *
 *   locked    reels held for the High Noon Respin (moonRespin.lockedReels)
 *   nails     Hired Gun: the bounty posters being nailed up, `at` = when each starts to drop (ms)
 *   arrival   Hired Gun: the cell the heroine lands on as a Wild
 *   collect   a bountyCollect playing: the shots, the posters in flight and the tally
 *   held      Second Shot: the cells that stay while every other cell spins again
 *   spinning  the reels are turning, so the layer draws the held cells itself over them
 *   cylinder  free spins: the six-shooter beside the board (Cylinder.svelte)
 */
/**
 * Pacing shared by the handlers and ShowdownLayer (ms; turbo runs them at 0.55). With music these are the lengths aimed
 * at: bookEventHandlerMap rounds them onto the beat (game/beatPlan.ts).
 */
export const CAST_RELEASE_MS = 460;
export const NAIL_STAGGER_MS = 170;
export const NAIL_DROP_MS = 260;
export const ARRIVE_MS = 320;
export const SHOT_STAGGER_MS = 150;
/** a long row of posters is shot faster, so the whole volley stays under this */
export const VOLLEY_MAX_MS = 900;
export const TEAR_MS = 110;
export const POSTER_FLY_MS = 400;
export const TALLY_STEP_MS = 430;
export const TALLY_HOLD_MS = 560;
export const TALLY_FADE_MS = 220;
/** the number's flight from the plate down to the WIN */
export const TALLY_PAY_MS = 420;
/** the strap harness falls over a held reel */
export const LANE_DROP_MS = 430;

export type CastPoint = { x: number; y: number };
export type CastOrigin = CastPoint & { at: number };
export type BloomCast = { hostess: 'scarlett' | 'delilah'; at: number; speed: number; releaseAt: number | null };
export type Cell = { reel: number; row: number };
export const cellKey = (c: Cell) => `${c.reel},${c.row}`;

export type PosterShot = { cell: Cell; value: number; hitAt: number; landAt: number; to: Cell };
/** one multiplication on the tally plate: `total` shows from `at` on */
export type TallyStep = { kind: 'guns' | 'draw' | 'cylinder'; label: string; factor: number; total: number; at: number; final: boolean };
export type BountyCollect = {
	from?: CastPoint;
	collectors: Cell[];
	posters: PosterShot[];
	steps: TallyStep[];
	startAt: number;
	/** the last stamp */
	sealAt: number;
	endAt: number;
	/** when the pay that flew off the plate reaches the WIN at the foot of the screen */
	paidAt: number;
	k: number;
};

// Sample the live Spine attachment at release, in the main layout's coordinates.
let readPropTip: (() => CastPoint) | undefined;
export const getCastOrigin = () => readPropTip?.();
export const trackCastOrigin = (read: () => CastPoint) => {
	readPropTip = read;
	return () => { if (readPropTip === read) readPropTip = undefined; };
};

export type Spot = { posters: { cell: Cell; value: number; at: number }[]; collectors: Cell[]; at: number };

export const bloomBoard = $state({
	cast: null as BloomCast | null,
	locked: [] as number[],
	lockedAt: 0,
	lockFadeAt: 0,
	nails: [] as { cell: Cell; value: number; at: number; k: number }[],
	arrival: null as { cell: Cell; at: number; k: number } | null,
	collect: null as BountyCollect | null,
	/** the reels stand and a collect follows: its posters stir one after the other, the rest of the board steps back */
	spot: null as Spot | null,
	held: [] as { cell: Cell; name: SymbolName }[],
	heldAt: 0,
	spinning: false,
	/** she has walked off her spot to play the free-spins entry / exit (DuelEntry.svelte) */
	offStage: false,
	cylinder: {
		bullets: 0, multiplier: 1, loadedAt: 0,
		/** when the new figure is stamped on it; it spins for `windMs` before that */
		levelAt: 0, windMs: 330,
		/** the rounds on their way to it: when each is pushed home */
		rounds: [] as number[], flightMs: 300,
		/** its multiplier leaves it and lands on the tally plate then */
		throwAt: 0, throwMs: 300,
	},
});

// A held cell's symbol is drawn by the layer whenever the reel under it is not showing that same symbol at rest.
// The reel mask (ReelMotion) and the overlay use this same predicate, including during pre-spin.
export const needsHeldOverlay = ({ cell, name }: { cell: Cell; name: SymbolName }) => {
	const state = stateGame.board[cell.reel]?.reelState;
	return bloomBoard.spinning || state?.motion !== 'stopped' || state?.symbols[cell.row]?.rawSymbol.name !== name;
};

export const setCylinder = (bullets: number, multiplier: number) => {
	bloomBoard.cylinder = { bullets, multiplier, loadedAt: 0, levelAt: 0, windMs: 330, rounds: [], flightMs: 300, throwAt: 0, throwMs: 300 };
};

/** every cell of the board back to clean (a new round, or the free spins begin or end) */
export const clearBloomBoard = () => {
	clearImpacts();
	bloomBoard.cast = null;
	bloomBoard.locked = [];
	bloomBoard.lockFadeAt = 0;
	bloomBoard.nails = [];
	bloomBoard.arrival = null;
	bloomBoard.collect = null;
	bloomBoard.spot = null;
	bloomBoard.held = [];
	bloomBoard.spinning = false;
	stateGame.heldCells = [];
};

/** write one cell of the standing board (the maths already counts it) */
export const setCell = (cell: Cell, symbol: RawSymbol) => {
	const reel = stateGame.board[cell.reel];
	if (!reel) return;
	const raw = reel.reelState.symbols.map((s) => s.rawSymbol) as RawSymbol[];
	if (!raw[cell.row]) return;
	raw[cell.row] = symbol;
	reel.setSymbolsWithRawSymbols(raw);
};

/** a poster that has been collected stays on its cell as a bare, dimmed scrap with no prize on it */
export const spendPoster = (cell: Cell) => {
	const raw = stateGame.board[cell.reel]?.reelState.symbols[cell.row]?.rawSymbol as RawSymbol | undefined;
	if (raw?.name === 'B' && !raw.spent) setCell(cell, { ...raw, spent: true });
};
