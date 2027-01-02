<script lang="ts">
	import { Container, Sprite } from 'pixi-svelte';

	import { SYMBOL_WIDTH, SYMBOL_HEIGHT, CARD_FILL, SYMBOL_CARD } from '../game/constants';

	/**
	 * The 60x44 card an object symbol stands on: purple under the high symbols, night blue under the low ones.
	 * W and the vaults are whole tiles of their own and have none. Static: only the object on it acts.
	 */
	type Props = { name: string; x?: number; y?: number; alpha?: number; tint?: number };
	const props: Props = $props();
	const key = $derived(SYMBOL_CARD[props.name]);
</script>

<!-- Keep this layer mounted even for full tiles. A new card created when
     returning from the vault otherwise lands above the existing artwork. -->
<Container label="loot-card">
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
</Container>
