<script lang="ts">
	import Symbol from './Symbol.svelte';
	import SymbolWrap from './SymbolWrap.svelte';
	import { getSymbolX } from '../game/utils';
	import { stateGame, type ReelSymbol } from '../game/stateGame.svelte';
	import { symbolFocus } from '../game/anticipationFocus';

	type Props = { reelIndex: number; reelSymbol: ReelSymbol };
	const props: Props = $props();

	const reelState = $derived(stateGame.board[props.reelIndex]?.reelState);
	// 'bouncing' is the overshoot at the end of a stop: still moving, far slower
	const blur = $derived(reelState?.motion === 'spinning' ? 1 : reelState?.motion === 'bouncing' ? 0.3 : 0);

	/** Landing weight: what a player looks for hits hardest, the letters land lightest */
	const LANDING_IMPACT: Record<string, number> = {
		S: 1.25, W: 1.2, P: 1.2, H1: 1, H2: 1, H3: 0.95, H4: 0.95, H5: 0.95, L1: 0.7, L2: 0.7, L3: 0.7, L4: 0.7,
	};
	const landingImpact = $derived(LANDING_IMPACT[props.reelSymbol.rawSymbol.name] ?? 0.9);

	/** the reel being teased comes forward */
	const focus = $derived(reelState?.anticipating ? symbolFocus(stateGame.anticipation[props.reelIndex]) : undefined);

	/** Steps back while other cells pay; never under a full-screen banner (it would read as an empty cell) */
	const dim = $derived(
		stateGame.winningCells.length > 0 &&
			!stateGame.winCelebrationShow &&
			props.reelSymbol.symbolState !== 'win' &&
			reelState?.motion !== 'spinning' &&
			!stateGame.winningCells.some((cell) => cell.reel === props.reelIndex && cell.row === props.reelSymbol.symbolIndex),
	);
</script>

<!-- `forState` pins each completion to the state it was made for: a landing squash that ends while a win has already begun
     must not finish the win. -->
{#if props.reelSymbol}
	{@const forState = props.reelSymbol.symbolState}
	<SymbolWrap
		x={getSymbolX(props.reelIndex)}
		y={props.reelSymbol.symbolY()}
		animating={props.reelSymbol.symbolState === 'win'}
	>
		<Symbol
			state={props.reelSymbol.symbolState}
			rawSymbol={props.reelSymbol.rawSymbol}
			{blur}
			{focus}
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
