<script lang="ts" module>
	import type { Container } from 'pixi.js';

	let layer = $state.raw<Container | null>(null);
	/** over the board and its frame, outside the board's mask, in the board's own coordinates */
	export const liftLayer = () => layer;
</script>

<script lang="ts">
	import { onDestroy } from 'svelte';
	import { getContextParent } from 'pixi-svelte';

	/** Where a symbol puts its picture while its act, or its landing at the edge of the board, swings out of its cell (components/SymbolSprite.svelte). */
	const own = getContextParent().parent;
	layer = own;
	onDestroy(() => {
		if (layer === own) layer = null;
	});
</script>
