<script lang="ts">
	import { Sprite } from 'pixi-svelte';

	import { BOARD_DIMENSIONS, SYMBOL_SIZE } from '../game/constants';
	import { getSymbolX } from '../game/utils';
	import { burstId, winBursts } from '../game/winBursts.svelte';

	const cells = Array.from({ length: BOARD_DIMENSIONS.x * BOARD_DIMENSIONS.y }, (_, i) => ({
		reel: Math.floor(i / BOARD_DIMENSIONS.y),
		row: i % BOARD_DIMENSIONS.y,
	}));
</script>

<!-- Every slot always mounted and switched by `visible`, so the layer's order never changes (see Blocks.svelte). -->
{#each cells as cell (burstId(cell))}
	{@const burst = winBursts.cells[burstId(cell)]}
	<Sprite
		key="swWinBurst"
		visible={!!burst && burst.alpha > 0}
		anchor={0.5}
		x={getSymbolX(cell.reel)}
		y={(cell.row + 0.5) * SYMBOL_SIZE}
		width={SYMBOL_SIZE * (burst?.size ?? 1)}
		height={SYMBOL_SIZE * (burst?.size ?? 1)}
		rotation={burst?.turn ?? 0}
		alpha={burst?.alpha ?? 0}
	/>
{/each}
