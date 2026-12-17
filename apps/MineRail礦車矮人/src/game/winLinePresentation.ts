import { BOARD_SIZES, SYMBOL_HEIGHT, reelCenterX, rowCenterY } from './constants';
import type { Position } from './types';
import type { BookEvent, BookEventOfType } from './typesBookEvent';

type MultiplierKind = 'car' | 'duel' | 'vein';
export type LineMultiplierSource = { x: number; y: number; multiplier: number };

export const multiplierPlateY = (kind: MultiplierKind, row = 0) =>
	kind === 'car' ? rowCenterY(row) + SYMBOL_HEIGHT * 0.28
		: BOARD_SIZES.height / 2 + (kind === 'duel' ? 27 : 30);

type Win = BookEventOfType<'winInfo'>['wins'][number];

export const multiplierSources = (events: BookEvent[], win: Win, multiplier: number): LineMultiplierSource[] => {
	const hits = events.flatMap((event) => {
		if (event.type === 'carReel') {
			// Book metadata names the first track cell touched. The actual
			// plaque belongs to the car's starting cell and may be off the line.
			const hit = win.positions.find((position) =>
				(event.cells?.length ? event.cells : [event]).some((cell) =>
					cell.reel === position.reel && cell.row === position.row),
			);
			return hit ? [{
				reel: hit.reel, x: reelCenterX(event.reel), y: multiplierPlateY('car', event.row),
				multiplier: event.multiplier,
			}] : [];
		}
		if (event.type !== 'duelReel' || !event.expanded || !win.positions.some((position) => position.reel === event.reel)) return [];
		return [{
			reel: event.reel, x: reelCenterX(event.reel), y: multiplierPlateY(event.symbol === 'VS' ? 'duel' : 'vein'),
			multiplier: event.multiplier,
		}];
	}).sort((a, b) => a.reel - b.reel);
	const bookHits = win.meta.reelMultipliers?.slice().sort((a, b) => a.reel - b.reel);
	if (bookHits?.length && (bookHits.length !== hits.length || bookHits.some((item, index) =>
		item.reel !== hits[index].reel || item.multiplier !== hits[index].multiplier))) return [];
	return hits.reduce((sum, hit) => sum + hit.multiplier, 0) === multiplier ? hits : [];
};

const cellKey = ({ reel, row }: Position) => `${reel},${row}`;
let payingCells: Set<string> | undefined;
const crossedAt = new Map<string, number>();
let passMs = 0;
const amberSteps = [1, 2, 3, 2];

export const clearRailWin = () => {
	payingCells = undefined;
	crossedAt.clear();
};

export const beginRailWin = (positions: Position[], duration: number) => {
	crossedAt.clear();
	payingCells = new Set(positions.map(cellKey));
	passMs = duration;
};

export const crossRailWin = (position: Position, now: number) => {
	const key = cellKey(position);
	if (payingCells?.has(key) && !crossedAt.has(key)) crossedAt.set(key, now);
};

/** Atlas banks: dark (0), three amber steps (1–3), or the resting tile (-1). */
export const railWinBank = (position: Position, half: number, now: number) => {
	const key = cellKey(position);
	if (!payingCells) return -1;
	if (!payingCells.has(key)) return 0;
	const crossed = crossedAt.get(key);
	if (crossed === undefined) return -1;
	const age = now - crossed - half * passMs / 5;
	if (age < 0 || age >= passMs) return -1;
	return amberSteps[Math.floor(age * 8 / passMs) % amberSteps.length];
};
