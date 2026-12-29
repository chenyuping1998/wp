<script lang="ts">
	import ReelSymbol from './ReelSymbol.svelte';
	import { SYMBOL_SIZE, BOARD_DIMENSIONS } from '../game/constants';
	import { stateGame } from '../game/stateGame.svelte';

	const props: { reelIndex: number } = $props();

	/**
	 * Only the cells of the strip that can be seen are mounted (12-29, "不能卡卡的").
	 *
	 * A spin hands every reel a strip of 18 to 46 symbols, about 190 over the board, and each one used to be a
	 * component from the first frame to the stop although SymbolWrap draws only those inside the frame. Every one of them
	 * worked out its own place on every frame of the roll.
	 *
	 * Keyed by the cell's own id: when a spin exchanges its strip (at the press, at the round's answer, at the stop) the
	 * cells still on screen keep their components instead of being built again. The window is one cell wider than
	 * SymbolWrap's test, which still decides what is drawn.
	 */
	const HEIGHT = SYMBOL_SIZE * BOARD_DIMENSIONS.y;
	const reelState = $derived(stateGame.board[props.reelIndex].reelState);
	const symbols = $derived(reelState.symbols);
	const top = $derived(symbols.length ? symbols[0].symbolY() - symbols[0].symbolIndex * SYMBOL_SIZE : 0);
	const first = $derived(Math.max(0, Math.ceil(-top / SYMBOL_SIZE) - 1));
	const last = $derived(Math.min(symbols.length - 1, Math.floor((HEIGHT - top) / SYMBOL_SIZE) + 1));
	const inView = $derived(symbols.slice(first, last + 1));
	/** the strip hangs a little low (the stop) or its end stands a little high (the wind-up, the bounce back) */
	const low = $derived(top > SYMBOL_SIZE / 2 + 0.5);
	const high = $derived(top + (symbols.length - 0.5) * SYMBOL_SIZE < HEIGHT - 0.5);
</script>

{#each inView as reelSymbol (reelSymbol.id)}
	<ReelSymbol reelIndex={props.reelIndex} {reelSymbol} />
{/each}
{#if low && reelState.above}
	<ReelSymbol reelIndex={props.reelIndex} reelSymbol={reelState.above} />
{/if}
{#if high && reelState.below}
	<ReelSymbol reelIndex={props.reelIndex} reelSymbol={reelState.below} />
{/if}
