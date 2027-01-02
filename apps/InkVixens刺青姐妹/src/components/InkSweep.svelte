<script lang="ts">
	// Reel FX v1's column light at the spin press, in this game's own material (2027-01-02): a drop of ink lands at the
	// top of each reel, runs down it and bleeds sideways until the column is a pale wash, then it dries away. Same timing
	// table as v1 (the middle reel first, spreading out).
	import { Graphics } from 'pixi-svelte';
	import type { Graphics as PixiGraphics } from 'pixi.js';
	import { BOARD_DIMENSIONS, SYMBOL_SIZE } from '../game/constants';
	import { getSymbolX } from '../game/utils';
	import { COLUMN_SWEEP } from '../game/reelFxV1';
	import { spinBreathElapsed } from '../game/spinBreath.svelte';
	import BoardContainer from './BoardContainer.svelte';

	const S = SYMBOL_SIZE;
	const H = BOARD_DIMENSIONS.y * S;
	const TINTS = [0x2fb7a6, 0xc22b45, 0x3aa0b8, 0xc22b45, 0x2fb7a6];
	const clamp = (v: number) => Math.max(0, Math.min(1, v));
	const STEPS = 12;

	function wash(g: PixiGraphics, col: number, length: number, half: number, color: number, alpha: number) {
		const x = getSymbolX(col);
		const edge = (i: number, side: number) => {
			const t = i / STEPS;
			const ripple = Math.sin(i * 2.3 + col * 1.9 + side) * 0.16 + Math.sin(i * 4.1 + col) * 0.08;
			return { x: x + side * half * (1 + ripple) * (1 - 0.72 * t ** 5), y: t * length };
		};
		const left = Array.from({ length: STEPS + 1 }, (_, i) => edge(i, -1));
		const right = Array.from({ length: STEPS + 1 }, (_, i) => edge(STEPS - i, 1));
		g.poly([...left, ...right]).fill({ color, alpha });
	}
	function draw(g: PixiGraphics) {
		const elapsed = spinBreathElapsed();
		for (let col = 0; col < BOARD_DIMENSIONS.x; col++) {
			const start = COLUMN_SWEEP.startMs[col] ?? 0, end = COLUMN_SWEEP.endMs[col] ?? 700;
			if (elapsed <= start || elapsed >= end) continue;
			const t = (elapsed - start) / (end - start);
			const run = 1 - (1 - clamp(t / 0.5)) ** 2;
			const bleed = clamp((t - 0.12) / 0.7) ** 0.7;
			const dry = 1 - clamp((t - 0.5) / 0.5);
			const color = TINTS[col % TINTS.length];
			wash(g, col, H * run, S * (0.07 + 0.42 * bleed), color, 0.2 * dry);
			wash(g, col, H * run, S * (0.05 + 0.26 * bleed), color, 0.26 * dry);
			wash(g, col, H * run, S * 0.045 * (1 + bleed), 0xf4e6d2, 0.5 * dry * (1 - bleed * 0.6));
		}
	}
</script>

<BoardContainer>
	<Graphics {draw} eventMode="none" />
</BoardContainer>
