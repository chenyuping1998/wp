<script lang="ts">
	import { onMount } from 'svelte';
	import { Container, Graphics } from 'pixi-svelte';

	import { BOARD_ART_DOT as U } from '../game/constants';

	// Reel stop: a few square chips of steel dust kicked out low along the floor, in whole art px.
	type Props = {
		x?: number;
		y?: number;
		oncomplete?: () => void;
	};

	const props: Props = $props();

	const DURATION = 360;
	const DUST_COLORS = [0xa3b0cd, 0xc8c3cc, 0x596b83];

	type Puff = { angle: number; speed: number; size: number; color: number };

	const puffs: Puff[] = Array.from({ length: 8 }, (_, i) => {
		const side = i % 2 === 0 ? 1 : -1;
		return {
			angle: -Math.PI / 2 + side * (0.75 + Math.random() * 0.65),
			speed: 120 + Math.random() * 110,
			size: 2 + Math.floor(Math.random() * 2),
			color: DUST_COLORS[i % DUST_COLORS.length],
		};
	});

	let t = $state(0);

	onMount(() => {
		let raf = 0;
		let start = 0;
		const tick = (now: number) => {
			if (!start) start = now;
			t = Math.min(1, (now - start) / DURATION);
			if (t >= 1) {
				props.oncomplete?.();
				return;
			}
			raf = requestAnimationFrame(tick);
		};
		raf = requestAnimationFrame(tick);
		return () => cancelAnimationFrame(raf);
	});

	const easeOut = (p: number) => 1 - (1 - p) ** 3;

	const puffState = (puff: Puff) => {
		const dist = puff.speed * easeOut(t) * 0.32;
		return {
			x: Math.cos(puff.angle) * dist,
			// the floor blocks downward motion: clamp above the impact line
			y: Math.min(0, Math.sin(puff.angle) * dist) - 4,
			dots: Math.max(1, Math.round(puff.size * (1 - t * 0.7))),
		};
	};
</script>

<Container x={props.x ?? 0} y={props.y ?? 0}>
	{#if t < 1}
		<Graphics draw={(g) => {
			g.clear();
			for (const puff of puffs) {
				const { x, y, dots } = puffState(puff);
				g.rect(Math.round(x / U) * U, Math.round(y / U) * U, dots * U, dots * U).fill(puff.color);
			}
		}} />
	{/if}
</Container>
