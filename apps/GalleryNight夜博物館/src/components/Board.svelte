<script lang="ts" module>
	import type { RawSymbol, Position } from '../game/types';

	export type EmitterEventBoard =
		| { type: 'boardSettle'; board: RawSymbol[][] }
		| { type: 'boardShow' }
		| { type: 'boardHide' }
		| {
				type: 'boardWithAnimateSymbols';
				symbolPositions: Position[];
				/** Paylines keep their own highlight in sync with the moving light. */
				highlight?: boolean;
		  };
</script>

<script lang="ts">
	import { waitForResolve, waitForTimeout } from 'utils-shared/wait';
	import { BoardContext } from 'components-shared';

	import { getContext } from '../game/context';
	import { HOLD_MS } from '../game/symbolWinMotion';
	import { isWideReel } from '../game/stateGame.svelte';
	import BoardContainer from './BoardContainer.svelte';
	import BoardMask from './BoardMask.svelte';
	import BoardBase from './BoardBase.svelte';

	const context = getContext();

	let show = $state(true);

	// A late completion from another presentation must leave the current highlight intact.
	let volleyToken = 0;

	context.eventEmitter.subscribeOnMount({
		stopButtonClick: () => context.stateGameDerived.enhancedBoard.stop(),
		boardSettle: ({ board }) => context.stateGameDerived.enhancedBoard.settle(board),
		boardShow: () => (show = true),
		boardHide: () => (show = false),
		boardWithAnimateSymbols: async ({ symbolPositions, highlight = true }) => {
			const token = ++volleyToken;
			if (highlight) {
				const prev = context.stateGame.winningCells;
				const add = symbolPositions
					.map(({ reel, row }) => ({ reel, row }))
					.filter((p) => !prev.some((q) => q.reel === p.reel && q.row === p.row));
				context.stateGame.winningCells = [...prev, ...add];
			}
			const getPromises = () =>
				symbolPositions.map(async (position) => {
					const reelSymbol = context.stateGame.board[position.reel].reelState.symbols[position.row];
					if (!reelSymbol) return; // guard against invalid positions
					// 12-25: a merged block acts as the one card it is (Blocks). The cells it covers used to play theirs
					// underneath, up to 36 at once, and showed along its edge whenever the big card dipped.
					if (isWideReel(position.reel)) return waitForTimeout(HOLD_MS);
					// Reset to static first to ensure the state transition triggers $effect
					if (reelSymbol.symbolState === 'win') {
						reelSymbol.symbolState = 'static';
						await waitForResolve((resolve) => setTimeout(resolve, 0));
					}
					const done = waitForResolve((resolve) => (reelSymbol.oncomplete = resolve));
					reelSymbol.symbolState = 'win';
					await done;
					reelSymbol.symbolState = 'postWinStatic';
				});

			// A watchdog, not politeness.
			//
			// Each promise resolves from the symbol's own `oncomplete`, and a symbol
			// whose component goes away mid-animation — the board torn down as a
			// free game ends, a round interrupted — never fires it. The await then
			// hangs forever, the `finally` never runs, and every cell that was not
			// in this volley stays dimmed for the rest of the session. That is the
			// "board is half dark after the free game" report.
			//
			// The cap is generous (four times the symbol hold) because it must
			// never cut a volley that is merely slow; it exists to bound the damage
			// of one that is dead.
			const WATCHDOG_MS = HOLD_MS * 4;
			try {
				await Promise.race([
					Promise.all(getPromises()),
					new Promise((resolve) => setTimeout(resolve, WATCHDOG_MS)),
				]);
			} finally {
				// Not ours any more: a later volley owns the dim, and something else
				// (setWin putting the big-win banner up) may already have cleared it.
				if (highlight && volleyToken === token) context.stateGame.winningCells = [];
			}
		},
	});

	context.stateGameDerived.enhancedBoard.readyToSpinEffect();
</script>

{#if show}
	<BoardContext animate={false}>
		<BoardContainer>
			<BoardMask />
			<BoardBase />
		</BoardContainer>
	</BoardContext>

	<BoardContext animate={true}>
		<BoardContainer>
			<BoardBase />
		</BoardContainer>
	</BoardContext>
{/if}
