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
		/** mounted but not drawn: its clocks and callbacks still run */
		hidden?: boolean;
		children: Snippet;
	};

	const props: Props = $props();
	const boardContext = getContextBoard();
	const show = $derived(
		(boardContext.animate && props.animating) || (!boardContext.animate && !props.animating),
	);
	// Cull on the tile's edges, not its centre (Pickle Panic review 11-18, ported 12-29). On the centre a tile half-way
	// in from above or half-way out below was dropped: a bare row at the start of every spin. In the masked layer it is
	// drawn while any part can be inside; BoardMask clips the rest. A tile parked in its resting slot just outside stays
	// unmounted, so the board at rest is what it was. The unmasked win layer keeps the strict test.
	const rowsHeight = SYMBOL_SIZE * BOARD_DIMENSIONS.y;
	const parked = (y: number) =>
		Math.abs(y + SYMBOL_SIZE / 2) < 0.5 || Math.abs(y - rowsHeight - SYMBOL_SIZE / 2) < 0.5;
	const inFrame = $derived(
		(props.y >= 0 && props.y <= rowsHeight) ||
			(!boardContext.animate && props.y > -SYMBOL_SIZE && props.y < rowsHeight + SYMBOL_SIZE && !parked(props.y)),
	);
</script>

{#if props.debug || (show && inFrame)}
	<Container x={props.x} y={props.y} visible={!props.hidden}>
		{@render props.children()}
	</Container>
{/if}
