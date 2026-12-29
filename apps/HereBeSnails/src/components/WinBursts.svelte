<script lang="ts">
	import { Container, Sprite } from 'pixi-svelte';

	import { overshoot } from '../game/animate';
	import { BOARD_DIMENSIONS, SYMBOL_SIZE } from '../game/constants';
	import { CONTOUR, GOLD_LIGHT } from '../game/palette';
	import { CARD_SHARE } from '../game/symbolCards';
	import { getSymbolX, getSymbolY } from '../game/utils';
	import { burstId, winBursts } from '../game/winBursts.svelte';

	const cells = Array.from({ length: BOARD_DIMENSIONS.x * BOARD_DIMENSIONS.y }, (_, i) => {
		const cell = { reel: Math.floor(i / BOARD_DIMENSIONS.y), row: i % BOARD_DIMENSIONS.y };
		// turned by quarters, so that no two in a row have the same edge
		return { id: burstId(cell), x: getSymbolX(cell.reel), y: getSymbolY(cell.row), turn: ((i * 3) % 4) * (Math.PI / 2) };
	});
	const CARD = SYMBOL_SIZE * CARD_SHARE;

	/**
	 * One outline round a whole group: under every one of its cells a sheet with a drawn, uneven edge (fx/win_plate) that is a
	 * little too large, the ink over the contour, and the light between its cards over the ink. Cells that touch grow together by
	 * themselves, inner corners included. v2 had a double frame round every single cell and black strokes across them: nobody
	 * could see what belonged together.
	 */
	const RINGS = [
		{ out: 10.5, colour: () => CONTOUR },
		{ out: 7.5, colour: (ink: number) => ink },
		{ out: 2, colour: () => GOLD_LIGHT },
	];
	/** the drawn edge is this much inside the picture, of its width */
	const EDGE = 5 / 320;
	const open = overshoot(2.2);
	const sizeOf = (out: number, u: number) => (CARD + 2 * out * open(u)) / (1 - 2 * EDGE);
</script>

<!-- Every slot always mounted and switched by `visible`, so the layer's order never changes: outlines, grounds. -->
{#snippet sheets({ out, colour }: (typeof RINGS)[number])}
	{#each cells as { id, x, y, turn } (id)}
		{@const ground = winBursts.grounds[id]}
		{@const size = sizeOf(out, ground?.lit ?? 0)}
		<Sprite key="maWinPlate" visible={!!ground} anchor={0.5} {x} {y} width={size} height={size} rotation={turn} tint={colour(ground?.ink ?? 0)} />
	{/each}
{/snippet}

<Container>{@render sheets(RINGS[0])}</Container>
<Container>{@render sheets(RINGS[1])}</Container>
<Container>{@render sheets(RINGS[2])}</Container>
<Container>
	{#each cells as { id, x, y } (id)}
		{@const ground = winBursts.grounds[id]}
		<Sprite key={ground?.card ?? 'maCell_empty'} visible={!!ground} anchor={0.5} {x} {y} width={CARD} height={CARD} />
	{/each}
</Container>
