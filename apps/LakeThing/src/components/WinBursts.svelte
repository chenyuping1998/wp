<script lang="ts">
	import { Container, Sprite } from 'pixi-svelte';

	import { BOARD_DIMENSIONS, SYMBOL_SIZE } from '../game/constants';
	import { ACCENT, ACCENT_DARK } from '../game/palette';
	import { CARD_SHARE } from '../game/symbolCards';
	import { getSymbolX, getSymbolY } from '../game/utils';
	import { burstId, winBursts } from '../game/winBursts.svelte';

	const cells = Array.from({ length: BOARD_DIMENSIONS.x * BOARD_DIMENSIONS.y }, (_, i) => {
		const cell = { reel: Math.floor(i / BOARD_DIMENSIONS.y), row: i % BOARD_DIMENSIONS.y };
		return { id: burstId(cell), x: getSymbolX(cell.reel), y: getSymbolY(cell.row) };
	});
	const CARD = SYMBOL_SIZE * CARD_SHARE;
	const FRAME = SYMBOL_SIZE * 1.03;
	/** the letters light up to the colour of paper: what bursts behind them is darker than they are. Everything else is seen against white */
	const burstTint = (card?: string) => (card === 'lkCell_low' ? ACCENT_DARK : 0xffffff);
</script>

<!-- Every slot always mounted and switched by `visible`, so the layer's order never changes: grounds, bursts, frames. The frame is mustard
     (what counts now): tomato is the colour of the hinge and of what can be pressed. -->
<Container>
	{#each cells as { id, x, y } (id)}
		{@const ground = winBursts.grounds[id]}
		<Sprite key={ground?.card ?? 'lkCell_empty'} visible={!!ground} anchor={0.5} {x} {y} width={CARD} height={CARD} />
		<Sprite key={ground?.card ?? 'lkCell_empty'} visible={!!ground} anchor={0.5} {x} {y} width={CARD} height={CARD} alpha={0.1 * (ground?.lit ?? 0)} blendMode="add" />
	{/each}
</Container>
<Container>
	{#each cells as { id, x, y } (id)}
		{@const burst = winBursts.cells[id]}
		<Sprite
			key="lkWinBurst"
			visible={!!burst && burst.alpha > 0}
			anchor={0.5}
			{x}
			{y}
			width={SYMBOL_SIZE * (burst?.size ?? 1)}
			height={SYMBOL_SIZE * (burst?.size ?? 1)}
			rotation={burst?.turn ?? 0}
			alpha={burst?.alpha ?? 0}
			tint={burstTint(winBursts.grounds[id]?.card)}
		/>
	{/each}
</Container>
<Container>
	{#each cells as { id, x, y } (id)}
		{@const ground = winBursts.grounds[id]}
		<Sprite key="lkWinFrame" visible={!!ground} anchor={0.5} {x} {y} width={FRAME} height={FRAME} tint={ACCENT} alpha={ground?.lit ?? 0} />
	{/each}
</Container>
