<script lang="ts">
	import { untrack } from 'svelte';
	import { stateBet } from 'state-shared';
	import Symbol from './Symbol.svelte';
	import SymbolWrap from './SymbolWrap.svelte';
	import { getSymbolX } from '../game/utils';
	import { stateGame, type ReelSymbol } from '../game/stateGame.svelte';
	import type { SymbolState } from '../game/types';
	import { symbolTravelBlur, type SymbolLandWindow } from '../game/symbolMotion';
	import { BOARD_DIMENSIONS, SYMBOL_SIZE } from '../game/constants';
	import { symbolWinWindow } from '../game/symbolWinMotion';

	type Props = {
		reelIndex: number;
		reelSymbol: ReelSymbol;
	};

	const props: Props = $props();

	/**
	 * Which of Board's two layers a symbol draws into: the masked one, or the
	 * unmasked one on top. Anything whose effect overflows its cell has to go
	 * unmasked, or it is clipped at the cell edge.
	 *
	 * This used to test `symbolInfo.type === 'spine'`, which worked only because the
	 * win state happened to be a Spine. It is a plain sprite now (see
	 * SymbolWinAnim), so the type test would silently send every winning symbol
	 * back inside the mask and crop its glow to the cell.
	 */
	const isOverflowState = (state: SymbolState) => state === 'win' || state === 'explosion';

	const reelMotion = $derived(stateGame.board[props.reelIndex]?.reelState.motion);
	const edgeTravel=$derived((reelMotion==='fallingOut'||reelMotion==='fallingIn'||
		(reelMotion==='stopped'&&props.reelSymbol.symbolState==='spin'))&&
		props.reelSymbol.symbolIndexOfBoard>=0&&props.reelSymbol.symbolIndexOfBoard<BOARD_DIMENSIONS.y);
	const landingGap = $derived((props.reelSymbol.symbolIndexOfBoard + .5) * SYMBOL_SIZE - props.reelSymbol.symbolY.current);
	const blur = $derived(reelMotion === 'fallingOut' ? .76
		: reelMotion === 'fallingIn' ? .24 * Math.max(0, Math.min(1, (landingGap - 15) / 68))
		: props.reelSymbol.symbolState === 'spin' ? symbolTravelBlur(props.reelSymbol, props.reelSymbol.symbolY.current) : 0);

	const seed=$derived(props.reelIndex*251+(props.reelSymbol.symbolIndexOfBoard+1)*431);
	let landWindow=$state.raw<SymbolLandWindow>();
	$effect.pre(()=>{
		const state=props.reelSymbol.symbolState;
		if(state==='land')landWindow=untrack(()=>({at:performance.now(),turbo:stateBet.isTurbo,reel:reelMotion==='fallingIn'}));
		else if(state!=='win')landWindow=undefined;
	});

</script>

<!--
	The snippet parameter `forState` pins each completion callback to the state it
	was rendered for. It has to be a real per-render capture, not a $derived —
	a derived would be re-read at call time and the guard below could never fire.

	Reading symbolState at call time instead lets a completion from one
	presentation resolve another's. Concretely: 'land' renders SymbolSprite and
	runs a ~240ms squash whose promise chain calls oncomplete when it ends. If a
	win volley set the symbol to 'win' while that squash was still in flight,
	SymbolSprite unmounted but its chain still finished — and the callback,
	reading the *current* state, saw 'win' and resolved the win promise straight
	away. Board then moved the symbol to 'postWinStatic' before the win spine had
	played, so it never lit up.
-->
{#snippet symbolAt(forState: SymbolState)}
	<SymbolWrap
		x={getSymbolX(props.reelIndex)}
		y={props.reelSymbol.symbolY.current}
		animating={isOverflowState(forState)}
		{edgeTravel}
	>
		<Symbol
			state={forState}
			reelLanding={reelMotion==='fallingIn'}
			rawSymbol={props.reelSymbol.rawSymbol}
			{blur}
			idleSeed={seed}
			{landWindow}
			winWindow={forState==='win'?symbolWinWindow(props.reelSymbol):undefined}
			oncomplete={() => {
				// a completion from a presentation the symbol has already left
				if (props.reelSymbol.symbolState !== forState) return;
				if (forState === 'win') props.reelSymbol.oncomplete();
				if (forState === 'land') props.reelSymbol.symbolState = 'static';
			}}
		/>
	</SymbolWrap>
{/snippet}

{@render symbolAt(props.reelSymbol.symbolState)}
