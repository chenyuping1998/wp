<script lang="ts">
	import { Graphics } from 'pixi-svelte';
	import type { Graphics as PixiGraphics } from 'pixi.js';

	import BoardContainer from './BoardContainer.svelte';
	import { BOARD_ART_DOT as U, BOARD_DIMENSIONS, BOARD_SIZES, SYMBOL_WIDTH } from '../game/constants';
	import { COLUMN_SWEEP, columnSweepAlpha } from '../game/reelFxV1';
	import { spinBreathElapsed } from '../game/spinBreath.svelte';

	/**
	 * Reel FX v1's column light at the press, as the hoist shafts' rail lamps: on each reel (the middle one first) pairs of
	 * lamps come on from the floor up along both rails, with a soft wash between them, on the art-pixel grid.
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
			for (let y = 0; y < reach; y += 8) {
				const top = rows - y - 8;
				const head = reach - y <= 16;
				for (const x of [x0 - 31, x0 + 27]) {
					g.rect(x * U, (top + 1) * U, 4 * U, 5 * U).fill({ color: 0xf8cf52, alpha: a * (head ? 1 : 0.6) });
					g.rect((x + 1) * U, (top + 2) * U, 2 * U, 3 * U).fill({ color: 0xfbeecd, alpha: a });
				}
				g.rect((x0 - 27) * U, top * U, 54 * U, 8 * U).fill({ color: 0xfbeecd, alpha: a * (head ? 0.26 : 0.12) });
			}
		}
	};
</script>

<BoardContainer>
	<Graphics {draw} blendMode="add" zIndex={5} />
</BoardContainer>
