import _ from 'lodash';

import { stateBet } from 'state-shared';
import { checkIsMultipleRevealEvents } from 'utils-book';
import { createPrimaryMachines, createIntermediateMachines, createGameActor } from 'utils-xstate';

import type { Bet } from './typesBookEvent';
import { playBet, convertTorResumableBet, stopWinLineReplay } from './utils';
import { stateGame, stateGameDerived } from './stateGame.svelte';
import { eventEmitter } from './eventEmitter';
import config from './config';
import type { RawSymbol } from './types';

// 12-17 self-check (from Fishnet Fatale v11): a play the RGS refuses (ERR_IPB after another tab spent the balance,
// ERR_GLE) ends in a notice the player closes and plays on from. By then the board has already left (the request goes
// out with the board-out), and settle() with no board left the grid empty until the next spin, so the board on screen
// when the spin was pressed is kept and settled back, with the big blocks that were riding it off.
let boardBeforeSpin: RawSymbol[][] | undefined;
const restoreBoardBeforeSpin = () => {
	stateGameDerived.enhancedBoard.settle(boardBeforeSpin);
	if (boardBeforeSpin) eventEmitter.broadcast({ type: 'blocksRestore' });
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
		// FIRST, before anything else and before the early returns below: the idle
		// win-line replay is showing last round's lines on a loop, and the reels
		// are about to move. playBet stops it too, but playBet does not run until
		// the RGS answers — so a pass landing inside the press-to-reply window drew
		// win lines, and lit symbols, over a board that was already spinning.
		// Reported as "lines appearing from nowhere before the reels stop".
		stopWinLineReplay();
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
		// sticky expanded wilds stay on screen through the free-game outro and
		// the idle board (they must keep hiding the W stacks underneath) — the
		// next spin is what sweeps them away
		if (stateGame.gameType === 'basegame') {

			// Neon Frames belong to the round that landed them, and the moment the
			// player asks for another round they are last round's furniture.
			//
			// They were already cleared, but in the `reveal` handler — which does
			// not run until the book has come back from the RGS. Between pressing
			// spin and that reply there is the pre-spin recoil plus a network
			// round-trip, and for all of it the previous round's gold sat on a
			// board that had visibly started moving. Turbo made it worse rather
			// than better: the recoil shortens, the network does not, so the frames
			// hung over a larger share of the spin.
			//
			// This is the press itself — before the `isSpaceHold` and turbo-autobet
			// early returns below, so it happens on every spin including the ones
			// that skip the pre-spin entirely. `reveal` still clears them, which is
			// now a no-op on the base game and still does the real work when a
			// round is resumed mid-flight.
			//
			// Feature beams are sticky by design and are not touched here; the
			// guard above is the same one expandingWildsClear uses, and gameType is
			// back to 'basegame' by this point in a round that ended in free spins
			// (freeSpinEnd sets it, and clears the lights itself).
			eventEmitter.broadcast({ type: 'wildTransferClear' });
		}
		// Big blocks are NOT cleared here: the reference pushes the landed block
		// off the board in one piece when the next spin starts (抄錄 §3.2 "下一手
		// 開轉時大格被整塊推走"). Clearing them showed the block's cells as small
		// cards for the whole press-to-reply wait — in turbo autoplay, where the
		// pre-spin used to be skipped, for the entire wait (Stone 2026-11-11).
		// Blocks.svelte follows the reel strip from here until it has left.
		eventEmitter.broadcast({ type: 'blocksLeave' });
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
	onNewGameError: restoreBoardBeforeSpin,
	onPlayGame: async (bet) => {
		await playBet(bet);
	},
	checkIsBonusGame: (bet) => checkIsMultipleRevealEvents({ bookEvents: bet.state }),
});

const intermediateMachines = createIntermediateMachines(primaryMachines);

export const gameActor = createGameActor(intermediateMachines);
