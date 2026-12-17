<script lang="ts">
	import { onMount } from 'svelte';
	import { Graphics } from 'pixi-svelte';
	import type { Graphics as PixiGraphics } from 'pixi.js';
	import { getContext } from '../game/context';
	import { featureScaled } from '../game/timeScale';
	import { TRANSITION_MS } from '../game/transitionFlag';
	import { UI_COLORS } from '../game/palette';

	const props: { onblack?: () => void; onclear?: () => void; oncomplete: () => void } = $props();
	const context = getContext();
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
	let phase = $state(0);

	const paint = (g: PixiGraphics) => {
		const { width, height } = context.stateLayoutDerived.canvasSizes();
		g.clear();
		if (phase === 0) return;
		if (phase >= 16) {
			g.rect(0, 0, width, height).fill(UI_COLORS.inkDeep);
			return;
		}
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
			const elapsed = now - start;
			phase = elapsed < enter ? Math.min(15, Math.floor(16 * elapsed / enter))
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

<Graphics zIndex={100} draw={paint} />
