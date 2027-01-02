<script lang="ts">
	import { onMount } from 'svelte';
	import { Container, Sprite } from 'pixi-svelte';
	import { stateUi } from 'state-shared';

	import BoardContainer from './BoardContainer.svelte';
	import { BOARD_ART_DOT as U } from '../game/constants';
	import { getContext } from '../game/context';
	import { musicClock, delayTo } from '../game/musicClock';

	/**
	 * The night, over the board: ten bulbs on the frame's top edge, two to a reel. One comes on with every free spin and
	 * the tenth turns to the sun when the dawn breaks. Free games only.
	 */
	const context = getContext();
	const total = $derived(Math.max(1, stateUi.freeSpinCounterTotal || 10));
	const lit = $derived(stateUi.freeSpinCounterCurrent);
	const show = $derived(context.stateGame.gameType === 'freegame');

	let now = $state(0);
	let litAt = $state(0);
	let last = 0;
	// one more part of the night's music with every spin
	$effect(() => {
		if (show) context.eventEmitter.broadcast({ type: 'soundNightLayers', layers: Math.max(1, Math.min(10, Math.ceil((lit / total) * 10))) });
	});
	$effect(() => {
		if (lit > last) {
			// on the next eighth of the night's music
			litAt = musicClock.next(0, 2);
			context.eventEmitter.broadcast({ type: 'soundCue', name: 'night_on', volume: 0.55, rate: 2 ** (Math.min(9, lit - 1) / 12), delay: delayTo(litAt) });
		}
		last = lit;
	});
	onMount(() => {
		let raf = 0;
		const tick = (t: number) => {
			if (show) now = t;
			raf = requestAnimationFrame(tick);
		};
		raf = requestAnimationFrame(tick);
		return () => cancelAnimationFrame(raf);
	});
	/** the bulb that has just come on swings one dot each way and stops */
	const SWING = [0, 1, 1, 0, -1, -1, 0, 1, 0, -1, 0];
	const swing = $derived(SWING[Math.floor((now - litAt) / 70)] ?? 0);
	const keyOf = (i: number) => (i >= lit ? 'zsNightOff' : context.stateGame.dawnBroke && i === total - 1 ? 'zsNightDawn' : 'zsNightOn');
</script>

{#if show}
	<BoardContainer>
		<Container zIndex={40} y={-15 * U}>
			{#each Array.from({ length: total }, (_, i) => i) as i (i)}
				<Sprite key={keyOf(i)} anchor={0.5} x={Math.round((320 / total) * (i + 0.5) + (i === lit - 1 ? swing : 0)) * U} scale={U} />
			{/each}
		</Container>
	</BoardContainer>
{/if}
