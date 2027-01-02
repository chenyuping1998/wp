<script lang="ts">
	import { Sprite } from 'pixi-svelte';

	import { SYMBOL_WIDTH, SYMBOL_HEIGHT, SYMBOL_CARD } from '../game/constants';

	/**
	 * The niche a symbol stands in (design/build_board.py). It stays as it is while the symbol above it moves; it only
	 * follows the cell's dimming and an optional brighten.
	 */
	type Props = { name: string; x?: number; y?: number; alpha?: number; tint?: number; scale?: number; hidden?: boolean };
	const props: Props = $props();
	const key = $derived(SYMBOL_CARD[props.name]);
</script>

<!-- CAR has none, and still this sprite is there, hidden: one that mounts later goes on top of its siblings.
     The cell is re-used for the next symbol, whose card then covered it: an empty cell (12-25, after the free games). -->
<Sprite
	key={key ?? 'lkCellLow'}
	visible={key !== undefined && !props.hidden}
	anchor={0.5}
	x={props.x ?? 0}
	y={props.y ?? 0}
	width={SYMBOL_WIDTH * (props.scale ?? 1)}
	height={SYMBOL_HEIGHT * (props.scale ?? 1)}
	alpha={props.alpha ?? 1}
	tint={props.tint ?? 0xffffff}
/>
