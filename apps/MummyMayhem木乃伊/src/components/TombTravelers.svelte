<script lang="ts">
	import { Graphics } from 'pixi-svelte';
	import type { Graphics as PixiGraphics } from 'pixi.js';
	import { onMount } from 'svelte';

	// Sand from the lintel: a thin stream of grains for a few seconds, then
	// nothing for a long while. (The scarabs that cross the floor are sprites
	// now: SceneLife.svelte, rendered in Blender.) Plate space is 1920x1080.
	const props: { x: number; y: number; width: number; height: number; mode: 'base' | 'feature' | 'hold'; active: boolean } = $props();
	let t = $state(0), reduced = false;
	onMount(() => {
		reduced = matchMedia('(prefers-reduced-motion: reduce)').matches;
		let raf = 0;
		const start = performance.now();
		const tick = (now: number) => { if (props.active && !document.hidden) t = (now - start) / 1000; raf = requestAnimationFrame(tick); };
		raf = requestAnimationFrame(tick);
		return () => cancelAnimationFrame(raf);
	});
	function draw(g: PixiGraphics) {
		g.clear();
		if (!props.active || reduced) return;
		const sand = (t + 9) % 31;
		if (sand >= 3.4) return;
		const strength = Math.sin((Math.PI * sand) / 3.4) ** 0.6, x0 = props.mode === 'feature' ? 1492 : 388;
		for (let i = 0; i < 26; i++) {
			const phase = (sand * 1.9 + i * 0.137) % 1, y = 96 + phase * phase * 560, x = x0 + Math.sin(i * 12.9) * 5 + Math.sin(sand * 3 + i) * 1.5;
			g.rect(x, y, 2 + (i % 3), 5 + phase * 9).fill({ color: 0xe9c98a, alpha: 0.55 * strength * (1 - phase * 0.6) });
		}
		g.ellipse(x0, 664, 26 * strength, 5 * strength).fill({ color: 0xe9c98a, alpha: 0.3 * strength });
	}
</script>

<Graphics x={props.x} y={props.y} scale={{ x: props.width / 1920, y: props.height / 1080 }} {draw} />
