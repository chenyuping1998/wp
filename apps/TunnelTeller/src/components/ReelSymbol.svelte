<script lang="ts">
	import Symbol from './Symbol.svelte';
	import SymbolWrap from './SymbolWrap.svelte';
	import { getSymbolX } from '../game/utils';
	import { BOARD_DIMENSIONS } from '../game/constants';
	import { stateGame, type ReelSymbol } from '../game/stateGame.svelte';

	type Props = { reelIndex: number; reelSymbol: ReelSymbol };
	const props: Props = $props();

	const motion = $derived(stateGame.board[props.reelIndex]?.reelState.motion);
	// the book row (0..2) once the reel is at rest; padding and moving strips have none
	const row = $derived.by(() => {
		if (motion === 'spinning') return null;
		const r = props.reelSymbol.symbolIndex - 1;
		return r >= 0 && r < BOARD_DIMENSIONS.y ? r : null;
	});

	// 'land' is the reel engine's landing beat: hold it one short squash, then rest
	$effect(() => {
		if (props.reelSymbol.symbolState !== 'land') return;
		const cell = props.reelSymbol;
		const id = setTimeout(() => {
			if (cell.symbolState === 'land') cell.symbolState = 'static';
		}, 160);
		return () => clearTimeout(id);
	});
</script>

{#if props.reelSymbol}
	<SymbolWrap x={getSymbolX(props.reelIndex)} y={props.reelSymbol.symbolY()} animating={props.reelSymbol.symbolState === 'win'}>
		<Symbol
			reelIndex={props.reelIndex}
			{row}
			rawSymbol={props.reelSymbol.rawSymbol}
			state={props.reelSymbol.symbolState}
			spinning={motion === 'spinning'}
		/>
	</SymbolWrap>
{/if}
