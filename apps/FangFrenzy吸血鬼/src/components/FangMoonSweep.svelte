<script lang="ts">
	// Reel FX v1's column light at the spin press, Fang Frenzy's own (12-12). Spray Monkey lights a straight pink
	// column on each reel; here each reel gets a SLANTED MOONBEAM that slides down onto it from above the board and
	// fades — a wide soft shaft with a thin bright core, moonlight silver-violet, leaning like light through the
	// castle windows. Same timing table as v1 (the middle reel first, spreading out).
	import { Sprite } from 'pixi-svelte';
	import { BOARD_DIMENSIONS, SYMBOL_SIZE } from '../game/constants';
	import { getSymbolX } from '../game/utils';
	import { columnSweepAlpha, COLUMN_SWEEP } from '../game/reelFxV1';
	import { spinBreathElapsed } from '../game/spinBreath.svelte';
	import BoardContainer from './BoardContainer.svelte';

	const COLS = BOARD_DIMENSIONS.x;
	const MID_Y = (BOARD_DIMENSIONS.y * SYMBOL_SIZE) / 2;
	const LEAN = 0.2;
	const columns = Array.from({ length: COLS }, (_, i) => i);
</script>

<BoardContainer>
	{#each columns as col (col)}
		{@const a = columnSweepAlpha(col, spinBreathElapsed(), COLS)}
		{#if a > 0}
			{@const u = a / COLUMN_SWEEP.alpha}
			{@const drop = (1 - u) * SYMBOL_SIZE * 0.9}
			<Sprite key="fxGlow" anchor={0.5} x={getSymbolX(col) - drop * Math.sin(LEAN)} y={MID_Y - drop} rotation={LEAN}
				width={SYMBOL_SIZE * 1.05} height={SYMBOL_SIZE * 4.8} tint={0x8f7fe0} blendMode="add" alpha={a * 0.7} />
			<Sprite key="fxGlow" anchor={0.5} x={getSymbolX(col) - drop * Math.sin(LEAN)} y={MID_Y - drop} rotation={LEAN}
				width={SYMBOL_SIZE * 0.32} height={SYMBOL_SIZE * 4.4} tint={0xe6ecff} blendMode="add" alpha={a * 0.85} />
		{/if}
	{/each}
</BoardContainer>
