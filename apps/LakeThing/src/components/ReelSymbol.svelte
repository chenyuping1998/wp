<script lang="ts">
	import Symbol from './Symbol.svelte';
	import SymbolWrap from './SymbolWrap.svelte';
	import type { ReelSymbol } from '../game/createTumbleReel.svelte';
	import { getSymbolX, getSymbolY } from '../game/utils';
	import { stateGame } from '../game/stateGame.svelte';
	import type { Position } from '../game/types';

	type Props = { reelIndex: number; reelSymbol: ReelSymbol };
	const props: Props = $props();

	/** Landing weight: what matters comes down hardest, the low ones lightest */
	const WEIGHT: Record<string, number> = { H: 1, L: 0.75, B: 1.1, J: 1.1, S: 1.2 };
	const landingImpact = $derived(WEIGHT[props.reelSymbol.rawSymbol.name[0]] ?? 0.9);
	const moving = $derived(props.reelSymbol.symbolState === 'spin' || props.reelSymbol.symbolState === 'sinking');

	const mine = (cells: readonly Position[]) => cells.some((cell) => cell.reel === props.reelIndex && cell.row === props.reelSymbol.symbolIndex);
	/** Steps back while other cells pay; never under a full-screen banner (it would read as an empty cell) */
	const light = $derived(stateGame.winningCells.length ? stateGame.winningCells : null);
	const dim = $derived(
		light !== null &&
			!stateGame.winCelebrationShow &&
			!moving &&
			props.reelSymbol.symbolState !== 'win' &&
			!mine(light),
	);
</script>

<!-- `forState` pins each completion to the state it was made for: a landing squash that ends while a win has already begun
     must not finish the win. A cleared cell (`explosion`) draws nothing. -->
{#if props.reelSymbol.symbolState !== 'explosion'}
	{@const forState = props.reelSymbol.symbolState}
	<SymbolWrap
		x={getSymbolX(props.reelIndex)}
		y={getSymbolY(props.reelSymbol.symbolIndex + props.reelSymbol.offset)}
		animating={props.reelSymbol.symbolState === 'win'}
	>
		<Symbol
			state={props.reelSymbol.symbolState}
			rawSymbol={props.reelSymbol.rawSymbol}
			{moving}
			cell={{ reel: props.reelIndex, row: props.reelSymbol.symbolIndex }}
			impact={landingImpact}
			raised={props.reelSymbol.raised}
			{dim}
			oncomplete={() => {
				if (props.reelSymbol.symbolState !== forState) return;
				if (forState === 'win') props.reelSymbol.oncomplete();
				if (forState === 'land') props.reelSymbol.symbolState = 'static';
			}}
		/>
	</SymbolWrap>
{/if}
