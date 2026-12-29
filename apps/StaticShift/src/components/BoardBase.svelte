<script lang="ts">
	import ReelSymbol from './ReelSymbol.svelte';
	import ReelMotion from './ReelMotion.svelte';
	import { getContext } from '../game/context';

	const context = getContext();
</script>

{#each context.stateGame.board as reel, reelIndex (reelIndex)}
	<!-- each reel in its own container: the speed-measured vertical blur (ReelMotion, 2026-12-14) -->
	<ReelMotion {reelIndex}>
		<!--
			Keyed by the cell's own id (Hairpin Heat review-1211, ported 12-13): unkeyed, every strip exchange in a
			spin handed each cell on screen to another list slot, and its symbol subtree was torn down and mounted
			again for a cell that did not move. Needs keepCellsMounted on the reels (stateGame.svelte.ts).
		-->
		{#each reel.reelState.symbols as reelSymbol (reelSymbol.id)}
			<ReelSymbol {reelIndex} {reelSymbol} />
		{/each}
	</ReelMotion>
{/each}
