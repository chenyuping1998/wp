<script lang="ts">
	import Symbol from './Symbol.svelte';
	import SymbolWrap from './SymbolWrap.svelte';
	import { getSymbolX } from '../game/utils';
	import { BOARD_DIMENSIONS, presenceScale } from '../game/constants';
	import { stateGame, type ReelSymbol } from '../game/stateGame.svelte';
	import { WIN_RELEASE_MS } from '../game/symbolWin.svelte';

	type Props = { reelIndex: number; reelSymbol: ReelSymbol };
	const props: Props = $props();

	const motion = $derived(stateGame.board[props.reelIndex]?.reelState.motion);
	// the book row (0..2) once the reel is at rest; padding and moving strips have none
	const row = $derived.by(() => {
		if (motion === 'spinning') return null;
		const r = props.reelSymbol.symbolIndex - 1;
		return r >= 0 && r < BOARD_DIMENSIONS.y ? r : null;
	});

	// A cell leaving its win stays in the unmasked layer for WIN_RELEASE_MS, so the same Symbol instance
	// eases its pop back to 1 and fades its gilded frame (switching layers at once remounted the cell at
	// rest: a 1.12 -> 1.0 snap at the end of every win, filmed 12-02). Decided in the same derivation as
	// the layer itself: an effect setting a flag runs after the layer switch and comes too late.
	let winEndedAt = -Infinity;
	let wasWin = false;
	let releaseTick = $state(0);
	const inWinLayer = $derived.by(() => {
		void releaseTick;
		const isWin = props.reelSymbol.symbolState === 'win';
		if (wasWin && !isWin) winEndedAt = performance.now();
		wasWin = isWin;
		return isWin || performance.now() - winEndedAt < WIN_RELEASE_MS;
	});
	$effect(() => {
		if (!inWinLayer || props.reelSymbol.symbolState === 'win') return;
		const id = setTimeout(() => (releaseTick += 1), WIN_RELEASE_MS + 20);
		return () => clearTimeout(id);
	});

	// a cell that stands out of its cell at rest (a scatter, a tier-3/4 guest: Symbol.svelte presence) draws in the
	// unmasked layer too, over its neighbours and past the board's edge
	const raised = $derived(row !== null && presenceScale(props.reelSymbol.rawSymbol, false) > 1);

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
	<SymbolWrap x={getSymbolX(props.reelIndex)} y={props.reelSymbol.symbolY()} animating={inWinLayer || raised}>
		<Symbol
			reelIndex={props.reelIndex}
			{row}
			rawSymbol={props.reelSymbol.rawSymbol}
			state={props.reelSymbol.symbolState}
			spinning={motion === 'spinning'}
		/>
	</SymbolWrap>
{/if}
