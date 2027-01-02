<script lang="ts">
	import { onMount } from 'svelte';
	import { Graphics } from 'pixi-svelte';
	import type { Graphics as PixiGraphics } from 'pixi.js';

	/**
	 * The dust a weight kicks up as it comes down (a reel on the floor of the board, the figure beside a card): shot out
	 * low to both sides, held up by the air, falling apart. Squares on the grid of dots in the colours of the stone.
	 */
	type Props = {
		x?: number;
		y?: number;
		/** 1 fits a reel */
		scale?: number;
		oncomplete?: () => void;
	};
	const props: Props = $props();
	// one instance is one landing
	// svelte-ignore state_referenced_locally
	const scale = props.scale ?? 1;

	const ALL_MS = 460;
	const DOT = 3.5 * scale;
	const STONE = [0xe7d8bc, 0xd4c4a9, 0xa0918a, 0x747486, 0x535870];
	const puffs = Array.from({ length: 14 }, (_, i) => ({
		side: i % 2 ? 1 : -1,
		/** dots from the middle of the foot, how far out it is shot, how high it gets */
		from: 3 + Math.random() * 11,
		reach: 6 + Math.random() * 17,
		rise: 1 + Math.random() * 6,
		size: 2 + (i % 4),
		late: Math.random() * 50,
	}));

	let t = $state(0);
	onMount(() => {
		const started = performance.now();
		let raf = 0;
		const tick = (now: number) => {
			t = Math.max(0, now - started);
			if (t < ALL_MS) raf = requestAnimationFrame(tick);
			else props.oncomplete?.();
		};
		raf = requestAnimationFrame(tick);
		return () => cancelAnimationFrame(raf);
	});

	const draw = (g: PixiGraphics) => {
		for (const puff of puffs) {
			const p = (t - puff.late) / (ALL_MS - 50);
			if (p <= 0 || p >= 1) continue;
			const out = 1 - (1 - p) ** 3;
			const n = Math.max(1, Math.ceil(puff.size * (1 - p)));
			const x = Math.round(puff.side * (puff.from + puff.reach * out) - n / 2);
			const y = Math.round(-puff.rise * out - n);
			// a square of four dots or more loses its corners
			const cut = n > 3 ? 1 : 0;
			g.rect(x * DOT, (y + cut) * DOT, n * DOT, (n - 2 * cut) * DOT);
			if (cut) g.rect((x + cut) * DOT, y * DOT, (n - 2 * cut) * DOT, n * DOT);
			g.fill(STONE[Math.floor(p * STONE.length)]);
		}
	};
</script>

{#if t < ALL_MS}
	<Graphics x={props.x ?? 0} y={props.y ?? 0} {draw} />
{/if}
