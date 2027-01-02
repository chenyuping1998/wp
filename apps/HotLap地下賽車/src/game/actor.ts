import _ from 'lodash';
import { triggerSpinBreath } from './spinBreath.svelte';

import { stateBet } from 'state-shared';
import { checkIsMultipleRevealEvents } from 'utils-book';
import { createPrimaryMachines, createIntermediateMachines, createGameActor } from 'utils-xstate';

import type { Bet } from './typesBookEvent';
import { stateXstateDerived } from './stateXstate';
import { playBet, convertTorResumableBet, stopWinLineReplay } from './utils';
import type { BookEventOfType } from './typesBookEvent';
import { stateGame, stateGameDerived } from './stateGame.svelte';
import { eventEmitter } from './eventEmitter';
import config from './config';
import { fromMathMode, toMathMode } from './hostessPlay.svelte';
import { clearBloomBoard } from './bloomBoard.svelte';

const primaryMachines = createPrimaryMachines<Bet>({
	onResumeGameActive: (betToResume) => convertTorResumableBet(betToResume),
	onResumeGameInactive: (betToResume) => {
		const reveal = _.findLast(betToResume.state, (e) => e?.type === 'reveal') as
			| BookEventOfType<'reveal'>
			| undefined;
		if (reveal) stateGameDerived.enhancedBoard.settle(reveal.board);
	},
	onNewGameStart: async () => {
		// Midnight Bloom: the bar's logical key becomes the chosen hostess's maths mode (base_roxy ...) for the
		// request that follows this hook (createPrimaryMachines: requireAffordablePlay -> onNewGameStart -> /play).
		// Synchronous and first, before any early return.
		toMathMode();
		// reel FX v1 (12-12): the board breathes, the frame flashes, the moonbeams fall, the camera pushes in
		triggerSpinBreath();
		eventEmitter.broadcast({ type: 'soundOnce', name: 'sfx_btn_spin' });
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
		// the last round's vines, potions and moonlight go as the new spin starts
		clearBloomBoard();
		if (stateBet.isSpaceHold) return;

		// Superspin is excluded alongside freegame. Skipping the pre-spin dropped the
		// wind-up entirely, so a turbo autoplay hold-and-spin went from board to
		// result with nothing in between — the opposite of a round whose whole
		// content is watching cells resolve one at a time.
		const keepsFullPreSpin = stateGame.gameType === 'freegame';
		const skipPreSpinInTurboAutoBet =
			stateBet.isTurbo && stateXstateDerived.isAutoBetting() && !keepsFullPreSpin;
		if (skipPreSpinInTurboAutoBet) return;

		const forceNormalPreSpin = stateBet.isTurbo && keepsFullPreSpin;
		await stateGameDerived.enhancedBoard.preSpin({
			paddingBoard: config.paddingReels[stateGame.gameType],
			isTurboBeforeAllOverride: forceNormalPreSpin ? false : undefined,
		});
	},
	onNewGameError: () => stateGameDerived.enhancedBoard.settle(),
	onPlayGame: async (bet) => {
		// back to the logical key; a resumed or replayed round's maths name says whose round it is
		fromMathMode();
		await playBet(bet);
	},
	checkIsBonusGame: (bet) => checkIsMultipleRevealEvents({ bookEvents: bet.state }),
});

const intermediateMachines = createIntermediateMachines(primaryMachines);

export const gameActor = createGameActor(intermediateMachines);
