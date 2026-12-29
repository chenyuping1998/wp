import { stateBet } from 'state-shared';

import { INITIAL_BOARD } from './constants';
import { debugging } from './debug';
import { featureShow } from './featureShow.svelte';
import { lakeShow, shownLake } from './lakeShow.svelte';
import { isQuiet } from './roundView';
import { board, stateGame } from './stateGame.svelte';

/**
 * The screen against the book, after every event. Only with ?lakedebug=1.
 *
 * `window.__LAKE_CHECK__()` compares what is on the table right now with what the book says is there (game/roundView.ts):
 * the board cell by cell with the numbers on it, the six numbers of the lake and which of them are dim, the product, the
 * spin count, the WIN readout. The wrapper round the handlers calls `checkTable` when a handler is done and keeps what did
 * not match. `window.__LAKE_SHOWN__` lists every amount the game wrote on the screen, for design/qa_tools/play.mjs to hold
 * against the book.
 */
type Shown = { kind: 'group' | 'win' | 'segment' | 'product' | 'banner' | 'outro'; amount: number; at: string };
const shown: Shown[] = [];
let current = '';
export const noteShown = (kind: Shown['kind'], amount: number) => {
	if (debugging) shown.push({ kind, amount, at: current });
};
export const noteEvent = (type: string) => (current = type);

const names = (cells: readonly (readonly { name: string; value?: number; spent?: boolean }[])[]) => cells.map((reel) => reel.map((cell) => `${cell.name}${cell.value ?? ''}${cell.spent ? ' (empty)' : ''}`).join(' '));

/** what is wrong right now, or an empty list */
export const readTable = () => {
	const problems: string[] = [];
	const { view } = stateGame;
	const have = names(board.names());
	// a round that has not dealt yet: the last round's board is on its way out, and the book has none to hold it against
	const dealt = view.board !== null || board.reels.every(({ reelState }) => reelState.motion === 'stopped');
	// between two free spins the old board is out and the new one has not come
	const between = current === 'updateFreeSpin';
	names(view.board ?? INITIAL_BOARD).forEach((reel, index) => {
		if (dealt && !between && reel !== have[index]) problems.push(`reel ${index + 1}: shows ${have[index]}, book ${reel}`);
	});
	const lake = shownLake();
	// ... and what is up in LEAVE IT UP keeps its number until its reel has landed again
	if (!between && lake.join() !== view.lake.join()) problems.push(`lake: shows ${lake.join(' ')}, book ${view.lake.join(' ')}`);
	view.lake.forEach((_, reel) => {
		if (!between && lakeShow.seats[reel].quiet !== isQuiet(view, reel)) problems.push(`lake, reel ${reel + 1}: ${lakeShow.seats[reel].quiet ? 'dim' : 'lit'} at ${view.lake[reel]}`);
	});
	if (lakeShow.product.value !== view.product) problems.push(`product: shows ${lakeShow.product.value}, book ${view.product}`);
	// the label is multiplied out of the six numbers as they come down; once the spin is over it has to be what the book makes of it
	if (view.feature === 'big' && current === 'backsGrow' && lake.reduce((all, value) => all * value, 1) !== view.product) problems.push(`product: the label says ${lake.reduce((all, value) => all * value, 1)}, book ${view.product}`);
	if (lakeShow.over !== view.over) problems.push(`the cap: ${lakeShow.over ? 'named' : 'not named'} beside the total, the book ${view.over ? 'pays less than it says' : 'pays all of it'}`);
	if (view.feature !== 'none' && (featureShow.spin !== view.spin || featureShow.spins !== view.spins)) {
		problems.push(`spins: shows ${featureShow.spin}/${featureShow.spins}, book ${view.spin}/${view.spins}`);
	}
	return problems;
};

const found: string[] = [];
/** something on the screen that no frame may show; once */
export const noteWrong = (problem: string) => {
	const line = `${current}: ${problem}`;
	if (debugging && !found.includes(line)) found.push(line);
};
/** events after which WIN has to say what the book says */
const SETTLED = ['updateTumbleWin', 'setWin', 'setTotalWin', 'createBonusSnapshot'];
export const checkTable = (type: string) => {
	if (!debugging) return;
	readTable().forEach((problem) => found.push(`${type}: ${problem}`));
	const { view } = stateGame;
	const want = view.total + view.tumble;
	if (SETTLED.includes(type) && stateBet.winBookEventAmount !== want) found.push(`${type}: WIN shows ${stateBet.winBookEventAmount}, book ${want}`);
};

if (debugging) {
	const probe = window as unknown as Record<string, unknown>;
	probe.__LAKE_SHOWN__ = shown;
	probe.__LAKE_CHECK__ = () => ({ problems: [...found], now: readTable() });
	probe.__LAKE_WATER__ = () => $state.snapshot(lakeShow);
}
