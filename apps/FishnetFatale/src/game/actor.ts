import _ from 'lodash';

import { stateBet } from 'state-shared';
import { checkIsMultipleRevealEvents } from 'utils-book';
import { createPrimaryMachines, createIntermediateMachines, createGameActor } from 'utils-xstate';

import type { Bet } from './typesBookEvent';
import { stateXstateDerived } from './stateXstate';
import { playBet, roundEndHold, convertTorResumableBet } from './utils';
import { stateGame, stateGameDerived } from './stateGame.svelte';
import { eventEmitter } from './eventEmitter';
import config from './config';
import type { RawSymbol } from './types';

// 12-16 (v11): a play the RGS refuses (ERR_IPB after another tab spent the balance, ERR_GLE) now ends in a notice the
// player closes and plays on from, no longer in the persistent error card. The board has already dropped out by then
// (the request goes out with the board-out), and settle() with no board left the grid empty until the next spin, so
// the board on screen when the spin was pressed is kept and put back, each cell at its own slot.
let boardBeforeSpin: RawSymbol[][] | undefined;
const restoreBoardBeforeSpin = () => {
	stateGameDerived.enhancedBoard.settle(boardBeforeSpin);
	for (const reel of stateGame.board)
		reel.reelState.symbols.forEach((symbol, slot) => void symbol.symbolY.set((slot - 0.5) * reel.symbolHeight, { duration: 0 }));
	boardBeforeSpin = undefined;
};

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
		boardBeforeSpin = stateGame.board.map((reel) => reel.reelState.symbols.map((symbol) => symbol.rawSymbol as RawSymbol));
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
		eventEmitter.broadcast({ type: 'soundCue', cue: 'sfx_board_out' });
		await stateGameDerived.enhancedBoard.preSpin({
			paddingBoard: config.paddingReels[stateGame.gameType] as RawSymbol[][],
			isTurboBeforeAllOverride: forceNormalPreSpin ? false : undefined,
		});
	},
	onNewGameError: restoreBoardBeforeSpin,
	onPlayGame: async (bet) => {
		await playBet(bet);
	},
	checkIsBonusGame: (bet) => checkIsMultipleRevealEvents({ bookEvents: bet.state }),
	onRoundEndHold: roundEndHold,
});

const intermediateMachines = createIntermediateMachines(primaryMachines);

export const gameActor = createGameActor(intermediateMachines);
