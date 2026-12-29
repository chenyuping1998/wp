<script lang="ts" module>
	import { RenderLayer, type ContainerChild, type IRenderLayer } from 'pixi.js';

	let layer = $state.raw<IRenderLayer | null>(null);
	/** under every picture on the board, inside the board's mask */
	export const groundLayer = () => layer;
</script>

<script lang="ts">
	import { onDestroy } from 'svelte';
	import { getContextParent } from 'pixi-svelte';

	/**
	 * The grounds of the cells that are not paying are drawn here, all of them before the first picture; each stays where it is, in
	 * its own cell (components/SymbolSprite.svelte). Drawn cell by cell, the ground of one cuts off what its neighbour swings over it.
	 */
	const own = new RenderLayer();
	// its type leaves out what a layer has no use for; it is a container like any other
	getContextParent().addToParent(own as unknown as ContainerChild);
	layer = own;
	onDestroy(() => {
		if (layer === own) layer = null;
	});
</script>
