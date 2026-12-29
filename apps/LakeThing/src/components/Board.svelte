<script lang="ts" module>
	import type { Position } from '../game/types';

	export type EmitterEventBoard =
		| { type: 'boardShow' }
		| { type: 'boardHide' }
		| {
				type: 'boardWithAnimateSymbols';
				symbolPositions: Position[];
		  };
</script>

<script lang="ts">
	import { stateConfig } from 'state-shared';
	import { waitForResolve } from 'utils-shared/wait';
	import { BoardContext } from 'components-shared';

	import { getContext } from '../game/context';
	import { hurry } from '../game/showClock';
	import { board } from '../game/stateGame.svelte';
	import { HOLD_MS } from '../game/symbolWinMotion';
	import BoardContainer from './BoardContainer.svelte';
	import BoardMask from './BoardMask.svelte';
	import BoardBase from './BoardBase.svelte';
	import GroundLayer from './GroundLayer.svelte';
	import LiftLayer from './LiftLayer.svelte';
	import TeaseLight from './TeaseLight.svelte';

	const context = getContext();

	let show = $state(true);

	/** Which volley owns the dim: two can overlap, only the last one started may clear it. */
	let volleyToken = 0;

	context.eventEmitter.subscribeOnMount({
		// one press: whatever is falling is there, and the rest of this spin runs one column faster (game/showClock.ts)
		stopButtonClick: () => {
			if (stateConfig.jurisdiction?.disabledSlamstop) return;
			board.stop();
			hurry(true);
		},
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
					const reelSymbol = board.cellAt(position);
					if (!reelSymbol) return; // guard against invalid positions
					// Reset to static first to ensure the state transition triggers $effect
					if (reelSymbol.symbolState === 'win') {
						reelSymbol.symbolState = 'static';
						await waitForResolve((resolve) => setTimeout(resolve, 0));
					}
					const done = waitForResolve((resolve) => (reelSymbol.oncomplete = resolve));
					reelSymbol.symbolState = 'win';
					await done;
					// cleared in the meantime: it stays gone
					if (reelSymbol.symbolState === 'win') reelSymbol.symbolState = 'postWinStatic';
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

</script>

{#if show}
	<BoardContext animate={false}>
		<BoardContainer>
			<BoardMask />
			<GroundLayer />
			<TeaseLight />
			<BoardBase />
		</BoardContainer>
		<BoardContainer>
			<LiftLayer />
		</BoardContainer>
	</BoardContext>
	<!-- the paying cards (animate) are drawn by BoardWinLayer.svelte, above the board and unmasked -->
{/if}
