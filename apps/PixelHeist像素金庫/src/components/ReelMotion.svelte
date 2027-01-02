<script lang="ts">
	import type { Snippet } from 'svelte';
	import type { Graphics as Pen } from 'pixi.js';
	import { Container, Graphics } from 'pixi-svelte';
	import { getContextBoard } from 'components-shared';
	import { BOARD_ART_DOT as U, BOARD_SIZES, reelCenterX } from '../game/constants';
	import { pixelPen } from '../game/heistFx';
	import { stateGame } from '../game/stateGame.svelte';

	const props: { reelIndex: number; children: Snippet } = $props();
	const board = getContextBoard();
	const reel = $derived(stateGame.board[props.reelIndex]);

	// Track the strip itself. A symbol coming round again has moved exactly one
	// pitch modulo 48. Only draw in the masked layer and leave the faces clear.
	const streaks = (g: Pen) => {
		g.clear();
		const symbol = reel.reelState.symbols[0];
		if (!symbol) return;
		const y = Math.round(symbol.symbolY() / U);
		const x = reelCenterX(props.reelIndex) / U;
		const box = pixelPen(g, U);
		for (const side of [-1, 1]) {
			const phase = (y + props.reelIndex * 13 + side * 9) % 48;
			for (let top = phase - 48; top < BOARD_SIZES.height / U; top += 48) {
				box(x + 27 * side, top, 1, 23, 0xbdc2d9, 0.45);
				box(x + 27 * side, top + 19, 1, 5, 0xfdfdfd);
				box(x + 23 * side, top + 28, 1, 9, 0x49e7fb, 0.72);
			}
		}
	};
</script>

<Container label={`reel-${props.reelIndex}-${board.animate ? 'foreground' : reel.reelState.motion}`} sortableChildren>
	{@render props.children()}
	{#if !board.animate && reel.reelState.motion === 'spinning'}
		<Graphics zIndex={2} draw={streaks} />
	{/if}
</Container>
