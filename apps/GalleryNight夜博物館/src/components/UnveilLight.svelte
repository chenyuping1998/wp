<script lang="ts">
	/** Puts the conversion's light and gold leaf (game/unveilLight.ts) into the board, over its cells; WildTransfer conducts it. */
	import { onDestroy } from 'svelte';
	import { Container, type Texture } from 'pixi.js';
	import { getContextApp, getContextParent } from 'pixi-svelte';

	import { UnveilLight } from '../game/unveilLight';

	const app = getContextApp();
	const parent = getContextParent();
	const root = new Container({ label: 'gn-unveil-light' });
	parent.addToParent(root);
	export const light = new UnveilLight(root, () => (app.stateApp.loadedAssets as Record<string, unknown> | undefined)?.fxGlow as Texture | undefined);
	onDestroy(() => {
		light.destroy();
		root.destroy({ children: true });
	});
</script>
