<script lang="ts">
	// ImpactDust's Blender version: the same 20-frame sand fan the mummy cat kicks up when he lands
	// (fxDust, wp/tools/blender-fx/render_light.py), thrown once along the floor at a reel stop or a Scatter
	// landing. Real rolling sand instead of eight tinted dots. Placed by ImpactDust at the impact point.
	import { onMount } from 'svelte';
	import { getContextApp, getContextParent } from 'pixi-svelte';
	import { Sprite as PixiSprite, type Texture } from 'pixi.js';
	import { FLIPBOOKS, cutFrames } from '../game/flipbook';

	const props: { width: number; oncomplete?: () => void } = $props();
	const app = getContextApp(), parent = getContextParent();

	onMount(() => {
		const frames = cutFrames(((app.stateApp.loadedAssets ?? {}) as Record<string, Texture>).fxDust, FLIPBOOKS.dust);
		if (!frames.length) { props.oncomplete?.(); return; }
		const sprite = new PixiSprite(frames[0]);
		sprite.anchor.set(0.5, 0.86);                  // the floor line of the render
		sprite.width = props.width; sprite.height = props.width / 2;
		sprite.tint = 0xe2d2ad; sprite.alpha = 0.75;
		parent.addToParent(sprite);
		const start = performance.now();
		let finished = false;
		const update = () => {
			const frame = Math.floor(((performance.now() - start) / 1000) * FLIPBOOKS.dust.fps);
			if (frame >= frames.length) {
				sprite.visible = false;
				if (!finished) { finished = true; props.oncomplete?.(); }
				return;
			}
			sprite.texture = frames[frame];
		};
		const ticker = app.stateApp.pixiApplication!.ticker;
		ticker.add(update);
		return () => { ticker.remove(update); for (const texture of frames) texture.destroy(false); sprite.destroy(); };
	});
</script>
