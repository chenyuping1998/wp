<script lang="ts" module>
	import type { RawSymbol, Position } from '../game/types';

	export type EmitterEventBoard =
		| { type: 'boardSettle'; board: RawSymbol[][] }
		| { type: 'boardShow' }
		| { type: 'boardHide' }
		| { type: 'boardWinAnimCancel' }
		| { type: 'boardWithAnimateSymbols'; symbolPositions: Position[] };
</script>

<script lang="ts">
	import { waitForResolve, waitForTimeout } from 'utils-shared/wait';
	import { BoardContext } from 'components-shared';

	import { getContext } from '../game/context';
	import BoardContainer from './BoardContainer.svelte';
	import BoardMask from './BoardMask.svelte';
	import BoardBase from './BoardBase.svelte';
	import BoardFrame from './BoardFrame.svelte';
	import WinScrim from './WinScrim.svelte';
	import CellBadges from './CellBadges.svelte';
	import WinLines from './WinLines.svelte';
	import BeaconAnticipation from './BeaconAnticipation.svelte';

	const context = getContext();

	// A win symbol stays lit at least this long, and a lost completion can never
	// hold the round for more than the upper bound.
	const WIN_ANIM_MAX_MS = 2600;

	let show = $state(true);
	// Bumped only by boardWinAnimCancel (every new round): a win pass still
	// resolving puts its symbols back instead of writing over the next spin.
	let animCancelToken = 0;

	context.eventEmitter.subscribeOnMount({
		stopButtonClick: () => context.stateGameDerived.enhancedBoard.stop(),
		boardSettle: ({ board }) => context.stateGameDerived.enhancedBoard.settle(board),
		boardShow: () => (show = true),
		boardHide: () => (show = false),
		boardWinAnimCancel: () => {
			animCancelToken += 1;
		},
		boardWithAnimateSymbols: async ({ symbolPositions }) => {
			const mine = animCancelToken;
			await Promise.all(
				symbolPositions.map(async (position) => {
					const reelSymbol = context.stateGame.board[position.reel]?.reelState.symbols[position.row];
					if (!reelSymbol) return;
					if (reelSymbol.symbolState === 'win') {
						reelSymbol.symbolState = 'static';
						await waitForResolve((resolve) => setTimeout(resolve, 0));
						if (mine !== animCancelToken) return;
					}
					reelSymbol.symbolState = 'win';
					await Promise.race([
						waitForResolve((resolve) => (reelSymbol.oncomplete = resolve)),
						waitForTimeout(WIN_ANIM_MAX_MS),
					]);
					if (mine === animCancelToken) reelSymbol.symbolState = 'postWinStatic';
				}),
			);
		},
	});

	context.stateGameDerived.enhancedBoard.readyToSpinEffect();
</script>

{#if show}
	<BoardContainer>
		<BoardFrame layer="back" />
	</BoardContainer>

	<BoardContext animate={false}>
		<BoardContainer>
			<BoardMask />
			<BoardBase />
		</BoardContainer>
	</BoardContext>

	<!-- between the resting symbols and the winning ones -->
	<BoardContainer>
		<WinScrim />
	</BoardContainer>

	<BoardContext animate={true}>
		<BoardContainer>
			<BoardBase />
		</BoardContainer>
	</BoardContext>

	<BoardContainer>
		<WinLines />
		<CellBadges />
		<BeaconAnticipation />
		<BoardFrame layer="front" />
	</BoardContainer>
{/if}
