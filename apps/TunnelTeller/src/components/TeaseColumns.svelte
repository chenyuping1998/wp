<script lang="ts">
	/** The reels that keep spinning after two dynamite: their column lights while they run. */
	import { Graphics } from 'pixi-svelte';
	import type { Graphics as PixiGraphics } from 'pixi.js';
	import { getContext } from '../game/context';
	import { clock } from '../game/clock.svelte';
	import { SYMBOL_SIZE, BOARD_SIZES, GREY } from '../game/constants';

	const context = getContext();
	const live = $derived(
		context.stateGame.teaseReels.filter((r) => context.stateGame.board[r]?.reelState.motion !== 'stopped'),
	);
	const pulse = $derived(live.length ? 0.5 + 0.5 * Math.sin((clock.now / 1000) * Math.PI * 4) : 0);
</script>

{#if live.length}
	<Graphics
		draw={(g: PixiGraphics) => {
			g.clear();
			for (const r of live) {
				g.roundRect(r * SYMBOL_SIZE + 3, 3, SYMBOL_SIZE - 6, BOARD_SIZES.height - 6, 16);
				g.fill({ color: GREY.glow, alpha: 0.18 + 0.12 * pulse });
				g.roundRect(r * SYMBOL_SIZE + 3, 3, SYMBOL_SIZE - 6, BOARD_SIZES.height - 6, 16);
				g.stroke({ width: 6, color: GREY.glow, alpha: 0.7 + 0.3 * pulse });
			}
		}}
	/>
{/if}
