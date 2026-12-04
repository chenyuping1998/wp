<script lang="ts">
	/** The corner logo with a glint running across it every few seconds (2026-12-04: the portrait screens have
	 *  almost no free backdrop left, so the logo carries one of their moving things). */
	import { Container, Sprite } from 'pixi-svelte';
	import { clock } from '../game/clock.svelte';
	const props: { x: number; y: number; width: number; height: number } = $props();
	const u = $derived(((clock.now / 1000) % 7.3) / 0.9);
	const g = $derived(u <= 0 || u >= 1 ? 0 : Math.sin(Math.PI * u) ** 1.5);
</script>

<Container x={props.x} y={props.y}>
	<Sprite key="ttLogo" width={props.width} height={props.height} />
	{#if g > 0}
		<Sprite key="ttBgGlint1" anchor={0.5} x={props.width * (0.08 + 0.84 * u)} y={props.height * 0.28} width={props.height * 0.5 * g} height={props.height * 0.5 * g} rotation={u * 3} />
	{/if}
</Container>
