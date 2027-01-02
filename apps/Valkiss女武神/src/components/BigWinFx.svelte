<script lang="ts">
	// Behind the win plaque (VALKISS, 2026-12-27): daylight stands up behind it and feathers rock slowly down past it on
	// both sides. A higher tier lets more of them fall; nothing flickers and nothing spins.
	import { Container, Sprite } from 'pixi-svelte';
	import { onMount } from 'svelte';

	const props: { x?: number; y?: number; radius?: number; intensity?: number } = $props();
	const radius = $derived(props.radius ?? 520);
	const power = $derived(Math.min(2, props.intensity ?? 1));
	let clock = $state(0), still = $state(false);
	onMount(() => {
		still = matchMedia('(prefers-reduced-motion: reduce)').matches;
		const start = performance.now();
		const timer = setInterval(() => { if (!document.hidden) clock = (performance.now() - start) / 1000; }, 16);
		return () => clearInterval(timer);
	});
	const rise = $derived(still ? 1 : 1 - (1 - Math.min(1, clock / .7)) ** 3);
	const FALL = Array.from({ length: 20 }, (_, i) => ({ side: i % 2 ? 1 : -1, s: Math.sin(i * 78.233) * .5 + .5, q: Math.sin(i * 12.99) * .5 + .5 }));
	const feathers = $derived(FALL.slice(0, Math.round(5 + power * 7)).map((f, i) => {
		const last = 4.2 + 2.6 * f.s, t = still ? f.q : ((clock + f.q * last) / last) % 1, sway = Math.sin(t * 11 + i * 2.1);
		return {
			key: `vkFeather${i % 6}` as 'vkFeather0',
			x: f.side * radius * (.3 + .95 * f.s) + sway * radius * .09, y: radius * (-1 + 1.9 * t - Math.abs(sway) * .03),
			size: radius * (.09 + .08 * f.q), rotation: sway * .6 + i, alpha: Math.min(1, t * 7, (1 - t) * 5) * Math.min(1, clock * 2 + (still ? 1 : 0)),
		};
	}));
</script>

<Container x={props.x ?? 0} y={props.y ?? 0}>
	<Sprite key="fxGlow" anchor={0.5} width={radius * 3.2} height={radius * 2.2} tint={0xf2a03c} alpha={0.26 + power * 0.05} blendMode="add" />
	<Sprite key="vkFan" anchor={{ x: .5, y: 1 }} y={radius * .75} width={radius * 3} height={radius * 1.9 * rise} tint={0xffc070} alpha={(.2 + power * .08) * rise} blendMode="add" />
	{#each feathers as f, i (i)}
		<Sprite key={f.key} anchor={0.5} x={f.x} y={f.y} width={f.size} height={f.size} rotation={f.rotation} alpha={f.alpha} />
	{/each}
</Container>
