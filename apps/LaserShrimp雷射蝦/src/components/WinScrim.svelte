<script lang="ts">
	// Dims every cell not in the win being presented. Drawn between the two
	// board passes, so the winning symbols (front pass) stay at full brightness.
	import { Graphics } from 'pixi-svelte';
	import type { Graphics as PixiGraphics } from 'pixi.js';
	import { stateGame } from '../game/stateGame.svelte';
	import { SYMBOL_SIZE, CELL_W, BOARD_DIMENSIONS } from '../game/constants';
	import { ease } from '../game/motion';

	const shade = $derived(0.58 * ease(stateGame.winClock / 128));

	const draw = (g: PixiGraphics) => {
		const lit = stateGame.winLitCells;
		if (!lit) return;
		const set = new Set(lit);
		for (let reel = 0; reel < BOARD_DIMENSIONS.x; reel++) {
			for (let row = 1; row <= BOARD_DIMENSIONS.y; row++) {
				if (!set.has(`${reel},${row}`)) g.rect(reel * CELL_W, (row - 1) * SYMBOL_SIZE, CELL_W, SYMBOL_SIZE);
			}
		}
		g.fill(0x020b10);
	};
</script>

<Graphics alpha={shade} {draw} />
