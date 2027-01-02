<script lang="ts">
	/**
	 * Wings of fire behind the win plate (hand-drawn cels, vk_c_wings): they beat open once when the plate slams in and
	 * once for every tier it climbs; from MEGA up they open again while the plate holds. Stays mounted behind the plate.
	 */
	import { onMount } from 'svelte';
	import { Container } from 'pixi-svelte';
	import Cel from './Cel.svelte';

	const props: { tier: string; width: number; y: number } = $props();
	const SIZE: Record<string, number> = { big: .86, superwin: .94, mega: 1.02, epic: 1.1, max: 1.18 };
	const FRAME_MS = 62, AGAIN_MS = 2800;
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
	const frame = $derived(reduced ? 16 : Math.floor(age / FRAME_MS));
	const w = $derived(props.width * .5 * size);
</script>

<Container y={props.y} eventMode="none">
	{#each [-1, 1] as side (side)}
		<!-- one cell is 232x464 and holds the left wing, its root at the right edge -->
		<Cel key2="vkWings" {frame} x={side * props.width * .2} y={0} width={w} height={w * 2} anchor={{ x: 1, y: .62 }} flip={side > 0} />
	{/each}
</Container>
