import _ from 'lodash';

import { stateBet } from 'state-shared';
import { checkIsMultipleRevealEvents } from 'utils-book';
import { createPrimaryMachines, createIntermediateMachines, createGameActor } from 'utils-xstate';
import { waitForTimeout } from 'utils-shared/wait';

import type { Bet } from './typesBookEvent';
import { stateXstateDerived } from './stateXstate';
import { playBet, roundEndHold, convertTorResumableBet } from './utils';
import { stateGame, stateGameDerived } from './stateGame.svelte';
import { eventEmitter } from './eventEmitter';
import config from './config';
import type { RawSymbol } from './types';
import { actsRemainingMs, clearAllActs } from './symbolFrameAct';
import { liveActCells } from './frameActLive.svelte';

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
		// Autoplay and Space-hold start the next round the moment the last one ends: a Scatter still in its drawn
		// landing act (symbolFrameAct.ts actsRemainingMs) shows its last drawing first, at most one act. A round the
		// player starts with a press is never held back. (Bet bar v3 mounts no Space-hold today, so in this game it is
		// autoplay; the isSpaceHold test is kept so a Space-hold added later is covered too.)
		if (stateXstateDerived.isAutoBetting() || stateBet.isSpaceHold) {
			const landing = actsRemainingMs();
			if (landing > 0) await waitForTimeout(landing + 17);
		}
		// the board is about to fall out: drop every act (an idle one may be mid-drawing) and put any cell lifted out
		// of the board mask for its act back under it before it moves
		clearAllActs();
		liveActCells.clear();
		stateBet.winBookEventAmount = 0;
		// Safety net for Medusa's running total. freeSpinEnd already clears and hides
		// it, but an interrupted round — a reconnect, a presentation that threw
		// part-way — could leave the base game showing the last feature's total,
		// claiming a multiplier that does not exist outside the feature.
		if (stateGame.gameType === 'basegame' && stateGame.medusaTotal !== 0) {
			stateGame.medusaTotal = 0;
			eventEmitter.broadcast({ type: 'medusaTotalHide' });
		}
		stateGame.tumbleWin = 0;
		stateGame.tumbleChain = 0;
		// The board drops out here, before the round's book arrives: last spin's
		// watches leave with it (MedusaThrow follows each one's cell).
		eventEmitter.broadcast({ type: 'hypnoWatchClear' });
		if (stateBet.isSpaceHold) return;

		const skipPreSpinInTurboAutoBet =
			stateBet.isTurbo && stateXstateDerived.isAutoBetting() && stateGame.gameType !== 'freegame';
		if (skipPreSpinInTurboAutoBet) return;

		const forceNormalPreSpin = stateBet.isTurbo && stateGame.gameType === 'freegame';
		await stateGameDerived.enhancedBoard.preSpin({
			paddingBoard: config.paddingReels[stateGame.gameType] as RawSymbol[][],
			isTurboBeforeAllOverride: forceNormalPreSpin ? false : undefined,
		});
	},
	onNewGameError: () => stateGameDerived.enhancedBoard.settle(),
	onPlayGame: async (bet) => {
		await playBet(bet);
	},
	checkIsBonusGame: (bet) => checkIsMultipleRevealEvents({ bookEvents: bet.state }),
	onRoundEndHold: roundEndHold,
});

const intermediateMachines = createIntermediateMachines(primaryMachines);

export const gameActor = createGameActor(intermediateMachines);
