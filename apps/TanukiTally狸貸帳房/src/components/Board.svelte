<script lang="ts">
	import { BoardContext } from 'components-shared';
	import { Sprite, Rectangle } from 'pixi-svelte';

	import { getContext } from '../game/context';
	import { BOARD_SIZES } from '../game/constants';
	import BoardContainer from './BoardContainer.svelte';
	import BoardMask from './BoardMask.svelte';
	import BoardBase from './BoardBase.svelte';
	import TeaseColumns from './TeaseColumns.svelte';
	import WinBursts from './WinBursts.svelte';
	import ReelDust from './ReelDust.svelte';
	import { teaseLive } from '../game/symbolWin.svelte';

	const context = getContext();
	const boardDim = $derived(context.stateGame.winLit !== null || teaseLive());

	context.eventEmitter.subscribeOnMount({
		stopButtonClick: () => context.stateGameDerived.enhancedBoard.stop(),
		boardSettle: ({ board }) => context.stateGameDerived.enhancedBoard.settle(board),
	});

	context.stateGameDerived.enhancedBoard.readyToSpinEffect();
</script>

<!-- the base board: its wells, the masked reels, then winning cells unmasked on top -->
<BoardContainer>
	<Sprite key="ttBoardWells" width={BOARD_SIZES.width} height={BOARD_SIZES.height} />
	<!-- the wells darken with the cells when a win or the tease dims the board (a round symbol's corners
	     otherwise showed the pale well around it) -->
	<Sprite key="ttBoardWells" width={BOARD_SIZES.width} height={BOARD_SIZES.height} tint={0x77685c} visible={boardDim} />
</BoardContainer>

<BoardContext animate={false}>
	<BoardContainer>
		<BoardMask />
		<BoardBase />
	</BoardContainer>
</BoardContext>

<!-- grit off each reel's floor as it lands (impact.ts), inside the reel window -->
<BoardContainer>
	<ReelDust />
</BoardContainer>

<!-- the two-dynamite tease: over the spinning reels (under them it showed only between the strips) -->
<BoardContainer>
	<TeaseColumns />
</BoardContainer>

<!-- the winners' ray bursts: over the dimmed board, under every winning card; clipped to the cells so a
     top-row burst never reaches the cast standing above the board in portrait -->
<BoardContainer>
	<Rectangle isMask width={BOARD_SIZES.width} height={BOARD_SIZES.height} />
	<WinBursts />
</BoardContainer>

<BoardContext animate={true}>
	<BoardContainer>
		<BoardBase />
	</BoardContainer>
</BoardContext>
