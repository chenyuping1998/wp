<script lang="ts">
	import { BoardContext } from 'components-shared';
	import { Sprite } from 'pixi-svelte';

	import { getContext } from '../game/context';
	import { BOARD_SIZES } from '../game/constants';
	import BoardContainer from './BoardContainer.svelte';
	import BoardMask from './BoardMask.svelte';
	import BoardBase from './BoardBase.svelte';
	import TeaseColumns from './TeaseColumns.svelte';

	const context = getContext();

	context.eventEmitter.subscribeOnMount({
		stopButtonClick: () => context.stateGameDerived.enhancedBoard.stop(),
		boardSettle: ({ board }) => context.stateGameDerived.enhancedBoard.settle(board),
	});

	context.stateGameDerived.enhancedBoard.readyToSpinEffect();
</script>

<!-- the base board: its wells, the masked reels, then winning cells unmasked on top -->
<BoardContainer>
	<Sprite key="ttBoardWells" width={BOARD_SIZES.width} height={BOARD_SIZES.height} />
	<TeaseColumns />
</BoardContainer>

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
