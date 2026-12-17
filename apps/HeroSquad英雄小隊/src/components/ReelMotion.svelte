<script lang="ts">
	import { onDestroy, type Snippet } from 'svelte';
	import { BlurFilter } from 'pixi.js';
	import { Container, getContextApp } from 'pixi-svelte';
	import { getContextBoard } from 'components-shared';
	import { createSprayReelBlur } from 'utils-slots';
	import { SYMBOL_SIZE } from '../game/constants';
	import { stateGame } from '../game/stateGame.svelte';

	const props: { reelIndex: number; children: Snippet } = $props();
	const board = getContextBoard();
	const reel = $derived(stateGame.board[props.reelIndex]);
	const app = getContextApp();
	const filter = new BlurFilter({ strengthX: 0, strengthY: 0, quality: 2, kernelSize: 9 });
	const filters = [filter];
	const blur = createSprayReelBlur(SYMBOL_SIZE);
	let enabled = $state(false);
	$effect(() => {
		const ticker = app.stateApp.pixiApplication?.ticker;
		const update = () => {
			const state = reel.reelState;
			const symbol = state.symbols[0];
			const amount = blur.sample({
				now: performance.now(),
				key: symbol?.id,
				offset: symbol ? symbol.symbolY() - symbol.symbolIndex * SYMBOL_SIZE : 0,
				motion: board.animate ? 'stopped' : state.fakeSpin ? 'fake' : state.motion,
				fullSpeed: state.spinOptions().reelSpinSpeed,
			});
			filter.strengthY = amount;
			enabled = amount > 0.1;
		};
		ticker?.add(update);
		return () => ticker?.remove(update);
	});
	onDestroy(() => filter.destroy());
</script>

<Container label={`reel-${props.reelIndex}-${board.animate ? 'foreground' : reel.reelState.motion}`} filters={enabled ? filters : []} sortableChildren>
	{@render props.children()}
</Container>

