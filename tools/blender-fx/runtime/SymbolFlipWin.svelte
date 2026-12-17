<script lang="ts" module>
	import type { Texture } from 'pixi.js';
	/** The atlas key of a symbol's Blender-rendered win, e.g. H1 -> symWinH1. */
	export const flipWinKey = (symbolName: string) => `symWin${symbolName}`;
	/** True once that symbol's atlas is loaded: the caller falls back to its older win animation otherwise. */
	export const hasFlipWin = (assets: Record<string, unknown> | undefined, symbolName: string) => !!assets?.[flipWinKey(symbolName)];
	export type FlipWinAssets = Record<string, Texture>;
</script>

<script lang="ts">
	// A symbol's win, played from frames rendered in Blender out of the symbol's own layers
	// (wp/tools/blender-fx/render_symbol.py): the subject comes out of its tile toward the camera in real
	// perspective, the tile tips behind it, the shadow slides, a highlight crosses. 36 frames at 24 fps = the
	// 1.5 s win gesture; the last frame is the still symbol, so the hand-back does not jump.
	// Source of truth: wp/tools/blender-fx/runtime/.
	import { onMount } from 'svelte';
	import { getContextApp, getContextParent } from 'pixi-svelte';
	import { Rectangle, Sprite as PixiSprite, Texture as PixiTexture } from 'pixi.js';
	import { SYMBOL_SIZE } from '../game/constants';
	import { winTimeScale } from '../game/timeScale';

	const props: { symbolName: string; oncomplete?: () => void } = $props();
	const app = getContextApp(), parent = getContextParent();
	const FRAMES = 36, FPS = 24, COLS = 6, FRAME = 192, VIEW = 1.25;      // each frame shows 1.25 cells

	onMount(() => {
		const atlas = ((app.stateApp.loadedAssets ?? {}) as FlipWinAssets)[flipWinKey(props.symbolName)];
		if (!atlas) { props.oncomplete?.(); return; }
		const frames = Array.from({ length: FRAMES }, (_, i) => new PixiTexture({ source: atlas.source, frame: new Rectangle((i % COLS) * FRAME, Math.floor(i / COLS) * FRAME, FRAME, FRAME) }));
		const sprite = new PixiSprite(frames[0]);
		sprite.anchor.set(0.5);
		sprite.setSize(SYMBOL_SIZE * VIEW);
		parent.addToParent(sprite);
		// Turbo is read once, as the move starts, like every other win animation here.
		const speed = winTimeScale(), start = performance.now();
		let finished = false;
		const update = () => {
			const frame = Math.floor(((performance.now() - start) / 1000) * FPS * speed);
			sprite.texture = frames[Math.min(FRAMES - 1, frame)];
			if (frame >= FRAMES && !finished) { finished = true; props.oncomplete?.(); }
		};
		const ticker = app.stateApp.pixiApplication!.ticker;
		ticker.add(update);
		return () => { ticker.remove(update); sprite.destroy(); for (const texture of frames) texture.destroy(false); };
	});
</script>
