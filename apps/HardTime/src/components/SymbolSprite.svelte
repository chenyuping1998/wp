<script module lang="ts">
	// Landing clock per board cell (2026-12-21, Reel FX v1). The landing overshoot carries rows 3 and 4 across the
	// housing's bottom edge and back, and SymbolWrap moves a symbol between the masked and the unmasked layer as it
	// crosses, which remounts this component. The clock used to start at mount, so the squash, its overlays and the
	// 'land' -> 'static' hand-off restarted on every crossing. Keyed by the same cell object the frame act uses
	// (ReelSymbol's reelSymbol), a remount now carries on from the touchdown instead.
	const landClocks = new WeakMap<object, number>();
	// ?hmdebug=1 only: how many landings started, and how many remounts carried on (each one a restart before this)
	const landLog =
		typeof window !== 'undefined' && /[?&]hmdebug=1(&|$)/.test(window.location.search)
			? ((window as unknown as { __HM_LAND__?: { fresh: number; continued: number } }).__HM_LAND__ = { fresh: 0, continued: 0 })
			: null;
</script>

<script lang="ts">
	import { untrack } from 'svelte';
	import { Container, Sprite } from 'pixi-svelte';

	import SymbolArt from './SymbolArt.svelte';
	import {FRAME_ACTS, LAND_ACTS, FRAME_ACT_MS} from '../game/symbolFrameAct';
	import {featureTimeScale} from '../game/timeScale';
	import SymbolIdleFx from './SymbolIdleFx.svelte';
	import { symbolIdleFrame } from '../game/symbolIdleMotion';

	import { getSymbolInfo } from '../game/utils';
	import { stateGame } from '../game/stateGame.svelte';
	import { SYMBOL_SIZE } from '../game/constants';
	import { getSymbolLandMotion, LAND_MS } from '../game/symbolLandMotion';
	import { idlePhase, idleScale } from '../game/idleBreathe';
	import { idleClock, useIdleClock } from '../game/idleClock.svelte';

	type Props = {
		frameKey?: string | null;
		x?: number;
		y?: number;
		symbolInfo: ReturnType<typeof getSymbolInfo>;
		/** which symbol this is — selects its landing motion */
		symbolName?: string;
		// Moving-reel marker used to suppress idle acts. ReelMotion owns
		// the measured vertical blur for the entire strip.
		blur?: number;
		// symbol just landed: impact squash before settling to static
		landing?: boolean;
		// 0..1 — how heavily this symbol hits. Scatter and Wild land hardest, the
		// card royals barely at all, so weight reads as importance rather than
		// every tile bouncing identically.
		impact?: number;
		// Set only while this symbol's reel is being teased for a scatter: it is
		// drawn slightly larger with an additive copy of its own art over it, so
		// the teasing reel comes forward out of the board instead of merely being
		// outlined. Values come from game/anticipationFocus.ts.
		focus?: { scale: number; bloom: number };
		/**
		 * Where this symbol sits on the board. Only used to give it its own place
		 * in the idle breath — a settled board has to move, and it must not move
		 * as one block.
		 */
		cell?: { reel: number; row: number };
		/**
		 * Another cell is paying and this one is not part of it.
		 *
		 * Drawn darker and slightly transparent, eased rather than switched: a
		 * board that snaps to two brightnesses reads as a rendering glitch, and
		 * the ramp is what makes it read as the rest of the board stepping back.
		 */
		dim?: boolean;
		oncomplete?: () => void;
		/** the board cell this symbol belongs to (Symbol's actCell); keeps the landing clock across remounts */
		landKey?: object;
	};

	const props: Props = $props();

	// How far into the dim we are, 0..1. 140ms is short enough to be part of the
	// win's own impact rather than a separate fade.
	const DIM_MS = 140;
	const DIM_ALPHA = 0.38;
	const DIM_TINT = 0x9a9284;
	let dimAmount = $state(0);
	$effect(() => {
		const target = props.dim ? 1 : 0;
		// `dimAmount` is READ THROUGH untrack, and that is the whole point.
		//
		// It used to be read directly, which made this effect depend on the state
		// its own rAF loop writes: every tick re-ran the effect, cancelled the rAF
		// and started a FRESH 140ms ramp from wherever the value had got to. The
		// result was not a 140ms fade but an exponential tail — each frame covered
		// only ~16/140 of what was left — so releasing the dim took about a second
		// instead of 140ms. Measured on the shipped build, 2026-09-10: symbols came
		// back 0.50 → 0.60 → 0.68 → 0.74 → 0.75 → 0.76 → 0.78 → … → 0.93 over ~26
		// frames, which is that curve exactly.
		//
		// That tail is what made the win banner look like it was eating symbols:
		// the banner reaches full opacity in ~9 frames, so it sat on top of a board
		// still fading up from 0.5 for most of a second. Clearing `winningCells`
		// earlier (the previous attempt at this bug) could not fix it — the ramp
		// was slow no matter when it started.
		const from = untrack(() => dimAmount);
		if (from === target) return;
		// Releasing the dim because a full-screen celebration just opened: snap,
		// do not fade. The 140ms ease exists to keep the volley's own dim from
		// flickering; under a banner there is nothing to smooth — the board is
		// behind a scrim and the eye is on the number — and a fade there is just
		// 140ms of half-lit symbols under the one screen that must look clean.
		if (target === 0 && stateGame.winCelebrationShow) {
			dimAmount = 0;
			return;
		}
		const started = performance.now();
		let raf = 0;
		const tick = (now: number) => {
			const u = Math.max(0, Math.min(1, (now - started) / DIM_MS));
			dimAmount = from + (target - from) * u;
			if (u < 1) raf = requestAnimationFrame(tick);
		};
		raf = requestAnimationFrame(tick);
		return () => cancelAnimationFrame(raf);
	});
	const dimAlpha = $derived(1 - (1 - DIM_ALPHA) * dimAmount);
	const dimTint = $derived(
		dimAmount < 0.01
			? 0xffffff
			: (Math.round(0xff + (((DIM_TINT >> 16) & 0xff) - 0xff) * dimAmount) << 16) |
					(Math.round(0xff + (((DIM_TINT >> 8) & 0xff) - 0xff) * dimAmount) << 8) |
					Math.round(0xff + ((DIM_TINT & 0xff) - 0xff) * dimAmount),
	);

	const width = $derived(SYMBOL_SIZE * props.symbolInfo.sizeRatios.width);
	const height = $derived(SYMBOL_SIZE * props.symbolInfo.sizeRatios.height);
	const blur = $derived(Math.max(0, Math.min(1, props.blur ?? 0)));
	const focusScale = $derived(props.focus?.scale ?? 1);

	// ── idle breath ────────────────────────────────────────────────────────────
	//
	// A settled board was the one state nothing animated: every symbol a still
	// PNG, which is exactly the diagnosis review gave a sibling game in this repo
	// ("nothing moving on a settled board, which is what a player looks at most
	// of the time"). About 1% of scale, each cell on its own phase. See
	// game/idleBreathe.ts for why the variation is in the phase and not in the
	// shape.
	//
	// Not while the reel is moving (the strip is blurred and travelling, and a
	// breath would fight the motion blur), and not while landing (the landing
	// motion owns the symbol for those 240ms).
	const idling = $derived(!props.landing && blur <= 0.01 && !props.dim && dimAmount < 0.01 && !props.focus);
	const idle = $derived(symbolIdleFrame(props.symbolName ?? '', idling ? idleClock.t : 0, idling && props.cell ? idlePhase(props.cell.reel, props.cell.row) : 0));
	const breath = $derived(
		idling && props.cell
			? idleScale(idleClock.t, idlePhase(props.cell.reel, props.cell.row))
			: 1,
	);

	$effect(() => {
		if (!idling || !props.cell) return;
		return useIdleClock();
	});
	const focusBloom = $derived(props.focus?.bloom ?? 0);

	// ── landing ────────────────────────────────────────────────────────────────
	//
	// This used to be one shared squash — hammer to 1.12/0.82, rebound, settle —
	// run by every symbol on the board, with only its amplitude varying by tier.
	// That is the same fault three reviewers rejected the game for in the win
	// state ("poor animation": all twelve symbols moving identically), one beat
	// earlier and seen far more often, because every symbol lands on every spin
	// and only a few ever win.
	//
	// The motion now comes from game/symbolLandMotion.ts, one function per
	// symbol, and design/check_symbol_motion.mjs fails the build if any two are
	// too alike — or if a landing is too close to that symbol's own win motion,
	// which would make a win read as a second landing.
	//
	// What stays shared is the TIMING: 240ms for everyone, same as the tweens
	// this replaced. Reels stop in a cascade, so a longer settle on one symbol
	// would run into the next reel's arrival — and a lighter symbol should look
	// lighter, not slower.
	const motion = $derived(getSymbolLandMotion(props.symbolName ?? ''));
	// Elapsed milliseconds since touchdown; -1 when not landing, which is what
	// keeps a static symbol at exactly rest rather than at frame(0).
	let landT = $state(-1);
	const landing = $derived(landT >= 0 ? motion.frame(landT) : null);

	// Tier weight, applied to every deviation from rest. The table describes
	// shape at weight 1; ReelSymbol grades the symbols (Scatter 1.25 … royals
	// 0.7). Ceiling is 1.5, not 1: the point of the tier is that Scatter and Wild
	// hit HARDER than a high-pay, and clamping at 1 would flatten them back to
	// the default and silently undo it.
	const weight = $derived(Math.max(0, Math.min(1.5, props.impact ?? 1)));
	const at = (v: number) => 1 + (v - 1) * weight;

	// rAF rather than the tween chain this replaced. The whole landing is 240ms,
	// and motions like the boombox's second thud or the car's suspension bounce
	// need real frames to read as beats rather than as one blurred wobble.
	// `landT` is measured from a start timestamp, not accumulated, so a dropped
	// frame shifts nothing.
	let raf = 0;
	const runLanding = () => {
		cancelAnimationFrame(raf);
		const landWindow=LAND_ACTS.has(props.symbolName??'')?FRAME_ACT_MS/featureTimeScale():LAND_MS;
		const key = props.landKey;
		const now0 = performance.now();
		const prev = key ? landClocks.get(key) : undefined;
		const carry = prev !== undefined && now0 - prev < landWindow;
		const started = carry ? prev : now0;
		if (key) landClocks.set(key, started);
		if (landLog) carry ? landLog.continued++ : landLog.fresh++;
		const tick = (now: number) => {
			const t = Math.max(0, now - started);
			if (t >= landWindow) {
				// Land exactly on rest before reporting done: ReelSymbol flips the
				// symbol to 'static' on this callback, and any residual transform
				// would snap away in the following frame.
				landT = -1;
				raf = 0;
				props.oncomplete?.();
				return;
			}
			landT = t;
			raf = requestAnimationFrame(tick);
		};
		raf = requestAnimationFrame(tick);
	};

	$effect(() => {
		props.symbolInfo;
		if (props.landing) {
			runLanding();
		} else {
			// Not landing (spinning, static): make sure nothing is left mid-motion
			// from a landing this symbol was interrupted out of.
			cancelAnimationFrame(raf);
			raf = 0;
			landT = -1;
			if (props.landKey) landClocks.delete(props.landKey);
			props.oncomplete?.();
		}
		return () => cancelAnimationFrame(raf);
	});
</script>

<!-- The entire strip is blurred by ReelMotion using its actual velocity.
     Keep the symbol artwork sharp in shape, with no duplicate ghosts. -->
{#if landing && blur <= 0.01}
	<!--
		Landing. Wrapped in a Container so the symbol can rotate and offset about
		its own centre; the plain Sprite path below is kept for the spinning and
		static cases, which are the overwhelming majority of frames.
	-->
	<Container
		x={(props.x ?? 0) + landing.dx * SYMBOL_SIZE * weight}
		y={(props.y ?? 0) + landing.dy * SYMBOL_SIZE * weight}
		rotation={landing.rotation * weight}
	>
		<!-- dust, shockwave, converging stars: drawn behind the symbol -->
		{#each landing.overlays.filter((o) => o.behind) as overlay, i (i)}
			<Sprite
				anchor={0.5}
				key={overlay.key}
				x={overlay.x * SYMBOL_SIZE}
				y={overlay.y * SYMBOL_SIZE}
				width={overlay.width * SYMBOL_SIZE}
				height={overlay.height * SYMBOL_SIZE}
				rotation={overlay.rotation}
				alpha={overlay.alpha * Math.min(1, weight)}
				tint={overlay.tint}
				blendMode="add"
			/>
		{/each}
		<!--
			The art. Scale lives on a Container rather than on the sprite's width and
			height, because a rigged symbol is a STACK — scaling each part's size
			individually would move them apart, while scaling the group squashes the
			whole object the way the landing intends.
		-->
		<Container scale={{ x: at(landing.scaleX), y: at(landing.scaleY) }}>
			<SymbolArt
				symbolInfo={props.symbolInfo}
			frameKey={props.frameKey}
				symbolName={props.symbolName}
				mode="land"
				t={landT}
				cell={props.cell}
			/>
		</Container>
		<!--
			Specular bloom on landing: an additive copy of the symbol's own art in a
			colour the landing table picks — the four chips catching the light off
			their engraving as they tap down, the signet ring flaring as its face
			comes square, the skyline's warm light stepping up. Zero for every other
			symbol, so it costs nothing where it is not wanted.

			(It said "neon-tube ignition" until 2026-09-07, inherited from the game
			this was reskinned from, where the four lows really were neon letters.)
		-->
		{#if landing.bloomAlpha > 0.01}
			<Container scale={{ x: at(landing.scaleX), y: at(landing.scaleY) }}>
				<SymbolArt
					symbolInfo={props.symbolInfo}
			frameKey={props.frameKey}
					symbolName={props.symbolName}
					mode="land"
					t={landT}
					overlayTint={landing.bloomTint}
					overlayAlpha={landing.bloomAlpha * Math.min(1, weight)}
				/>
			</Container>
		{/if}
		{#each landing.overlays.filter((o) => !o.behind) as overlay, i (i)}
			<Sprite
				anchor={0.5}
				key={overlay.key}
				x={overlay.x * SYMBOL_SIZE}
				y={overlay.y * SYMBOL_SIZE}
				width={overlay.width * SYMBOL_SIZE}
				height={overlay.height * SYMBOL_SIZE}
				rotation={overlay.rotation}
				alpha={overlay.alpha * Math.min(1, weight)}
				tint={overlay.tint}
				blendMode="add"
			/>
		{/each}
	</Container>
{:else}
	<!--
		Resting and spinning.

		SymbolArt draws the flat sprite here — one draw call, exactly what this was
		before — and reaches for the part stack only for the ~110ms a blink lasts,
		on the symbols that have a blink at all. The idle breath and the
		anticipation lift stay on the Container so they apply to whichever of the
		two it drew.
	-->
	<Container
		x={(props.x ?? 0) + (idling ? idle.dx * SYMBOL_SIZE : 0)}
		y={(props.y ?? 0) + (idling ? idle.dy * SYMBOL_SIZE : 0)}
		rotation={idling ? idle.rotation : 0}
		scale={{
			x: focusScale * breath * (idling ? idle.scaleX : 1),
			y: focusScale * breath * (idling ? idle.scaleY : 1),
		}}
		alpha={dimAlpha}
		tint={dimTint}
	>
		<SymbolArt
			symbolInfo={props.symbolInfo}
			frameKey={props.frameKey}
			symbolName={props.symbolName}
			mode="none"
			cell={blur > 0.01 ? undefined : props.cell}
			swayT={idling ? idleClock.t : undefined}
		/>
		{#if idling && props.cell && !FRAME_ACTS[props.symbolName??'']}
			<SymbolIdleFx name={props.symbolName ?? ''} frame={idle} assetKey={props.symbolInfo.assetKey} {width} {height} />
		{/if}
	</Container>
	<!-- focus bloom: additive copy of the same art, so the teased reel reads as
	     lit rather than just bigger -->
	{#if focusBloom > 0.01}
		<Sprite
			x={props.x}
			y={props.y}
			anchor={0.5}
			key={props.symbolInfo.assetKey}
			width={width * focusScale}
			height={height * focusScale}
			tint={0xffd6f4}
			alpha={focusBloom}
			blendMode="add"
		/>
	{/if}
{/if}
