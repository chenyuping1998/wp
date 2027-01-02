<script lang="ts">
	import { onMount } from 'svelte';
	import { OnMount } from 'components-shared';
	import { SECOND } from 'constants-shared/time';

	import { getContext } from '../game/context';
	import { castCue } from '../game/stateGame.svelte';
	import { reelRect } from '../game/featureStage';
	import FlameFrame from './FlameFrame.svelte';
	import BoardContainer from './BoardContainer.svelte';

	/**
	 * Reel flame frames (SPEC §2.5). A reel is framed while it is teased (two
	 * scatters down: the engine arms each later reel as the one before it stops,
	 * so they light ONE AT A TIME) or, on a SLASH SPIN, from the start
	 * (stateGame.teaseFrames, all five). A reel's frame goes out when it stops.
	 * Frame: a gold band with two lights running round it, a lap to the bar the reel takes (game/runningLight.ts).
	 */
	const context = getContext();

	const framed = $derived(
		context.stateGame.board.map(
			(reel, i) =>
				(context.stateGame.teaseFrames[i] || reel.reelState.anticipating) && reel.reelState.motion !== 'stopped',
		),
	);
	const teasing = $derived(context.stateGame.board.some((reel) => reel.reelState.anticipating && reel.reelState.motion !== 'stopped'));

	let t = $state(0);
	onMount(() => {
		let raf = 0;
		const start = performance.now();
		const tick = (now: number) => {
			t = (now - start) / 1000;
			raf = requestAnimationFrame(tick);
		};
		raf = requestAnimationFrame(tick);
		return () => cancelAnimationFrame(raf);
	});

</script>

{#if teasing}
	<OnMount
		onmount={() => {
			context.eventEmitter.broadcast({ type: 'soundLoop', name: 'sfx_anticipation' });
			context.eventEmitter.broadcast({ type: 'soundFade', name: 'sfx_anticipation', from: 0, to: 1, duration: SECOND });
			context.eventEmitter.broadcast({ type: 'soundMusicDuck' });
			// the side character watches from the second scatter on; the reveal
			// handler lets go once the reels have stopped (no-op while already watching)
			castCue('watch');
			context.eventEmitter.broadcast({ type: 'soundVoice', cue: 'tease', delay: 180 });
			return () => {
				context.eventEmitter.broadcast({ type: 'soundStop', name: 'sfx_anticipation' });
				context.eventEmitter.broadcast({ type: 'soundMusicRelease' });
			};
		}}
	/>
{/if}

<BoardContainer>
	{#each framed as on, i}
		{#if on}
			<FlameFrame rect={reelRect(i)} t={t + i * 0.37} />
		{/if}
	{/each}
</BoardContainer>
