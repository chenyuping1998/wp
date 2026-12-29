<script lang="ts">
	/**
	 * Starts game/textureMemory.ts once the pixi application exists (this component is a child of <App>, which
	 * renders its children only after InitialiseApplication): decoded images are released after their GPU upload and
	 * a 3x phone renders at 2x (house-rules G10, preflight B16; 2026-12-07).
	 */
	import { onMount } from 'svelte';
	import { getContext } from '../game/context';
	import { setTextureMemory, startTextureMemory } from '../game/textureMemory';

	const context = getContext();
	setTextureMemory({ releaseUploadedImages: true, maxResolution: 2 });

	onMount(() => {
		const app = context.stateApp.pixiApplication;
		if (app) startTextureMemory(app);
	});
</script>
