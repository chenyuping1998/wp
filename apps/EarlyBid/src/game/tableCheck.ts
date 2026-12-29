import { stateBet } from 'state-shared';

import { INITIAL_BOARD } from './constants';
import { seatShow } from './seatShow.svelte';
import { stateGame, stateGameDerived } from './stateGame.svelte';

/**
 * The screen against the book, after every event. Only with ?hmdebug=1.
 *
 * `window.__SWAN_CHECK__()` compares what is on the table right now with what the book says is there (game/roundView.ts):
 * the board cell by cell, the five digits, the multiplier, the reserve board, the sale's counter, the WIN readout. The
 * wrapper round the handlers calls `checkTable` when a handler is done and keeps what did not match.
 * `window.__SWAN_SHOWN__` lists every amount the game wrote on the screen, for design/qa_tools/play.mjs to hold against
 * the book.
 */
export const debugging = typeof window !== 'undefined' && /[?&]hmdebug=1(&|$)/.test(window.location.search);

type Shown = { kind: 'line' | 'lines' | 'win' | 'sold' | 'banner' | 'outro' | 'multiplier'; amount: number; at: string };
const shown: Shown[] = [];
let current = '';
export const noteShown = (kind: Shown['kind'], amount: number) => {
	if (debugging) shown.push({ kind, amount, at: current });
};
export const noteEvent = (type: string) => (current = type);

const names = (board: readonly (readonly { name: string }[])[]) => board.map((reel) => reel.map((cell) => cell.name).join(' '));

/** what is wrong right now, or an empty list */
export const readTable = () => {
	const problems: string[] = [];
	const { view } = stateGame;
	const want = names(view.board ?? INITIAL_BOARD);
	const have = names(stateGameDerived.boardRaw() as { name: string }[][]);
	want.forEach((reel, index) => {
		if (reel !== have[index]) problems.push(`reel ${index + 1}: shows ${have[index]}, book ${reel}`);
	});
	view.digits.forEach((digit, index) => {
		if (seatShow.seats[index].digit !== digit) problems.push(`seat ${index + 1}: shows ${seatShow.seats[index].digit}, book ${digit}`);
	});
	const lead = view.digits.findIndex((digit) => !digit);
	const length = lead < 0 ? view.digits.length : lead;
	const value = length ? Number(view.digits.slice(0, length).join('')) : 0;
	if (seatShow.length !== length || seatShow.value !== value) problems.push(`multiplier: shows ${seatShow.value}, book ${value}`);
	if (view.feature === 'reserve') {
		if (stateGame.reserve.lowest !== view.reserve) problems.push(`reserve: shows ${stateGame.reserve.lowest}, book ${view.reserve}`);
		const count = Math.min(view.reserveCount, view.reserveTarget);
		if (stateGame.reserve.count !== count) problems.push(`reserve count: shows ${stateGame.reserve.count}, book ${count}`);
	}
	if (view.feature === 'glove' && stateGame.sale.count !== view.saleCount) {
		problems.push(`sale: shows ${stateGame.sale.count}, book ${view.saleCount}`);
	}
	return problems;
};

const found: string[] = [];
export const checkTable = (type: string) => {
	if (!debugging) return;
	readTable().forEach((problem) => found.push(`${type}: ${problem}`));
	const { view } = stateGame;
	const want = view.total + view.tumble;
	if (['updateTumbleWin', 'setTotalWin', 'createBonusSnapshot'].includes(type) && stateBet.winBookEventAmount !== want) {
		found.push(`${type}: WIN shows ${stateBet.winBookEventAmount}, book ${want}`);
	}
};

if (debugging) {
	const probe = window as unknown as Record<string, unknown>;
	probe.__SWAN_SHOWN__ = shown;
	probe.__SWAN_CHECK__ = () => ({ problems: [...found], now: readTable() });
}
