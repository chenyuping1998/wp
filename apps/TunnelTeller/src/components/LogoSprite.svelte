<script lang="ts">
	/** The corner logo with a glint running across it every few seconds (2026-12-04: the portrait screens have
	 *  almost no free backdrop left, so the logo carries one of their moving things). */
	import { Container, Sprite } from 'pixi-svelte';
	import { clock } from '../game/clock.svelte';
	import { beatPos, onBeat } from '../game/drawnTime';
	const props: { x: number; y: number; width: number; height: number } = $props();
	// 12-14 (hand-drawn timing): the glint is drawn on twos (sampled in the middle of each drawing) and turns a step with each
	const u = $derived(((onBeat(clock.now / 1000, 2) + 1 / 24) % 7.3) / 0.9);
	const g = $derived(u <= 0 || u >= 1 ? 0 : Math.sin(Math.PI * u) ** 1.5);
</script>

<Container x={props.x} y={props.y}>
	<Sprite key="ttLogo" width={props.width} height={props.height} />
	{#if g > 0}
		<Sprite key="ttBgGlint1" anchor={0.5} x={props.width * (0.08 + 0.84 * u)} y={props.height * 0.28} width={props.height * 0.5 * g} height={props.height * 0.5 * g} rotation={beatPos(u * 0.9, 2) * 0.25} />
	{/if}
</Container>
