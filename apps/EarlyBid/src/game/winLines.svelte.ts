import { SYMBOL_SIZE } from './constants';
import { getSymbolX } from './utils';

/**
 * The pay lines of the volley on the board (12-27, front v5 returned: "The line win animations are too simple").
 *
 * A swallow flies each line: it pulls a painted silk ribbon through the paying cells, they spring as it passes, and it
 * hangs the lot's price on the ribbon's end and leaves. The lines go one after the other, so each of them is seen being
 * drawn. More than MAX_TAGS lines: the ribbons only stream through and are gone again (all of them lying there together
 * was a lattice nobody could read), and one plaque adds the prices up as they come in. The plaque also takes the tickets'
 * place where their figures would be too small to read (a long amount in a 400x225 pop-out).
 *
 * Until v6 every line was three code-drawn strokes that all stood there after a third of a second.
 *
 * One clock for everything: `winLines.at`, ms since the volley began, at normal pace (WinLines.svelte runs it). The ribbons
 * (WinLinePaths.svelte) lie between the paying cards and their pictures; the birds, feathers and prices over all of it.
 */
export type Point = { x: number; y: number };
export type Cell = { reel: number; row: number };
export type WinLine = {
	lineIndex: number;
	/** which of the painted ribbons */
	ribbon: number;
	/** the line's height at the middle of every reel */
	ys: number[];
	/** where the ribbon ends (board units), and the last paying reel */
	endX: number;
	reach: number;
	/** ms after the volley begins: the bird sets out, the price is hung */
	launch: number;
	paidAt: number;
	win: number;
	plate: Point;
};
export const RIBBONS = 6;
export const MAX_TAGS = 4;

export const winLines = $state<{
	lines: WinLine[];
	total: number;
	totalAt: Point;
	/** ms since the volley began, at normal pace */
	at: number;
	/** the ribbons pass through and do not stay */
	streaming: boolean;
	/** one plaque with the sum instead of a ticket on every line */
	summed: boolean;
	/** ms after which every paying cell is released, all of them together; 0 = no lines on the board */
	total_ms: number;
	/** `reel,row` -> when a bird passes this cell: the first pass starts its act, a later one makes it hop */
	passes: Record<string, number[]>;
}>({ lines: [], total: 0, totalAt: { x: 0, y: 0 }, at: 0, streaming: false, summed: false, total_ms: 0, passes: {} });

/** a bird needs this long from reel to reel; it comes in from this far left of the board */
export const PER_REEL = 80;
const ENTER = 60;
export const SPEED = SYMBOL_SIZE / PER_REEL;
/** the ribbon's first visible point */
export const RIBBON_X0 = 28;
/** ms between two birds; many of them share SPREAD */
const GAP = 135;
const SPREAD = 540;
export const launchGap = (count: number) => (count < 2 ? 0 : Math.min(GAP, SPREAD / (count - 1)));
/** a cell starts to spring this long before the bird is over its middle */
const LEAD = 35;

/** the bird's x at a moment of its own flight */
export const birdX = (ms: number) => -ENTER + SPEED * ms;
export const timeAtX = (x: number) => (x + ENTER) / SPEED;
export const passOf = (line: { launch: number }, reel: number) => Math.max(0, line.launch + timeAtX(getSymbolX(reel)) - LEAD);

/** the ribbons run out, the cards go dark and the prices leave in the last LEAVE ms */
export const LEAVE = 190;
/** the last cells to be reached still act to their end (symbolWinMotion's ACT_MS); the ribbons leave meanwhile */
const LAST_ACT = 910;
export const volleyLength = (lines: WinLine[]) => Math.max(...lines.map((line) => passOf(line, line.reach))) + LAST_ACT;

export const cellId = (cell: Cell) => `${cell.reel},${cell.row}`;
export const cellCentre = (reel: number, row: number): Point => ({ x: getSymbolX(reel), y: SYMBOL_SIZE * (row + 0.5) });

/** ms after the volley begins until this cell acts; nothing waits when no line is shown (the scatters) */
export const firstPass = (cell: Cell | undefined) => (winLines.total_ms && cell ? (winLines.passes[cellId(cell)]?.[0] ?? 0) : 0);

/** the line's height at any x: through the middle of every cell, in soft S-bends between them, as silk would lie */
export const lineY = (ys: number[], x: number) => {
	const at = Math.max(0, Math.min(ys.length - 1, x / SYMBOL_SIZE - 0.5));
	const i = Math.min(ys.length - 2, Math.floor(at));
	const u = at - i;
	const soft = u * u * (3 - 2 * u);
	return ys[i] + (ys[i + 1] - ys[i]) * (0.4 * u + 0.6 * soft);
};
