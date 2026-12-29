<script lang="ts">
	import ReelSymbol from './ReelSymbol.svelte';
	import ReelMotion from './ReelMotion.svelte';
	import { getContext } from '../game/context';

	const context = getContext();
</script>

{#each context.stateGame.board as reel, reelIndex (reelIndex)}
	<ReelMotion {reelIndex}>
		<!--
			Keyed by the cell's own id (review-1211): unkeyed, every strip exchange in a spin handed each cell on
			screen to another list slot, and its symbol subtree was torn down and mounted again for a cell that did
			not move (the ~100 ms frame as the reels reach full speed). A stopped board still gets fresh instances
			when it starts moving: game/createBountyReel.svelte.ts renewKeysAtRest.
		-->
		{#each reel.reelState.symbols as reelSymbol (reelSymbol.id)}
			<ReelSymbol {reelIndex} {reelSymbol} />
		{/each}
	</ReelMotion>
{/each}
