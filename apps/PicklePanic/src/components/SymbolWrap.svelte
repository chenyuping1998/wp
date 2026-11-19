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
	const show = $derived(
		(boardContext.animate && props.animating) || (!boardContext.animate && !props.animating),
	);
	// One cell of slack each way (review 2026-11-18): a tile half-way into the
	// window from above, or half-way out below, has its centre outside the board,
	// and culling on the centre left a one-cell black hole running down every reel
	// at the start of each spin. BoardMask clips the overhang.
	const top = -SYMBOL_SIZE;
	const bottom = SYMBOL_SIZE * (BOARD_DIMENSIONS.y + 1);
	const inFrame = $derived(props.y >= top && props.y <= bottom);
</script>

{#if props.debug || (show && inFrame)}
	<Container x={props.x} y={props.y}>
		{@render props.children()}
	</Container>
{/if}
