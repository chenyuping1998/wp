<script lang="ts">
	import { onMount } from 'svelte';
	import { BaseSprite, Graphics, Sprite, getContextApp } from 'pixi-svelte';
	import { Texture, type Graphics as PixiGraphics } from 'pixi.js';
	import { stateGame } from '../game/stateGame.svelte';
	import { getContext } from '../game/context';
	import { featureScaled } from '../game/timeScale';
	import { TRANSITION_MS } from '../game/transitionFlag';
	import { GOLD, GOLD_LIGHT, NEON_CYAN, NEON_PINK, UI_COLORS } from '../game/palette';

	const props: { onblack?: () => void; onclear?: () => void; oncomplete: () => void } = $props();
	const context = getContext();
	// the free-game gate needs room to open (2.2x the wash's rise)
	const enter = featureScaled(TRANSITION_MS.in) * (stateGame.gameType !== 'freegame' ? 2.2 : 1);
	// 12-18 ULTRA SURVIVAL (500x): its own way in (below); the cover holds longer for the word's slam
	const ultraIn = stateGame.gameType !== 'freegame' && stateGame.ultra;
	const hold = featureScaled(TRANSITION_MS.hold) * (ultraIn ? 2.6 : 1);
	const exit = featureScaled(TRANSITION_MS.out);
	const clear = enter + hold;
	const end = clear + exit;
	const bayer = [
		[0, 8, 2, 10],
		[12, 4, 14, 6],
		[3, 11, 1, 9],
		[15, 7, 13, 5],
	];
	let phase = $state(0);

	// 12-11 into the free games (animation brief 進 FG): the portal stone's gate opens in the middle of the screen,
	// swirls up until it fills the view, then the light dissolves the screen into bone white (the same 4x4 dither),
	// and the reveal dithers back out of the white. Back to the base game keeps the dark wash.
	const portalIn = stateGame.gameType !== 'freegame';
	const app = getContextApp();
	// 12-19 Hero Squad's portal stone is gone (not KO's): the way in uses the dark dither cover
	const portalFrames = undefined as Texture[] | undefined;
	void app;
	const usePortal = portalIn && !ultraIn && !!portalFrames?.length;
	const COVER = usePortal ? 0xfcf4e6 : UI_COLORS.inkDeep;
	/** share of `enter` the gate takes to grow before the white dither starts */
	const GATE = 0.55;
	let elapsedMs = $state(0);
	const gate = $derived.by(() => {
		if (!usePortal) return null;
		const { width, height } = context.stateLayoutDerived.canvasSizes();
		const u = Math.min(1, elapsedMs / (enter * GATE));
		const frame = portalFrames![Math.floor(elapsedMs / (1000 / 20)) % portalFrames!.length];
		// whole-number art pixels: the gate grows in steps of one art pixel scale (crisp pixels all the way)
		const full = (Math.max(width, height) * 1.5) / Math.max(1, frame.height);
		const k = Math.max(1, Math.round(2 + (full - 2) * u ** 2.2));
		return { frame, x: width / 2, y: height / 2, k, alpha: elapsedMs < clear ? 1 : 0 };
	});

	/**
	 * 12-18 ULTRA SURVIVAL's way in (only the 500x buy): two gold lightning bolts tear in from the screen's
	 * corners and meet in the middle (stepped zig-zags, pink and cyan edges: the word mark's colours) while
	 * the dark dither rises behind them; at full cover a white flash, then the big ULTRA slams down in three
	 * hard scale steps with a shake and gold speed lines behind it; as the cover clears it pops up and out.
	 * Everything on whole art pixels (P) so it stays crisp.
	 */
	const SLAM_MS = 150;
	const ultraWord = $derived.by(() => {
		if (!ultraIn) return null;
		const { width, height } = context.stateLayoutDerived.canvasSizes();
		const k = Math.max(2, Math.floor(Math.min(width * 0.72, height * 0.9 * (110 / 34)) / 110));
		const t = elapsedMs - enter;
		if (t < 0) return null;
		const out = elapsedMs - clear;
		// slam: 2.2x -> 1.4x -> 0.92x -> 1x, a step each SLAM_MS / 3
		const step = Math.min(3, Math.floor(t / (SLAM_MS / 3)));
		let scale = [2.2, 1.4, 0.92, 1][step];
		let alpha = 1;
		if (out > 0) {
			const u = Math.min(1, out / (exit * 0.5));
			scale = 1 + 0.35 * Math.ceil(u * 3) / 3;
			alpha = u >= 1 ? 0 : 1 - Math.ceil(u * 3) / 4;
		}
		const shake = t < SLAM_MS + 260 && t > SLAM_MS ? Math.max(0, 1 - (t - SLAM_MS) / 260) : 0;
		const sx = shake ? Math.round(Math.sin(t * 0.09) * 3 * shake) * k : 0;
		const sy = shake ? Math.round(Math.cos(t * 0.077) * 2 * shake) * k : 0;
		return { x: width / 2 + sx, y: height / 2 + sy, w: 110 * k * scale, h: 34 * k * scale, alpha, k };
	});
	const paintUltra = (g: PixiGraphics) => {
		g.clear();
		if (!ultraIn) return;
		const { width, height } = context.stateLayoutDerived.canvasSizes();
		const P = Math.max(4, Math.round(Math.min(width, height) / 120));
		const snap = (v: number) => Math.round(v / P) * P;
		const cx = width / 2;
		const cy = height / 2;
		const t = elapsedMs;
		if (t < enter) {
			// the bolts: from the top-left and bottom-right corners to the centre, a zig-zag of 7 legs
			const u = Math.min(1, t / (enter * 0.7));
			const reach = 1 - (1 - u) ** 2;
			for (const side of [-1, 1]) {
				const sx0 = cx + side * width * 0.62;
				const sy0 = cy + side * height * 0.62;
				const pts: [number, number][] = [];
				for (let i = 0; i <= 7; i++) {
					const f = (i / 7) * reach;
					const zig = i % 2 === 0 ? 0 : side * (i % 4 === 1 ? 1 : -1) * Math.min(width, height) * 0.06;
					pts.push([snap(sx0 + (cx - sx0) * f + zig), snap(sy0 + (cy - sy0) * f - zig * 0.6)]);
				}
				const stroke = (w: number, color: number) => {
					g.moveTo(pts[0][0], pts[0][1]);
					for (const [x, y] of pts.slice(1)) g.lineTo(x, y);
					g.stroke({ width: w, color, cap: 'square', join: 'miter' });
				};
				stroke(P * 7, side < 0 ? NEON_PINK : NEON_CYAN);
				stroke(P * 5, UI_COLORS.inkDeep);
				stroke(P * 3, GOLD);
				stroke(P, GOLD_LIGHT);
			}
			return;
		}
		const h = t - enter;
		// the white flash: two hard frames at the moment of cover
		if (h < 90) {
			g.rect(0, 0, width, height).fill({ color: 0xfaeee7, alpha: h < 45 ? 1 : 0.55 });
			return;
		}
		if (t >= clear) return;
		// gold speed lines from behind the word, stepped outwards
		const n = 18;
		const spin = Math.floor(h / 120) * 0.06;
		for (let i = 0; i < n; i++) {
			const a = (i / n) * Math.PI * 2 + spin;
			const r0 = Math.min(width, height) * (0.28 + (i % 3) * 0.04);
			const r1 = Math.max(width, height) * 0.75;
			g.moveTo(snap(cx + Math.cos(a) * r0), snap(cy + Math.sin(a) * r0));
			g.lineTo(snap(cx + Math.cos(a) * r1), snap(cy + Math.sin(a) * r1));
		}
		g.stroke({ width: P * 2, color: GOLD, alpha: 0.55, cap: 'butt' });
	};
	let flashSent = false;
	$effect(() => {
		if (ultraIn && !flashSent && elapsedMs >= enter + SLAM_MS) {
			flashSent = true;
			context.eventEmitter.broadcast({ type: 'soundOnce', name: 'sfx_superfreespin' });
		}
	});

	const paint = (g: PixiGraphics) => {
		const { width, height } = context.stateLayoutDerived.canvasSizes();
		g.clear();
		if (phase === 0) return;
		if (phase >= 16) {
			g.rect(0, 0, width, height).fill(COVER);
			return;
		}
		const tile = Math.max(8, Math.round(width / 64));
		for (let y = 0, row = 0; y < height; y += tile, row++) {
			for (let x = 0, col = 0; x < width; x += tile, col++) {
				if (bayer[row % 4][col % 4] < phase) g.rect(x, y, tile, tile);
			}
		}
		g.fill(COVER);
	};

	onMount(() => {
		let black = false;
		let clearSent = false;
		let raf = 0;
		const start = performance.now();
		const tick = (now: number) => {
			// A callback queued during a frame can receive a timestamp earlier than mount.
			const elapsed = Math.max(0, now - start);
			elapsedMs = elapsed;
			// with the gate, the white only starts once the gate has grown (GATE of `enter`)
			const inU = usePortal ? Math.max(0, (elapsed - enter * GATE) / (enter * (1 - GATE))) : elapsed / enter;
			phase = elapsed < enter ? Math.min(15, Math.floor(16 * inU))
				: elapsed < clear ? 16 : Math.max(0, 16 - Math.ceil(16 * (elapsed - clear) / exit));
			if (!black && elapsed >= enter) {
				black = true;
				phase = 16;
				props.onblack?.();
			}
			if (!clearSent && elapsed >= clear) {
				clearSent = true;
				props.onclear?.();
			}
			if (elapsed >= end) props.oncomplete();
			else raf = requestAnimationFrame(tick);
		};
		raf = requestAnimationFrame(tick);
		return () => cancelAnimationFrame(raf);
	});
</script>

{#if gate}
	<BaseSprite zIndex={99} texture={gate.frame} x={gate.x} y={gate.y} anchor={0.5} scale={gate.k} alpha={gate.alpha} roundPixels />
{/if}
<Graphics zIndex={100} draw={paint} />
{#if ultraIn}
	<!-- paintUltra reads elapsedMs, so it redraws every frame like `paint` does on `phase` -->
	<Graphics zIndex={101} draw={paintUltra} />
	{#if ultraWord}
		<Sprite key="koUltraBig" zIndex={102} anchor={0.5} x={ultraWord.x} y={ultraWord.y} width={ultraWord.w} height={ultraWord.h} alpha={ultraWord.alpha} roundPixels />
	{/if}
{/if}
