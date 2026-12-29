import type { RawSymbol } from './types';
import _ from 'lodash';

import { stateBet } from 'state-shared';
import { checkIsMultipleRevealEvents } from 'utils-book';
import { waitForTimeout } from 'utils-shared/wait';
import { createPrimaryMachines, createIntermediateMachines, createGameActor } from 'utils-xstate';

import type { Bet } from './typesBookEvent';
import { stateXstateDerived } from './stateXstate';
import { playBet, convertTorResumableBet, stopWinLineReplay, lastRevealBoard } from './utils';
import { stateGame, stateGameDerived } from './stateGame.svelte';
import { eventEmitter } from './eventEmitter';
import config from './config';
import { landActsRemainingMs } from './symbolFrameAct';

// 12-28 (as Sold to the Swan): a play the RGS refuses (ERR_IPB after another tab spent the balance, ERR_GLE) ends in a
// notice the player closes and plays on from. By then the reels are already running, so the board on screen when the spin
// was pressed is kept and put back; it used to be left empty.
let boardBeforeSpin: RawSymbol[][] = [];

const primaryMachines = createPrimaryMachines<Bet>({
	onResumeGameActive: (betToResume) => convertTorResumableBet(betToResume),
	onResumeGameInactive: (betToResume) => {
		const board = lastRevealBoard(betToResume.state);
		if (board) stateGameDerived.enhancedBoard.settle(board);
	},
	onNewGameStart: async () => {
		// Autoplay and Space-hold start the next round the moment the last one ends: let a Wild, Scatter or Pack still
		// in its drawn landing act show its last drawing first (symbolFrameAct.ts). A pressed round is never held back.
		if (stateXstateDerived.isAutoBetting() || stateBet.isSpaceHold) {
			const landing = landActsRemainingMs();
			if (landing > 0) await waitForTimeout(landing + 17);
		}
 performance.clearMarks(); performance.mark('staticshift:spin-pressed');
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
		if (stateBet.isSpaceHold) return;

		const keepsFullPreSpin = stateGame.gameType === 'freegame';
		const skipPreSpinInTurboAutoBet =
			stateBet.isTurbo && stateXstateDerived.isAutoBetting() && !keepsFullPreSpin;
		if (skipPreSpinInTurboAutoBet) return;

		const forceNormalPreSpin = stateBet.isTurbo && keepsFullPreSpin;
		await stateGameDerived.enhancedBoard.preSpin({
			paddingBoard: config.paddingReels[stateGame.gameType] as RawSymbol[][],
			isTurboBeforeAllOverride: forceNormalPreSpin ? false : undefined,
		});
	},
	onNewGameError: () => stateGameDerived.enhancedBoard.settle(boardBeforeSpin),
	onPlayGame: async (bet) => {
		await playBet(bet);
	},
	checkIsBonusGame: (bet) => checkIsMultipleRevealEvents({ bookEvents: bet.state }),
});

const intermediateMachines = createIntermediateMachines(primaryMachines);

export const gameActor = createGameActor(intermediateMachines);
