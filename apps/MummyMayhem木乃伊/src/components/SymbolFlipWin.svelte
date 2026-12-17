<script lang="ts" module>
	import type { Texture } from 'pixi.js';
	/** The atlas key of a symbol's Blender-rendered win, e.g. H1 -> symWinH1. */
	export const flipWinKey = (symbolName: string) => `symWin${symbolName}`;
	/** True once that symbol's atlas is loaded: the caller falls back to its older win animation otherwise. */
	export const hasFlipWin = (assets: Record<string, unknown> | undefined, symbolName: string) => !!assets?.[flipWinKey(symbolName)];
	/** The between-spins idle act (24 frames, acts_mummy.py MUMMY_IDLE), e.g. H1 -> symIdleH1. */
	export const idleActKey = (symbolName: string) => `symIdle${symbolName}`;
	export const hasIdleAct = (assets: Record<string, unknown> | undefined, symbolName: string) => !!assets?.[idleActKey(symbolName)];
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

	// idle: play the 24-frame idle act instead of the win (not sped up by Turbo: nothing waits on it)
	const props: { symbolName: string; idle?: boolean; oncomplete?: () => void } = $props();
	const app = getContextApp(), parent = getContextParent();
	// 256 px frames (tools/blender-fx/render_acts.py ACT_SIZE=256). A win frame shows 1.5 cells (ACT_VIEW=1.5), so the
	// subject can swell out of its tile over its neighbours; an idle frame stays inside its tile and shows 1.25.
	const FRAMES = props.idle ? 24 : 36, FPS = 24, COLS = 6, FRAME = 256, VIEW = props.idle ? 1.25 : 1.5;

	onMount(() => {
		const atlas = ((app.stateApp.loadedAssets ?? {}) as FlipWinAssets)[(props.idle ? idleActKey : flipWinKey)(props.symbolName)];
		if (!atlas) { props.oncomplete?.(); return; }
		const frames = Array.from({ length: FRAMES }, (_, i) => new PixiTexture({ source: atlas.source, frame: new Rectangle((i % COLS) * FRAME, Math.floor(i / COLS) * FRAME, FRAME, FRAME) }));
		const sprite = new PixiSprite(frames[0]);
		sprite.anchor.set(0.5);
		sprite.setSize(SYMBOL_SIZE * VIEW);
		parent.addToParent(sprite);
		// in-betweens: the next frame is laid over the current one at the fraction of the way to it, so the 24 fps
		// render plays smoothly on a 60 Hz screen instead of stepping (2026-11-15)
		const tween = new PixiSprite(frames[0]);
		tween.anchor.set(0.5); tween.setSize(SYMBOL_SIZE * VIEW); tween.alpha = 0;
		parent.addToParent(tween);
		// Turbo is read once, as the move starts, like every other win animation here.
		const speed = props.idle ? 1 : winTimeScale(), start = performance.now();
		let finished = false;
		const update = () => {
			const exact = ((performance.now() - start) / 1000) * FPS * speed, frame = Math.floor(exact);
			sprite.texture = frames[Math.min(FRAMES - 1, frame)];
			if (frame + 1 < FRAMES) { tween.texture = frames[frame + 1]; tween.alpha = exact - frame; } else tween.alpha = 0;
			if (frame >= FRAMES && !finished) { finished = true; props.oncomplete?.(); }
		};
		const ticker = app.stateApp.pixiApplication!.ticker;
		ticker.add(update);
		return () => { ticker.remove(update); sprite.destroy(); tween.destroy(); for (const texture of frames) texture.destroy(false); };
	});
</script>
