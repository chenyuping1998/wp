<script lang="ts">
	import { BoardContext } from 'components-shared';
	import { Container } from 'pixi-svelte';

	import { getContext } from '../game/context';
	import BoardBase from './BoardBase.svelte';
	import BoardContainer from './BoardContainer.svelte';
	import WinBursts from './WinBursts.svelte';
	import WinCards from './WinCards.svelte';
	import WinLinePaths from './WinLinePaths.svelte';

	/**
	 * The paying cells, unmasked and above the seats, from the back to the front: bursts, cards, pay lines, pictures. The
	 * amounts lie over all of it (WinLines.svelte).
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
		<Container><WinBursts /></Container>
		<Container><WinCards /></Container>
		<Container><WinLinePaths /></Container>
	</BoardContainer>
	<BoardContext animate={true}>
		<BoardContainer>
			<BoardBase />
		</BoardContainer>
	</BoardContext>
{/if}
