<script lang="ts">
	// The plain scene change: a sandstorm blows across the street and takes the old scene with it.
	import { onMount } from 'svelte';
	import { Container, Graphics } from 'pixi-svelte';
	import { getContext } from '../game/context';
	import DustWall from './DustWall.svelte';

	const props: { oncomplete: () => void; oncover?: () => void } = $props();
	const context = getContext();
	const TOTAL_MS = 1400, COVER_MS = 700;
	let age = $state(0), reduced = $state(false);
	let covered = false, done = false;
	const size = $derived(context.stateLayoutDerived.canvasSizes());
	const fade = $derived(Math.min(1, Math.min(age, TOTAL_MS - age) / 480));
	function cover() { if (!covered) { covered = true; props.oncover?.(); } }
	function complete() { if (done) return; cover(); done = true; props.oncomplete(); }
	onMount(() => {
		reduced = matchMedia('(prefers-reduced-motion: reduce)').matches;
		context.eventEmitter.broadcast({ type: 'soundWheel', cue: 'bandageSweep' });
		const start = performance.now(), speed = reduced ? TOTAL_MS / 220 : 1;
		const id = setInterval(() => {
			age = Math.min(TOTAL_MS, (performance.now() - start) * speed);
			if (age >= COVER_MS) cover();
			if (age >= TOTAL_MS) { clearInterval(id); complete(); }
		}, 16);
		return () => clearInterval(id);
	});
</script>

<Container zIndex={1000}>
	{#if reduced}
		<Graphics draw={(g) => g.clear().rect(0, 0, size.width, size.height).fill({ color: 0x3a1d16, alpha: Math.max(0.001, fade) })} />
	{:else}
		<DustWall w={size.width} h={size.height} p={age / TOTAL_MS} time={age / 1000} />
	{/if}
</Container>
