<script lang="ts">
	// The loader is a cartridge belt: twelve loops, and a round drops into the next one for every twelfth loaded.
	import { Container, Sprite, Text } from 'pixi-svelte';
	import { onMount } from 'svelte';
	import { BODY_FONT } from '../game/fonts';

	const props: { progress: number; label: string; reducedMotion?: boolean; x: number; y: number; width: number } = $props();
	const W = $derived(props.width);
	const H = $derived((W * 169) / 1100);
	const LOOPS = 12;
	// loop centres measured off belt.webp (1100 x 169)
	const loopX = (i: number) => (292 + (950 - 292) * (i / (LOOPS - 1))) / 1100 - 0.5;
	let now = $state(0);
	const since: number[] = [];
	onMount(() => {
		const id = setInterval(() => { now = performance.now(); }, 16);
		return () => clearInterval(id);
	});
	const loaded = $derived(Math.floor((props.progress / 100) * LOOPS + 0.001));
	const rounds = $derived(Array.from({ length: LOOPS }, (_, i) => {
		if (i >= loaded) return null;
		since[i] ??= now;
		const u = props.reducedMotion ? 1 : Math.min(1, (now - since[i]) / 260);
		return { i, drop: (1 - u) ** 2, knock: Math.sin(Math.PI * Math.min(1, u * 1.1)) };
	}));
</script>

<Container x={props.x} y={props.y}>
	<Sprite key="bloomGlow" anchor={0.5} width={W * 1.35} height={H * 3.6} tint={0x140503} alpha={0.72} />
	<!-- the round stands in its loop: the tip above the leather, the belt drawn over the case -->
	{#each rounds as r (r?.i)}
		{#if r}
			<Sprite key="sdBulletUp" anchor={{ x: 0.5, y: 1 }} x={loopX(r.i) * W} y={H * (0.27 - r.drop * 0.9)} width={H * 0.25} height={H * 0.8} alpha={1 - r.drop} />
		{/if}
	{/each}
	<Sprite key="sdBelt" anchor={0.5} width={W} height={H} />
	<Text
		anchor={0.5}
		y={H * 0.92}
		text={`${props.label}  ${Math.round(props.progress)}%`}
		style={{ fontFamily: BODY_FONT, fontSize: 15, fontWeight: '800', letterSpacing: 2.5, fill: 0xffdf9c, dropShadow: { color: 0x000000, alpha: 0.8, blur: 4, angle: Math.PI / 2, distance: 2 } }}
	/>
</Container>
