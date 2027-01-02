<script lang="ts">
	import { onMount } from 'svelte';
	import { Container, Sprite } from 'pixi-svelte';

	// a Scatter (or a big win) launches: two tyre-spark sprays kick back from the foot, low and flat, under a flat flash
	const props: { x?: number; y?: number; scale?: number; delay?: number; flavour?: 'gold' | 'jungle'; oncomplete?: () => void } = $props();
	let t = $state(-1), reduced = $state(false);
	const scale = $derived(props.scale ?? 1);
	onMount(() => {
		reduced = matchMedia('(prefers-reduced-motion: reduce)').matches;
		const start = performance.now() + (props.delay ?? 0);
		const timer = setInterval(() => {
			t = Math.min(1, (performance.now() - start) / 850);
			if (t >= 1) { clearInterval(timer); props.oncomplete?.(); }
		}, 24);
		return () => clearInterval(timer);
	});
	const SPARKS = Array.from({ length: 16 }, (_, i) => ({ s: Math.sin(i * 41.7) * 0.5 + 0.5, dir: i % 2 ? 1 : -1 }));
	const sparks = $derived(
		reduced || t < 0 || t >= 1 ? [] : SPARKS.map(({ s, dir }) => ({
			dir,
			x: dir * (24 + (60 + 110 * s) * (1 - (1 - t) ** 2)),
			y: 46 - (16 + 46 * s) * Math.sin(Math.PI * Math.min(1, t * 1.1)),
			length: (34 + 40 * s) * (1 - t) + 2,
			hot: s > 0.6,
		})),
	);
</script>

<Container x={props.x ?? 0} y={props.y ?? 0} {scale}>
	{#if t >= 0 && t < 1}
		<Sprite key="fxGlow" anchor={0.5} y={44} width={250 * (0.5 + 0.5 * t)} height={64} tint={0xff7a1a} alpha={0.6 * (1 - t)} blendMode="add" />
		{#each sparks as spark, i (i)}
			<Container x={spark.x} y={spark.y} rotation={-0.18 * spark.dir} scale={{ x: spark.dir, y: 1 }}>
				<Sprite key="hlLightTrail" anchor={{ x: 1, y: 0.5 }} width={spark.length} height={9} tint={spark.hot ? 0xfff0dc : 0xff8a26} alpha={Math.min(1, (1 - t) * 2)} blendMode="add" />
			</Container>
		{/each}
	{/if}
</Container>
