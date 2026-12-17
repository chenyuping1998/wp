<script lang="ts" module>
	/** The atlas key of a symbol's win overlay, e.g. H1 -> symOverlayH1. */
	export const overlayKey = (symbolName: string) => `symOverlay${symbolName}`;
</script>

<script lang="ts">
	// What the mesh win act PRODUCES, rendered in Blender and drawn over it (wp/tools/blender-fx/render_overlay_fx.py):
	// sound waves, paint mist, light running round an edge, fizz, vapour, arcs... 36 frames at 24 fps from the moment
	// the act starts, 1.25 cells across, add-blended on top of the performing symbol. Purely decorative: the mesh act
	// still owns the timing and calls oncomplete.
	import { onMount } from 'svelte';
	import { getContextApp, getContextParent } from 'pixi-svelte';
	import { Rectangle, Sprite as PixiSprite, Texture as PixiTexture } from 'pixi.js';
	import { SYMBOL_SIZE } from '../game/constants';
	import { winTimeScale } from '../game/timeScale';

	const props: { symbolName: string } = $props();
	const app = getContextApp(), parent = getContextParent();
	const FRAMES = 36, FPS = 24, COLS = 6, FRAME = 192, VIEW = 1.25;

	onMount(() => {
		const atlas = (app.stateApp.loadedAssets ?? {})[overlayKey(props.symbolName)] as PixiTexture | undefined;
		if (!atlas) return;
		const frames = Array.from({ length: FRAMES }, (_, i) => new PixiTexture({ source: atlas.source, frame: new Rectangle((i % COLS) * FRAME, Math.floor(i / COLS) * FRAME, FRAME, FRAME) }));
		const sprite = new PixiSprite(frames[0]);
		sprite.anchor.set(0.5); sprite.setSize(SYMBOL_SIZE * VIEW); sprite.blendMode = 'add'; sprite.eventMode = 'none';
		parent.parent.addChild(sprite);          // next to the mesh act's root, added after it: on top
		const speed = winTimeScale(), start = performance.now();
		const update = () => {
			const frame = Math.floor(((performance.now() - start) / 1000) * FPS * speed);
			sprite.visible = frame < FRAMES;
			sprite.texture = frames[Math.min(FRAMES - 1, frame)];
		};
		const ticker = app.stateApp.pixiApplication!.ticker;
		ticker.add(update);
		return () => { ticker.remove(update); sprite.destroy(); for (const t of frames) t.destroy(false); };
	});
</script>
