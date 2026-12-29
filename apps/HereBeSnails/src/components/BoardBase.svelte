<script lang="ts">
	import { board } from '../game/stateGame.svelte';
	import ReelSymbol from './ReelSymbol.svelte';
</script>

{#each board.reels as reel (reel.reelIndex)}
	<!-- keyed: a cell that stays on the board through a tumble keeps its component -->
	{#each reel.reelState.symbols as reelSymbol (reelSymbol.id)}
		<ReelSymbol reelIndex={reel.reelIndex} {reelSymbol} />
	{/each}
{/each}
