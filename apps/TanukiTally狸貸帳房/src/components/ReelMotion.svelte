<script lang="ts">
	import { onMount, type Snippet } from 'svelte';
	import { BlurFilter } from 'pixi.js';
	import { Container, getContextApp } from 'pixi-svelte';
	import { getContextBoard } from 'components-shared';
	import { stateGame } from '../game/stateGame.svelte';
	import { SYMBOL_SIZE, BOARD_SIZES } from '../game/constants';
	import { createSprayReelBlur } from 'utils-slots';
	import { clock } from '../game/clock.svelte';
	import { entryDrop } from '../game/impact';

	const props: { reelIndex: number; children: Snippet } = $props();
	const boardContext = getContextBoard();
	const reel = $derived(stateGame.board[props.reelIndex]);
	const app = getContextApp();
	// One directional filter per moving reel, rather than copies of every tile.
	// The animated foreground pass and settled reels stay sharp.
	// quality 2 / kernel 9: one vertical pass (strengthX stays 0, so pixi skips the X pass), half the samples of the old 4/15 (2026-12-06 review "Performance issues")
	let activeFilters = $state.raw<BlurFilter[]>([]);
	/** the entry reveal drops the reel into its window (impact.ts); a reel that moves is never held by it */
	const drop = $derived(reel.reelState.motion === 'stopped' ? entryDrop(props.reelIndex, clock.now, BOARD_SIZES.height + SYMBOL_SIZE * 1.1) : 0);
	onMount(() => {
		if (boardContext.animate) return;
		const filter = new BlurFilter({ strengthX: 0, strengthY: 0, quality: 2, kernelSize: 9 });
		const filters = [filter];
		const sharp: BlurFilter[] = [];
		const blur = createSprayReelBlur(SYMBOL_SIZE);
		const ticker = app.stateApp.pixiApplication?.ticker;
		const update = () => {
			const symbol = reel.reelState.symbols[0];
			const amount = blur.sample({
				now: performance.now(), key: symbol?.id,
				offset: symbol ? symbol.symbolY() - symbol.symbolIndex * SYMBOL_SIZE : 0,
				motion: reel.reelState.fakeSpin ? 'fake' : reel.reelState.motion,
				fullSpeed: reel.reelState.spinOptions().reelSpinSpeed,
			});
			filter.strengthY = amount;
			activeFilters = amount > 0.1 ? filters : sharp;
		};
		ticker?.add(update);
		return () => { ticker?.remove(update); filter.destroy(); };
	});
</script>

<Container label={`reel-${props.reelIndex}-${boardContext.animate ? 'foreground' : reel.reelState.motion}`} y={drop} filters={activeFilters}>
	{@render props.children()}
</Container>
