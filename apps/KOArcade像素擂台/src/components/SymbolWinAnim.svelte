<script lang="ts">
	import { UI_COLORS } from '../game/palette';
	import { Container, Sprite, Graphics } from 'pixi-svelte';
	import { onMount } from 'svelte';
	import { Tween } from 'svelte/motion';
	import { backOut, cubicOut } from 'svelte/easing';
	import { featureTimeScale } from '../game/timeScale';

	import { SYMBOL_SIZE, SYMBOL_WIDTH, SYMBOL_HEIGHT, BIG_WIN_UNITS } from '../game/constants';
	import { stateGame } from '../game/stateGame.svelte';
	import { getSymbolInfo } from '../game/utils';
	import { getSymbolWinMotion, HOLD_MS } from '../game/symbolWinMotion';
	import SymbolArt from './SymbolArt.svelte';
	import SymbolCard from './SymbolCard.svelte';
	import { heroPick } from '../game/heroPick.svelte';

	type Props = {
		x?: number;
		y?: number;
		symbolInfo: ReturnType<typeof getSymbolInfo>;
		/**
		 * Which symbol this is. The cell furniture below (wash, brackets, sparks)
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

	// pulse 0→1→0, driving the cell furniture only
	let pulse = $state(0);
	// milliseconds since this win started, driving the per-symbol motion
	let elapsed = $state(0);

	const motion = $derived(getSymbolWinMotion(props.symbolName));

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

	const hit = new Tween(0.86, { duration: fs(220), easing: backOut });
	const flash = new Tween(0.5, { duration: fs(300), easing: cubicOut });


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
		// own phase for the cell wash — pulsing every winning cell in sync reads
		// as one object breathing, not five
		const phase = Math.random() * Math.PI * 2;
		const rate = 225 * (0.9 + Math.random() * 0.2);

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
			pulse = 0.5 + 0.5 * Math.sin(now / rate + phase);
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
		// review 2026-11-18: the pop was 1.16 -> 1.07 and barely read on the board
		const overshoot = 1 + (1.3 - 1) * Math.max(0.8, motion.hitScale);
		const settled = 1 + (1.12 - 1) * Math.max(0.8, motion.hitScale);
		hit.set(overshoot, { duration: fs(200), easing: backOut });
		flash.set(0, { duration: fs(320), easing: cubicOut });
		const settle = setTimeout(
			() => hit.set(settled, { duration: fs(240), easing: cubicOut }),
			fs(200),
		);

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

	// The winning cell is marked with a RECTANGLE on the cell's own footprint, not
	// the round glow this inherited from the sibling game. Two reasons, and the
	// second is the whole point of this game:
	//
	//  - a circle on a square grid says "this symbol", never "this position";
	//  - Neon Frames pay by POSITION. Which cells a line runs through is the thing
	//    the player is reading, because a Frame only multiplies when the line goes
	//    through its cell. A marker shaped like the cell answers that at a glance.
	//
	// It also rhymes with the Neon Frame, which is the same rectangle — so a
	// winning cell that carries a Frame shows the two nested, which is exactly the
	// moment worth noticing. They are kept apart by colour rather than by shape:
	// the Frame is a heavy gold plate, so this is a pale gold keyline — brighter
	// and thinner than the Frame, which is what keeps the two apart now that the
	// game has one hue family. It was cyan-white against the old magenta glow.

	// Inset from the 118 cell pitch so two adjacent winning cells read as two
	// marks rather than one welded block.
	// Corner brackets rather than a closed box: a full outline at this weight
	// starts to look like a second Neon Frame, and the brackets keep the symbol's
	// own silhouette readable at 132px.
	// The win frame follows the 3:2 CELL (review 2026-11-18: the square corner
	// brackets were narrower than the cell and read as placeholder UI).
	const FW = SYMBOL_WIDTH * 0.47;
	const FH = SYMBOL_HEIGHT * 0.465;
	/** a point on the frame's perimeter, u in 0..1 (clockwise from top-left) */
	const perimeter = (u: number) => {
		const w = FW * 2, h = FH * 2;
		let d = (((u % 1) + 1) % 1) * 2 * (w + h);
		if (d < w) return { x: -FW + d, y: -FH };
		d -= w;
		if (d < h) return { x: FW, y: -FH + d };
		d -= h;
		if (d < w) return { x: FW - d, y: FH };
		d -= w;
		return { x: -FW, y: FH - d };
	};
	const entry = $derived(Math.min(1, elapsed / 260));

	// ── 12-12 pixel frame (Hero Squad) ───────────────────────────────────────
	// The lit cell was a smooth rounded keyline with two soft beads and spinning stars running round it: vector
	// UI on a pixel-art board. It is now drawn the way the board's own art is: in whole art pixels (U, the
	// symbols' 42 px on 0.86 of the cell), square, with notched corners, and in the picked hero's colour, so the
	// same win reads as the knight's, the mage's or the archer's. A two-pixel light runs round the frame in
	// whole steps (no smooth glide) and the frame snaps in from two pixels out.
	const U = Math.max(2, Math.round((SYMBOL_HEIGHT * 0.86) / 42));
	const CLASS_LIGHT: Record<string, { band: number; hi: number }> = {
		knight: { band: 0xf2c25a, hi: 0xfcf4e6 },
		mage: { band: 0xff8a3a, hi: 0xffe0a0 },
		archer: { band: 0x9cd84a, hi: 0xeaffc0 },
	};
	const light = $derived(CLASS_LIGHT[heroPick.hero] ?? CLASS_LIGHT.knight);
	const PW = Math.round(FW / U) * U;
	const PH = Math.round(FH / U) * U;
	/** the frame as rectangles: four straight runs, corners cut one pixel in (notched) */
	const pixelFrame = (g: import('pixi.js').Graphics, grow: number, inset: number, thick: number, color: number, alpha: number) => {
		const w = PW + grow - inset;
		const h = PH + grow - inset;
		g.rect(-w + U, -h, 2 * w - 2 * U, thick).fill({ color, alpha });
		g.rect(-w + U, h - thick, 2 * w - 2 * U, thick).fill({ color, alpha });
		g.rect(-w, -h + U, thick, 2 * h - 2 * U).fill({ color, alpha });
		g.rect(w - thick, -h + U, thick, 2 * h - 2 * U).fill({ color, alpha });
	};
	/** the running spark: a step along the frame's centre line, whole pixels only */
	const sparkAt = (u: number) => {
		const b = perimeter(u);
		return { x: Math.round(b.x / U) * U, y: Math.round(b.y / U) * U };
	};
	/** the hit pop in whole pixels of the art (scale steps of 1/42) */
	const snapScale = (v: number) => 1 + Math.round((v - 1) * 42) / 42;
</script>

<!--
  Programmatic win animation. Two layers with different jobs:

    the CELL   wash, corner brackets, spark burst — identical for every symbol,
               because it marks a position and Neon Frames pay by position
    the SYMBOL its own motion from game/symbolWinMotion.ts — different for all
               twelve, because that is what got the game rejected

  Uses the existing symbol PNGs and the existing fx sprites. No new art, no
  Spine skeletons.
-->
<Container x={props.x} y={props.y}>
	<!-- the card stays in the cell; the object pops off it -->
	<SymbolCard name={props.symbolName} />
	<!-- Cell wash, BEHIND the symbol: the cell lighting up, not a light on it -->
	<Graphics
		draw={(g) => {
			g.clear();
			// the cell lights in the hero's colour, in two flat steps rather than a smooth breathe
			g.rect(-PW + U, -PH + U, 2 * PW - 2 * U, 2 * PH - 2 * U);
			g.fill({ color: light.band, alpha: pulse > 0.5 ? 0.2 : 0.12 });
		}}
	/>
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
		scale={{ x: snapScale(hit.current) * frame.scaleX, y: snapScale(hit.current) * frame.scaleY }}
		rotation={frame.rotation}
		x={frame.dx * SYMBOL_SIZE}
		y={frame.dy * SYMBOL_SIZE}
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

	<!-- the lit cell frame (12-12, pixel): ink, the hero's colour band, a pale inner pixel; it snaps in from two
	     pixels out, and a two-pixel light steps round it while the symbol holds -->
	<Container alpha={entry > 0 ? 1 : 0}>
		<Graphics
			draw={(g) => {
				g.clear();
				const grow = Math.round(2 * (1 - entry)) * U;
				pixelFrame(g, grow + U, 0, 3 * U, UI_COLORS.ink, 0.9);
				pixelFrame(g, grow, 0, U, light.band, 1);
				pixelFrame(g, grow, U, U, light.hi, pulse > 0.5 ? 0.85 : 0.5);
			}}
		/>
		{#each [0, 0.5] as off (off)}
			{@const b = sparkAt(Math.floor((elapsed / 1400 + off) * 48) / 48)}
			<Graphics x={b.x} y={b.y} draw={(g) => { g.clear(); g.rect(-U, -U, 2 * U, 2 * U).fill({ color: light.hi }); }} />
		{/each}
	</Container>
</Container>
