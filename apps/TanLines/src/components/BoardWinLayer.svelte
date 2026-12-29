<script lang="ts">
	import { BoardContext } from 'components-shared';

	import { getContext } from '../game/context';
	import BoardBase from './BoardBase.svelte';
	import BoardContainer from './BoardContainer.svelte';
	import WinBursts from './WinBursts.svelte';

	/**
	 * The paying 1x1 cards, unmasked, mounted ABOVE the merged blocks (Game.svelte). Inside Board.svelte this layer sat under
	 * Blocks: a paying card next to a big one sprang up and lost its edge behind it (film 12-22, book 452). A cell that lies
	 * under a block draws nothing here (SymbolWinAnim `underBlock`): the block plays that win itself.
	 */
	const context = getContext();
	let show = $state(true);
	context.eventEmitter.subscribeOnMount({
		boardShow: () => (show = true),
		boardHide: () => (show = false),
	});
</script>

{#if show}
	<BoardContainer>
		<WinBursts />
	</BoardContainer>
	<BoardContext animate={true}>
		<BoardContainer>
			<BoardBase />
		</BoardContainer>
	</BoardContext>
{/if}
