<script lang="ts">
	import { onDestroy } from 'svelte';
	import { Graphics } from 'pixi-svelte';
	import type { Graphics as PixiGraphics } from 'pixi.js';

	import { stateGame } from '../game/stateGame.svelte';
	import { SYMBOL_SIZE, REEL_PADDING } from '../game/constants';
	import { drawWinHalo, WIN_HALO_COLOR, WIN_GLOSS_COLOR } from '../game/winLayers';
	import TileSheen, { type SheenCell } from './TileSheen.svelte';

	// One of the two light layers of a win, in board coordinates. It needs
	// nothing from WinLines: it watches stateGame.winLitCells and times every
	// cell from the moment that cell lit, so the light follows the reel-by-reel
	// reveal whatever its stagger.
	//   halo  – mounted in WinScrim, between the two board layers (behind winners):
	//           stacked translucent plates, breathing on the three beats of the win
	//   gloss – mounted in WinLines, over the tiles and under the line: the
	//           Blender-rendered highlight crossing each tile once (TileSheen)
	const { layer }: { layer: 'halo' | 'gloss' } = $props();

	let now = $state(0), cells = $state<SheenCell[]>([]);
	const litAt = new Map<string, number>();
	let frame = 0;
	const tick = (time: number) => {
		now = time;
		frame = requestAnimationFrame(tick);
	};
	const centre = (key: string) => {
		const [reel, row] = key.split(',').map(Number);
		return { x: SYMBOL_SIZE * (reel + REEL_PADDING), y: -SYMBOL_SIZE + (row + 0.5) * SYMBOL_SIZE };
	};
	$effect(() => {
		const lit = stateGame.winLitCells;
		cancelAnimationFrame(frame);
		if (!lit || lit.length === 0) {
			litAt.clear();
			now = 0;
			cells = [];
			return;
		}
		const stamp = performance.now();
		for (const key of [...litAt.keys()]) if (!lit.includes(key)) litAt.delete(key);
		for (const key of lit) if (!litAt.has(key)) litAt.set(key, stamp);
		if (layer === 'gloss') cells = [...litAt].map(([key, at]) => ({ key, ...centre(key), startedAt: at + 40 }));
		else {
			now = stamp;
			frame = requestAnimationFrame(tick);
		}
	});
	onDestroy(() => cancelAnimationFrame(frame));

	const draw = (g: PixiGraphics) => {
		g.clear();
		if (!now) return;
		for (const [key, at] of litAt) {
			const { x, y } = centre(key);
			drawWinHalo(g, x, y, SYMBOL_SIZE, now - at, WIN_HALO_COLOR);
		}
	};
</script>

{#if layer === 'halo'}
	<Graphics {draw} />
{:else}
	<!-- the Blender sheen across each winning tile was removed: a white sweep read as odd (Fang review) -->
{/if}
