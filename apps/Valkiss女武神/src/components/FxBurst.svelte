<script lang="ts">
	import { onMount } from 'svelte';
	import { Container, Graphics, Sprite } from 'pixi-svelte';
	import type { Graphics as PixiGraphics } from 'pixi.js';

	// a Scatter (or a big win) opens like a door on daylight: a fan of light stands up behind it and sparks from the hinge fall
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
	function draw(g: PixiGraphics) {
		g.clear();
		if (reduced || t < 0) return;
		for (let i = 0; i < 12; i++) {
			const s = Math.sin(i * 57.3) * 0.5 + 0.5, dir = i % 2 ? 1 : -1, vx = dir * (30 + 90 * s);
			const x = vx * t, y = 20 - (120 + 70 * s) * t + 210 * t * t, k = 0.045;
			g.moveTo(x, y).lineTo(x - vx * k, y + (120 + 70 * s - 420 * t) * k).stroke({ color: t < 0.4 ? 0xfff0c8 : 0xf0903a, width: 2.6 * (1 - t * 0.6), alpha: Math.min(1, (1 - t) * 2), cap: 'round' });
		}
	}
</script>

<Container x={props.x ?? 0} y={props.y ?? 0} {scale}>
	{#if t >= 0 && t < 1}
		<Sprite key="vkFan" anchor={{ x: 0.5, y: 1 }} y={54} width={170} height={190 * (1 - (1 - t) ** 3)} tint={0xffb45a} alpha={0.75 * Math.sin(Math.PI * Math.min(1, t * 1.15))} blendMode="add" />
		<Graphics {draw} />
	{/if}
</Container>
