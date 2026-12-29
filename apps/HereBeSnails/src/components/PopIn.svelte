<script lang="ts">
	import { onMount, type Snippet } from 'svelte';
	import { Container } from 'pixi-svelte';

	import { overshoot } from '../game/animate';
	import { centreOf, type Rect } from '../game/marginLayout';

	/** A plate that is put down on the page: small, too large, right. Its children draw in canvas px. */
	const props: { box: Rect; delay?: number; children: Snippet } = $props();
	const TIME = 0.32;
	let t = $state(0);
	onMount(() => {
		const start = performance.now();
		let raf = requestAnimationFrame(function tick(now) {
			t = Math.max(0, now - start) / 1000;
			if (t < TIME + (props.delay ?? 0)) raf = requestAnimationFrame(tick);
		});
		return () => cancelAnimationFrame(raf);
	});
	const u = $derived(Math.min(1, Math.max(0, t - (props.delay ?? 0)) / TIME));
	const land = overshoot(1.8);
	const centre = $derived(centreOf(props.box));
</script>

<Container x={centre.x} y={centre.y} pivot={centre} scale={u <= 0 ? 0 : 0.4 + 0.6 * land(u)} alpha={Math.min(1, u * 4)}>
	{@render props.children()}
</Container>
