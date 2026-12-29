<!--
	Reel FX v1 spin-press light (2026-12-21): a copy of the collaborator's components-pixi SpinBoardLight
	(origin/wip/20261129-wp-updates), kept local so the shared package is untouched. Per-reel light columns that
	open from the middle reel outward, a flash round the board edge, and the landing kick at the bottom of each
	reel. Drawn in board coordinates inside BoardContainer; additive.
-->
<script lang="ts">
	import type { Graphics as PixiGraphics } from 'pixi.js';
	import { Graphics } from 'pixi-svelte';

	const props: { width: number; height: number; columns: number; color: number; elapsed: number; flashAlpha: number; impacts: { reel: number; span: number; strength: number; age: number }[]; columnAlpha: (column: number, count: number, time: number) => number } = $props();
	const paint = (g: PixiGraphics, elapsed: number) => {
		g.clear();
		const { width, height, columns, color } = props;
		const cell = width / columns;
		for (let i = 0; i < columns; i++) {
			const alpha = props.columnAlpha(i, columns, elapsed);
			if (alpha <= 0) continue;
			const x = (i + 0.5) * cell;
			for (const spread of [0.48, 0.36, 0.24, 0.12]) {
				g.roundRect(x - spread * cell, 2, spread * 2 * cell, height - 4, cell * 0.13)
					.fill({ color, alpha: alpha * 0.105 });
			}
		}
		const flash = props.flashAlpha;
		if (elapsed < 720 && flash > 0) g.roundRect(-5, -5, width + 10, height + 10, 8)
			.stroke({ color, width: 3.5, alpha: flash * 0.76 });
		for (const impact of props.impacts) {
			const { reel, span, strength, age } = impact;
			const x = (reel + span / 2) * cell;
			const y = height - 4;
			const alpha = (1 - age) ** 2 * strength;
			const reach = cell * (0.25 + span * (0.23 + age * 0.30));
			g.ellipse(x, y, reach, 3 + age * 8).fill({ color, alpha: alpha * 0.62 });
			for (let i = 0; i < 7 + span; i++) {
				const side = i % 2 ? 1 : -1;
				const offset = 0.22 + i / (7 + span);
				const px = x + side * reach * offset * (0.55 + age);
				const py = y - 5 - cell * (0.32 + (i % 3) * 0.14) * (age * 2 - age * age);
				g.moveTo(px - side * (3 + 8 * age), py + 3).lineTo(px, py)
					.stroke({ color: i % 3 ? color : 0xfff6e7, width: 1.7 + (i % 3) * 0.65, alpha, cap: 'round' });
			}
		}
	};
</script>

<Graphics label="spray-spin-board-light" blendMode="add" draw={(g) => paint(g, props.elapsed)} />
