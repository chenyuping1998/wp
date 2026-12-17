<script lang="ts">
	// 轉輪效果 v1（wp/tools/reel-fx-v1）：按下 spin 時每欄一道柔光，中間先亮、往兩邊擴散。
	// 用遊戲原有的 fxGlow 柔光圖拉長成光柱（add），不畫硬邊；顏色是噴漆的粉紅，
	// 不沿用對方的金色。寬 1.2 格、高 4.6 格、峰值 alpha 0.72。
	import { Sprite } from 'pixi-svelte';
	import { BOARD_DIMENSIONS, SYMBOL_SIZE } from '../game/constants';
	import { getSymbolX } from '../game/utils';
	import { columnSweepAlpha, COLUMN_SWEEP } from '../game/reelFxV1';
	import { spinBreathElapsed } from '../game/spinBreath.svelte';
	import symbolManifest from '../game/artBriefSymbols.json';
	import BoardContainer from './BoardContainer.svelte';

	const THEME = (symbolManifest as { theme?: string }).theme ?? 'spray';
	const TINT = THEME === 'gallery' ? 0x86b4ff : THEME === 'fjord' ? 0xffc865 : 0xff5fb8;
	const COLS = BOARD_DIMENSIONS.x;
	const MID_Y = (BOARD_DIMENSIONS.y * SYMBOL_SIZE) / 2;
	const columns = Array.from({ length: COLS }, (_, i) => i);
</script>

<BoardContainer>
	{#each columns as col (col)}
		{@const a = columnSweepAlpha(col, spinBreathElapsed(), COLS)}
		{#if a > 0}
			<Sprite
				key="fxGlow"
				anchor={0.5}
				x={getSymbolX(col)}
				y={MID_Y}
				width={SYMBOL_SIZE * COLUMN_SWEEP.widthCells}
				height={SYMBOL_SIZE * COLUMN_SWEEP.heightCells}
				tint={TINT}
				blendMode="add"
				alpha={a}
			/>
		{/if}
	{/each}
</BoardContainer>
