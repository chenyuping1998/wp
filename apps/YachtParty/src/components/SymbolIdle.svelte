<script lang="ts">
	/**
	 * The lows' own small idle (house rule C1: every symbol acts on its own clock; C1b keeps the royals out of
	 * drawn acts). Ahoy Sweetheart's lows are the five royals A K Q J 10 on navy cards: a painted sparkle
	 * (ypSparkle) runs along each letter's stroke and twinkles where it leaves, a different path per letter so
	 * a row of them never moves in step. The card itself stays fixed. 12-06: replaces the source app's
	 * stone / gear / rope overlays.
	 */
	import { Container, Sprite } from 'pixi-svelte';
	import type { SymbolName } from '../game/types';
	import { SYMBOL_IDLE } from '../game/symbolIdleMotion';
	import { CARD_ART_ZOOM } from '../game/constants';

	const props: { name: SymbolName; age: number; size: number } = $props();
	const p = $derived(props.age < 0 ? 0 : Math.min(1, props.age / SYMBOL_IDLE[props.name].duration));
	const envelope = $derived(props.age < 0 ? 0 : Math.sin(Math.PI * p));
	/** each letter's stroke, as fractions of the tile from its centre: where the sparkle starts and ends */
	// measured on the Josefin Sans letters (12-06 re-typeset, house rule E4)
	const PATHS: Partial<Record<SymbolName, [number, number, number, number]>> = {
		L1: [-0.15, 0.13, 0, -0.22], // A: up the left leg to the apex
		L2: [-0.11, -0.21, -0.11, 0.13], // K: down the stem
		L3: [-0.12, -0.17, 0.17, 0.13], // Q: across the bowl to the tail
		L4: [0.03, -0.21, -0.05, 0.2], // J: down the stem into the hook
		L5: [-0.15, -0.15, 0.17, 0.1], // 10: across the two figures
	};
	// the letters were measured on the ringed cards; the cards are CARD_ART_ZOOM larger since 12-23
	const path = $derived(PATHS[props.name]?.map((v) => v * CARD_ART_ZOOM) as [number, number, number, number] | undefined);
	const e = $derived(p < 0.5 ? 2 * p * p : 1 - (-2 * p + 2) ** 2 / 2);
	const run = $derived(path ? { x: props.size * (path[0] + (path[2] - path[0]) * e), y: props.size * (path[1] + (path[3] - path[1]) * e) } : null);
	/** the twinkle where the run ends, over its last third */
	const tw = $derived(Math.max(0, (p - 0.62) / 0.38));
</script>

{#if props.age >= 0 && !SYMBOL_IDLE[props.name].frames && run && path}
	<Container alpha={envelope} eventMode="none">
		<Sprite key="ypSparkle" anchor={0.5} x={run.x} y={run.y} rotation={p * 2.4} width={props.size * 0.2 * (0.7 + envelope * 0.3)} height={props.size * 0.2 * (0.7 + envelope * 0.3)} />
		{#if tw > 0}
			<Sprite key="ypSparkle" anchor={0.5} x={props.size * path[2]} y={props.size * path[3]} rotation={-tw} width={props.size * 0.3 * Math.sin(Math.PI * tw)} height={props.size * 0.3 * Math.sin(Math.PI * tw)} />
		{/if}
	</Container>
{/if}
