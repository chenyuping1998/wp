<script lang="ts" module>
	import type { RawSymbol, Position } from '../game/types';

	export type EmitterEventBoard =
		| { type: 'boardSettle'; board: RawSymbol[][] }
		| { type: 'boardShow' }
		| { type: 'boardHide' }
		| {
				type: 'boardWithAnimateSymbols';
				symbolPositions: Position[];
		  };
</script>

<script lang="ts">
	import { waitForResolve } from 'utils-shared/wait';
	import { BoardContext } from 'components-shared';

	import { getContext } from '../game/context';
	import { hurrySeats } from '../game/seatShow.svelte';
	import { HOLD_MS } from '../game/symbolWinMotion';
	import BoardContainer from './BoardContainer.svelte';
	import BoardMask from './BoardMask.svelte';
	import BoardBase from './BoardBase.svelte';

	const context = getContext();

	let show = $state(true);

	/** Which volley owns the dim: two can overlap (the scatters and a win), only the last one started may clear it. */
	let volleyToken = 0;

	context.eventEmitter.subscribeOnMount({
		// one press for whatever is going on: the reels stop, a paddle on its way up shows its number
		stopButtonClick: () => {
			context.stateGameDerived.enhancedBoard.stop();
			hurrySeats();
		},
		boardSettle: ({ board }) => context.stateGameDerived.enhancedBoard.settle(board),
		boardShow: () => (show = true),
		boardHide: () => (show = false),
		boardWithAnimateSymbols: async ({ symbolPositions }) => {
			// Everything not in this volley stands down while it plays. Set before
			// the first symbol changes state and cleared in a finally, so an
			// interrupted volley (a new spin, a slam stop) can never leave the
			// board dimmed with nothing lit.
			const token = ++volleyToken;
			context.stateGame.winningCells = symbolPositions.map((position) => ({
				reel: position.reel,
				row: position.row,
			}));
			const getPromises = () =>
				symbolPositions.map(async (position) => {
					const reelSymbol = context.stateGame.board[position.reel].reelState.symbols[position.row];
					if (!reelSymbol) return; // guard against invalid positions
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

			// Each promise waits for the symbol's own oncomplete; a symbol whose component goes away never sends it. The cap
			// is generous (four times the act): it only bounds the damage, it never cuts a volley that is merely slow.
			const WATCHDOG_MS = HOLD_MS * 4;
			try {
				await Promise.race([
					Promise.all(getPromises()),
					new Promise((resolve) => setTimeout(resolve, WATCHDOG_MS)),
				]);
			} finally {
				// Not ours any more: a later volley owns the dim, and something else
				// (setWin putting the big-win banner up) may already have cleared it.
				if (volleyToken === token) context.stateGame.winningCells = [];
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
	<!-- the paying cards (animate) are drawn by BoardWinLayer.svelte, above the seats -->
{/if}
