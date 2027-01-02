<script lang="ts">
	// Reel-stop impact: a flat puff of street dust off the foot of the reel. Weight landing, not a celebration.
	import { onMount } from 'svelte';
	import Cel from './Cel.svelte';
	import { SYMBOL_SIZE } from '../game/constants';

	const props: { x?: number; y?: number; oncomplete?: () => void } = $props();
	const MS = 420;
	const flip = Math.random() < 0.5;
	let t = $state(0);
	onMount(() => {
		let raf = 0;
		const start = performance.now();
		const tick = (now: number) => {
			t = (now - start) / MS;
			if (t >= 1) { props.oncomplete?.(); return; }
			raf = requestAnimationFrame(tick);
		};
		raf = requestAnimationFrame(tick);
		return () => cancelAnimationFrame(raf);
	});
</script>

<Cel key="sdDustLand" t={Math.max(0, t)} anchor={{ x: 0.5, y: 0.86 }} x={props.x ?? 0} y={(props.y ?? 0) + SYMBOL_SIZE * 0.08} width={SYMBOL_SIZE * 1.15} height={SYMBOL_SIZE * 0.5} {flip} alpha={0.6} />
