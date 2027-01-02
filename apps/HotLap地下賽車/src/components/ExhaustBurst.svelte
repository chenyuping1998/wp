<script lang="ts">
	/**
	 * Backfire behind the win plate: two exhaust flames shoot out left and right (hand-drawn cels, hl_exhaust).
	 * One bang when the plate slams in and one for every tier it climbs; from MEGA up the engine fires again while the
	 * plate holds. Stays mounted behind the plate, so nothing has to be re-inserted under it.
	 */
	import { onMount } from 'svelte';
	import { Container } from 'pixi-svelte';
	import Cel from './Cel.svelte';

	const props: { tier: string; width: number; y: number } = $props();
	const SIZE: Record<string, number> = { big: .86, superwin: .94, mega: 1.02, epic: 1.1, max: 1.18 };
	const FRAME_MS = 46, AGAIN_MS = 2300;
	const size = $derived(SIZE[props.tier] ?? 1);
	const repeats = $derived(props.tier === 'mega' || props.tier === 'epic' || props.tier === 'max');
	let now = $state(0), firedAt = $state(0), reduced = $state(false);
	onMount(() => {
		reduced = matchMedia('(prefers-reduced-motion: reduce)').matches;
		const clock = setInterval(() => { now = performance.now(); }, 16);
		return () => clearInterval(clock);
	});
	$effect(() => { void props.tier; now = firedAt = performance.now(); });
	const age = $derived(repeats ? (now - firedAt) % AGAIN_MS : now - firedAt);
	// the right pipe answers a frame later than the left
	const frame = (side: number) => reduced ? 16 : Math.floor((age - (side > 0 ? FRAME_MS : 0)) / FRAME_MS);
	const w = $derived(props.width * .5 * size);
</script>

<Container y={props.y} eventMode="none">
	{#each [-1, 1] as side (side)}
		<!-- cell 250x336, the pipe mouth sits at (.904, .63) -->
		<Cel key2="hlExhaust" frame={frame(side)} x={side * props.width * .37} y={0} width={w} height={w * 336 / 250}
			anchor={{ x: .904, y: .63 }} flip={side > 0} />
	{/each}
</Container>
