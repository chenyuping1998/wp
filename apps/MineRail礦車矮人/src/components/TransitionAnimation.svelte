<script lang="ts">
	import { onMount } from 'svelte';
	import { BaseSprite, Graphics, getContextApp } from 'pixi-svelte';
	import type { Graphics as PixiGraphics, Texture } from 'pixi.js';
	import { getContext } from '../game/context';
	import { featureScaled } from '../game/timeScale';
	import { TRANSITION_MS } from '../game/transitionFlag';
	import { UI_COLORS } from '../game/palette';

	const props: { onblack?: () => void; onclear?: () => void; oncomplete: () => void } = $props();
	const context = getContext();
	const app = getContextApp();
	const canvas = $derived(context.stateLayoutDerived.canvasSizes());
	const enter = featureScaled(TRANSITION_MS.in);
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
	let elapsed = $state(0);
	const covered = $derived(elapsed >= enter && elapsed < clear);
	const phase = $derived(elapsed < enter ? Math.floor(16 * elapsed / enter)
		: Math.max(0, 16 - Math.ceil(16 * (elapsed - clear) / exit)));
	const frames = $derived(app.stateApp.loadedAssets?.mrOreDissolve as Texture[] | undefined);
	// Map the library's full-cover span to the game's onblack/onclear hold.
	const film = $derived(elapsed < enter ? elapsed / enter : 1.1 + (elapsed - clear) * 1.1 / exit);
	const texture = $derived(!covered && frames?.length
		? frames[Math.min(frames.length - 1, Math.floor(film * frames.length / 2.2))] : undefined);
	const fit = $derived(texture ? Math.max(canvas.width / texture.width, canvas.height / texture.height) : 1);

	const paint = (g: PixiGraphics) => {
		const { width, height } = context.stateLayoutDerived.canvasSizes();
		g.clear();
		if (covered) {
			g.rect(0, 0, width, height).fill(UI_COLORS.inkDeep);
			return;
		}
		if (texture || phase <= 0) return;
		const tile = Math.max(8, Math.round(width / 64));
		for (let y = 0, row = 0; y < height; y += tile, row++) {
			for (let x = 0, col = 0; x < width; x += tile, col++) {
				if (bayer[row % 4][col % 4] < phase) g.rect(x, y, tile, tile);
			}
		}
		g.fill(UI_COLORS.inkDeep);
	};

	onMount(() => {
		let black = false;
		let clearSent = false;
		let raf = 0;
		const start = performance.now();
		const tick = (now: number) => {
			elapsed = now - start;
			if (!black && elapsed >= enter) {
				black = true;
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

<Graphics zIndex={100} draw={paint} />
{#if texture}
	<BaseSprite
		label="mine-transition-dissolve"
		{texture}
		zIndex={100}
		anchor={0.5}
		x={canvas.width / 2}
		y={canvas.height / 2}
		scale={fit}
		roundPixels
	/>
{/if}
