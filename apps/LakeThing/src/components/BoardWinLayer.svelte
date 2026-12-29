<script lang="ts">
	import { BoardContext } from 'components-shared';

	import { getContext } from '../game/context';
	import { winLeaving } from '../game/winLeaving.svelte';
	import BoardBase from './BoardBase.svelte';
	import BoardContainer from './BoardContainer.svelte';
	import WinBursts from './WinBursts.svelte';
	import WinLeaving from './WinLeaving.svelte';

	/** The paying cells, unmasked and above everything else on the board, with their bursts under all of them. */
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
	<BoardContainer>
		{#key winLeaving.now?.id}
			{#if winLeaving.now}
				<WinLeaving leaving={winLeaving.now} />
			{/if}
		{/key}
	</BoardContainer>
{/if}
