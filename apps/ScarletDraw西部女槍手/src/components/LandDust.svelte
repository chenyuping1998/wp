<script lang="ts">
	// Dust thrown out along the floor when the character lands: 20 frames rendered in Blender
	// (wp/tools/blender-fx/render_light.py), played once each time `trigger` changes.
	// Source of truth: wp/tools/blender-fx/runtime/. Mount it BEFORE the character so it sits behind the feet.
	import { onMount } from 'svelte';
	import { getContextApp, getContextParent } from 'pixi-svelte';
	import { Sprite as PixiSprite, type Texture } from 'pixi.js';
	import { FLIPBOOKS, cutFrames } from '../game/flipbook';

	const props: { trigger: number; x: number; y: number; width: number; tint?: number; zIndex?: number } = $props();
	const app = getContextApp(), parent = getContextParent();

	onMount(() => {
		const frames = cutFrames(((app.stateApp.loadedAssets ?? {}) as Record<string, Texture>).fxDust, FLIPBOOKS.dust);
		if (!frames.length) return;
		const sprite = new PixiSprite();
		sprite.anchor.set(0.5, 0.86);                  // the floor line of the render
		sprite.visible = false; sprite.zIndex = props.zIndex ?? 0;
		parent.addToParent(sprite);
		let seen = props.trigger, startedAt = -1;
		const update = () => {
			if (props.trigger !== seen) { seen = props.trigger; startedAt = performance.now(); }
			const frame = startedAt < 0 ? -1 : Math.floor(((performance.now() - startedAt) / 1000) * FLIPBOOKS.dust.fps);
			sprite.visible = frame >= 0 && frame < frames.length;
			if (!sprite.visible) return;
			sprite.texture = frames[frame];
			sprite.position.set(props.x, props.y);
			sprite.width = props.width; sprite.height = props.width / 2;
			sprite.tint = props.tint ?? 0xd9ccb6; sprite.alpha = 0.7;
		};
		const ticker = app.stateApp.pixiApplication!.ticker;
		ticker.add(update);
		return () => { ticker.remove(update); for (const texture of frames) texture.destroy(false); sprite.destroy(); };
	});
</script>
