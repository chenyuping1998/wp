<script lang="ts" module>
	/**
	 * A high symbol's act played from frames rendered in Blender out of the
	 * symbol's own painting (2026-11-22, Stake: "Static symbols"; Volt
	 * Monster's method — wp/tools/blender-fx/acts_putt_saucer.py, packed by
	 * pack_symbols.py into static/assets/sprites/symbolActs/). The painting
	 * lifts off its paper card (Symbol.svelte keeps drawing the card), does the
	 * one thing it does, and settles back into the board's resting sprite.
	 *
	 * Without its atlas the caller falls back to the mesh act (game/meshWin).
	 */
	export const flipWinKey = (symbolName: string) => `symWin${symbolName}`;
	export const idleActKey = (symbolName: string) => `symIdle${symbolName}`;
	export const hasFlipWin = (assets: Record<string, unknown> | undefined, symbolName: string) => !!assets?.[flipWinKey(symbolName)];
	export const hasIdleAct = (assets: Record<string, unknown> | undefined, symbolName: string) => !!assets?.[idleActKey(symbolName)];
	/** 36 frames at 24 fps */
	export const FLIP_WIN_MS = 1500;
	// Primary contact cels from acts_putt_saucer.py, at the atlas's 24 fps.
	const HIT_FRAME = { H1: 10, H2: 12, H3: 10, H4: 13, W: 11, S: 12 };
	export const FLIP_HIT_MS: Record<string, number> = Object.fromEntries(
		Object.entries(HIT_FRAME).map(([symbol, frame]) => [symbol, Math.ceil(frame * 1000 / 24)]),
	);
</script>

<script lang="ts">
	import { onMount } from 'svelte';
	import { Graphics, getContextApp, getContextParent } from 'pixi-svelte';
	import { Rectangle, Sprite as PixiSprite, Texture, type Graphics as PixiGraphics } from 'pixi.js';
	import { stateBetDerived } from 'state-shared';
	import { SYMBOL_SIZE } from '../game/constants';
	import type { getSymbolInfo } from '../game/utils';
	import { getContext } from '../game/context';
	import type { EmitterEventSound } from './Sound.svelte';

	type Props = {
		symbolName: string;
		symbolInfo: ReturnType<typeof getSymbolInfo>;
		/** the 24-frame idle act instead of the win (never sped up: nothing waits on it) */
		idle?: boolean;
		/** the win choreography's speed for this performance */
		motionRate?: number;
		startedAt?: number;
		hitAt?: number;
		/** the pay frame round the cell */
		showWinFrame?: boolean;
		oncomplete?: () => void;
	};
	const props: Props = $props();
	const app = getContextApp();
	const { eventEmitter } = getContext();
	type ActCue = Extract<EmitterEventSound, { type: 'soundSymbolAct' }>['cue'];
	const parent = getContextParent();

	// render_acts.py ACT_SIZE=320; a win frame shows 1.5 cards (ACT_VIEW=1.5) so the
	// painting can come out over its neighbours, an idle frame 1.25
	const FRAMES = props.idle ? 24 : 36;
	const FPS = 24, COLS = 6, FRAME = 320;
	const VIEW = props.idle ? 1.25 : 1.5;
	const card = SYMBOL_SIZE * props.symbolInfo.sizeRatios.height;

	// SymbolMeshWin's frame: an ink-red keyline under a paper one
	const FRAME_PAPER = 0xe9e1c8, KEYLINE = 0xe8433a;
	const drawFrame = (g: PixiGraphics) => {
		g.clear();
		if (!props.showWinFrame) return;
		const w = SYMBOL_SIZE * props.symbolInfo.sizeRatios.width;
		const h = SYMBOL_SIZE * props.symbolInfo.sizeRatios.height;
		const inset = SYMBOL_SIZE * 0.02;
		g.roundRect(-w / 2 + inset + 2, -h / 2 + inset + 2, w - inset * 2, h - inset * 2, SYMBOL_SIZE * 0.05).stroke({ width: 2, color: KEYLINE });
		g.roundRect(-w / 2 + inset, -h / 2 + inset, w - inset * 2, h - inset * 2, SYMBOL_SIZE * 0.05).stroke({ width: 2, color: FRAME_PAPER });
	};

	// The painted action leads. A small anticipation, accent and recoil add
	// weight around its contact frame while the paper behind it stays fixed.
	const poses: Record<string, [number, number, number]> = {
		H1: [-6, 2, -0.04], H2: [0, -6, 0.02], H3: [3, -3, -0.035],
		H4: [0, -5, 0.025], W: [1, -4, 0.02], S: [0, -7, 0],
	};
	const ease = (t: number) => {
		const u = Math.min(1, Math.max(0, t));
		return u * u * (3 - 2 * u);
	};

	onMount(() => {
		const speed = props.idle ? 1 : props.motionRate ?? stateBetDerived.timeScale();
		const duration = FRAMES / FPS * 1000;
		const start = props.startedAt ?? performance.now();
		const done = setTimeout(() => props.oncomplete?.(), Math.max(0, start + duration / speed - performance.now()));
		const atlas = (app.stateApp.loadedAssets ?? {})[(props.idle ? idleActKey : flipWinKey)(props.symbolName)] as Texture | undefined;
		if (!atlas) return () => clearTimeout(done);

		const frames = Array.from({ length: FRAMES }, (_, i) => new Texture({
			source: atlas.source,
			frame: new Rectangle((i % COLS) * FRAME, Math.floor(i / COLS) * FRAME, FRAME, FRAME),
		}));
		const still = app.stateApp.loadedAssets?.[props.symbolInfo.assetKey] as Texture | undefined;
		const rest = new PixiSprite(still ?? frames[0]);
		rest.anchor.set(0.5);
		rest.setSize(still ? SYMBOL_SIZE * props.symbolInfo.sizeRatios.width : card * VIEW, still ? card : card * VIEW);
		parent.addToParent(rest);

		const sprite = new PixiSprite(frames[0]);
		sprite.label = (props.idle ? "idle " : "win ") + props.symbolName;
		sprite.anchor.set(0.5);
		sprite.setSize(card * VIEW);
		sprite.alpha = 0;
		parent.addToParent(sprite);

		const hit = FLIP_HIT_MS[props.symbolName] ?? 460;
		let showedHit = false;
		const [x, y, tilt] = poses[props.symbolName] ?? [0, 0, 0];
		let lastFrame = 0;
		let accentPlayed = false;
		const update = () => {
			const now = performance.now();
			let ms = Math.max(0, now - start) * speed;
			if (props.startedAt !== undefined) {
				// Even if a slow frame crosses the intended beat, keep the main
				// cel for the frame that actually presents its light and score.
				if (props.hitAt === undefined) ms = Math.min(ms, hit - 1);
				else {
					ms = hit + (showedHit ? Math.max(0, now - props.hitAt) * speed : 0);
					showedHit = true;
				}
			}
			const frame = Math.min(FRAMES - 1, Math.floor(ms * FPS / 1000));
			// One cel at a time keeps the ink contours and fast-moving props crisp.
			if (frame !== lastFrame) {
				sprite.texture = frames[frame];
				lastFrame = frame;
			}
			// Some baked endpoints retain prop motion. Blend only at the
			// hand-off so the last pose matches the exact resting art.
			const live = ease(ms / 110) * ease((duration - ms) / 170);
			sprite.alpha = live;
			rest.alpha = 1 - live;
			if (props.idle) return;
			const beat = ease((ms - (hit - 150)) / 150) - ease((ms - hit) / 230);
			const dip = ease(ms / 90) - ease((ms - 90) / 110);
			const recoil = ease((ms - hit - 180) / 110) - ease((ms - hit - 290) / 220);
			const weight = beat - dip * 0.32 - recoil * 0.3;
			const unit = card / 160;
			sprite.position.set(x * weight * unit, (y * weight + dip * 2) * unit);
			sprite.rotation = tilt * weight;
			if (!accentPlayed && ms >= hit) {
				accentPlayed = true;
				if (props.startedAt === undefined && ms < hit + 200 && props.symbolName in poses) {
					eventEmitter.broadcast({ type: 'soundSymbolAct', cue: props.symbolName as ActCue });
				}
			}
		};
		const ticker = app.stateApp.pixiApplication!.ticker;
		ticker.add(update);
		return () => {
			clearTimeout(done);
			ticker.remove(update);
			sprite.destroy();
			rest.destroy();
			for (const texture of frames) texture.destroy(false);
		};
	});
</script>

<Graphics draw={drawFrame} />
