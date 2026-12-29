import { stateBet } from 'state-shared';

import { beastShow } from './beastShow.svelte';
import { INITIAL_BOARD } from './constants';
import { debugging } from './debug';
import { featureShow } from './featureShow.svelte';
import { board, stateGame } from './stateGame.svelte';

/**
 * The screen against the book, after every event. Only with ?hmdebug=1.
 *
 * `window.__SNAILS_CHECK__()` compares what is on the table right now with what the book says is there (game/roundView.ts):
 * the board cell by cell, the six healths, who is down, the multiplier, the spin count, the WIN readout. The wrapper round
 * the handlers calls `checkTable` when a handler is done and keeps what did not match.
 * `window.__SNAILS_SHOWN__` lists every amount the game wrote on the screen, and every fall and mark it played, for design/qa_tools/play.mjs to hold against
 * the book.
 */
/** `fall`: the slot; `mark`: the slot times ten and the stage. Everything else is an amount */
type Shown = { kind: 'group' | 'win' | 'hit' | 'fall' | 'mark' | 'prize' | 'raw' | 'product' | 'mult' | 'banner' | 'outro'; amount: number; at: string };
const shown: Shown[] = [];
let current = '';
export const noteShown = (kind: Shown['kind'], amount: number) => {
	if (debugging) shown.push({ kind, amount, at: current });
};
export const noteEvent = (type: string) => (current = type);

const names = (cells: readonly (readonly { name: string }[])[]) => cells.map((reel) => reel.map((cell) => cell.name).join(' '));

/** what is wrong right now, or an empty list */
export const readTable = () => {
	const problems: string[] = [];
	const { view } = stateGame;
	const have = names(board.names());
	// a round that has not dealt yet: the last round's board is on its way out, and the book has none to hold it against
	const dealt = view.board !== null || board.reels.every(({ reelState }) => reelState.motion === 'stopped');
	names(view.board ?? INITIAL_BOARD).forEach((reel, index) => {
		if (dealt && reel !== have[index]) problems.push(`reel ${index + 1}: shows ${have[index]}, book ${reel}`);
	});
	if (view.feature !== 'gold') {
		view.beasts.forEach(({ hp, maxHp }, slot) => {
			const seat = beastShow.seats[slot];
			if (seat.hp !== hp || seat.maxHp !== maxHp) problems.push(`beast ${slot}: shows ${seat.hp}/${seat.maxHp}, book ${hp}/${maxHp}`);
			if (slot < 4 && seat.down !== (hp === 0)) problems.push(`beast ${slot}: ${seat.down ? 'down' : 'up'} at ${hp}`);
			if (!!seat.reward !== view.pendingRewards.includes(slot)) problems.push(`beast ${slot}: ${seat.reward ? 'still shows a reward' : 'shows no reward'}`);
		});
	}
	if (view.feature !== 'none') {
		if (featureShow.mult !== view.mult) problems.push(`multiplier: shows ${featureShow.mult}, book ${view.mult}`);
		if (featureShow.spin !== view.spin || featureShow.spins !== view.spins) problems.push(`spins: shows ${featureShow.spin}/${featureShow.spins}, book ${view.spin}/${view.spins}`);
	}
	return problems;
};

const found: string[] = [];
/** events after which WIN has to say what the book says. A gilded page keeps its sum back until setWin */
const SETTLED = ['updateTumbleWin', 'bossPrize', 'setWin', 'setTotalWin', 'createBonusSnapshot'];
export const checkTable = (type: string) => {
	if (!debugging) return;
	readTable().forEach((problem) => found.push(`${type}: ${problem}`));
	const { view } = stateGame;
	const want = view.total + view.tumble;
	if (SETTLED.includes(type) && !(type === 'updateTumbleWin' && view.feature === 'gold') && stateBet.winBookEventAmount !== want) {
		found.push(`${type}: WIN shows ${stateBet.winBookEventAmount}, book ${want}`);
	}
};

if (debugging) {
	const probe = window as unknown as Record<string, unknown>;
	probe.__SNAILS_SHOWN__ = shown;
	probe.__SNAILS_CHECK__ = () => ({ problems: [...found], now: readTable() });
	probe.__SNAILS_ACTS__ = () => beastShow.seats.map(({ act }) => act && { clip: act.clip, at: act.at, seconds: act.seconds });
}
