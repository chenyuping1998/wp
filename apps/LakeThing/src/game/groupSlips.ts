import { BOARD_SIZES, SYMBOL_SIZE } from './constants';
import type { Position } from './types';

/**
 * Where the amounts of one clearing stand, board coordinates. Each slip wants to lie on the lower edge of the cell in the
 * middle of those its group has to itself. Where two would cover each other they push each other
 * aside, and one that finds no way out goes to the nearest free place. All of it is worked out at once, when the groups light
 * up, for the size a slip has at the top of its pop: a slip on show never moves.
 * Plain node loads this file (design/check_page_layout.mjs).
 */
export type Slip = { cells: readonly Position[]; width: number };
type Point = { x: number; y: number };
type Placed = Point & { width: number };

/** room between two slips */
const GAP = SYMBOL_SIZE * 0.03;
/** they push each other this often at most; the fullest boards have settled long before */
const ROUNDS = 200;
/** the places one goes to that is still in the way, this far apart */
const STEP = SYMBOL_SIZE / 8;

/** a slip lies on the lower edge of its cell: in the middle of it nothing would be left to be seen of what has won */
const LOW = SYMBOL_SIZE * 0.4;

const same = (a: Position, b: Position) => a.reel === b.reel && a.row === b.row;
/** the cell nearest to the middle of them */
const middleOf = (cells: readonly Position[]) => {
	const at = cells.map(({ reel, row }) => ({ x: SYMBOL_SIZE * (reel + 0.5), y: SYMBOL_SIZE * (row + 0.5) }));
	const x = at.reduce((sum, cell) => sum + cell.x, 0) / at.length;
	const y = at.reduce((sum, cell) => sum + cell.y, 0) / at.length;
	const far = (cell: Point) => (cell.x - x) ** 2 + (cell.y - y) ** 2;
	return at.reduce((best, cell) => (far(cell) < far(best) ? cell : best));
};
const inside = (at: number, reach: number, end: number) => Math.min(Math.max(at, reach), end - reach);

/** letters, px high, and a slip px wide at the most */
export const SLIP_SIZE = SYMBOL_SIZE * 0.42;
export const SLIP_WIDEST = SYMBOL_SIZE * 2.4;
/** the largest it gets, at the top of its pop */
const POP = 1.05;
const SLIP_HIGH = SLIP_SIZE * 1.3 * POP;

/** at least as wide as components/InkText.svelte draws it */
export const slipWidth = (text: string, size: number, widest: number) => Math.min(widest, (text.length * 0.62 + 0.5) * size);

export const placeSlips = (slips: readonly Slip[], height: number): Point[] => {
	const at: Placed[] = slips.map(({ cells, width }) => {
		const own = cells.filter((cell) => slips.filter((other) => other.cells.some((theirs) => same(theirs, cell))).length === 1);
		const middle = middleOf(own.length ? own : cells);
		return { x: inside(middle.x, width / 2, BOARD_SIZES.width), y: inside(middle.y + LOW, height / 2, BOARD_SIZES.height), width };
	});
	/** how far two of them lie in each other's way, sideways and up and down; clear of each other when either is 0 */
	const across = (a: Placed, b: Placed) => Math.max(0, (a.width + b.width) / 2 + GAP - Math.abs(a.x - b.x));
	const down = (a: Placed, b: Placed) => Math.max(0, height + GAP - Math.abs(a.y - b.y));
	const apart = (a: Placed, b: Placed) => across(a, b) < 0.01 || down(a, b) < 0.01;

	for (let round = 0, pushed = true; pushed && round < ROUNDS; round++) {
		pushed = false;
		at.forEach((a, n) =>
			at.slice(0, n).forEach((b) => {
				if (apart(a, b)) return;
				pushed = true;
				// the shorter way, half each
				const [x, y] = [across(a, b), down(a, b)];
				if (y <= x) {
					const half = ((a.y < b.y ? -1 : 1) * y) / 2;
					a.y = inside(a.y + half, height / 2, BOARD_SIZES.height);
					b.y = inside(b.y - half, height / 2, BOARD_SIZES.height);
				} else {
					const half = ((a.x < b.x ? -1 : 1) * x) / 2;
					a.x = inside(a.x + half, a.width / 2, BOARD_SIZES.width);
					b.x = inside(b.x - half, b.width / 2, BOARD_SIZES.width);
				}
			}),
		);
	}

	at.forEach((slip, n) => {
		const others = at.slice(0, n);
		if (others.every((other) => apart(slip, other))) return;
		let nearest = Infinity;
		const { x, y, width } = slip;
		for (let to = width / 2; to <= BOARD_SIZES.width - width / 2; to += STEP) {
			for (let row = height / 2; row <= BOARD_SIZES.height - height / 2; row += STEP) {
				const place = { x: to, y: row, width };
				const far = (to - x) ** 2 + (row - y) ** 2;
				if (far < nearest && others.every((other) => apart(place, other))) [at[n], nearest] = [place, far];
			}
		}
	});
	return at.map(({ x, y }) => ({ x, y }));
};
/** the slips of one clearing, for what is written on them, in the order of the groups */
export const slipsFor = (slips: readonly { cells: readonly Position[]; text: string }[]): Placed[] => {
	const sized = slips.map(({ cells, text }) => ({ cells, width: slipWidth(text, SLIP_SIZE, SLIP_WIDEST) * POP }));
	return placeSlips(sized, SLIP_HIGH).map((at, n) => ({ ...at, width: sized[n].width }));
};
