import { bookEventAmountToCurrencyString } from 'utils-shared/amount';

import { slipsFor } from './groupSlips';
import { seconds } from './showClock';
import { CLEAR } from './showTiming';
import { nowTime } from './showTime.svelte';
import { board, stateGame } from './stateGame.svelte';
import type { Position, RawSymbol } from './types';

/**
 * The paying cells on their way off the board. The board itself is done with them the moment the clearing begins, and what comes next falls at
 * once: this is only a picture of them, on a clock of its own (CLEAR.leaves), that nobody waits for (components/WinLeaving.svelte).
 */
type Leaving = { id: number; at: number; long: number; cells: (Position & { rawSymbol: RawSymbol })[]; slips: { text: string; x: number; y: number }[] };
let id = 0;
export const winLeaving = $state<{ now: Leaving | null }>({ now: null });

/** before the marks and the cells are cleared. A round that is resumed at its clearing has nothing lit: its cells just go */
export const letWinnersGo = (cells: readonly Position[]) => {
	const lit = cells.flatMap((position) => {
		const cell = board.cellAt(position);
		return cell && (cell.symbolState === 'win' || cell.symbolState === 'postWinStatic') ? [{ ...position, rawSymbol: { ...cell.rawSymbol } }] : [];
	});
	if (!lit.length) return;
	const paying = stateGame.groups.filter(({ amount }) => amount > 0).map(({ cells, amount }) => ({ cells, text: bookEventAmountToCurrencyString(amount) }));
	const places = slipsFor(paying);
	winLeaving.now = { id: ++id, at: nowTime(), long: seconds(CLEAR.leaves), cells: lit, slips: paying.map(({ text }, n) => ({ text, x: places[n].x, y: places[n].y })) };
};
export const forgetLeaving = (which: number) => {
	if (winLeaving.now?.id === which) winLeaving.now = null;
};
