<script lang="ts" module>
	/**
	 * A symbol's DRAWN act (2026-12-05, user: 獎圖動態用逐格、動態大一點; the
	 * frame-animation skill's symbol act, Hairpin / Pickle / Bounty method).
	 * Eight drawings: 1 and 8 are the board's own still art, 2-7 are hand-drawn
	 * cels (design/逐格_20261205, cut and registered onto the game art by
	 * process.py into static/assets/sprites/symbolCels/<code>_cel.webp — 3x2
	 * cells, each 1.5x the art so the action can leave its card).
	 *
	 * Played ONCE on a hold table (60 fps frames per drawing; a looping drawn act
	 * boils). The hop and the pop on the biggest drawing are added here, not drawn.
	 * Without its atlas the caller falls back to the Blender / mesh act.
	 */
	export const celKey = (symbolName: string) => `symCel${symbolName}`;
	export const hasCelAct = (assets: Record<string, unknown> | undefined, symbolName: string) => !!assets?.[celKey(symbolName)];
	/** frames (60 fps) each drawing holds: 1 (still), 2..7 (cels), 8 (still, to the end) */
	const HOLDS = [4, 6, 5, 6, 14, 7, 7];
	const at = (i: number) => HOLDS.slice(0, i).reduce((a, b) => a + b, 0) * 1000 / 60;
	/** the biggest drawing (5) lands on the reel's beat */
	export const CEL_HIT_MS = Math.round(at(4));
	/** the act, with the rest drawing held to settle */
	export const CEL_WIN_MS = 1100;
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
		/** a stop reaction / idle: never sped up, no beat to wait for, no win frame */
		idle?: boolean;
		motionRate?: number;
		startedAt?: number;
		hitAt?: number;
		showWinFrame?: boolean;
		/** scale on the code-added hop (0: stays on its spot, e.g. the cow under her tag) */
		hop?: number;
		oncomplete?: () => void;
	};
	const props: Props = $props();
	const app = getContextApp();
	const parent = getContextParent();
	const { eventEmitter } = getContext();
	type ActCue = Extract<EmitterEventSound, { type: 'soundSymbolAct' }>['cue'];
	const CUES = new Set(['H1', 'H2', 'H3', 'H4', 'W', 'S']);

	const COLS = 3, CELL = 384, VIEW = 1.5;
	const width = SYMBOL_SIZE * props.symbolInfo.sizeRatios.width;
	const height = SYMBOL_SIZE * props.symbolInfo.sizeRatios.height;

	// SymbolFlipWin's pay frame: an ink-red keyline under a paper one
	const FRAME_PAPER = 0xe9e1c8, KEYLINE = 0xe8433a;
	const drawFrame = (g: PixiGraphics) => {
		g.clear();
		if (!props.showWinFrame || props.idle) return;
		const inset = SYMBOL_SIZE * 0.02;
		g.roundRect(-width / 2 + inset + 2, -height / 2 + inset + 2, width - inset * 2, height - inset * 2, SYMBOL_SIZE * 0.05).stroke({ width: 2, color: KEYLINE });
		g.roundRect(-width / 2 + inset, -height / 2 + inset, width - inset * 2, height - inset * 2, SYMBOL_SIZE * 0.05).stroke({ width: 2, color: FRAME_PAPER });
	};

	const smooth = (t: number) => {
		const u = Math.min(1, Math.max(0, t));
		return u * u * (3 - 2 * u);
	};

	onMount(() => {
		const speed = props.idle ? 1 : props.motionRate ?? stateBetDerived.timeScale();
		const start = props.startedAt ?? performance.now();
		const done = setTimeout(() => props.oncomplete?.(), Math.max(0, start + CEL_WIN_MS / speed - performance.now()));
		const assets = (app.stateApp.loadedAssets ?? {}) as Record<string, Texture>;
		const atlas = assets[celKey(props.symbolName)];
		const still = assets[props.symbolInfo.assetKey];
		if (!atlas || !still) return () => clearTimeout(done);

		const cels = Array.from({ length: 6 }, (_, i) => new Texture({
			source: atlas.source,
			frame: new Rectangle((i % COLS) * CELL, Math.floor(i / COLS) * CELL, CELL, CELL),
		}));
		const sprite = new PixiSprite(still);
		sprite.label = `cel ${props.symbolName}`;
		sprite.anchor.set(0.5);
		parent.addToParent(sprite);
		let shown = -1;
		const show = (d: number) => {
			if (d === shown) return;
			shown = d;
			if (d === 0 || d === 7) {
				sprite.texture = still;
				sprite.setSize(width, height);
			} else {
				sprite.texture = cels[d - 1];
				sprite.setSize(width * VIEW, height * VIEW);
			}
		};
		show(0);

		const ends = HOLDS.map((_, i) => at(i + 1));
		let showedHit = false;
		let cued = false;
		const update = () => {
			const now = performance.now();
			let ms = Math.max(0, now - start) * speed;
			if (!props.idle && props.startedAt !== undefined) {
				// WinWays owns the beat: hold just before the biggest drawing until
				// the reel's hit, then run on from it
				if (props.hitAt === undefined) ms = Math.min(ms, CEL_HIT_MS - 1);
				else {
					ms = CEL_HIT_MS + (showedHit ? Math.max(0, now - props.hitAt) * speed : 0);
					showedHit = true;
				}
			}
			let d = ends.findIndex((e) => ms < e);
			if (d < 0) d = 7;
			show(d);
			// the hop (up through the wind-up, highest on the biggest drawing, down
			// by drawing 6) and the pop on drawing 5 — added by code, never drawn
			const hop = smooth((ms - at(1)) / (CEL_HIT_MS - at(1))) - smooth((ms - CEL_HIT_MS - 40) / 160);
			const k = props.hop ?? 1;
			const pop = d === 4 ? 1 + 0.12 * k * (1 - smooth((ms - CEL_HIT_MS) / 180)) : 1;
			const land = k * (smooth((ms - CEL_HIT_MS - 150) / 60) - smooth((ms - CEL_HIT_MS - 210) / 140));
			const base = d === 0 || d === 7 ? [width, height] : [width * VIEW, height * VIEW];
			sprite.setSize(base[0] * pop * (1 + land * 0.06), base[1] * pop * (1 - land * 0.07));
			sprite.position.set(0, -hop * SYMBOL_SIZE * (props.idle ? 0.06 : 0.12) * k + land * SYMBOL_SIZE * 0.02);
			if (!cued && ms >= CEL_HIT_MS) {
				cued = true;
				if (!props.idle && props.startedAt === undefined && CUES.has(props.symbolName)) {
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
			for (const t of cels) t.destroy(false);
		};
	});
</script>

<Graphics draw={drawFrame} />
