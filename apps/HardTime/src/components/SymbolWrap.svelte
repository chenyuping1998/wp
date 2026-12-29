<script lang="ts">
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
	// Cull on the tile's edges, not its centre (Pickle Panic review 2026-11-18).
	// Culling on the centre dropped a tile that was half-way into the window
	// from above, or half-way out below, so a one-cell hole ran down every reel
	// at the start of each spin (and tiles popped in and out half-cut on a
	// cascade). In the masked layer a tile is now drawn while any part of it can
	// be inside the window; BoardMask clips the overhang. A padding tile parked
	// in its resting slot just outside the window stays unmounted, so the board
	// at rest draws exactly what it did before: no edge of an oversized special
	// peeking in, no idle act or landing squash on a hidden row. The unmasked
	// win layer keeps the strict centre test.
	const rowsHeight = SYMBOL_SIZE * BOARD_DIMENSIONS.y;
	// Reel FX v1 landing (2026-12-21): a reel now shoots ~1.26 cells past rest and springs back, and a landing
	// Wild / Scatter / Searchlight is already 'land' (animating) at the impact. The unmasked layer drew it riding
	// the overshoot half a cell below the housing (and a hidden-row Wild above it). So a symbol goes on top only
	// while its whole cell is inside the window; crossing an edge it stays in the masked layer. At rest every
	// visible row is inside, so a win or a landing act still overflows its cell exactly as before. 2 px covers the
	// backOut return's sub-pixel dip past rest.
	const inside = $derived(props.y - SYMBOL_SIZE / 2 >= -2 && props.y + SYMBOL_SIZE / 2 <= rowsHeight + 2);
	const onTop = $derived(props.animating && inside);
	const show = $derived((boardContext.animate && onTop) || (!boardContext.animate && !onTop));
	const parked = (y: number) =>
		Math.abs(y + SYMBOL_SIZE / 2) < 0.5 || Math.abs(y - rowsHeight - SYMBOL_SIZE / 2) < 0.5;
	const inFrame = $derived(
		(props.y >= 0 && props.y <= rowsHeight) ||
			(!boardContext.animate &&
				props.y > -SYMBOL_SIZE &&
				props.y < rowsHeight + SYMBOL_SIZE &&
				!parked(props.y)),
	);
</script>

{#if props.debug || (show && inFrame)}
	<Container x={props.x} y={props.y}>
		{@render props.children()}
	</Container>
{/if}
