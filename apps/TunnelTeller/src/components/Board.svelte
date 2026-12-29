<script lang="ts">
	import { BoardContext } from 'components-shared';
	import { Sprite, Rectangle } from 'pixi-svelte';

	import { getContext } from '../game/context';
	import { BOARD_SIZES } from '../game/constants';
	import BoardContainer from './BoardContainer.svelte';
	import BoardMask from './BoardMask.svelte';
	import BoardFrame from './BoardFrame.svelte';
	import BoardBase from './BoardBase.svelte';
	import TeaseColumns from './TeaseColumns.svelte';
	import WinLines from './WinLines.svelte';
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
	<!-- the wells darken with the cells when a win or the tease dims the board -->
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

<!-- the housing lies over the reels' edge and under the winning cells (12-24: under the wells, its timber and
     corners were cut off by their straight edge) -->
<BoardFrame />

<BoardContext animate={true}>
	<BoardContainer>
		<BoardBase />
	</BoardContainer>
</BoardContext>

<!-- the paying lines' fuse cords, over the winning cards (12-11, Stone picked B: under the cards they all but
     vanished; thinner than v22 and only to each line's last winning reel, so they no longer knot into a net; the ray
     bursts that sat under the cards are gone). Game.svelte keeps the spark and the amount on top. Clipped to the
     cells so nothing reaches the cast above the board in portrait. -->
<BoardContainer>
	<Rectangle isMask width={BOARD_SIZES.width} height={BOARD_SIZES.height} />
	<WinLines part="cords" />
</BoardContainer>

