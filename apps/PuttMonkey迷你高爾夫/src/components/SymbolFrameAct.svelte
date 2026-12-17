<script lang="ts">
	/**
	 * One drawn symbol act (game/symbolFrameAct.ts): drawings 1 and 8 are the
	 * resting sprite, 2..7 come from the symbol's atlas, each drawn at the
	 * resting sprite's scale with its own offset (the drawings leave the square:
	 * clubs fly up, the lemonade splashes, the ball bounces). One cel at a time,
	 * no blending, so the ink stays crisp.
	 */
	import { onMount } from 'svelte';
	import { Graphics, getContextApp, getContextParent } from 'pixi-svelte';
	import { Rectangle, Sprite as PixiSprite, Texture, type Graphics as PixiGraphics } from 'pixi.js';
	import { stateBetDerived } from 'state-shared';
	import { SYMBOL_SIZE } from '../game/constants';
	import type { getSymbolInfo } from '../game/utils';
	import {
		FRAME_ACT_MS, LAND_ACT_SPEED, SYMBOL_FRAMES, WIN_HIT_MS, badgeAt, drawingAt, frameActKey,
		type PointFrame,
	} from '../game/symbolFrameAct';

	type Props = {
		symbolName: string;
		symbolInfo: ReturnType<typeof getSymbolInfo>;
		mode: 'land' | 'idle' | 'win';
		/** win: the choreography's speed, when it started, when its beat reached this reel */
		motionRate?: number;
		startedAt?: number;
		hitAt?: number;
		showWinFrame?: boolean;
		oncomplete?: () => void;
		/** the prize ball's place in each drawing (SackBadge) */
		onbadge?: (frame: PointFrame) => void;
	};
	const props: Props = $props();
	const app = getContextApp();
	const parent = getContextParent();

	// SymbolMeshWin's pay frame: an ink-red keyline under a paper one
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
		const speed = props.mode === 'land' ? LAND_ACT_SPEED : props.mode === 'idle' ? 1 : props.motionRate ?? stateBetDerived.timeScale();
		const start = props.startedAt ?? performance.now();
		const entry = SYMBOL_FRAMES.symbols[props.symbolName];
		const atlas = (app.stateApp.loadedAssets ?? {})[frameActKey(props.symbolName)] as Texture | undefined;
		const still = app.stateApp.loadedAssets?.[props.symbolInfo.assetKey] as Texture | undefined;
		let finished = false;
		const finish = () => {
			if (finished) return;
			finished = true;
			props.onbadge?.(badgeAt(props.symbolName, 0));
			props.oncomplete?.();
		};
		// the end is promised even if the ticker stops (a hidden tab)
		const safety = setTimeout(finish, FRAME_ACT_MS / speed + 400 + (props.mode === 'win' && props.hitAt === undefined && props.startedAt !== undefined ? 4000 : 0));
		if (!atlas || !entry || !still) {
			finish();
			return () => clearTimeout(safety);
		}

		const cols = SYMBOL_FRAMES.cols;
		const cels = Array.from({ length: 6 }, (_, i) => new Texture({
			source: atlas.source,
			frame: new Rectangle((i % cols) * entry.w, Math.floor(i / cols) * entry.h, entry.w, entry.h),
		}));
		const restW = SYMBOL_SIZE * props.symbolInfo.sizeRatios.width;
		const restH = SYMBOL_SIZE * props.symbolInfo.sizeRatios.height;
		const rest = new PixiSprite(still);
		rest.anchor.set(0.5);
		rest.setSize(restW, restH);
		parent.addToParent(rest);

		// one 384-space px of the drawings = restW / 384 display px
		const k = restW / SYMBOL_FRAMES.space;
		const cel = new PixiSprite(cels[0]);
		cel.label = `${props.mode} ${props.symbolName}`;
		cel.scale.set(k);
		cel.position.set(entry.x * k, entry.y * k);
		cel.visible = false;
		parent.addToParent(cel);

		let shown = -2;
		let showedHit = false;
		const update = () => {
			if (finished) return;
			const now = performance.now();
			let ms = Math.max(0, now - start) * speed;
			if (props.mode === 'win' && props.startedAt !== undefined) {
				// wind up and wait on drawing 3; the big drawing lands on the beat
				if (props.hitAt === undefined) ms = Math.min(ms, WIN_HIT_MS - 1);
				else {
					ms = WIN_HIT_MS + (showedHit ? Math.max(0, now - props.hitAt) * speed : 0);
					showedHit = true;
				}
			}
			const d = drawingAt(ms);
			if (d < 0) {
				cel.visible = false;
				rest.visible = true;
				finish();
				return;
			}
			if (d === shown) return;
			shown = d;
			const drawn = d >= 1 && d <= 6;
			rest.visible = !drawn;
			cel.visible = drawn;
			if (drawn) cel.texture = cels[d - 1];
			props.onbadge?.(badgeAt(props.symbolName, d));
		};
		update();
		const ticker = app.stateApp.pixiApplication!.ticker;
		ticker.add(update);
		return () => {
			clearTimeout(safety);
			ticker.remove(update);
			cel.destroy();
			rest.destroy();
			for (const texture of cels) texture.destroy(false);
		};
	});
</script>

<Graphics draw={drawFrame} />
