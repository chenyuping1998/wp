<script lang="ts">
	import { onMount } from 'svelte';
	import { BaseSprite, getContextApp } from 'pixi-svelte';
	import type { Texture } from 'pixi.js';
	import { cutFrames, FLIPBOOKS } from '../game/flipbook';

	const { y, width }: { y: number; width: number } = $props();
	const app = getContextApp();
	const spec = FLIPBOOKS.winAmountFlare;
	let frames = $state.raw<Texture[]>([]);
	let frame = $state(0);

	onMount(() => {
		frames = cutFrames(app.stateApp.loadedAssets?.winFxAmountFlare as Texture | undefined, spec);
		if (!frames.length) return;
		const ticker = app.stateApp.pixiApplication!.ticker;
		const start = performance.now();
		const update = () => {
			frame = Math.floor((performance.now() - start) * spec.fps / 1000);
			if (frame >= frames.length) ticker.remove(update);
		};
		ticker.add(update);
		return () => {
			ticker.remove(update);
			for (const texture of frames) texture.destroy(false);
		};
	});
</script>

{#if frames[frame]}
	<BaseSprite texture={frames[frame]} anchor={.5} {y} {width} height={width / 4}
		tint={0xffa65d} alpha={.80} blendMode="add" />
{/if}
