<script lang="ts">
	// Reel FX v1's column accent at the spin press, in SCARLET DRAW's own hand: the press kicks up the street. Each reel
	// throws a puff of dust off the foot of the frame and the low sun runs up the column behind it, the middle reel
	// first and the outer ones after (reelFxV1's timing table).
	import { Sprite } from 'pixi-svelte';
	import { BOARD_DIMENSIONS, BOARD_SIZES, SYMBOL_SIZE } from '../game/constants';
	import { getSymbolX } from '../game/utils';
	import { columnSweepAlpha, columnSweepTiming, COLUMN_SWEEP } from '../game/reelFxV1';
	import { spinBreathElapsed } from '../game/spinBreath.svelte';
	import BoardContainer from './BoardContainer.svelte';
	import Cel from './Cel.svelte';

	const COLS = BOARD_DIMENSIONS.x;
	const S = SYMBOL_SIZE, H = BOARD_SIZES.height;
	const { startMs } = columnSweepTiming(COLS);
	const columns = Array.from({ length: COLS }, (_, i) => i);
</script>

<BoardContainer>
	{#each columns as col (col)}
		{@const age = spinBreathElapsed() - startMs[col]}
		{@const a = columnSweepAlpha(col, spinBreathElapsed(), COLS)}
		{#if age >= 0 && age < 620}
			{@const rise = 1 - (1 - Math.min(1, age / 430)) ** 2}
			<Sprite key="bloomGlow" anchor={0.5} x={getSymbolX(col)} y={H * (1.04 - 0.72 * rise)} width={S * 1.15} height={S * (1.6 + 1.5 * rise)}
				tint={0xff8f3c} blendMode="add" alpha={a / COLUMN_SWEEP.alpha * 0.4} eventMode="none" />
			<Cel key="sdDustLand" t={age / 620} anchor={{ x: 0.5, y: 0.86 }} x={getSymbolX(col)} y={H + S * 0.1}
				width={S * 1.5} height={S * 1.05} flip={col % 2 === 1} alpha={0.8} />
		{/if}
	{/each}
</BoardContainer>
