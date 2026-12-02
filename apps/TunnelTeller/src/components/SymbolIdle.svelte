<script lang="ts">
	import { Container, Graphics, Sprite } from 'pixi-svelte';
	import type { Graphics as PixiGraphics } from 'pixi.js';
	import { GREY } from '../game/constants';
	import type { SymbolName } from '../game/types';
	import { SYMBOL_IDLE } from '../game/symbolIdleMotion';

	const props: { name: SymbolName; age: number; size: number } = $props();
	const p = $derived(props.age < 0 ? 0 : Math.min(1, props.age / SYMBOL_IDLE[props.name].duration));
	const envelope = $derived(props.age < 0 ? 0 : Math.sin(Math.PI * p));
	const drawGear = (g: PixiGraphics) => {
		g.clear();
		for (let i = 0; i < 3; i++) {
			const a = p * Math.PI * 1.8 + i * 2.1;
			const r = props.size * (0.2 + i * 0.018);
			const x = Math.cos(a) * r;
			const y = Math.sin(a) * r;
			g.moveTo(x - 3, y).lineTo(x + 3, y).moveTo(x, y - 3).lineTo(x, y + 3);
		}
		g.stroke({ color: GREY.glow, width: 2.5, cap: 'round' });
	};
	const drawRope = (g: PixiGraphics) => {
		g.clear();
		for (let i = 0; i < 5; i++) {
			const x = props.size * 0.16 + Math.sin(p * 4 + i) * 7 + i * 2;
			const y = props.size * 0.18 + p * (9 + i * 3);
			g.circle(x, y, 1.3 + (i % 2));
		}
		g.fill({ color: GREY.light, alpha: 0.85 });
	};
</script>

{#if props.age >= 0 && !SYMBOL_IDLE[props.name].frames}
	<Container alpha={envelope} eventMode="none">
		{#if props.name === 'L1'}
			<!-- A glint travels over the stone's pale fracture; the card stays fixed. -->
			<Sprite key="ttFxSparkle" anchor={0.5} x={props.size * (-0.2 + p * 0.35)} y={props.size * (-0.12 + p * 0.12)} width={props.size * 0.25 * (0.65 + envelope * 0.35)} height={props.size * 0.25 * (0.65 + envelope * 0.35)} />
		{:else if props.name === 'L2'}
			<!-- Three tiny sparks walk round the exposed brass teeth. -->
			<Graphics draw={drawGear} />
		{:else if props.name === 'L3'}
			<!-- Fibres and a little dust drift from the loose rope end. -->
			<Graphics draw={drawRope} />
		{/if}
	</Container>
{/if}
