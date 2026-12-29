import { stateBet, stateConfig } from 'state-shared';
import { checkIsMultipleRevealEvents } from 'utils-book';
import { createPrimaryMachines, createIntermediateMachines, createGameActor } from 'utils-xstate';

import { INITIAL_BOARD } from './constants';
import { eventEmitter } from './eventEmitter';
import { placeFeature } from './featureShow.svelte';
import { clearMarks } from './handlers/common';
import { placeLake, setSeats, writeLine } from './lakeShow.svelte';
import { foldEvents, emptyView, type RoundView } from './roundView';
import { rested } from './restClock';
import { noteSpin } from './sceneSignals';
import { waitSeconds } from './showClock';
import { nowTime } from './showTime.svelte';
import { board, stateGame } from './stateGame.svelte';
import type { Bet } from './typesBookEvent';
import type { RawSymbol } from './types';
import { playBet, convertTorResumableBet } from './utils';

/** whatever is up over the last board goes under with it */
const placeStill = () => {
	setSeats(emptyView());
	writeLine(null);
};

const settleTable = (view: RoundView) => {
	stateGame.view = view;
	stateGame.before = view;
	board.settle((view.board as RawSymbol[][] | null) ?? INITIAL_BOARD);
	placeLake(view);
	placeFeature(view);
};

// self-check: a play the RGS refuses (ERR_IPB after another tab spent the balance, ERR_GLE) ends in a notice the player
// closes and plays on from. By then the board has already left, so the table on screen when the spin was pressed is kept
// and put back.
let tableBeforeSpin: RoundView = emptyView();
/** when the spin was pressed, for a jurisdiction that sets how long a round takes at least */
let pressedAt = -Infinity;

const primaryMachines = createPrimaryMachines<Bet>({
	onResumeGameActive: (betToResume) => convertTorResumableBet(betToResume),
	// A finished round shown again on the way in: the table as that round left it.
	onResumeGameInactive: (betToResume) => settleTable(foldEvents(betToResume.state)),
	onNewGameStart: async () => {
		tableBeforeSpin = stateGame.view;
		pressedAt = performance.now();
		// First of all, before the reels move: nothing of the last round's show may be drawn over a board that is leaving.
		// playBet runs only when the RGS has answered, too late for this.
		clearMarks();
		placeStill();
		noteSpin(nowTime());
		stateBet.winBookEventAmount = 0;
		if (stateBet.isSpaceHold) return;
		eventEmitter.broadcast({ type: 'soundOnce', name: 'board_drop' });
		// not waited for: the bet is on its way to the server meanwhile, and `reveal` waits until the last cell is out
		board.leave();
	},
	onNewGameError: () => settleTable(tableBeforeSpin),
	onPlayGame: async (bet) => {
		await playBet(bet);
	},
	checkIsBonusGame: (bet) => checkIsMultipleRevealEvents({ bookEvents: bet.state }),
	onRoundEndHold: async () => {
		await rested();
		await waitSeconds((stateConfig.jurisdiction.minimumRoundDuration - (performance.now() - pressedAt)) / 1000);
	},
});

const intermediateMachines = createIntermediateMachines(primaryMachines);

export const gameActor = createGameActor(intermediateMachines);
