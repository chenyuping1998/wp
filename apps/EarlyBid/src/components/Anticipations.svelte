<script lang="ts">
	import { OnMount } from 'components-shared';

	import { getContext } from '../game/context';
	import ReelTease from './ReelTease.svelte';

	/**
	 * Two catalogues are down: every reel that could bring the third is lit while it turns, one after the other. The
	 * reel's own state decides, so a frame goes out in the moment its reel stops, also when the stop button did it.
	 */
	const context = getContext();
	const teased = $derived(
		context.stateGame.board.filter((reel) => reel.reelState.anticipating && reel.reelState.motion !== 'stopped' && (context.stateGame.anticipation[reel.reelIndex] ?? 0) > 0),
	);
	const last = $derived(teased.at(-1)?.reelIndex ?? -1);
	/** the roll climbs from reel to reel */
	const step = $derived(last < 0 ? 0 : (context.stateGame.anticipation[teased[0].reelIndex] ?? 1) - 1);
	$effect(() => {
		if (last >= 0) context.eventEmitter.broadcast({ type: 'soundLoop', name: 'scatter_tease', fade: 0.2, rate: 1 + 0.04 * step });
	});
</script>

{#if last >= 0}
	<OnMount
		onmount={() => {
			context.eventEmitter.broadcast({ type: 'soundDuck', db: 0, hz: 500 });
			return () => {
				context.eventEmitter.broadcast({ type: 'soundLoopEnd', name: 'scatter_tease', fade: 0.08 });
				context.eventEmitter.broadcast({ type: 'soundRelease', seconds: 0.4 });
			};
		}}
	/>
{/if}

{#each teased as reel (reel.reelIndex)}
	<ReelTease {reel} magnitude={context.stateGame.anticipation[reel.reelIndex] ?? 1} />
{/each}
