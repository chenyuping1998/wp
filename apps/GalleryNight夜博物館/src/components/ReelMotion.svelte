<script lang="ts">
	import { onDestroy, type Snippet } from 'svelte';
	import { BlurFilter } from 'pixi.js';
	import { Container, getContextApp } from 'pixi-svelte';
	import { getContextBoard } from 'components-shared';
	import { stateGame } from '../game/stateGame.svelte';
	import { SYMBOL_SIZE } from '../game/constants';
	import { createSprayReelBlur } from 'utils-slots';

	const props: { reelIndex: number; children: Snippet } = $props();
	const boardContext = getContextBoard();
	const reel = $derived(stateGame.board[props.reelIndex]);
	const app = getContextApp();
	// One directional filter per moving reel, rather than copies of every tile.
	// The animated foreground pass and settled reels stay sharp.
	const filter = new BlurFilter({ strengthX: 0, strengthY: 0, quality: 2, kernelSize: 9 });
	const filters = [filter];
	const blur = createSprayReelBlur(SYMBOL_SIZE);
	let enabled = $state(false);
	$effect(() => {
		const ticker = app.stateApp.pixiApplication?.ticker;
		const update = () => {
			const symbol = reel.reelState.symbols[0];
			const amount = blur.sample({
				now: performance.now(), key: symbol?.id,
				offset: symbol ? symbol.symbolY() - symbol.symbolIndex * SYMBOL_SIZE : 0,
				// 12-11（使用者：轉輪鈍鈍的）：等結果的整段全速空轉都算 'fake'，模糊被壓在 7px（全速 'spinning' 是 13px），
				// 看起來像清楚的圖在滑。起步加速過了（motion 已是 spinning）就用全速模糊。
				motion: boardContext.animate ? 'stopped' : reel.reelState.fakeSpin && reel.reelState.motion !== 'spinning' ? 'fake' : reel.reelState.motion,
				fullSpeed: reel.reelState.spinOptions().reelSpinSpeed,
			});
			filter.strengthY = amount;
			enabled = amount > 0.1;
		};
		ticker?.add(update);
		return () => ticker?.remove(update);
	});
	onDestroy(() => filter.destroy());
</script>

<Container label={`reel-${props.reelIndex}-${boardContext.animate ? 'foreground' : reel.reelState.motion}`} filters={enabled ? filters : []}>
	{@render props.children()}
</Container>
