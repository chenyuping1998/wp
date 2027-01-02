<script lang="ts">
	import { onMount } from 'svelte';
	import { Container, Graphics, Sprite } from 'pixi-svelte';
	import type { Graphics as PixiGraphics } from 'pixi.js';

	import { SYMBOL_HEIGHT, SYMBOL_WIDTH } from '../game/constants';

	/**
	 * A heavy blow on the beat (the scatters of a trigger, the count of the free games, their total, a win level): a
	 * flash of dithered light for three steps, and embers struck out of it that slow down, fall and cool from white to
	 * dark red. Squares on a grid of dots, like everything else here. 12-25: it was two vector rings and soft stars.
	 */
	type Props = {
		x?: number;
		y?: number;
		/** 1 fits one symbol cell */
		scale?: number;
		oncomplete?: () => void;
	};
	const props: Props = $props();
	// one instance is one blow
	// svelte-ignore state_referenced_locally
	const scale = props.scale ?? 1;

	const ALL_MS = 760;
	const FLASH_MS = 40;
	const FLASH = [0.9, 0.55, 0.25];
	/** the game's palette, hot to cold */
	const HEAT = [0xfff0d2, 0xffce73, 0xe6a64b, 0xed713e, 0xd34242, 0x9c263d];
	const DOT = 3.5 * Math.max(1, scale * 0.9);
	const COUNT = 30;
	const embers = Array.from({ length: COUNT }, (_, i) => ({
		angle: ((i + Math.random() * 0.8) / COUNT) * Math.PI * 2,
		/** how far the air lets it go, board units */
		reach: (42 + Math.random() * 100) * scale,
		size: 1 + (i % 3),
		life: 360 + Math.random() * 400,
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
		const square = (ember: (typeof embers)[number], ms: number, size: number, heat: number) => {
			const s = ms / 1000;
			const out = ember.reach * (1 - Math.exp(-6 * s));
			const x = Math.round((Math.cos(ember.angle) * out) / DOT - size / 2);
			const y = Math.round((Math.sin(ember.angle) * out + 170 * scale * s * s) / DOT - size / 2);
			g.rect(x * DOT, y * DOT, size * DOT, size * DOT).fill(HEAT[Math.min(HEAT.length - 1, heat)]);
		};
		for (const ember of embers) {
			const p = t / ember.life;
			if (p <= 0 || p >= 1) continue;
			const heat = Math.floor(p * HEAT.length);
			const size = Math.max(1, Math.ceil(ember.size * (1 - p * 0.8)));
			// a streak behind it while it is fast
			if (t < 260 && t > 30) square(ember, t - 30, Math.max(1, size - 1), heat + 2);
			square(ember, t, size, heat);
		}
	};
</script>

<Container x={props.x ?? 0} y={props.y ?? 0}>
	{#if t < FLASH_MS * FLASH.length}
		<Sprite
			key="lkCardLight"
			anchor={0.5}
			width={SYMBOL_WIDTH * 1.2 * scale}
			height={SYMBOL_HEIGHT * 1.2 * scale}
			tint={HEAT[1]}
			alpha={FLASH[Math.floor(t / FLASH_MS)]}
			blendMode="add"
		/>
	{/if}
	{#if t < ALL_MS}
		<Graphics {draw} />
	{/if}
</Container>
