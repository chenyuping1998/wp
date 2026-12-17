<script lang="ts">
	/**
	 * The painted ray burst (ttBurst) behind each winning card, in a layer between the dimmed board and the
	 * winning cells, so no burst lies over another reel's winner. Read from symbolWin's winCells.
	 */
	import { Sprite } from 'pixi-svelte';
	import { clock } from '../game/clock.svelte';
	import { SYMBOL_SIZE, SYMBOL_SCALE } from '../game/constants';
	import { winBurst, winCells } from '../game/symbolWin.svelte';

	const size = SYMBOL_SIZE * SYMBOL_SCALE;
	const bursts = $derived(
		Object.entries(winCells).map(([key, at]) => {
			const [reel, row] = key.split(',').map(Number);
			return { key, x: (reel + 0.5) * SYMBOL_SIZE, y: (row + 0.5) * SYMBOL_SIZE, ...winBurst(clock.now - at) };
		}),
	);
	const density = $derived(bursts.length > 8 ? 0.48 : bursts.length > 5 ? 0.72 : 1);
</script>

{#each bursts as b (b.key)}
	<Sprite key="ttBurst" anchor={0.5} x={b.x} y={b.y} rotation={b.rotation} width={size * 1.24 * b.scale} height={size * 1.24 * b.scale} alpha={b.alpha * density} visible={b.alpha > 0} />
{/each}
