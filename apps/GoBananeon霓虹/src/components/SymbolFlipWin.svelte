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
	import { musicAnchor, musicAt } from '../game/beatClock';

	/** play rate and start delay that put the act's beats (every 0.5 s) on the bed's beats; neutral with no bed */
	const actSync = () => {
		const a = musicAnchor();
		if (!a) return { rate: 1, waitMs: 0 };
		const m = musicAt(performance.now(), a.scene, a);
		const half = m.beatMs / 2, into = (m.phase * m.beatMs) % half;
		return { rate: 500 / m.beatMs, waitMs: into < 24 ? 0 : half - into };
	};

	const props: { symbolName: string; oncomplete?: () => void } = $props();
	const app = getContextApp(), parent = getContextParent();
	// 256 px frames showing 1.5 cells (ACT_SIZE=256 ACT_VIEW=1.5 ACT_BREAKOUT=1, 2026-11-15, after Mummy / Volt): the
	// subject swells out of its tile over its neighbours (the winning tiles are drawn on the board's top layer)
	const FRAMES = 36, FPS = 24, COLS = 6, FRAME = 256, VIEW = 1.5;

	onMount(() => {
		const atlas = ((app.stateApp.loadedAssets ?? {}) as FlipWinAssets)[flipWinKey(props.symbolName)];
		if (!atlas) { props.oncomplete?.(); return; }
		const frames = Array.from({ length: FRAMES }, (_, i) => new PixiTexture({ source: atlas.source, frame: new Rectangle((i % COLS) * FRAME, Math.floor(i / COLS) * FRAME, FRAME, FRAME) }));
		const sprite = new PixiSprite(frames[0]);
		sprite.anchor.set(0.5);
		sprite.setSize(SYMBOL_SIZE * VIEW);
		parent.addToParent(sprite);
		// in-betweens (2026-11-15, after Volt Monster): the next frame is laid over the current one at the fraction of
		// the way to it, so the 24 fps render plays smoothly on a 60 Hz screen instead of stepping
		const tween = new PixiSprite(frames[0]);
		tween.anchor.set(0.5); tween.setSize(SYMBOL_SIZE * VIEW); tween.alpha = 0;
		parent.addToParent(tween);
		// ON THE MUSIC (2026-11-15): the act has three beats at 0 / 0.5 / 1.0 s; it is played at the tempo that puts
		// one act beat on one beat of the bed, and it waits (holding the still symbol) for the next half beat so the
		// hits land on the drums. No bed playing: as rendered. Turbo is read once, as the move starts.
		const sync = actSync();
		const speed = winTimeScale() * sync.rate, start = performance.now() + sync.waitMs;
		let finished = false;
		const update = () => {
			const exact = Math.max(0, ((performance.now() - start) / 1000) * FPS * speed), frame = Math.floor(exact);
			sprite.texture = frames[Math.min(FRAMES - 1, frame)];
			if (frame + 1 < FRAMES) { tween.texture = frames[frame + 1]; tween.alpha = exact - frame; } else tween.alpha = 0;
			if (frame >= FRAMES && !finished) { finished = true; props.oncomplete?.(); }
		};
		const ticker = app.stateApp.pixiApplication!.ticker;
		ticker.add(update);
		return () => { ticker.remove(update); sprite.destroy(); tween.destroy(); for (const texture of frames) texture.destroy(false); };
	});
</script>
