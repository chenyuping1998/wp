import { stateBet } from 'state-shared';
import { checkIsMultipleRevealEvents, recordBookEvent } from 'utils-book';

import { clearBeastMarks, placeBeasts, slotOf } from '../beastShow.svelte';
import { INITIAL_BOARD } from '../constants';
import { eventEmitter } from '../eventEmitter';
import { featureShow, nodMult, popCells } from '../featureShow.svelte';
import { chainBeat, hurry, wait, waitSeconds } from '../showClock';
import { BANNER_COVERS, CLEAR, ROUND, SPIN } from '../showTiming';
import { chainCue } from '../sounds';
import { board, cast, stateGame } from '../stateGame.svelte';
import { noteShown } from '../tableCheck';
import type { HandlersOf } from '../typesBookEvent';
import type { Position, RawSymbol } from '../types';
import { aimVolley, dropVolley, quillAway, taunt, throwVolley, volleyLanded, volleyRest } from './beasts';
import { banner, clearMarks, music, musicOf, setPage, showBanner, showWin, sound } from './common';
import { afterSpin, multiplyPage } from './features';
import { CAP_AMOUNT, underCap } from '../roundView';

/**
 * The board and the money. A handler reads the table, never the list: `stateGame.before` is the table it starts from and
 * `stateGame.view` the one it has to leave on the screen (game/roundView.ts, moved on by the wrapper in game/utils.ts).
 */
type BoardEvent = 'reveal' | 'winInfo' | 'updateTumbleWin' | 'tumbleBoard' | 'setWin' | 'setTotalWin' | 'wincap' | 'finalWin' | 'createBonusSnapshot';

let groupId = 0;

export const boardHandlers: HandlersOf<BoardEvent> = {
	reveal: async (bookEvent, { bookEvents }) => {
		if (checkIsMultipleRevealEvents({ bookEvents })) recordBookEvent({ bookEvent });
		eventEmitter.broadcast({ type: 'stopButtonEnable' });
		hurry(false);
		banner.seen = false;
		clearMarks();
		clearBeastMarks();
		dropVolley();
		stateGame.clearing = 0;
		stateGame.fresh = false;
		stateGame.gameType = bookEvent.gameType;
		cast('ready');
		// the track that belongs here; it is running already unless something has stopped it
		music(musicOf(stateGame.view));
		await board.deal(bookEvent.board);
		cast('settle');
		await wait(SPIN.settle);
	},

	/** the groups light up together, then their cells leave the board: from here they are in the lead's hands */
	winInfo: async (bookEvent) => {
		stateGame.clearing += 1;
		const beatOf = chainBeat(stateGame.clearing);
		const light = chainBeat(stateGame.clearing, stateGame.fresh)(CLEAR.light);
		stateGame.fresh = false;
		stateGame.currentWinTotal = bookEvent.totalWin;
		const cells = uniqueCells(bookEvent.wins.flatMap((win) => win.positions));
		const wins = [...bookEvent.wins].sort((a, b) => slotOf(a.symbol) - slotOf(b.symbol));
		// a gilded page is multiplied as a whole, at its end. No group says more than what is left under the cap
		const { before, view } = stateGame;
		const gold = view.feature === 'gold';
		const amounts = underCap(wins.map((win) => (gold ? win.meta.winWithoutMult : win.win)), CAP_AMOUNT - (gold ? before.raw : before.total + before.tumble));
		stateGame.groups = wins.map((win, n) => ({ id: groupId++, symbol: win.symbol, amount: amounts[n], cells: win.positions, at: null }));
		amounts.forEach((amount) => amount && noteShown('group', amount));

		stateGame.lightMs = light * 1000;
		sound(chainCue(stateGame.clearing));
		if (bookEvent.totalWin >= 1000) sound('win_large');
		else if (bookEvent.totalWin >= 500) sound('win_mid');
		aimVolley(wins, beatOf);
		eventEmitter.broadcast({ type: 'boardWithAnimateSymbols', symbolPositions: cells });
		await waitSeconds(light);
		// group by group, each with its cells
		throwVolley();
		if (gold) popCells(cells);
	},

	/** WIN takes the groups in as the last of them lands. A gilded page keeps its sum to itself until it is multiplied */
	updateTumbleWin: async (bookEvent) => {
		await volleyLanded();
		if (stateGame.view.feature !== 'gold') showWin(stateGame.view.total + bookEvent.amount);
		if (stateGame.view.feature === 'season') nodMult();
		await volleyRest();
	},

	tumbleBoard: async (bookEvent) => {
		const beatOf = chainBeat(stateGame.clearing);
		clearMarks();
		quillAway();
		// a round that is resumed right here has them still standing
		board.clear(bookEvent.explodingSymbols);
		await board.tumble(bookEvent.newSymbols, beatOf);
		await waitSeconds(beatOf(CLEAR.reread));
	},

	/** sent only by a spin that has won. After the cap the banner has been and gone */
	setWin: async (bookEvent) => {
		if (stateGame.view.feature === 'gold' && !stateGame.view.capped) await multiplyPage(bookEvent.amount);
		showWin(stateGame.view.total + bookEvent.amount);
		if (!stateGame.view.capped) banner.seen = await showBanner(bookEvent.amount, bookEvent.winLevel);
	},

	/** the cap. It comes before setWin, and it is the only MAX WIN banner there is. A gilded page that gets there is not
	 *  multiplied out: what it would make is more than the round can pay */
	wincap: async (bookEvent) => {
		if (stateGame.view.feature === 'gold') await multiplyPage(null);
		showWin(bookEvent.amount);
		const seen = showBanner(bookEvent.amount, 5);
		await waitSeconds(BANNER_COVERS * 2);
		featureShow.sum = null;
		banner.seen = await seen;
	},

	setTotalWin: async (bookEvent) => {
		const paid = bookEvent.amount > stateGame.before.total;
		showWin(bookEvent.amount);
		if (paid && !banner.seen) await wait(ROUND.winHold);
		cast('settle');
		if (!paid) taunt();
		await afterSpin();
	},

	/** the round is over; whatever a broken feature may have left is put away here */
	finalWin: async () => {
		clearMarks();
		if (stateGame.view.feature === 'none' && stateGame.scene !== 'mg') setPage(stateGame.view);
	},

	/** a resumed round: the whole table at once, no show (game/utils.ts convertTorResumableBet) */
	createBonusSnapshot: async ({ view }) => {
		clearMarks();
		dropVolley();
		if (view.feature !== 'none' || stateGame.scene !== 'mg') setPage(view);
		else placeBeasts(view);
		stateGame.gameType = view.gameType;
		board.settle((view.board as RawSymbol[][] | null) ?? INITIAL_BOARD);
		stateBet.winBookEventAmount = view.total + view.tumble;
	},
};

const uniqueCells = (cells: Position[]) => [...new Map(cells.map((cell) => [`${cell.reel},${cell.row}`, cell])).values()];
