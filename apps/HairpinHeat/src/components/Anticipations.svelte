<script lang="ts">
	import { onMount, untrack } from 'svelte';
	import { OnMount } from 'components-shared';
	import { SECOND } from 'constants-shared/time';

	import { getContext } from '../game/context';
	import { reelRect } from '../game/featureStage';
	import { stateSuperChance, SUPER_TEASE } from '../game/superChance.svelte';
	import FlameFrame from './FlameFrame.svelte';
	import BoardContainer from './BoardContainer.svelte';

	/**
	 * Reel flame frames (SPEC §2.5). A reel is framed while it is teased (two
	 * scatters down: the engine arms each later reel as the one before it stops,
	 * so they light ONE AT A TIME) or, on a SLASH SPIN, from the start
	 * (stateGame.teaseFrames, all five). A reel's frame goes out when it stops.
	 * Frame: the old-gold-and-cream racing kerb with sparks (FlameFrame.svelte / flameFrame.ts, 1123D).
	 * 12-09 B2: a reel teased with three SCATTERs already down chases SUPER free games (stateSuperChance, set by the
	 * reveal handler from the book's board): its frame is the gold chequered kerb (variant 'chequer') and, while it
	 * spins, the tease bed glides up to SUPER_TEASE.rate (soundLoopRetune; back to 1 if an ordinary reel follows).
	 */
	const context = getContext();

	const framed = $derived(
		context.stateGame.board.map(
			(reel, i) =>
				(context.stateGame.teaseFrames[i] || reel.reelState.anticipating) && reel.reelState.motion !== 'stopped',
		),
	);
	const teasing = $derived(context.stateGame.board.some((reel) => reel.reelState.anticipating && reel.reelState.motion !== 'stopped'));
	/** 12-09 B2: the reel being teased right now is a SUPER chance */
	const superTeasing = $derived(
		context.stateGame.board.some(
			(reel, i) => stateSuperChance.reels[i] && reel.reelState.anticipating && reel.reelState.motion !== 'stopped',
		),
	);
	const teaseRate = $derived(superTeasing ? SUPER_TEASE.rate : 1);
	// the bed is started at the rate of the moment (OnMount below) and bent as the teased reel changes; a retune
	// of a bed that is not playing yet is a no-op, so either order of the two is right
	let bedRate = 1;
	$effect(() => {
		const rate = teaseRate;
		const on = teasing;
		untrack(() => {
			if (!on) {
				bedRate = 1;
				return;
			}
			if (rate === bedRate) return;
			bedRate = rate;
			context.eventEmitter.broadcast({ type: 'soundLoopRetune', name: 'sfx_anticipation', rate, glide: SUPER_TEASE.glide });
		});
	});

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
			context.eventEmitter.broadcast({ type: 'soundLoop', name: 'sfx_anticipation', rate: teaseRate });
			context.eventEmitter.broadcast({ type: 'soundFade', name: 'sfx_anticipation', from: 0, to: 1, duration: SECOND });
			context.eventEmitter.broadcast({ type: 'soundMusicDuck' });
			// the side character reaches for its goggles from the second scatter on and holds (12-09 B1); the
			// reveal handler cues teaseMiss when nothing came of it, a trigger / retrigger carries the move on
			context.stateGame.castReaction = { kind: 'tease', seq: context.stateGame.castReaction.seq + 1 };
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
			{#if stateSuperChance.reels[i]}
				<FlameFrame rect={reelRect(i)} t={t + i * 0.37} strength={1.1} variant="chequer" />
			{:else}
				<FlameFrame rect={reelRect(i)} t={t + i * 0.37} strength={1.1} />
			{/if}
		{/if}
	{/each}
</BoardContainer>
