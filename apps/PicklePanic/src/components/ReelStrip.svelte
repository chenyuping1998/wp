<script lang="ts">
	import ReelSymbol from './ReelSymbol.svelte';
	import { getContext } from '../game/context';
	import { SYMBOL_SIZE, BOARD_DIMENSIONS } from '../game/constants';

	const props: { reelIndex: number } = $props();
	const context = getContext();

	/**
	 * Only the cells of the strip that can be seen are mounted (2026-12-29, from Tan Lines).
	 *
	 * A spin hands every reel a strip of padding, and each symbol of it used to be a component from the first frame to the
	 * stop although SymbolWrap draws only those inside the frame - in both layers (the board and the win layer above it).
	 * Every one of them worked out its own place on every frame of the roll.
	 *
	 * Keyed by the cell's own id (createReelForSpinning's keepCellsMounted): when a spin exchanges its strip (at the press,
	 * at the round's answer, at the stop) the cells still on screen keep their components instead of being built again. The
	 * window is one cell wider than SymbolWrap's test, which still decides what is drawn; at rest it is the whole reel.
	 */
	const HEIGHT = SYMBOL_SIZE * BOARD_DIMENSIONS.y;
	const symbols = $derived(context.stateGame.board[props.reelIndex].reelState.symbols);
	const top = $derived(symbols.length ? symbols[0].symbolY() - (symbols[0].symbolIndex + 0.5) * SYMBOL_SIZE : 0);
	const first = $derived(Math.max(0, Math.floor(-top / SYMBOL_SIZE) - 2));
	const last = $derived(Math.min(symbols.length - 1, Math.floor((HEIGHT - top) / SYMBOL_SIZE) + 1));
	const near = $derived(symbols.slice(first, last + 1));
</script>

{#each near as reelSymbol (reelSymbol.id)}
	<ReelSymbol reelIndex={props.reelIndex} {reelSymbol} />
{/each}
