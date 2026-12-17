<script lang="ts">
	import Symbol from './Symbol.svelte';
	import SymbolWrap from './SymbolWrap.svelte';
	import { getSymbolX } from '../game/utils';
	import { cellKey, stateGame, type ReelSymbol } from '../game/stateGame.svelte';
	import type { SymbolState } from '../game/types';

	type Props = { reelIndex: number; reelSymbol: ReelSymbol };
	const props: Props = $props();

	// A completion is pinned to the state that produced it, so a late callback
	// from a presentation the symbol has already left cannot advance it.
	const makeOnComplete = (forState: SymbolState) => () => {
		if (props.reelSymbol.symbolState !== forState) return;
		if (forState === 'win') props.reelSymbol.oncomplete();
		if (forState === 'land') props.reelSymbol.symbolState = 'static';
	};
	const oncomplete = $derived(makeOnComplete(props.reelSymbol.symbolState));
	const row = $derived(props.reelSymbol.symbolIndex);
	const hit = $derived(stateGame.shotPose?.key === cellKey({ reel: props.reelIndex, row }));
</script>

<SymbolWrap
	x={getSymbolX(props.reelIndex)}
	y={props.reelSymbol.symbolY()}
	animating={props.reelSymbol.symbolState === 'win' || hit}
>
	<Symbol
		rawSymbol={props.reelSymbol.rawSymbol}
		state={props.reelSymbol.symbolState}
		reel={props.reelIndex}
		{row}
		{oncomplete}
	/>
</SymbolWrap>
