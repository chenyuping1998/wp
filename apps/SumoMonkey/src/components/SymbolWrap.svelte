<script lang="ts">
	import { stateGame, stateGameDerived } from '../game/stateGame.svelte';
	import { getBoardSymbolTop } from '../game/expansionPreview';
	import type { Snippet } from 'svelte';

	import { Container } from 'pixi-svelte';
	import { getContextBoard } from 'components-shared';

	import { SYMBOL_SIZE, BOARD_DIMENSIONS } from '../game/constants';

	type Props = {
		debug?: boolean;
		x: number;
		y: number;
		animating: boolean;
		children: Snippet;
	};

	const props: Props = $props();
	const boardContext = getContextBoard();
	const show = $derived(
		(boardContext.animate && props.animating) || (!boardContext.animate && !props.animating),
	);
	const top = $derived(getBoardSymbolTop(stateGameDerived.boardLayout().contentOffset, SYMBOL_SIZE));
	const bottom = $derived(SYMBOL_SIZE * Math.min(stateGame.rows, stateGame.sourceRows));
	// Bottom edge: cull on the tile's edge, not its centre (Pickle Panic review
	// 2026-11-18). A tile half-way out below has its centre past `bottom`, and
	// dropping it left a half-cell hole at the foot of every reel as the spin
	// started (and under the wind-up lift). In the masked layer it is now drawn
	// until it has fully left; BoardMask clips the overhang. The padding tile
	// parked in its resting slot below the window stays unmounted, so the board
	// at rest draws exactly what it did before. The top already keeps a partly
	// exposed tile (getBoardSymbolTop); the unmasked win layer keeps the centre
	// test at the bottom.
	const parkedBelow = (y: number, b: number) => Math.abs(y - b - SYMBOL_SIZE / 2) < 0.5;
	const inFrame = $derived(
		props.y >= top &&
			(props.y <= bottom ||
				(!boardContext.animate && props.y < bottom + SYMBOL_SIZE && !parkedBelow(props.y, bottom))),
	);
</script>

{#if props.debug || (show && inFrame)}
	<Container x={props.x} y={props.y}>
		{@render props.children()}
	</Container>
{/if}
