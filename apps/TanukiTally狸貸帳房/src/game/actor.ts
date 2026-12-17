import { stateBet } from 'state-shared';
import { startSpraySpinPush } from 'utils-slots';
import { checkIsMultipleRevealEvents } from 'utils-book';
import { waitForTimeout } from 'utils-shared/wait';
import { createPrimaryMachines, createIntermediateMachines, createGameActor } from 'utils-xstate';

import type { Bet } from './typesBookEvent';
import { stateXstateDerived } from './stateXstate';
import { playBet, convertTorResumableBet, stopWinLineReplay, lastRevealBoard } from './utils';
import { stateGame, stateGameDerived } from './stateGame.svelte';
import { markSpinPressed, handRestAt } from './bookEventHandlerMap';
import { TIMING, paced, ms } from './refTiming';
import config from './config';
import type { RawSymbol } from './types';
import { symbolActsRemainingMs } from './symbolFrameAct';

const primaryMachines = createPrimaryMachines<Bet>({
	onResumeGameActive: (betToResume) => convertTorResumableBet(betToResume),
	onResumeGameInactive: (betToResume) => {
		const board = lastRevealBoard(betToResume.state);
		if (board) stateGameDerived.enhancedBoard.settle(board);
	},
	onNewGameStart: async () => {
		const symbolTail = symbolActsRemainingMs();
		if (symbolTail > 0) await waitForTimeout(symbolTail);
		// Autoplay and Space-hold: the next hand starts no sooner than the reference's
		// stopToNext (0.4 s, turbo 0.3) after the last reels came to rest. A hand that
		// presented a win is already past that when it ends (refTiming.ts base).
		if (stateXstateDerived.isAutoBetting() || stateBet.isSpaceHold) {
			const gap = handRestAt() + ms(paced(TIMING.base.stopToNext)) - performance.now();
			if (gap > 0) await waitForTimeout(gap);
		}
		stateBet.winBookEventAmount = 0;
		stopWinLineReplay();
		for (const reel of stateGame.board)
			for (const s of reel.reelState.symbols) if (s.symbolState === 'win') s.symbolState = 'postWinStatic';
		markSpinPressed();
		startSpraySpinPush(stateBet.isTurbo);
		if (stateBet.isSpaceHold) return;
		if (stateBet.isTurbo && stateXstateDerived.isAutoBetting()) return;
		await stateGameDerived.enhancedBoard.preSpin({
			paddingBoard: config.paddingReels.basegame as RawSymbol[][],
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
