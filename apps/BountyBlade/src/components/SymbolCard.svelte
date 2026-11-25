<script lang="ts">
	import { Sprite } from 'pixi-svelte';

	import { SYMBOL_WIDTH, SYMBOL_HEIGHT, CARD_FILL, SYMBOL_CARD } from '../game/constants';

	/**
	 * The framed card a symbol stands on (review 2026-11-18, "Low quality assets":
	 * frameless stickers on a flat navy board). Static: the object art above it
	 * keeps its own idle acts, landing and win motion; the card only follows the
	 * cell's dimming and an optional brighten.
	 */
	type Props = { name: string; x?: number; y?: number; alpha?: number; tint?: number; scale?: number };
	const props: Props = $props();
	const key = $derived(SYMBOL_CARD[props.name]);
</script>

{#if key}
	<Sprite
		{key}
		anchor={0.5}
		x={props.x ?? 0}
		y={props.y ?? 0}
		width={SYMBOL_WIDTH * CARD_FILL.width * (props.scale ?? 1)}
		height={SYMBOL_HEIGHT * CARD_FILL.height * (props.scale ?? 1)}
		alpha={props.alpha ?? 1}
		tint={props.tint ?? 0xffffff}
	/>
{/if}
