<script lang="ts">
	// Behind the win plaque (HOT LAP, 2026-12-22): a long exposure of traffic. Soft light trails run out from behind the
	// plaque to both sides, warm heads one way and red tails the other. Higher tiers bring more lanes, not more flicker.
	import { stateGame } from '../game/stateGame.svelte';
	import { Container, Sprite } from 'pixi-svelte';
	import { onMount } from 'svelte';

	const props: { x?: number; y?: number; radius?: number; intensity?: number } = $props();
	const radius = $derived(props.radius ?? 520);
	const power = $derived(Math.min(2, props.intensity ?? 1));
	let clock = $state(0), still = $state(false);
	onMount(() => {
		still = matchMedia('(prefers-reduced-motion: reduce)').matches;
		const start = performance.now();
		let raf=0;
		const tick = (now:number) => {
			if (!document.hidden) clock = Math.max(0,now-start)/1000;
			raf=requestAnimationFrame(tick);
		};
		if(!still) raf=requestAnimationFrame(tick);
		return () => cancelAnimationFrame(raf);
	});

	const LANES = Array.from({ length: 22 }, (_, i) => ({
		y: Math.sin(i * 12.9898) * 0.62,
		seed: Math.sin(i * 78.233) * 0.5 + 0.5,
		side: i % 2 ? 1 : -1,
	}));
	const trails = $derived(
		LANES.slice(0, Math.round(10 + power * 6)).map(({ y, seed, side }) => {
			const t = still ? 0.45 : (clock / (1.7 + seed * 1.4) + seed) % 1;
			const head = radius * (0.25 + 2.6 * t**1.48), length = Math.min(head - radius * 0.1, radius * (0.8 + seed * 0.7));
			const near = y * radius * 0.55, slope = (y * radius * 0.55 * t) / head;
			return {
				x: side * head, y: near + slope * head, length, side,
				rotation: Math.atan(slope) * side,
				// nearer lanes are thicker and a little brighter: that is what gives the road its depth
				height: radius * (0.045 + 0.06 * seed) * (0.6 + 0.6 * t),
				alpha: Math.sin(Math.PI * Math.min(1, t * 1.1)) ** 0.8 * (0.55 + 0.4 * seed),
			};
		}),
	);
</script>

<Container x={props.x ?? 0} y={props.y ?? 0}>
	<Sprite key="fxGlow" anchor={0.5} width={radius * 3.6} height={radius * 1.7} tint={stateGame.hostess === 'jade' ? 0x45b5ff : 0xff7a1a} alpha={0.22 + power * 0.05} blendMode="add" />
	{#each trails as trail, i (i)}
		<Container x={trail.x} y={trail.y} rotation={trail.rotation} scale={{ x: trail.side, y: 1 }}>
			<Sprite key="hlLightTrail" anchor={{ x: 1, y: 0.5 }} width={trail.length} height={trail.height} tint={trail.side > 0 ? 0xff3a28 : 0xffb870} alpha={trail.alpha} blendMode="add" />
			<Sprite key="hlLightTrail" anchor={{ x: 1, y: 0.5 }} width={trail.length * 0.35} height={trail.height * 0.5} tint={trail.side > 0 ? 0xffb8a4 : 0xffffff} alpha={trail.alpha * 0.8} blendMode="add" />
		</Container>
	{/each}
</Container>
