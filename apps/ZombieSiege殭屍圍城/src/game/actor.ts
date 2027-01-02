import _ from 'lodash';

import { stateBet } from 'state-shared';
import { checkIsMultipleRevealEvents } from 'utils-book';
import { waitForTimeout } from 'utils-shared/wait';
import { createPrimaryMachines, createIntermediateMachines, createGameActor } from 'utils-xstate';

import type { Bet } from './typesBookEvent';
import { playBet, convertTorResumableBet, stopWinLineReplay } from './utils';
import { stateGame, stateGameDerived } from './stateGame.svelte';
import { eventEmitter } from './eventEmitter';
import config from './config';
import { landActsRemainingMs } from './symbolFrameAct';
import { triggerSpinBreath } from './spinBreath.svelte';
import { dealZombieLooks } from './zombieLooks';

const primaryMachines = createPrimaryMachines<Bet>({
	onResumeGameActive: (betToResume) => convertTorResumableBet(betToResume),
	onResumeGameInactive: (betToResume) => {
		const lastRevealEvent = _.findLast(
			betToResume.state,
			(bookEvent) => bookEvent?.type === 'reveal',
		);

		if (lastRevealEvent) stateGameDerived.enhancedBoard.settle(dealZombieLooks(lastRevealEvent.board, () => 0.5));
	},
	onNewGameStart: async () => {
		// FIRST, before anything else and before the early returns below: the idle
		// win-line replay is showing last round's lines on a loop, and the reels
		// are about to move. playBet stops it too, but playBet does not run until
		// the RGS answers — so a pass landing inside the press-to-reply window drew
		// win lines, and lit symbols, over a board that was already spinning.
		// Reported as "lines appearing from nowhere before the reels stop".
		stopWinLineReplay();
		if (stateBet.autoSpinsCounter > 0 || stateBet.isSpaceHold) {
			// autoplay shows the whole landing act; a held Space and Turbo go on once everything is down
			const landing = landActsRemainingMs(!stateBet.isSpaceHold && !stateBet.isTurbo);
			if (landing > 0) await waitForTimeout(landing + 17);
		}
		stateGame.winningCells = [];
		stateBet.winBookEventAmount = 0;
		eventEmitter.broadcast({ type: 'zombieSpinEnd' });
		triggerSpinBreath();
		if (stateBet.isSpaceHold) return;

		// Turbo autoplay used to skip the pre-spin and sit still until the RGS
		// answered. The reference's turbo starts the reels at the press like
		// normal speed (only its stop interval and round delays change), so the
		// pre-spin always runs now.

		const forceNormalPreSpin = stateBet.isTurbo && stateGame.gameType === 'freegame';
		await stateGameDerived.enhancedBoard.preSpin({
			paddingBoard: dealZombieLooks(config.paddingReels[stateGame.gameType], Math.random),
			isTurboBeforeAllOverride: forceNormalPreSpin ? false : undefined,
		});
	},
	onNewGameError: () => stateGameDerived.enhancedBoard.settle(),
	onPlayGame: async (bet) => {
		await playBet(bet);
	},
	checkIsBonusGame: (bet) => checkIsMultipleRevealEvents({ bookEvents: bet.state }),
});

const intermediateMachines = createIntermediateMachines(primaryMachines);

export const gameActor = createGameActor(intermediateMachines);
