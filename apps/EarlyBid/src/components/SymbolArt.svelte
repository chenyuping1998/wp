<script lang="ts">
	import { SYMBOL_SIZE } from '../game/constants';
	import type { getSymbolInfo } from '../game/utils';
	import type { ActDraw } from '../game/symbolWarp';
	import WarpSprite from './WarpSprite.svelte';

	/**
	 * One symbol's picture, or the drawing of its act that is due, bent toward the next one: they are swapped, never blended.
	 * With `overlayTint` it draws the same picture once more as light. Everything that moves a symbol as a whole (landing,
	 * win, idle) is outside of this; `bend` leans it over from its foot.
	 */
	type Props = {
		symbolInfo: ReturnType<typeof getSymbolInfo>;
		overlayTint?: number;
		overlayAlpha?: number;
		act?: ActDraw | null;
		bend?: number;
	};
	const props: Props = $props();

	const key = $derived(props.act?.key ?? props.symbolInfo.assetKey);
	const scale = $derived(props.act?.scale ?? 1);
	const width = $derived(SYMBOL_SIZE * props.symbolInfo.sizeRatios.width * scale);
	const height = $derived(SYMBOL_SIZE * props.symbolInfo.sizeRatios.height * scale);
	const overlay = $derived((props.overlayAlpha ?? 0) > 0.01);
	const warp = $derived(props.act?.warp ?? null);
	const bend = $derived(props.bend ?? 0);
</script>

{#if overlay}
	<WarpSprite {key} {width} {height} {warp} {bend} tint={props.overlayTint} alpha={props.overlayAlpha} blendMode="add" />
{:else}
	<!-- a flat print shadow: it lifts the picture off its cell -->
	<WarpSprite {key} {width} {height} {warp} {bend} x={2} y={4} tint={0x2b211c} alpha={0.22} />
	<WarpSprite {key} {width} {height} {warp} {bend} />
{/if}
