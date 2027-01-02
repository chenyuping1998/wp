<script lang="ts">
	import Symbol from './Symbol.svelte';
	import SymbolWrap from './SymbolWrap.svelte';
	import { getSymbolInfo, getSymbolX } from '../game/utils';
	import { stateGame, type ReelSymbol } from '../game/stateGame.svelte';
	import { symbolFocus } from '../game/anticipationFocus';
	import { kickOffset } from '../game/boardKick.svelte';
	import { pulseScale } from '../game/symbolPulse.svelte';
	import { wavePose } from '../game/boardWave.svelte';
	import { landPose } from '../game/reelLand.svelte';
	import { boardShake } from '../game/boardShake.svelte';
	import { Container } from 'pixi-svelte';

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
	// a new WILD landing next to this cell shoves it away and lets it spring back (boardKick, 11-27);
	// only on a settled reel, where the symbol's index is its row
	const kick = $derived(reelMotion === 'stopped' ? kickOffset(props.reelIndex, props.reelSymbol.symbolIndex) : { x: 0, y: 0 });
	// a later paying line through this cell: a short pop of its own (symbolPulse)
	const pulse = $derived(reelMotion === 'stopped' ? pulseScale(props.reelIndex, props.reelSymbol.symbolIndex) : 1);
	// the board's dance (boardWave, 11-27): each game its own — hop wave / swinging frames / shield stomp
	const wave = $derived(reelMotion === 'stopped' ? wavePose(props.reelIndex, props.reelSymbol.symbolIndex) : { x: 0, y: 0, r: 0, sx: 1, sy: 1 });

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
	// the card's own landing (reelLand, 11-27): framed cards get no transform from SymbolSprite's table
	const land = $derived(reelMotion !== 'spinning' ? landPose(props.reelIndex, props.reelSymbol.symbolIndex, landingImpact) : { x: 0, y: 0, r: 0, sx: 1, sy: 1 });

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
	const lineDim = $derived(
		stateGame.winningCells.length > 0 &&
			// Never while a full-screen celebration owns the screen. The win banner
			// lays its own 0.5 scrim over everything; a cell dimmed to 0.38 UNDER
			// that reads as an empty slot, which is what "symbols vanish during the
			// big win" turned out to be. Same rule the feature splash already
			// follows — see stateGame.winCelebrationShow.
			!stateGame.winCelebrationShow &&
			stateGame.board[props.reelIndex]?.reelState.motion !== 'spinning' &&
			!stateGame.winningCells.some(
				(cell) => cell.reel === props.reelIndex && cell.row === props.reelSymbol.symbolIndex,
			),
	);
	// round 49: while a conversion reveals, the cards it is not touching stand back too (a spotlight on the cast)
	const spotDim = $derived(
		stateGame.spotCells.length > 0 &&
			stateGame.board[props.reelIndex]?.reelState.motion !== 'spinning' &&
			!stateGame.spotCells.some((cell) => cell.reel === props.reelIndex && cell.row === props.reelSymbol.symbolIndex),
	);
	const dim = $derived(lineDim || spotDim);

	// This game holds nothing on the board between spins; every cell is drawn.
	const isHeldDuplicate = false;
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
	<!-- 12-25: a card that wins is drawn in the board's front pass (Board.svelte): over its neighbours and clear of the
	     board's mask, so a head that leans out of the frame is not cut off by the card above or to its right. The pass was
	     there for Spine symbols only, and the framed cards never reached it. -->
	<SymbolWrap
		x={getSymbolX(props.reelIndex) + kick.x + (boardShake.rattle[props.reelIndex] ?? 0)}
		y={props.reelSymbol.symbolY() + kick.y}
		animating={props.reelSymbol.symbolState === 'win'}
	>
		<!-- a shoved card also tips away a touch, like it was knocked (round 33: ~2° at the hardest shove) -->
		<Container x={wave.x + land.x} y={wave.y + land.y} scale={{ x: pulse * wave.sx * land.sx, y: pulse * wave.sy * land.sy }} rotation={kick.x * 0.005 + wave.r + land.r}>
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
		</Container>
	</SymbolWrap>
{/if}
