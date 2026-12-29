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
		/** it goes on living out of sight: a squash that has begun ends there */
		hidden?: boolean;
		children: Snippet;
	};

	const props: Props = $props();
	const boardContext = getContextBoard();
	const show = $derived(
		(boardContext.animate && props.animating) || (!boardContext.animate && !props.animating),
	);
	// Drawn while any of it can be on the board: cells enter from above the mask and leave under it.
	const MARGIN = SYMBOL_SIZE * 0.62;
	const inFrame = $derived(props.y >= -MARGIN && props.y <= SYMBOL_SIZE * BOARD_DIMENSIONS.y + MARGIN);
</script>

{#if props.debug || (show && inFrame)}
	<Container x={props.x} y={props.y} visible={!props.hidden}>
		{@render props.children()}
	</Container>
{/if}
