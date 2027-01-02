<script lang="ts">
	import { Sprite } from 'pixi-svelte';

	import { SYMBOL_WIDTH, SYMBOL_HEIGHT, CARD_FILL, SYMBOL_CARD } from '../game/constants';

	/** The 62x40 card an object symbol stands on. W is a whole plate of its own and has none. Static: only the object acts. */
	type Props = { name: string; x?: number; y?: number; alpha?: number; tint?: number };
	const props: Props = $props();
	const key = $derived(SYMBOL_CARD[props.name]);
</script>

{#if key}
	<Sprite
		{key}
		anchor={0.5}
		x={props.x ?? 0}
		y={props.y ?? 0}
		width={SYMBOL_WIDTH * CARD_FILL.width}
		height={SYMBOL_HEIGHT * CARD_FILL.height}
		alpha={props.alpha ?? 1}
		tint={props.tint ?? 0xffffff}
	/>
{/if}
