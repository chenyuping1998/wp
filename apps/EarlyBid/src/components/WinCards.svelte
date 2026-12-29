<script lang="ts">
	import { Sprite } from 'pixi-svelte';

	import { BOARD_DIMENSIONS, SYMBOL_SIZE } from '../game/constants';
	import { CARD_SHARE } from '../game/symbolCards';
	import { getSymbolX } from '../game/utils';
	import { burstId, winBursts } from '../game/winBursts.svelte';

	/**
	 * The ground of every paying cell and the light frame round it, in one layer: over the bursts, under the pay lines and
	 * the pictures. The card keeps its own colour. Until v3 it was lit with yellow light, which turned the gold card of WILD
	 * into fluorescent yellow; what says "this one pays" is the frame, the burst and the dark round it.
	 */
	const cells = Array.from({ length: BOARD_DIMENSIONS.x * BOARD_DIMENSIONS.y }, (_, i) => ({
		reel: Math.floor(i / BOARD_DIMENSIONS.y),
		row: i % BOARD_DIMENSIONS.y,
	}));
	const CARD = SYMBOL_SIZE * CARD_SHARE;
</script>

<!-- every slot always mounted and switched by `visible`, so the layer's order never changes -->
{#each cells as cell (burstId(cell))}
	{@const own = winBursts.cells[burstId(cell)]}
	{@const x = getSymbolX(cell.reel)}
	{@const y = (cell.row + 0.5) * SYMBOL_SIZE}
	<Sprite key={own?.card ?? 'swCellLow'} visible={!!own?.card} anchor={0.5} {x} {y} width={CARD * (own?.swell ?? 1)} height={CARD * (own?.swell ?? 1)} />
	<Sprite
		key="swWinFrame"
		visible={(own?.lit ?? 0) > 0}
		anchor={0.5}
		{x}
		{y}
		width={SYMBOL_SIZE * 1.03 * (own?.swell ?? 1)}
		height={SYMBOL_SIZE * 1.03 * (own?.swell ?? 1)}
		alpha={own?.lit ?? 0}
	/>
{/each}
