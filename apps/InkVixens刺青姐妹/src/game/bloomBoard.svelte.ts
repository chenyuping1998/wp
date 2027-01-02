import { stateGame } from './stateGame.svelte';
import type { RawSymbol, SymbolName } from './types';

/**
 * What the Ink Vixens features leave on the board (2027-01-02 math, INKVIXENS_SPEC.md), drawn by InkBoardLayer.svelte
 * and TattooPanel.svelte. Rows are PADDED rows as the books give them (visible rows 1..5).
 *
 *   locked   reels held for the Second Pass Respin (moonRespin.lockedReels)
 *   needle   Sable: the cells of her one unbroken line, in the order she draws them; `at` = when the needle sets off
 *   floods   Ruby: ink spreading over one cell each, `to` = the symbol it leaves behind
 *   tattoo   free spins: the back piece. One winning line = one segment, 10 segments a panel, 5 panels
 */
/** pacing shared by the handlers and the layer (ms; turbo runs them at 0.55) */
export const CAST_RELEASE_MS = 460;
export const NEEDLE_CELL_MS = 210;
export const FLOOD_COVER_MS = 240;
export const FLOOD_CLEAR_MS = 420;
export const FLOOD_STAGGER_MS = 45;
export const SEGMENT_MS = 70;
export const PANEL_MS = 900;

export type CastPoint = { x: number; y: number };
export type CastOrigin = CastPoint & { at: number };
export type BloomCast = { hostess: 'sable' | 'ruby'; at: number; speed: number; releaseAt: number | null };
export type Cell = { reel: number; row: number };
export type Painted = { from: SymbolName; to: SymbolName };
export const cellKey = (c: Cell) => `${c.reel},${c.row}`;

// Sample the live Spine attachment at release, in the main layout's coordinates.
let readPropTip: (() => CastPoint) | undefined;
export const getCastOrigin = () => readPropTip?.();
export const trackCastOrigin = (read: () => CastPoint) => {
	readPropTip = read;
	return () => { if (readPropTip === read) readPropTip = undefined; };
};

const blankTattoo = () => ({ inked: 0, level: 0, painted: [] as Painted[], multiplier: 1, panelAt: 0 });

export const bloomBoard = $state({
	cast: null as BloomCast | null,
	locked: [] as number[],
	lockedAt: 0,
	lockFadeAt: 0,
	needle: null as { cells: Cell[]; at: number; cellMs: number; from?: CastOrigin } | null,
	needleFadeAt: 0,
	floods: [] as { cell: Cell; to: SymbolName; at: number; k: number }[],
	tattoo: blankTattoo(),
});

/** every cell of the board back to clean (a new spin) */
export const clearBloomBoard = () => {
	bloomBoard.cast = null;
	bloomBoard.locked = [];
	bloomBoard.lockFadeAt = 0;
	bloomBoard.needle = null;
	bloomBoard.needleFadeAt = 0;
	bloomBoard.floods = [];
};

/** the back piece at a given point of the feature; without an argument, clean skin */
export const setTattoo = (next?: { inked: number; level: number; painted: Painted[]; multiplier?: number }) => {
	bloomBoard.tattoo = next ? { ...next, multiplier: next.multiplier ?? 1, panelAt: 0 } : blankTattoo();
};

/** the cell shows another symbol on the reel itself (the needle or the ink reached it; the maths already counts it) */
export const setCellSymbols = (cells: Cell[], name: SymbolName) => {
	for (const reelIndex of new Set(cells.map((c) => c.reel))) {
		const reel = stateGame.board[reelIndex];
		if (!reel) continue;
		const raw = reel.reelState.symbols.map((s) => s.rawSymbol) as RawSymbol[];
		let changed = false;
		for (const { row } of cells.filter((c) => c.reel === reelIndex)) {
			if (!raw[row] || raw[row].name === name) continue;
			raw[row] = (name === 'W' ? { name, wild: true } : { name }) as RawSymbol;
			changed = true;
		}
		if (changed) reel.setSymbolsWithRawSymbols(raw);
	}
};

/** the ink each high symbol is filled with */
export const INK_COLOR: Record<string, number> = { H1: 0xb4233c, H2: 0xd0952f, H3: 0x1f9a8c, H4: 0x46579f };
