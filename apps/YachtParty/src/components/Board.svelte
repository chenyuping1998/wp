<script lang="ts">
	import { BoardContext } from 'components-shared';
	import { Sprite, Rectangle } from 'pixi-svelte';

	import { getContext } from '../game/context';
	import { BOARD_SIZES, DIM_TINT } from '../game/constants';
	import BoardContainer from './BoardContainer.svelte';
	import BoardMask from './BoardMask.svelte';
	import BoardBase from './BoardBase.svelte';
	import TeaseColumns from './TeaseColumns.svelte';
	import RespinCells from './RespinCells.svelte';
	import RespinTrack from './RespinTrack.svelte';
	import PlaqueMissLight from './PlaqueMissLight.svelte';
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
	<Sprite key="ypBoardWells" width={BOARD_SIZES.width} height={BOARD_SIZES.height} />
	<!-- the wells darken by the same tint as the dimmed cells (Symbol.svelte, DIM_TINT) when a win or the
	     tease dims the board; a round symbol's corners otherwise showed the pale well around it -->
	<Sprite key="ypBoardWells" width={BOARD_SIZES.width} height={BOARD_SIZES.height} tint={DIM_TINT} visible={boardDim} />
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

<!-- the two-scatter tease: over the spinning reels (under them it showed only between the strips) -->
<BoardContainer>
	<TeaseColumns />
</BoardContainer>

<!-- the cells spinning on their own (a respin, a reel-in: a little reel each), and a respin's teased reels framed over
     them; under the unmasked layer below, so a held scatter standing 1.2x out of its cell stays over its reel's frame
     as it does over the reel engine's (2026-12-07; until then drawn by YachtFx over everything) -->
<BoardContainer>
	<RespinCells />
	<TeaseColumns respin />
	<!-- the respin track: where the pairs will drop, framed, and the row lamps on the housing's left rope -->
	<RespinTrack />
</BoardContainer>

<!-- a big reply card that got away: the pool of light behind her (unclipped, tier 4's ring reaches past the board) -->
<BoardContainer>
	<PlaqueMissLight />
</BoardContainer>

<BoardContext animate={true}>
	<BoardContainer>
		<BoardBase />
	</BoardContainer>
</BoardContext>

<!-- the paying lines' ropes, over the winning cards and only to each line's last winning reel (12-13, Tunnel 12-11:
     the radial ray bursts under the cards and the ropes knotting through the losing reels are gone). Game.svelte
     keeps the star and the amount on top. Clipped to the cells so nothing reaches the cast above the board in
     portrait. -->
<BoardContainer>
	<Rectangle isMask width={BOARD_SIZES.width} height={BOARD_SIZES.height} />
	<WinLines part="cords" />
</BoardContainer>
