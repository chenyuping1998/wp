<script lang="ts">
	// Draws a symbol in exactly one of the two board passes: resting symbols in
	// the back pass, animating (winning / hit) ones in the front pass above the
	// win dimmer. Off-window symbols are skipped.
	import type { Snippet } from 'svelte';
	import { Container } from 'pixi-svelte';
	import { getContextBoard } from 'components-shared';
	import { SYMBOL_SIZE, BOARD_DIMENSIONS } from '../game/constants';

	type Props = { x: number; y: number; animating: boolean; children: Snippet };
	const props: Props = $props();
	const boardContext = getContextBoard();
	const show = $derived((boardContext.animate && props.animating) || (!boardContext.animate && !props.animating));
	const inFrame = $derived(props.y >= -SYMBOL_SIZE * 0.5 && props.y <= SYMBOL_SIZE * (BOARD_DIMENSIONS.y + 0.5));
</script>

{#if show && inFrame}
	<Container x={props.x} y={props.y}>
		{@render props.children()}
	</Container>
{/if}
