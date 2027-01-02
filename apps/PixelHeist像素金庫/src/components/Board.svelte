<script lang="ts" module>
	import type { RawSymbol, Position } from '../game/types';

	export type EmitterEventBoard =
		| { type: 'boardSettle'; board: RawSymbol[][] }
		| { type: 'boardShow' }
		| { type: 'boardHide' }
		| { type: 'reelBrake'; reel: number; teased: boolean }
		| { type: 'crewStrike'; skill: 'key' | 'dynamite' | 'collect'; targets: Position[] }
		/** the strike goes on from the cells just paid to the next symbol's, reaching the first of them at `at` (performance.now()) */
		| { type: 'crewChain'; from: Position[]; targets: Position[]; at: number }
		| {
				type: 'boardWithAnimateSymbols';
				symbolPositions: Position[];
				/** cells that stay lit with them (the wins said just before) */
				lit?: Position[];
		  };
</script>

<script lang="ts">
	import { waitForResolve } from 'utils-shared/wait';
	import { BoardContext } from 'components-shared';

	import { getContext } from '../game/context';
	import { HOLD_MS } from '../game/symbolFrameAct';
	import BoardContainer from './BoardContainer.svelte';
	import BoardMask from './BoardMask.svelte';
	import BoardBase from './BoardBase.svelte';

	const context = getContext();

	let show = $state(true);

	let volleyToken = 0;

	context.eventEmitter.subscribeOnMount({
		stopButtonClick: () => context.stateGameDerived.enhancedBoard.stop(),
		boardSettle: ({ board }) => context.stateGameDerived.enhancedBoard.settle(board),
		boardShow: () => (show = true),
		boardHide: () => (show = false),
		boardWithAnimateSymbols: async ({ symbolPositions, lit }) => {
			const token = ++volleyToken;
			context.stateGame.winningCells = [...(lit ?? []), ...symbolPositions].map((position) => ({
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

			const WATCHDOG_MS = HOLD_MS * 4;
			try {
				await Promise.race([
					Promise.all(getPromises()),
					new Promise((resolve) => setTimeout(resolve, WATCHDOG_MS)),
				]);
			} finally {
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

	<BoardContext animate={true}>
		<BoardContainer>
			<BoardBase />
		</BoardContainer>
	</BoardContext>
{/if}
