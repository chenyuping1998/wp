import { stateBet } from 'state-shared';
import { checkIsMultipleRevealEvents } from 'utils-book';
import { createPrimaryMachines, createIntermediateMachines, createGameActor } from 'utils-xstate';

import type { Bet } from './typesBookEvent';
import { playBet, convertTorResumableBet } from './utils';
import { stateGame, stateGameDerived } from './stateGame.svelte';
import { eventEmitter } from './eventEmitter';
import { foldEvents, emptyView, type RoundView } from './roundView';
import { clearSeatShow, paddlesDown, placeSeats } from './seatShow.svelte';
import { INITIAL_BOARD } from './constants';
import config from './config';
import type { RawSymbol } from './types';

const settleTable = (view: RoundView) => {
	stateGame.view = view;
	stateGame.before = view;
	stateGameDerived.enhancedBoard.settle((view.board as RawSymbol[][] | null) ?? INITIAL_BOARD);
	placeSeats(view.digits);
};

// self-check: a play the RGS refuses (ERR_IPB after another tab spent the balance, ERR_GLE)
// ends in a notice the player closes and plays on from. By then the board has already left and the paddles are down, so
// the table on screen when the spin was pressed is kept and put back.
let tableBeforeSpin: RoundView = emptyView();

const primaryMachines = createPrimaryMachines<Bet>({
	onResumeGameActive: (betToResume) => convertTorResumableBet(betToResume),
	// A finished round shown again on the way in: the table as that round left it, pushes and paddles included.
	onResumeGameInactive: (betToResume) => settleTable(foldEvents(betToResume.state)),
	onNewGameStart: async () => {
		tableBeforeSpin = stateGame.view;
		// First of all, before the reels move: nothing of the last round's show may be drawn over a spinning board. playBet
		// runs only when the RGS has answered, too late for this.
		eventEmitter.broadcast({ type: 'winLinesHide' });
		clearSeatShow();
		stateGame.winningCells = [];
		stateGame.anticipation = [];
		stateBet.winBookEventAmount = 0;
		if (stateBet.isSpaceHold) return;
		// both, or a refusal that comes back at once puts the old paddles up and these take them down again
		await Promise.all([
			paddlesDown(),
			stateGameDerived.enhancedBoard.preSpin({
				paddingBoard: config.paddingReels.basegame.map((reel) => reel.map((symbol) => ({ ...symbol }) as RawSymbol)),
			}),
		]);
	},
	onNewGameError: () => settleTable(tableBeforeSpin),
	onPlayGame: async (bet) => {
		await playBet(bet);
	},
	checkIsBonusGame: (bet) => checkIsMultipleRevealEvents({ bookEvents: bet.state }),
});

const intermediateMachines = createIntermediateMachines(primaryMachines);

export const gameActor = createGameActor(intermediateMachines);
