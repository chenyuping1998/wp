<script lang="ts">
	import { onMount } from 'svelte';
	import { BaseSprite, Graphics, getContextApp } from 'pixi-svelte';
	import { Texture, type Graphics as PixiGraphics } from 'pixi.js';
	import { stateGame } from '../game/stateGame.svelte';
	import { getContext } from '../game/context';
	import { featureScaled } from '../game/timeScale';
	import { TRANSITION_MS } from '../game/transitionFlag';
	import { UI_COLORS } from '../game/palette';

	const props: { onblack?: () => void; onclear?: () => void; oncomplete: () => void } = $props();
	const context = getContext();
	// the free-game gate needs room to open (2.2x the wash's rise)
	const enter = featureScaled(TRANSITION_MS.in) * (stateGame.gameType !== 'freegame' ? 2.2 : 1);
	const hold = featureScaled(TRANSITION_MS.hold);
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
	const portalFrames = ((app.stateApp.loadedAssets ?? {}) as Record<string, unknown>)['hsfx_portal'] as Texture[] | undefined;
	const usePortal = portalIn && !!portalFrames?.length;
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
