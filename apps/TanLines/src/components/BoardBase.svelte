<script lang="ts">
	import ReelStrip from './ReelStrip.svelte';
	import ReelMotion from './ReelMotion.svelte';
	import { getContext } from '../game/context';

	const context = getContext();
</script>

{#each context.stateGame.board as _reel, reelIndex (reelIndex)}
	<ReelMotion {reelIndex}>
		<ReelStrip {reelIndex} />
	</ReelMotion>
{/each}
