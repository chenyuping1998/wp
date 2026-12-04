<script lang="ts">
	import Symbol from './Symbol.svelte';
	import SymbolWrap from './SymbolWrap.svelte';
	import { getSymbolX } from '../game/utils';
	import { stateGame, type ReelSymbol } from '../game/stateGame.svelte';
	import type { SymbolState } from '../game/types';
	import { SYMBOL_SIZE, BOARD_DIMENSIONS } from '../game/constants';
	import { liveActCells } from '../game/frameActLive.svelte';
	import { symbolTravelBlur } from '../game/symbolMotion';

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

	// Cascading reels report motion as fallingOut / hanging / fallingIn / stopped
	// rather than the spinning reel's spinning / bouncing. Blur belongs to the
	// drop-out, which is the only genuinely fast movement; the fall-in ends in a
	// bounce and carrying full blur through it made symbols snap from heavily
	// smeared to perfectly sharp in a single frame.
	// A multiplier's cell draws no totem (Symbol.svelte), so nothing ever resolves its 'land' back to 'static': counted
	// here, one orb left on the board after a round that paid nothing kept boardActing true and every symbol's idle
	// motion off until the next spin (measured 2026-11-20: 30 of 30 moving before the spin, 0 of 29 after).
	const boardActing=$derived(stateGame.board.some(reel=>reel.reelState.anticipating||reel.reelState.symbols.slice(1,-1).some(symbol=>symbol.rawSymbol.watchValue===undefined&&['win','explosion','spin','land'].includes(symbol.symbolState))));
	const reelMotion = $derived(stateGame.board[props.reelIndex]?.reelState.motion);
	const blur = $derived(reelMotion === 'fallingOut' ? 1 : reelMotion === 'fallingIn' ? 0.35 : props.reelSymbol.symbolState === 'spin' ? symbolTravelBlur(props.reelSymbol, props.reelSymbol.symbolY.current) : 0);

	// Landing weight by tier. The Aegis is the symbol a player is looking for, so
	// it hits hardest; the low symbols make up most of every board and land
	// lightest, which stops the whole grid bouncing as one.
	const LANDING_IMPACT: Record<string, number> = {
		S: 1.25,
		H1: 1,
		H2: 1,
		H3: 0.95,
		H4: 0.95,
		H5: 0.9,
		L1: 0.7,
		L2: 0.7,
		L3: 0.7,
		L4: 0.7,
	};
	const landingImpact = $derived(LANDING_IMPACT[props.reelSymbol.rawSymbol.name] ?? 0.9);

	const inView = $derived(props.reelSymbol.symbolY.current >= 0 && props.reelSymbol.symbolY.current <= SYMBOL_SIZE * BOARD_DIMENSIONS.y);
	// A frame act that leaves the art square (game/frameActLive.svelte.ts: H1's crown, H5's banana)
	// is drawn in the unmasked layer wins use, only while the reel is at rest and the cell in the window. The act clock
	// is keyed to this cell, so the swap of component instance between the layers does not restart or cut it. Not
	// during 'land' (that would remount SymbolSprite mid-squash and replay it; S does not leave its square anyway).
	// Every caller of clearAllActs() empties liveActCells before the reels move, so the cell is back under the mask.
	const liftForAct = $derived(
		liveActCells.has(props.reelSymbol) &&
			reelMotion === 'stopped' &&
			['static', 'postWinStatic'].includes(props.reelSymbol.symbolState) &&
			inView,
	);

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
		animating={isOverflowState(forState) || liftForAct}
	>
		<Symbol
			state={forState}
   cell={{reel:props.reelIndex,row:Math.round(props.reelSymbol.symbolY.current / SYMBOL_SIZE)}}
   idle={!boardActing&&reelMotion==='stopped'&&(forState==='static'||forState==='postWinStatic')}
			rawSymbol={props.reelSymbol.rawSymbol}
			reelCell={props.reelSymbol}
			{inView}
			{blur}
			impact={landingImpact}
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
