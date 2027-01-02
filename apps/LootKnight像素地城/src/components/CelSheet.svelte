<script lang="ts">
	// A CelLayer (game/celLayer.ts) in this place of the tree, handed to `onlayer` for as long as it is there.
	import { onMount } from 'svelte';
	import type { Texture } from 'pixi.js';
	import { getContextApp, getContextParent } from 'pixi-svelte';
	import { CelLayer } from '../game/celLayer';
	import { BOARD_ART_DOT } from '../game/constants';

	const props: { onlayer: (layer: CelLayer | undefined) => void } = $props();
	const app = getContextApp();
	const layer = new CelLayer((key) => app.stateApp.loadedAssets?.[key] as Texture | undefined, BOARD_ART_DOT);
	getContextParent().addToParent(layer);
	props.onlayer(layer);
	onMount(() => () => props.onlayer(undefined));
</script>
