<script lang="ts">
	// Compact contact accents, kept under this legacy component name. No smoke.
	// Fishnet Fatale 12-13: two painted chrome sparkles (dragonArt/glint.webp, cut from the burst pieces) flash either
	// side of where a tumbled column lands and slide out a little; they were a code ellipse and two tick lines (A21).
	import { onMount } from 'svelte';
	import { Container, Sprite } from 'pixi-svelte';
	type Props = { x?: number; y?: number; durationMs?: number; oncomplete?: () => void };
	const props: Props = $props(); let t = $state(0);
	onMount(() => {
		const duration = props.durationMs ?? 135, start = performance.now(); let raf = 0, done = false;
		const finish = () => { if (!done) { done = true; t = 1; props.oncomplete?.(); } };
		const tick = (now: number) => { if (done) return; t = Math.min(1, (now - start) / duration); if (t < 1) raf = requestAnimationFrame(tick); else finish(); };
		raf = requestAnimationFrame(tick); const fallback = setTimeout(finish, duration + 100);
		return () => { done = true; cancelAnimationFrame(raf); clearTimeout(fallback); };
	});
	// up fast, down slower; a quarter turn over the life
	const bloom = $derived(t < 0.3 ? t / 0.3 : (1 - t) / 0.7);
</script>
<Container x={props.x ?? 0} y={props.y ?? 0}>
	{#each [-1, 1] as side (side)}
		<Sprite
			key="fnGlint"
			anchor={0.5}
			x={side * (16 + t * 18)}
			y={-2 - t * 4}
			width={10 + 16 * bloom}
			height={10 + 16 * bloom}
			rotation={side * t * 0.8}
			alpha={Math.min(1, 1.3 * bloom) * 0.85}
		/>
	{/each}
</Container>
