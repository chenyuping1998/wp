<script lang="ts">
	import { Graphics } from 'pixi-svelte';
	import type { Graphics as PixiGraphics } from 'pixi.js';

	import BoardContainer from './BoardContainer.svelte';
	import { BOARD_ART_DOT as U, BOARD_DIMENSIONS, BOARD_SIZES, SYMBOL_WIDTH } from '../game/constants';
	import { COLUMN_SWEEP, columnSweepAlpha } from '../game/reelFxV1';
	import { spinBreathElapsed } from '../game/spinBreath.svelte';

	/**
	 * Reel FX v1's column light at the press, as a torch: on each reel (the middle one first) a stepped beam from above
	 * the board swings down its cells, with a pale round end, on the art-pixel grid.
	 */
	const draw = (g: PixiGraphics) => {
		g.clear();
		const at = spinBreathElapsed();
		if (!Number.isFinite(at)) return;
		const rows = Math.round(BOARD_SIZES.height / U);
		for (let col = 0; col < BOARD_DIMENSIONS.x; col++) {
			const a = columnSweepAlpha(col, at, BOARD_DIMENSIONS.x);
			if (a <= 0) continue;
			const u = Math.min(1, a / COLUMN_SWEEP.alpha);
			const x0 = Math.round((col * SYMBOL_WIDTH) / U) + 32;
			const reach = Math.round(rows * (0.35 + 0.65 * u));
			for (let y = 0; y < reach; y += 4) {
				const half = 6 + Math.round((y / rows) * 22);
				const lean = Math.round((1 - u) * 10 * (y / rows));
				g.rect((x0 - half + lean) * U, y * U, 2 * half * U, 4 * U).fill({ color: 0xfeef6f, alpha: a * 0.3 });
				g.rect((x0 - half / 2 + lean) * U, y * U, half * U, 4 * U).fill({ color: 0xfdfdfd, alpha: a * 0.22 });
			}
		}
	};
</script>

<BoardContainer>
	<Graphics {draw} blendMode="add" zIndex={5} />
</BoardContainer>
