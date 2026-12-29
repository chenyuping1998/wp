<script lang="ts">
	import Symbol from './Symbol.svelte';
	import SymbolWrap from './SymbolWrap.svelte';
	import type { ReelSymbol } from '../game/createTumbleReel.svelte';
	import { getSymbolX, getSymbolY } from '../game/utils';
	import { beastShow } from '../game/beastShow.svelte';
	import { stateGame } from '../game/stateGame.svelte';
	import type { Position } from '../game/types';

	type Props = { reelIndex: number; reelSymbol: ReelSymbol };
	const props: Props = $props();

	/** Landing weight: what hurts a boss comes down hardest, the bucket and the carrot lightest */
	const LANDING_IMPACT: Record<string, number> = { W: 1.2, H1: 1, H2: 1, M1: 0.9, M2: 0.9, L1: 0.75, L2: 0.75 };
	const landingImpact = $derived(LANDING_IMPACT[props.reelSymbol.rawSymbol.name] ?? 0.9);
	const moving = $derived(props.reelSymbol.symbolState === 'spin');

	const mine = (cells: readonly Position[]) => cells.some((cell) => cell.reel === props.reelIndex && cell.row === props.reelSymbol.symbolIndex);
	/** a big WILD lies here in one picture */
	const covered = $derived(beastShow.bigs.some((big) => mine(big.cells)));
	/** Steps back while other cells pay; never under a full-screen banner (it would read as an empty cell) */
	const light = $derived(beastShow.lit?.cells ?? (stateGame.winningCells.length ? stateGame.winningCells : null));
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
		hidden={covered}
	>
		<Symbol
			state={props.reelSymbol.symbolState}
			rawSymbol={props.reelSymbol.rawSymbol}
			{moving}
			cell={{ reel: props.reelIndex, row: props.reelSymbol.symbolIndex }}
			impact={landingImpact}
			{dim}
			oncomplete={() => {
				if (props.reelSymbol.symbolState !== forState) return;
				if (forState === 'win') props.reelSymbol.oncomplete();
				if (forState === 'land') props.reelSymbol.symbolState = 'static';
			}}
		/>
	</SymbolWrap>
{/if}
