import _ from 'lodash';

import { stateBet } from 'state-shared';
import { checkIsMultipleRevealEvents } from 'utils-book';
import { waitForTimeout } from 'utils-shared/wait';
import { createPrimaryMachines, createIntermediateMachines, createGameActor } from 'utils-xstate';

import type { RawSymbol } from './types';
import type { Bet } from './typesBookEvent';
import { stateXstateDerived } from './stateXstate';
import { playBet, convertTorResumableBet, stopWinLineReplay, lastRevealBoard } from './utils';
import { stateGame, stateGameDerived } from './stateGame.svelte';
import { eventEmitter } from './eventEmitter';
import config from './config';
import { actsRemainingMs } from './symbolFrameAct';

// 12-29 (as Sold to the Swan, Static v34): a play the RGS refuses (ERR_IPB after another tab spent the balance, ERR_GLE) ends
// in a notice the player closes and plays on from. By then the reels are already running: they now stop on the board that was
// showing when the spin was pressed. They used to be emptied, and the pre-spin loop kept sliding under the empty board.
let boardBeforeSpin: RawSymbol[][] = [];
let reelsReleased = false;
let landing: Promise<void> | null = null; // the next round waits for these reels
const landOnBoardBeforeSpin = async () => {
	if (!reelsReleased) {
		stateGameDerived.enhancedBoard.settle(boardBeforeSpin);
		return;
	}
	const strips = config.paddingReels[stateGame.gameType] as RawSymbol[][];
	await stateGameDerived.enhancedBoard.spin({
		revealEvent: {
			index: 0,
			type: 'reveal',
			board: boardBeforeSpin,
			anticipation: boardBeforeSpin.map(() => 0),
			paddingPositions: strips.map((strip) => Math.floor(Math.random() * strip.length)),
		},
		paddingBoard: strips,
	});
	eventEmitter.broadcast({ type: 'soundScatterCounterClear' });
};

const primaryMachines = createPrimaryMachines<Bet>({
	onResumeGameActive: (betToResume) => convertTorResumableBet(betToResume),
	onResumeGameInactive: (betToResume) => {
		const board = lastRevealBoard(betToResume.state);
		if (board) stateGameDerived.enhancedBoard.settle(board);
	},
	onNewGameStart: async () => {
		// the notice closed and Spin pressed again while the refused spin's reels are still coming to rest
		if (landing) await landing;
		// Autoplay and Space-hold start the next round the moment the last one ends, which on a spin that paid
		// nothing is a few tenths of a second after the reels stop: the cancel below then dropped a Scatter, Wild or
		// jar still in its drawn landing act, or a win act under Space-hold (symbolFrameAct.ts actsRemainingMs). Let it
		// show its last drawing first. A round the player starts with a press is never held back.
		if (stateXstateDerived.isAutoBetting() || stateBet.isSpaceHold) {
			const landing = actsRemainingMs();
			if (landing > 0) await waitForTimeout(landing + 17);
		}
		stateBet.winBookEventAmount = 0;
		// Cancel any win-symbol animation still resolving from the previous round.
		// Those promises run for up to 2.6s and end by writing symbolState, so
		// without this a press mid-presentation stamps a post-win frame onto the
		// board seconds into the NEXT spin.
		// Order matters: kill the idle replay loop BEFORE hiding what it drew.
		// Hiding first only clears the current pass; the loop would wake up mid
		// pre-spin and draw the next one.
		stopWinLineReplay();
		eventEmitter.broadcast({ type: 'boardWinAnimCancel' });
		// The collection overlay is NOT cleared here: the reveal handler clears
		// it at the moment the reels are released, under the motion.
		boardBeforeSpin = stateGameDerived.boardRaw();
		reelsReleased = false;
		if (stateBet.isSpaceHold) return;

		const keepsFullPreSpin = stateGame.gameType === 'freegame';
		const skipPreSpinInTurboAutoBet =
			stateBet.isTurbo && stateXstateDerived.isAutoBetting() && !keepsFullPreSpin;
		if (skipPreSpinInTurboAutoBet) return;

		const forceNormalPreSpin = stateBet.isTurbo && keepsFullPreSpin;
		reelsReleased = true;
		await stateGameDerived.enhancedBoard.preSpin({
			paddingBoard: config.paddingReels[stateGame.gameType],
			isTurboBeforeAllOverride: forceNormalPreSpin ? false : undefined,
		});
	},
	onNewGameError: () => {
		landing = landOnBoardBeforeSpin().finally(() => (landing = null));
	},
	onPlayGame: async (bet) => {
		await playBet(bet);
	},
	checkIsBonusGame: (bet) => checkIsMultipleRevealEvents({ bookEvents: bet.state }),
});

const intermediateMachines = createIntermediateMachines(primaryMachines);

export const gameActor = createGameActor(intermediateMachines);
