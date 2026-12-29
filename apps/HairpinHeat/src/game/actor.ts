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

/** the board as it stood when the round was asked for: what a refused bet goes back to (see onNewGameError) */
let boardAtPress: ReturnType<typeof stateGameDerived.boardRaw> | undefined;

const primaryMachines = createPrimaryMachines<Bet>({
	onResumeGameActive: (betToResume) => convertTorResumableBet(betToResume),
	onResumeGameInactive: (betToResume) => {
		const lastRevealEvent = _.findLast(
			betToResume.state,
			(bookEvent) => bookEvent?.type === 'reveal',
		);

		if (lastRevealEvent) stateGameDerived.enhancedBoard.settle(lastRevealEvent.board);
	},
	onNewGameStart: async () => {
		// FIRST, before anything else and before the early returns below: the idle
		// win-line replay is showing last round's lines on a loop, and the reels
		// are about to move. playBet stops it too, but playBet does not run until
		// the RGS answers — so a pass landing inside the press-to-reply window drew
		// win lines, and lit symbols, over a board that was already spinning.
		// Reported as "lines appearing from nowhere before the reels stop".
		stopWinLineReplay();
		boardAtPress = stateGameDerived.boardRaw().map((reel) => reel.map((symbol) => ({ ...symbol })));
		// Autoplay and Space-hold start the next round the moment the last one ends: let a Scatter, Wild or reel
		// feature still in its drawn landing act show its last drawing first (symbolFrameAct.ts). A round the
		// player starts with a press is never held back.
		if (stateBet.autoSpinsCounter > 0 || stateBet.isSpaceHold) {
			const landing = landActsRemainingMs();
			if (landing > 0) await waitForTimeout(landing + 17);
		}
		// Same argument as the line replay above, one layer down: `winningCells`
		// dims every cell that is NOT paying, and it is cleared by the volley that
		// set it. A volley that never completes — the board torn down by a feature
		// ending underneath it, a round interrupted — therefore leaves the board
		// permanently half-dark, which is exactly what was reported after a free
		// game ended. Belt and braces with the watchdog in Board.svelte: this
		// guarantees a fresh round starts with every symbol lit whatever happened
		// in the last one.
		stateGame.winningCells = [];
		stateBet.winBookEventAmount = 0;
		// Last round's expanded VOLLEY / DUEL / SLASH reels stay on the board
		// until the next spin (SPEC §2.2): this press is that spin. Cleared here
		// rather than in `reveal`, which only runs once the RGS has answered.
		eventEmitter.broadcast({ type: 'featureReelsClear' });
		if (stateBet.isSpaceHold) return;

		// Turbo autoplay used to skip the pre-spin and sit still until the RGS
		// answered. The reference's turbo starts the reels at the press like
		// normal speed (only its stop interval and round delays change), so the
		// pre-spin always runs now.

		const forceNormalPreSpin = stateBet.isTurbo && stateGame.gameType === 'freegame';
		await stateGameDerived.enhancedBoard.preSpin({
			paddingBoard: config.paddingReels[stateGame.gameType].map((reel) => reel.map((symbol) => ({ ...symbol }))),
			isTurboBeforeAllOverride: forceNormalPreSpin ? false : undefined,
		});
	},
	// The RGS refused the bet (loss limit, balance, session): the reels are already in their pre-spin. settle() without a
	// board handed every reel an empty list, so the grid stayed bare until the next spin (self-check 12-27).
	onNewGameError: () => stateGameDerived.enhancedBoard.settle(boardAtPress),
	onPlayGame: async (bet) => {
		await playBet(bet);
	},
	checkIsBonusGame: (bet) => checkIsMultipleRevealEvents({ bookEvents: bet.state }),
});

const intermediateMachines = createIntermediateMachines(primaryMachines);

export const gameActor = createGameActor(intermediateMachines);
