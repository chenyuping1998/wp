<script lang="ts" module>
	/**
	 * A high symbol's (and, since 11-23, a royal's) act played from frames rendered in Blender out of the
	 * symbol's own painting (2026-11-22, Stake: "Static symbols"; Volt
	 * Monster's method — wp/tools/blender-fx/acts_putt_saucer.py, packed by
	 * pack_symbols.py into static/assets/sprites/symbolActs/). The painting
	 * lifts off its paper card (Symbol.svelte keeps drawing the card), does the
	 * one thing it does, and settles; the first and last frames are the still
	 * symbol, so the hand-over to the sprite does not jump.
	 *
	 * Without its atlas the caller falls back to the mesh act (game/meshWin).
	 */
	export const flipWinKey = (symbolName: string) => `symWin${symbolName}`;
	export const idleActKey = (symbolName: string) => `symIdle${symbolName}`;
	export const hasFlipWin = (assets: Record<string, unknown> | undefined, symbolName: string) => !!assets?.[flipWinKey(symbolName)];
	export const hasIdleAct = (assets: Record<string, unknown> | undefined, symbolName: string) => !!assets?.[idleActKey(symbolName)];
	/** 36 frames at 24 fps */
	export const FLIP_WIN_MS = 1500;
	/** when each act's main beat lands, ms at normal speed (the win choreography puts it on the music grid) */
	export const FLIP_HIT_MS: Record<string, number> = { H1: 460, H2: 420, H3: 540, H4: 380, W: 420, S: 420, L1: 460, L2: 460, L3: 460, L4: 460, L5: 460 };
</script>

<script lang="ts">
	import { onMount } from 'svelte';
	import { Graphics, getContextApp, getContextParent } from 'pixi-svelte';
	import { Rectangle, Sprite as PixiSprite, Texture, type Graphics as PixiGraphics } from 'pixi.js';
	import { stateBetDerived } from 'state-shared';
	import { SYMBOL_SIZE } from '../game/constants';
	import type { getSymbolInfo } from '../game/utils';

	type Props = {
		symbolName: string;
		symbolInfo: ReturnType<typeof getSymbolInfo>;
		/** the 24-frame idle act instead of the win (never sped up: nothing waits on it) */
		idle?: boolean;
		/** the win choreography's speed for this performance */
		motionRate?: number;
		/** the pay frame round the cell */
		showWinFrame?: boolean;
		oncomplete?: () => void;
	};
	const props: Props = $props();
	const app = getContextApp();
	const parent = getContextParent();

	// render_acts.py ACT_SIZE=320; a win frame shows 1.5 cards (ACT_VIEW=1.5) so the
	// painting can come out over its neighbours; since 2026-11-23 the idle too (its
	// sway grew past a 1.25-card frame: build_putt_saucer_acts.py idle_view)
	const FRAMES = props.idle ? 24 : 36;
	const FPS = 24, COLS = 6, FRAME = 320;
	const VIEW = 1.5;
	const card = SYMBOL_SIZE * props.symbolInfo.sizeRatios.height;

	// SymbolMeshWin's frame: an ink-red keyline under a paper one
	const FRAME_PAPER = 0xf4eacb, KEYLINE = 0xe5432f;
	const drawFrame = (g: PixiGraphics) => {
		g.clear();
		if (!props.showWinFrame) return;
		const w = SYMBOL_SIZE * props.symbolInfo.sizeRatios.width;
		const h = SYMBOL_SIZE * props.symbolInfo.sizeRatios.height;
		const inset = SYMBOL_SIZE * 0.02;
		g.roundRect(-w / 2 + inset + 2, -h / 2 + inset + 2, w - inset * 2, h - inset * 2, SYMBOL_SIZE * 0.05).stroke({ width: 2, color: KEYLINE });
		g.roundRect(-w / 2 + inset, -h / 2 + inset, w - inset * 2, h - inset * 2, SYMBOL_SIZE * 0.05).stroke({ width: 2, color: FRAME_PAPER });
	};

	onMount(() => {
		const speed = props.idle ? 1 : props.motionRate ?? stateBetDerived.timeScale();
		// completion is on a TIMER, not the frame loop: rAF stops in a hidden tab,
		// and the board awaits the completion to move on
		const done = setTimeout(() => props.oncomplete?.(), ((FRAMES / FPS) * 1000) / speed);
		const atlas = (app.stateApp.loadedAssets ?? {})[(props.idle ? idleActKey : flipWinKey)(props.symbolName)] as Texture | undefined;
		if (!atlas) return () => clearTimeout(done);
		const frames = Array.from({ length: FRAMES }, (_, i) => new Texture({ source: atlas.source, frame: new Rectangle((i % COLS) * FRAME, Math.floor(i / COLS) * FRAME, FRAME, FRAME) }));
		const sprite = new PixiSprite(frames[0]);
		sprite.anchor.set(0.5);
		sprite.setSize(card * VIEW);
		parent.addToParent(sprite);
		// in-betweens: the next frame laid over the current one at the fraction of
		// the way to it, so the 24 fps render plays smoothly at 60 Hz
		const tween = new PixiSprite(frames[0]);
		tween.anchor.set(0.5);
		tween.setSize(card * VIEW);
		tween.alpha = 0;
		parent.addToParent(tween);
		const start = performance.now();
		const update = () => {
			const exact = ((performance.now() - start) / 1000) * FPS * speed;
			const frame = Math.floor(exact);
			sprite.texture = frames[Math.min(FRAMES - 1, frame)];
			if (frame + 1 < FRAMES) {
				tween.texture = frames[frame + 1];
				tween.alpha = exact - frame;
			} else tween.alpha = 0;
		};
		const ticker = app.stateApp.pixiApplication!.ticker;
		ticker.add(update);
		return () => {
			clearTimeout(done);
			ticker.remove(update);
			sprite.destroy();
			tween.destroy();
			for (const texture of frames) texture.destroy(false);
		};
	});
</script>

<Graphics draw={drawFrame} />
