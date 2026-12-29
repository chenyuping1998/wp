<script lang="ts">
	import { Sprite } from 'pixi-svelte';

	import { SYMBOL_SIZE } from '../game/constants';
	import type { getSymbolInfo } from '../game/utils';

	/**
	 * One symbol's resting picture (its act is components/SymbolWarp.svelte). With `overlayTint` it draws the same picture once
	 * more as light. Everything that moves a symbol (landing, win, idle) is outside of this.
	 */
	type Props = {
		symbolInfo: ReturnType<typeof getSymbolInfo>;
		overlayTint?: number;
		overlayAlpha?: number;
	};
	const props: Props = $props();

	const key = $derived(props.symbolInfo.assetKey);
	const width = $derived(SYMBOL_SIZE * props.symbolInfo.sizeRatios.width);
	const height = $derived(SYMBOL_SIZE * props.symbolInfo.sizeRatios.height);
	const overlay = $derived((props.overlayAlpha ?? 0) > 0.01);
</script>

{#if overlay}
	<Sprite anchor={0.5} {key} {width} {height} tint={props.overlayTint} alpha={props.overlayAlpha} blendMode="add" />
{:else}
	<!-- a flat print shadow: it lifts the picture off its cell -->
	<Sprite anchor={0.5} {key} {width} {height} x={2} y={4} tint={0x2b211c} alpha={0.22} />
	<Sprite anchor={0.5} {key} {width} {height} />
{/if}
