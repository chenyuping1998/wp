<script lang="ts">
	import { onMount, type Snippet } from 'svelte';
	import { BlurFilter } from 'pixi.js';
	import { Container, getContextApp } from 'pixi-svelte';
	import { getContextBoard } from 'components-shared';
	import { stateGame } from '../game/stateGame.svelte';
	import { SYMBOL_SIZE, BOARD_SIZES } from '../game/constants';
	import { createReelBlur } from '../game/reelMotion';
	import { clock } from '../game/clock.svelte';
	import { entryDrop } from '../game/impact';

	const props: { reelIndex: number; children: Snippet } = $props();
	const boardContext = getContextBoard();
	const reel = $derived(stateGame.board[props.reelIndex]);
	const app = getContextApp();
	// One directional filter per moving reel, rather than copies of every tile.
	// The animated foreground pass and settled reels stay sharp.
	const filter = new BlurFilter({ strengthX: 0, strengthY: 0, quality: 4, kernelSize: 15 });
	const filters = [filter];
	const blur = createReelBlur(SYMBOL_SIZE);
	let enabled = $state(false);
	/** the entry reveal drops the reel into its window (impact.ts); a reel that moves is never held by it */
	const drop = $derived(reel.reelState.motion === 'stopped' ? entryDrop(props.reelIndex, clock.now, BOARD_SIZES.height + SYMBOL_SIZE * 1.1) : 0);
	onMount(() => {
		const ticker = app.stateApp.pixiApplication?.ticker;
		const update = () => {
			const symbol = reel.reelState.symbols[0];
			const amount = blur.sample({
				now: performance.now(), key: symbol?.id,
				offset: symbol ? symbol.symbolY() - symbol.symbolIndex * SYMBOL_SIZE : 0,
				motion: boardContext.animate ? 'stopped' : reel.reelState.motion,
			});
			filter.strengthY = amount;
			enabled = amount > 0.1;
		};
		ticker?.add(update);
		return () => { ticker?.remove(update); filter.destroy(); };
	});
</script>

<Container label={`reel-${props.reelIndex}-${boardContext.animate ? 'foreground' : reel.reelState.motion}`} y={drop} filters={enabled ? filters : []}>
	{@render props.children()}
</Container>
