<script lang="ts">
	import Symbol from './Symbol.svelte';
	import SymbolWrap from './SymbolWrap.svelte';
	import { getSymbolX } from '../game/utils';
	import { stateGame, type ReelSymbol } from '../game/stateGame.svelte';
	import { SYMBOL_SIZE, SYMBOL_WIDTH, BOARD_DIMENSIONS } from '../game/constants';
	import { isDrawn } from '../game/symbolFrameAct';
	import {
		ACT_SHADOW_CLIP,
		type ActShadowClip,
		cellKey,
		idleActOpened,
		liveActCells,
		LIFT_ON_LAND,
	} from '../game/frameActLive.svelte';
	import ActShadowClipRect from './ActShadowClip.svelte';
	import { setContext, untrack } from 'svelte';

	type Props = {
		reelIndex: number;
		reelSymbol: ReelSymbol;
	};

	const props: Props = $props();
	// what the reel is doing, 0..1: spinning, rocking back from its stop, standing (SymbolSprite)
	const reelMotion = $derived(stateGame.board[props.reelIndex]?.reelState.motion);
	const blur = $derived(reelMotion === 'spinning' ? 1 : reelMotion === 'bouncing' ? 0.3 : 0);

	/**
	 * Stand down while some OTHER cell is paying.
	 *
	 * Not applied to a cell that is itself in the volley, and not while the reel
	 * is moving — a dimmed symbol mid-spin would fight the motion blur and read
	 * as the reel going dark.
	 */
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

	// A cell CarRun draws itself (the car it took over, the road tiles): kept mounted at alpha 0
	// so a 'win' state still completes, but never seen under or round the road tile.
	const carCovered = $derived(
		stateGame.board[props.reelIndex]?.reelState.motion !== 'spinning' &&
			stateGame.carCells.some((cell) => cell.reel === props.reelIndex && cell.row === props.reelSymbol.symbolIndex),
	);
	// On a reel that has come down the lower cell is drawn over the one above it: what leaps out of a cell goes up, over
	// its neighbour's card (12-25: this went by the order the strip was built in, and a card could cover a leaping
	// symbol). The knight overhangs his cell (1.2 cells tall): over both his neighbours.
	const zIndex = $derived(
		reelMotion === 'spinning' ? 0 : props.reelSymbol.symbolIndex + (props.reelSymbol.rawSymbol.name === 'CAR' ? 20 : 0),
	);

	// While a cell's idle, its win or a feature symbol's landing is on, it is drawn in the board's UNMASKED layer
	// (SymbolWrap `animating`), over the mask's edge and the neighbouring cells: the drawings leave the symbol's square
	// (game/frameActLive.svelte.ts). The landing of a feature symbol lifts as soon as the strip stands.
	const actKey = $derived(cellKey({ reel: props.reelIndex, row: props.reelSymbol.symbolIndex }));
	// while lifted, the shadow copy is masked to the board window (ACT_SHADOW_CLIP); the cell frame is its centre
	let shadowClipG = $state.raw<ActShadowClip['g']>(null);
	const shadowClip: ActShadowClip = {
		get g() {
			return shadowClipG;
		},
		set g(v) {
			shadowClipG = v;
		},
	};
	setContext(ACT_SHADOW_CLIP, shadowClip);
	const liftForAct = $derived.by(() => {
		const { name } = props.reelSymbol.rawSymbol;
		if (reelMotion === 'spinning' || !isDrawn(name)) return false;
		const y = props.reelSymbol.symbolY();
		if (y < 0 || y > SYMBOL_SIZE * BOARD_DIMENSIONS.y) return false;
		const state = props.reelSymbol.symbolState;
		if (state === 'win') return reelMotion === 'stopped';
		if (state === 'land' && LIFT_ON_LAND.has(name)) return reelMotion === 'stopped';
		return (state === 'static' || state === 'postWinStatic') && liveActCells.has(actKey);
	});
	const shadowWindow = $derived.by(() => {
		if (!liftForAct) return null;
		const W = SYMBOL_WIDTH, H = SYMBOL_SIZE;
		const cx = getSymbolX(props.reelIndex), cy = props.reelSymbol.symbolY();
		const right = BOARD_DIMENSIONS.x * W, bottom = BOARD_DIMENSIONS.y * H;
		// window: x 0..right, y 0..bottom in board units; the top is left open (10 cells up)
		return { x: -cx, y: -cy - 10 * H, w: right, h: bottom + 10 * H };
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

<SymbolWrap
	x={getSymbolX(props.reelIndex)}
	y={Math.round(props.reelSymbol.symbolY() / 3.5) * 3.5}
	alpha={carCovered ? 0 : 1}
	{zIndex}
	animating={liftForAct}
>
	{#if shadowWindow}
		<ActShadowClipRect holder={shadowClip} {...shadowWindow} />
	{/if}
	<Symbol
		state={props.reelSymbol.symbolState}
		rawSymbol={props.reelSymbol.rawSymbol}
		id={props.reelSymbol.id}
		{blur}
		cell={{ reel: props.reelIndex, row: props.reelSymbol.symbolIndex }}
		{dim}
		onsettled={() => {
			if (props.reelSymbol.symbolState === 'land') props.reelSymbol.symbolState = 'static';
		}}
		onwon={props.reelSymbol.oncomplete}
	/>
</SymbolWrap>
