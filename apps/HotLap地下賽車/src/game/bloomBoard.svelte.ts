import { stateGame } from './stateGame.svelte';
import type { RawSymbol } from './types';

/**
 * What the HOT LAP features leave on the board (2026-12-22 math, HOTLAP_數學需求單.md), drawn by
 * BloomBoardLayer.svelte over the reels. Rows are PADDED rows as the books give them (visible rows 1..5).
 *
 * The state keeps the maths' event names (vines = burn trails, potions = nitro bottles).
 *   locked     reels held under red lights for the Red Light Respin (moonRespin.lockedReels)
 *   vines      Roxy's burn trails this spin: cells bottom-up, `at` = when the wheels bite (ms)
 *   spreads    Roxy's free spins: one trail segment per new cell, from -> to, `at` = when it lit
 *   burned     Full Burn: reel -> multiplier; `burnedAt` = when each lit
 *   spills     Overheat: 2x sprayed from a cell that reached 10x onto a neighbour
 *   sticky     Roxy's free spins: every sticky Wild ("reel,row")
 *   potions    Jade: the bottle multiplier on each cell ("reel,row" -> value) once landed; `falls` those in the air
 *   spinning   free spins: the reels are turning, so the layer draws the sticky Wilds itself over them
 */
/** pacing shared by the handlers and BloomBoardLayer (ms; turbo runs them at 0.55) */
export { CAST_RELEASE_MS } from './driverMotion';
export const SEED_FLIGHT_MS = 390;
export const VINE_CELL_MS = 170;
export const VINE_STAGGER_MS = 260;
export const SPREAD_MS = 420;
export const FULL_BURN_MS = 820;
export const SPILL_MS = 340;

export type CastPoint = { x: number; y: number };
export type CastOrigin = CastPoint & { at: number };
export type BloomCast = { hostess: "roxy" | "jade"; at: number; speed: number; volleyMs: number; releaseAt: number | null };
export type Cell = { reel: number; row: number };
export const cellKey = (c: Cell) => `${c.reel},${c.row}`;
export const parseKey = (k: string): Cell => {
	const [reel, row] = k.split(',').map(Number);
	return { reel, row };
};

// Sample the live Spine attachment at release, in the main layout's coordinates.
let readPropTip: (() => CastPoint) | undefined;
export const getCastOrigin = () => readPropTip?.();
export const trackCastOrigin = (read: () => CastPoint) => {
	readPropTip = read;
	return () => { if (readPropTip === read) readPropTip = undefined; };
};

export const bloomBoard = $state({
	skillScale: 1,
	impactTime: 0,
	impacts: {} as Record<string, { at: number; nitro: boolean; heavy: boolean }>,
	cast: null as BloomCast | null,
	locked: [] as number[],
	lockedAt: 0,
	lockFadeAt: 0,
	vines: [] as { reel: number; cells: Cell[]; at: number; from?: CastOrigin }[],
	vineFadeAt: 0,
	spreads: [] as { from: Cell; to: Cell; at: number }[],
	sticky: [] as string[],
	stickyAt: {} as Record<string, number>,
	potions: {} as Record<string, number>,
	/** potions in the air: drawn falling from `at`, landing POTION_FALL_MS later */
	falls: [] as { key: string; value: number; at: number; from?: CastOrigin }[],
	burned: {} as Record<number, number>,
	burnedAt: {} as Record<number, number>,
	spills: [] as { from: Cell; to: Cell; at: number }[],
	spinning: false,
});

// The fixed Wild replaces the reel's pixels at this position. The reel
// mask and the overlay use this same predicate, including during pre-spin.
export const needsStickyWildOverlay = ({ reel, row }: Cell) => {
	const state = stateGame.board[reel]?.reelState;
	return bloomBoard.spinning || state?.motion !== 'stopped' || state?.symbols[row]?.rawSymbol.name !== 'W';
};

/** every cell of the board back to clean (a new round, or the free spins end) */
export const clearBloomBoard = () => {
	bloomBoard.cast = null;
	bloomBoard.impacts = {};
	bloomBoard.locked = [];
	bloomBoard.lockFadeAt = 0;
	bloomBoard.vines = [];
	bloomBoard.vineFadeAt = 0;
	bloomBoard.spreads = [];
	bloomBoard.sticky = [];
	bloomBoard.stickyAt = {};
	bloomBoard.potions = {};
	bloomBoard.falls = [];
	bloomBoard.burned = {};
	bloomBoard.burnedAt = {};
	bloomBoard.spills = [];
	bloomBoard.spinning = false;
};

/** the cell's symbol becomes a Wild on the reel itself (the burn trail reached it; the maths already counts it) */
export const setCellWild = (cell: Cell) => {
	const reel = stateGame.board[cell.reel];
	if (!reel) return;
	const raw = reel.reelState.symbols.map((s) => s.rawSymbol) as RawSymbol[];
	if (!raw[cell.row] || raw[cell.row].name === 'W') return;
	raw[cell.row] = { name: 'W', wild: true } as RawSymbol;
	reel.setSymbolsWithRawSymbols(raw);
};

/** Full Burn: light the reels that were not burning yet; returns how many are new */
export const lightFullBurn = (reels: { reel: number; value: number }[]) => {
	const now = performance.now();
	let fresh = 0;
	for (const { reel, value } of reels) {
		if (bloomBoard.burned[reel] === value) continue;
		bloomBoard.burned[reel] = value;
		bloomBoard.burnedAt[reel] = now + fresh++ * 160;
	}
	return fresh;
};

/** the bottle art for a multiplier */
export const potionArt = (value: number) => (value >= 5 ? 'bloomPotion5' : value >= 3 ? 'bloomPotion3' : 'bloomPotion2');

// One recoil on the final contact. Two reels arriving together share it.
export function skillRecoil() {
	let last = -Infinity;
	for (const hit of Object.values(bloomBoard.impacts)) if (hit.heavy) last = Math.max(last, hit.at);
	const t = (bloomBoard.impactTime-last)/(130+95*bloomBoard.skillScale);
	return t > 0 && t < 1 ? 1+.013*Math.min(1,t/.19)*(1-((t-.19)/.81)**2)**3 : 1;
}
