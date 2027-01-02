<script lang="ts">
	import { getContextBoard } from 'components-shared';

	import Symbol from './Symbol.svelte';
	import SymbolCard from './SymbolCard.svelte';
	import SymbolWrap from './SymbolWrap.svelte';
	import { getSymbolInfo, getSymbolX } from '../game/utils';
	import { stateGame, type ReelSymbol } from '../game/stateGame.svelte';
	import { symbolFocus } from '../game/anticipationFocus';
	import { SYMBOL_SIZE, SYMBOL_WIDTH, BOARD_DIMENSIONS, BOARD_ART_DOT, artNameOf } from '../game/constants';
	import { FRAME_ACTS } from '../game/symbolFrameAct';
	import {
		cellKey,
		idleActOpened,
		liveActCells,
	} from '../game/frameActLive.svelte';
	import { boardLook, DIM_LOOK } from '../game/boardLook';
	import { untrack } from 'svelte';

	type Props = {
		reelIndex: number;
		reelSymbol: ReelSymbol;
	};

	const props: Props = $props();
	const symbolInfo = $derived(
		getSymbolInfo({ rawSymbol: props.reelSymbol.rawSymbol, state: props.reelSymbol.symbolState }),
	);


	const reelMotion = $derived(stateGame.board[props.reelIndex]?.reelState.motion);
	const blur = $derived(reelMotion === 'spinning' ? 1 : reelMotion === 'bouncing' ? 0.3 : 0);

	// While THIS reel is the one being teased, its symbols are lifted: slightly
	// larger, with an additive copy of their own art over them. The tease used to
	// be drawn entirely outside the reel — a lit column and a dim over the stopped
	// reels — so the reel that mattered was framed but never actually came
	// forward. Read per reel rather than per spin, because on a book with
	// anticipation [0,0,1,2,3] two reels can be teasing at different tiers.
	const focus = $derived(
		stateGame.board[props.reelIndex]?.reelState.anticipating
			? symbolFocus(stateGame.anticipation[props.reelIndex])
			: undefined,
	);

	const dim = $derived(
		stateGame.winningCells.length > 0 &&
			// Never while a full-screen celebration owns the screen. The win banner
			// lays its own 0.5 scrim over everything; a cell dimmed to 0.38 UNDER
			// that reads as an empty slot, which is what "symbols vanish during the
			// big win" turned out to be. Same rule the feature splash already
			// follows — see stateGame.winCelebrationShow.
			!stateGame.winCelebrationShow &&
			props.reelSymbol.symbolState !== 'win' &&
			stateGame.board[props.reelIndex]?.reelState.motion !== 'spinning' &&
			!stateGame.winningCells.some(
				(cell) => cell.reel === props.reelIndex && cell.row === props.reelSymbol.symbolIndex,
			),
	);

	/** the layer over the board: it draws the acting objects alone. Their cards stay in the board, under every object,
	 *  so a head or a falling can is never cut off by the next cell's card. */
	const over = getContextBoard().animate;
	const actKey = $derived(cellKey({ reel: props.reelIndex, row: props.reelSymbol.symbolIndex }));
	const liftForAct = $derived.by(() => {
		if (reelMotion === 'spinning' || !FRAME_ACTS[`${artNameOf(props.reelSymbol.rawSymbol)}_idle`]) return false;
		const y = props.reelSymbol.symbolY();
		if (y < 0 || y > SYMBOL_SIZE * BOARD_DIMENSIONS.y) return false;
		const state = props.reelSymbol.symbolState;
		if (state === 'win') return reelMotion === 'stopped';
		return (state === 'static' || state === 'postWinStatic') && liveActCells.has(actKey);
	});
	// a reel that spins again drops whatever its cells had running, and the idle start decision with it (the idle
	// clock wraps every 520 s and every cycle divides that, so a kept decision could match a window again much later)
	$effect(() => {
		if (props.reelSymbol.symbolState !== 'spin') return;
		const key = actKey;
		untrack(() => {
			liveActCells.delete(key);
			idleActOpened.delete(key);
		});
	});
</script>

{#if props.reelSymbol}
	{@const forState = props.reelSymbol.symbolState}
	{@const lifted =
		liftForAct ||
		('animationName' in symbolInfo && (props.reelSymbol.symbolState === 'land' || props.reelSymbol.symbolState === 'win'))}
	{@const x = getSymbolX(props.reelIndex)}
	{@const y = Math.round(props.reelSymbol.symbolY() / BOARD_ART_DOT) * BOARD_ART_DOT}
	{#if lifted && !over && y >= 0 && y <= SYMBOL_SIZE * BOARD_DIMENSIONS.y}
		<SymbolCard name={artNameOf(props.reelSymbol.rawSymbol)} {x} {y} alpha={dim ? DIM_LOOK[boardLook].alpha : 1} tint={dim ? DIM_LOOK[boardLook].tint : 0xffffff} />
	{/if}
	<SymbolWrap
		{x}
		{y}
		zIndex={over ? props.reelSymbol.symbolIndex : 0}
		animating={lifted}
	>
		<Symbol
			state={props.reelSymbol.symbolState}
			rawSymbol={props.reelSymbol.rawSymbol}
			{blur}
			{focus}
			card={!over}
			cell={{ reel: props.reelIndex, row: props.reelSymbol.symbolIndex }}
			{dim}
			oncomplete={() => {
				// a completion from a presentation the symbol has already left
				if (props.reelSymbol.symbolState !== forState) return;
				if (forState === 'win') props.reelSymbol.oncomplete();
				if (forState === 'land') props.reelSymbol.symbolState = 'static';
			}}
		/>
	</SymbolWrap>
{/if}
