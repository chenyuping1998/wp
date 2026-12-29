<script lang="ts">
	import { Container, Sprite } from 'pixi-svelte';
	import type { SymbolName } from '../game/types';
	import { SYMBOL_IDLE } from '../game/symbolIdleMotion';
	import { onBeat } from '../game/drawnTime';

	const props: { name: SymbolName; age: number; size: number } = $props();
	// 12-14 (hand-drawn timing): the marks are drawn on twos from the act's own start and come and go by size
	// (small, full, small); the whole group faded in and out on a sine
	const p = $derived(props.age < 0 ? 0 : Math.min(1, (onBeat(props.age / 1000, 2) * 1000 + 1000 / 24) / SYMBOL_IDLE[props.name].duration));
	const envelope = $derived(props.age < 0 ? 0 : Math.sin(Math.PI * p));
	const size01 = $derived(0.3 + 0.7 * envelope);
	/** three painted glints walking round the gear's teeth; fibres of dust drifting off the rope (painted puff) */
	const gearGlints = $derived([0, 1, 2].map((i) => {
		const a = p * Math.PI * 1.8 + i * 2.1;
		const r = props.size * (0.2 + i * 0.018);
		return { x: Math.cos(a) * r, y: Math.sin(a) * r, s: props.size * 0.09 * (0.7 + 0.3 * Math.sin(p * Math.PI * 4 + i)) };
	}));
	const ropeDust = $derived([0, 1, 2].map((i) => ({
		x: props.size * 0.16 + Math.sin(p * 4 + i) * 7 + i * 4,
		y: props.size * 0.18 + p * (9 + i * 5),
		s: props.size * (0.06 + 0.02 * i),
	})));
</script>

{#if props.age >= 0 && !SYMBOL_IDLE[props.name].frames}
	<Container eventMode="none" visible={p < 1}>
		{#if props.name === 'L1'}
			<!-- A glint travels over the stone's pale fracture; the card stays fixed. -->
			<Sprite key="ttFxSparkle" anchor={0.5} x={props.size * (-0.2 + p * 0.35)} y={props.size * (-0.12 + p * 0.12)} width={props.size * 0.25 * size01} height={props.size * 0.25 * size01} />
		{:else if props.name === 'L2'}
			<!-- Three tiny sparks walk round the exposed brass teeth. -->
			{#each gearGlints as g, i (i)}<Sprite key="ttFxSparkle" anchor={0.5} x={g.x} y={g.y} width={g.s * size01} height={g.s * size01} />{/each}
		{:else if props.name === 'L3'}
			<!-- Fibres and a little dust drift from the loose rope end. -->
			{#each ropeDust as d, i (i)}<Sprite key="ttFxPuff" anchor={0.5} x={d.x} y={d.y} width={d.s * size01} height={d.s * size01} alpha={0.75} />{/each}
		{/if}
	</Container>
{/if}
