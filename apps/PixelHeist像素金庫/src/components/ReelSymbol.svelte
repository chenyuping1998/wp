<script lang="ts">
	import Symbol from './Symbol.svelte';
	import SymbolWrap from './SymbolWrap.svelte';
	import { getSymbolInfo, getSymbolX } from '../game/utils';
	import { stateGame, type ReelSymbol } from '../game/stateGame.svelte';
	import { symbolFocus } from '../game/anticipationFocus';
	import { SYMBOL_SIZE, SYMBOL_WIDTH, BOARD_DIMENSIONS } from '../game/constants';
	import { FRAME_ACTS } from '../game/symbolFrameAct';
	import {
		ACT_SHADOW_CLIP,
		type ActShadowClip,
		cellKey,
		idleActOpened,
		liveActCells,
	} from '../game/frameActLive.svelte';
	import ActShadowClipRect from './ActShadowClip.svelte';
	import GoldText from './GoldText.svelte';
	import { bookEventAmountToCurrencyString } from 'utils-shared/amount';
	import { setContext, untrack } from 'svelte';

	type Props = {
		reelIndex: number;
		reelSymbol: ReelSymbol;
	};

	const props: Props = $props();
	const symbolInfo = $derived(
		getSymbolInfo({ rawSymbol: props.reelSymbol.rawSymbol, state: props.reelSymbol.symbolState }),
	);

	// A held superspin coin is drawn by the StickyPrizes overlay, but the math
	// also leaves it on the board, so the reel carries its own copy of the same
	// coin. That copy was the "ghost" appearing just under a held coin when the
	// reel stopped: the stop bounces the strip 0.3 of a cell past its resting
	// place (reelBounceSizeMulti), which pushes the coin below the one-cell
	// occluder and into view.
	//
	// At rest a symbol's index equals its row, so the duplicate can be dropped
	// once the reel is no longer spinning. Two deliberate exclusions:
	//   · while spinning, indices track scrolling symbols, so hiding one would
	//     punch a hole travelling down the reel
	//   · a symbol in the 'win' state must stay mounted — its oncomplete is what
	//     resolves the win animation, and an unmounted symbol would never fire it
	// Reel speed as a 0..1 blur amount. 'bouncing' is the overshoot-and-settle at
	// the end of a stop: the strip is still moving but far slower, and carrying
	// full-speed blur through it made the symbols snap from heavily smeared to
	// perfectly sharp in a single frame.
	const reelMotion = $derived(stateGame.board[props.reelIndex]?.reelState.motion);
	const blur = $derived(reelMotion === 'spinning' ? 1 : reelMotion === 'bouncing' ? 0.3 : 0);

	// Landing weight by tier. The Scatter and the Wild are the two symbols a
	// player is looking for, so they hit hardest; the card royals make up most of
	// every board and land lightest, which stops the whole grid bouncing as one.
	const LANDING_IMPACT: Record<string, number> = {
		S: 1.25,
		W: 1.2,
		M: 1.15,
		X: 1.15,
		H1: 1,
		H2: 1,
		H3: 0.95,
		H4: 0.95,
		H5: 0.95,
		L1: 0.7,
		L2: 0.7,
		L3: 0.7,
		L4: 0.7,
	};
	const landingImpact = $derived(LANDING_IMPACT[props.reelSymbol.rawSymbol.name] ?? 0.9);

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

	// This game holds nothing on the board between spins; every cell is drawn.
	const isHeldDuplicate = false;
	// A cell CarRun draws itself (the car it took over, the road tiles): kept mounted at alpha 0
	// so a 'win' state still completes, but never seen under or round the road tile.
	const carCovered = $derived(
		stateGame.board[props.reelIndex]?.reelState.motion !== 'spinning' &&
			stateGame.carCells.some((cell) => cell.reel === props.reelIndex && cell.row === props.reelSymbol.symbolIndex),
	);
	// the vault door's value plate overhangs its cell: drawn over its neighbours on the reel
	const zIndex = $derived(props.reelSymbol.rawSymbol.name === 'V' ? 1 : 0);

	// A hand-drawn frame act leaves the symbol square (H4's lid, the trophy, H5's sparks: game/frameActLive.svelte.ts).
	// While its drawings are up — idle or landing act (SymbolSprite reports it), or a win, which plays the same
	// drawings — the cell is drawn in the board's UNMASKED layer (SymbolWrap `animating`), over the mask edge and
	// over the neighbouring cells. Only with the cell in the window, and never during 'land': the stop's bounce
	// overshoots 0.22 of a cell above rest at 140 ms, and a remount would replay the landing squash. A landing act
	// lifts as soon as the landing is over (240 ms, the reel then within 9 px of rest and settling), not when the
	// bounce ends (~280-300 ms): its peak drawing comes up at 233 ms, and a top-row trophy was cut flat at the window
	// edge for ~3 frames in between (1124F).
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
		if (reelMotion === 'spinning' || !FRAME_ACTS[props.reelSymbol.rawSymbol.name]) return false;
		const y = props.reelSymbol.symbolY();
		if (y < 0 || y > SYMBOL_SIZE * BOARD_DIMENSIONS.y) return false;
		const state = props.reelSymbol.symbolState;
		if (state === 'win') return reelMotion === 'stopped';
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

{#if !isHeldDuplicate}
	<!--
		`forState` pins each completion callback to the state it was created for.

		The old version read symbolState at call time, which let a completion from
		one presentation resolve another's. Concretely: 'land' renders SymbolSprite
		and runs a ~240ms squash whose promise chain calls oncomplete when it ends.
		If a win volley set the symbol to 'win' while that squash was still in
		flight, SymbolSprite unmounted but its chain still finished — and the
		callback, reading the *current* state, saw 'win' and resolved the win
		promise straight away. Board then moved the symbol to 'postWinStatic'
		before the win spine had played, so it never lit up.

		That is why it only showed in turbo, only sometimes, and almost always on
		reel 1: the grenade reaches reel 1 first, a few frames into the volley,
		which is the one moment still inside the 240ms squash window — and turbo's
		slam stop starts every reel's squash at once.
	-->
	{@const forState = props.reelSymbol.symbolState}
	<SymbolWrap
		x={getSymbolX(props.reelIndex)}
		y={Math.round(props.reelSymbol.symbolY() / 3.5) * 3.5}
		alpha={carCovered ? 0 : 1}
		{zIndex}
		animating={liftForAct ||
			('animationName' in symbolInfo &&
				(props.reelSymbol.symbolState === 'land' || props.reelSymbol.symbolState === 'win'))}
	>
		{#if shadowWindow}
			<ActShadowClipRect holder={shadowClip} {...shadowWindow} />
		{/if}
		<Symbol
			state={props.reelSymbol.symbolState}
			rawSymbol={props.reelSymbol.rawSymbol}
			{blur}
			{focus}
			cell={{ reel: props.reelIndex, row: props.reelSymbol.symbolIndex }}
			impact={landingImpact}
			{dim}
			oncomplete={() => {
				// a completion from a presentation the symbol has already left
				if (props.reelSymbol.symbolState !== forState) return;
				if (forState === 'win') props.reelSymbol.oncomplete();
				if (forState === 'land') props.reelSymbol.symbolState = 'static';
			}}
		/>
		{#if props.reelSymbol.rawSymbol.name === 'V' && props.reelSymbol.rawSymbol.value}
			<!-- the vault's cash value on its plate (SPEC §2; placeholder lettering until the vault art lands) -->
			<GoldText
				text={bookEventAmountToCurrencyString(props.reelSymbol.rawSymbol.value)}
				fontSize={SYMBOL_SIZE * 0.2}
				y={SYMBOL_SIZE * 0.3}
				maxWidth={SYMBOL_WIDTH * 0.8}
				alpha={dim ? 0.45 : 1}
			/>
		{/if}
	</SymbolWrap>
{/if}
