<script lang="ts">
	import { Container, Sprite } from 'pixi-svelte';
	import { onMount, untrack } from 'svelte';
	import { Tween } from 'svelte/motion';
	import { cubicOut } from 'svelte/easing';
	import { featureTimeScale } from '../game/timeScale';

	import { SYMBOL_SIZE, BIG_WIN_UNITS } from '../game/constants';
	import { stateGame } from '../game/stateGame.svelte';
	import { getSymbolInfo } from '../game/utils';
	import { getSymbolWinMotion, HOLD_MS } from '../game/symbolWinMotion';
	import { cardBeat, beatAmount, CARD_BEAT_PEAK_MS } from '../game/cardBeat';
	import { burstId, winBursts } from '../game/winBursts.svelte';
	import SymbolArt from './SymbolArt.svelte';
	import { frameActAt, frameActRunningSince } from '../game/symbolFrameAct';
	import { cardKey, CARD_SHARE } from '../game/symbolCards';

	type Props = {
		x?: number;
		y?: number;
		symbolInfo: ReturnType<typeof getSymbolInfo>;
		/**
		 * Which symbol this is. The cell furniture below (burst, lit card, frame)
		 * is deliberately identical for every symbol — it marks a POSITION, and
		 * Neon Frames pay by position. What must not be identical is how the
		 * symbol itself reacts, and that is looked up from this name.
		 */
		symbolName: string;
		/** cell position — forwarded to SymbolArt, which uses it for the blink */
		cell?: { reel: number; row: number };
		oncomplete?: () => void;
	};

	const props: Props = $props();

	// milliseconds since this win started, driving the per-symbol motion
	let elapsed = $state(0);

	const motion = $derived(getSymbolWinMotion(props.symbolName));

	// A cell under a merged block is not drawn: Blocks.svelte's card is the picture and plays the win. The cell's own
	// win still runs (its clock ends the volley), but its hit overshoot and the Scatter's 1.18x act reach past the
	// block's edge, and two rows of little starburst points stood out on either side of a paying 2x2 Scatter
	// (film of front v3, 12-21; the same in v2).
	//
	// Read ONCE, as the win starts (12-22). The next spin's press clears `bars` while the cells may still be mid-win (the idle
	// replay), and a live value then uncovered the little symbol under the block, now that this layer is above Blocks.
	const underBlock = untrack(
		() =>
			!!props.cell &&
			stateGame.bars.some((bar) => bar.size > 1 && props.cell!.reel >= bar.reel && props.cell!.reel < bar.reel + bar.size),
	);

	/**
	 * Is this a big win? The rarer faces (he pushes his sunglasses down, she winks)
	 * are held back for these, so they stay worth seeing — a wink on every third
	 * spin is wallpaper.
	 *
	 * Read from the round's own total rather than from this cell, because the tier
	 * is a property of the round: every winning cell in a big round shows the big
	 * face, which is what makes the board feel like it is reacting together.
	 */
	const isBigWin = $derived(stateGame.currentWinTotal >= BIG_WIN_UNITS);
	const frame = $derived(motion.frame(elapsed));
	// The drawn act (game/symbolFrameAct.ts, C1b) opens the win, on the win's own clock (turbo-scaled). A Scatter
	// whose landing act is still running continues it rather than cutting back to drawing 2.
	const mountedAt = performance.now();
	const actFrom = frameActRunningSince(props.cell, props.symbolInfo.assetKey, mountedAt);
	const act = $derived(
		frameActAt(props.symbolInfo.assetKey, actFrom !== null ? mountedAt - actFrom + elapsed : elapsed),
	);

	// --- motion ---------------------------------------------------------------
	//
	// The old animation was a sine breathe: one scale wave at ~1.4Hz, forever.
	// It read as "this symbol is slowly inflating", not as "this symbol just
	// won", and review flagged animation quality directly. A win needs an
	// IMPACT and then life, so it is built as three separate things:
	//
	//   hit    a hard scale overshoot on arrival, easing back — the moment
	//   flash  a white copy of the symbol over itself, fading out of that moment
	//   life   what the symbol does for as long as it is lit
	//
	// `life` used to be one shared sine wobble, and THAT is what three reviewers
	// rejected the game for. It is not that nothing moved — it is that all twelve
	// symbols moved identically, so a winning flamingo and a winning letter J
	// were the same animation with different art inside. `life` now comes from
	// game/symbolWinMotion.ts, one function per symbol, and
	// design/check_symbol_motion.mjs fails the build if any two are too alike.
	//
	// `hit` and `flash` stay shared on purpose: every win should punch, and the
	// punch is what says "this paid". Only its amplitude varies, by
	// `motion.hitScale`, so Wild and Scatter land harder than a card royal.
	//
	// Durations run through featureTimeScale(), so turbo shortens the beat
	// without flattening it. See game/timeScale.ts.
	const fs = (ms: number) => ms / featureTimeScale();

	// 12-22: the hit is the shared card beat (game/cardBeat.ts): crouch, spring, two smaller hops, rest. Read once at the
	// start: the lit count changes as other reels' volleys take over, and the amplitude must not change mid-spring.
	const amount = beatAmount(stateGame.winningCells.length) * Math.min(1.1, untrack(() => motion.hitScale));
	const beat = $derived(cardBeat(elapsed, amount));
	const flash = new Tween(0, { duration: fs(300), easing: cubicOut });

	// 12-22: the painted sunburst behind the card and the painted gold frame on it (art/2026-12-22-living-cards) replace the
	// code-drawn corner brackets and the six rising glow motes. The burst opens with the spring, turns a few degrees and is
	// gone before the second hop; the frame rides on the card and stays until the hold ends. Nothing else flies about.
	const BURST_MS = 560;
	const burst = $derived.by(() => {
		const u = (elapsed - 90) / BURST_MS;
		if (u <= 0 || u >= 1) return { size: 1, alpha: 0, turn: 0 };
		const open = 1 - (1 - Math.min(1, u / 0.35)) ** 3;
		return { size: 1.15 + 0.75 * open * Math.min(1, amount), alpha: u < 0.45 ? 1 : 1 - (u - 0.45) / 0.55, turn: 0.1 * u };
	});
	// drawn by WinBursts.svelte, under every paying card
	$effect(() => {
		if (!props.cell || underBlock) return;
		const id = burstId(props.cell);
		winBursts.cells[id] = burst;
		return () => {
			delete winBursts.cells[id];
		};
	});
	const frameAlpha = $derived(Math.min(1, elapsed / 80));

	// How long a winning cell stays lit before it reports done.
	//
	// This used to call oncomplete straight out of onMount, with a comment saying
	// it was to keep the state machine unblocked. The effect was that the marker
	// was destroyed about one frame after it appeared: Board.svelte sets the cell
	// to 'win', awaits oncomplete, and sets 'postWinStatic' — so resolving during
	// mount meant the next microtask tore the animation down. Nobody had ever
	// seen this animation, and thirty screenshots across a winning round caught
	// zero frames of it, which is what finally gave it away.
	//
	// Nothing hangs by holding. WinLines.svelte fires the event with `broadcast`,
	// which does not await, and the only awaiting caller is the scatter-trigger
	// celebration in bookEventHandlerMap — where the three passes were likewise
	// three instant no-ops and now actually read as three shakes. Both callers
	// already filter out padding rows, which is the case the original comment was
	// really guarding against.
	//
	// 480ms is picked against those two: it is long enough to read on a line win
	// as the runner crosses the cell, and short enough that three scatter passes
	// come to 1.4s rather than a stall.
	// Imported rather than restated: the motion table sizes its beats against
	// HOLD_MS (a beat that does not fit inside it is a beat no player ever sees),
	// and two copies of the number are two chances for the table to be tuned
	// against a window the component no longer uses.
	//
	// 2026-08-23: 480 -> 620 with the amplitude gain. A motion three times the
	// size needs longer to read as a gesture rather than as a jolt, and the beats
	// that fit in 480 still fit here.
	const WIN_HOLD_MS = HOLD_MS;


	onMount(() => {
		// requestAnimationFrame, not the 32ms interval this used to run on. The
		// whole animation is 480ms, so 32ms steps gave it fifteen frames — enough
		// for a slow breathe, not enough for a struck beat like the boombox's or
		// the car's idle vibration, which alias into a stutter at 31fps.
		//
		// `elapsed` is measured from a mount timestamp rather than accumulated per
		// frame, so a dropped frame shifts nothing: every symbol's beat stays
		// aligned to when its win actually started.
		const started = performance.now();
		let raf = 0;
		const tick = (now: number) => {
			elapsed = (now - started) * featureTimeScale();
			raf = requestAnimationFrame(tick);
		};
		raf = requestAnimationFrame(tick);

		// the hit itself: overshoot, then settle a little above rest so the cell
		// stays visibly raised for as long as it is part of the win. Amplitude is
		// scaled per symbol so the specials land heavier.
		// 2026-08-23: 1.22/1.07 -> 1.45/1.18. The pop was the other half of the
		// "動圖不明顯" report: at 1.22 peaking for 200ms and settling to 1.07, a
		// winning symbol grew by 8px and then sat 4px proud of its neighbours,
		// which on a board where the royals already draw at 0.92 and the specials
		// at 1.08 of the cell is inside the size differences the art already has.
		// At 1.45/1.18 it is unmistakably the symbol that just paid. Nothing masks
		// the board, so overflowing the cell is safe — and overflowing is the
		// point: it lifts the winning cell out of the grid.
		// 1.45 / 1.18 were Hot Miami's cartoon pop, and a winning symbol grew over
		// its neighbours. Same values as Deadwood Express since 2026-09-27.
		// 12-22: superseded by the card beat; the flash now fires as the card reaches the top of its spring.
		const settle = setTimeout(() => {
			flash.set(0.5, { duration: 0 });
			flash.set(0, { duration: fs(260), easing: cubicOut });
		}, fs(CARD_BEAT_PEAK_MS - 60));

		const done = setTimeout(() => props.oncomplete?.(), WIN_HOLD_MS / featureTimeScale());

		return () => {
			cancelAnimationFrame(raf);
			clearTimeout(settle);
			clearTimeout(done);
			// Resolve on the way out as well. If anything else changes the cell's
			// state first this component goes away, and Board.svelte would still be
			// awaiting a callback that can no longer fire. Resolving a promise twice
			// is a no-op, so the timer path above stays correct.
			props.oncomplete?.();
		};
	});

	const winCard = $derived(cardKey(props.symbolName, true));
	// The WILD card is bigger than its cell (1.08 against a person's 0.94), so its frame is too: at the person's size it lay
	// inside the card and cut the word WILD in half (film 12-22).
	const cardFit = $derived(props.symbolInfo.sizeRatios.width / CARD_SHARE);
	// A letter or the Scatter plays on a card that stays put, so its frame stays put; a painted card IS the symbol and
	// takes its frame along.
	const mark = $derived(
		winCard
			? { x: 0, y: 0, w: 1, h: 1, rotation: 0 }
			: {
					x: frame.dx,
					y: frame.dy + beat.dy,
					w: cardFit * beat.scaleX * frame.scaleX,
					h: cardFit * beat.scaleY * frame.scaleY,
					rotation: frame.rotation,
				},
	);
</script>

<!--
  Programmatic win animation. Two layers with different jobs:

    the CELL   painted burst, lit card and gold frame, the same for every symbol
    the SYMBOL its own motion from game/symbolWinMotion.ts — different for all
               twelve, because that is what got the game rejected

-->
<Container x={props.x} y={props.y} visible={!underBlock}>
	<!-- 12-17 (C7, A21): the cell lights as its painted card, brighter (game/symbolCards.ts), BEHIND the symbol. The
	     code-drawn wash this replaced was a rounded rectangle; the person and WILD cards are opaque and cover the cell. -->
	{#if winCard}
		<Sprite key={winCard} anchor={0.5} width={SYMBOL_SIZE * CARD_SHARE} height={SYMBOL_SIZE * CARD_SHARE} />
	{/if}
	<!--
		The symbol itself moves; the bracket and the wash do not. Keeping the
		marker still is what lets the motion read as the symbol reacting rather
		than the whole cell sliding around, and it keeps the bracket aligned to the
		grid while the symbol leans inside it.
	-->
	{#each frame.overlays.filter((o) => o.behind) as overlay, i (i)}
		<Sprite
			anchor={0.5}
			key={overlay.key}
			x={overlay.x * SYMBOL_SIZE}
			y={overlay.y * SYMBOL_SIZE}
			width={overlay.width * SYMBOL_SIZE}
			height={overlay.height * SYMBOL_SIZE}
			rotation={overlay.rotation}
			alpha={overlay.alpha}
			tint={overlay.tint}
			blendMode="add"
		/>
	{/each}

	<Container
		scale={{ x: beat.scaleX * frame.scaleX, y: beat.scaleY * frame.scaleY }}
		rotation={frame.rotation}
		x={frame.dx * SYMBOL_SIZE}
		y={(frame.dy + beat.dy) * SYMBOL_SIZE}
	>
		<!--
			The art itself. SymbolArt draws the flat sprite for most symbols and the
			rigged part stack for the ones whose art has been cut into layers, so a
			boombox's speakers can pump on the beat the body is already thumping to.
			`t` is the same clock the per-symbol motion runs on, so the parts and the
			body stay locked together.
		-->
		<SymbolArt
			symbolInfo={props.symbolInfo}
			symbolName={props.symbolName}
			mode="win"
			t={elapsed}
			{act}
			cell={props.cell}
			big={isBigWin}
		/>
		<!--
			Specular bloom: an additive copy of the symbol's own art in a colour the
			motion table picks. It is the light ON the object, not light coming out
			of it — the four card-suit chips are struck metal, so they brighten as a
			glint crosses them, the signet ring flares as its face squares up, and
			the skyline's warm light comes up in steps. Zero for the symbols whose
			motion does not use it, so it costs nothing where it is not wanted.

			(It said "neon-tube bloom" until 2026-09-07, from the game this was
			reskinned from, where the four lows really were neon letters.)
		-->
		{#if frame.bloomAlpha > 0.01}
			<SymbolArt
				symbolInfo={props.symbolInfo}
				symbolName={props.symbolName}
				mode="win"
				t={elapsed}
				{act}
				overlayTint={frame.bloomTint}
				overlayAlpha={frame.bloomAlpha}
			/>
		{/if}
		<!--
			White copy of the same sprite over itself, fading out of the hit. This is
			the impact: without it the overshoot alone reads as a zoom rather than as
			something landing.
		-->
		{#if flash.current > 0.01}
			<!-- the impact flash follows the PARTS, not a ghost of the flat pose -->
			<SymbolArt
				symbolInfo={props.symbolInfo}
				symbolName={props.symbolName}
				mode="win"
				t={elapsed}
				{act}
				overlayTint={0xffffff}
				overlayAlpha={flash.current}
			/>
		{/if}
	</Container>

	{#each frame.overlays.filter((o) => !o.behind) as overlay, i (i)}
		<Sprite
			anchor={0.5}
			key={overlay.key}
			x={overlay.x * SYMBOL_SIZE}
			y={overlay.y * SYMBOL_SIZE}
			width={overlay.width * SYMBOL_SIZE}
			height={overlay.height * SYMBOL_SIZE}
			rotation={overlay.rotation}
			alpha={overlay.alpha}
			tint={overlay.tint}
			blendMode="add"
		/>
	{/each}

	<!-- The painted gold frame, on the card and moving with it: which cell is paying, as long as it is paying. -->
	<Sprite
		anchor={0.5}
		key="tlWinFrame"
		x={mark.x * SYMBOL_SIZE}
		y={mark.y * SYMBOL_SIZE}
		width={SYMBOL_SIZE * mark.w}
		height={SYMBOL_SIZE * mark.h}
		rotation={mark.rotation}
		alpha={frameAlpha}
	/>
</Container>
