<script lang="ts">
	import { untrack } from 'svelte';
	import { Container, Sprite } from 'pixi-svelte';

	import SymbolArt from './SymbolArt.svelte';
	import SymbolIdleFx from './SymbolIdleFx.svelte';
	import { framedIdleProgress, symbolIdleFrame } from '../game/symbolIdleMotion';

	import { getSymbolInfo } from '../game/utils';
	import { isWideReel, stateGame } from '../game/stateGame.svelte';
	import { BOARD_DIMENSIONS, SYMBOL_SIZE } from '../game/constants';
	import { getSymbolLandMotion, LAND_MS } from '../game/symbolLandMotion';
	import { CARD_LAND_MS, landLag, landRate, reelLand } from '../game/reelLand.svelte';
	import { idlePhase, idleScale } from '../game/idleBreathe';
	import { idleClock, useIdleClock } from '../game/idleClock.svelte';

	type Props = {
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
	};

	const props: Props = $props();
	// New framed illustrations act inside the card; the painted border stays still.
	const framedArt=$derived(/^(?:hm[HL][1-4]|hm[WS]|waWH[1-4])$/.test(props.symbolInfo.assetKey));

	// How far into the dim we are, 0..1. 140ms is short enough to be part of the
	// win's own impact rather than a separate fade.
	const DIM_MS = 140;
	// round 23 (11-27): 0.38 over the alchemy template's violet left the board nearly black while a line
	// paid (seen in the dev build); the others now stand back but stay readable, in the theme's own shade
	const DIM_ALPHA = 0.6;
	const DIM_TINT = 0x7a6a5e;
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
			// Clamped at 0 too: the rAF timestamp is the FRAME's start, which on
			// a long frame can precede `started` by tens of ms. A negative u pushed
			// dimAmount past 1, a colour channel below 0, and Pixi threw "Unable
			// to convert color -662" (qa/runs/ref_bonus_1c, under load).
			const u = Math.max(0, Math.min(1, (now - started) / DIM_MS));
			dimAmount = from + (target - from) * u;
			if (u < 1) raf = requestAnimationFrame(tick);
		};
		raf = requestAnimationFrame(tick);
		return () => cancelAnimationFrame(raf);
	});
	const dimAlpha = $derived(1 - (1 - DIM_ALPHA) * dimAmount);
	const dimTint = $derived.by(() => {
		const d = Math.max(0, Math.min(1, dimAmount));
		if (d < 0.01) return 0xffffff;
		const channel = (shift: number) => Math.round(0xff + (((DIM_TINT >> shift) & 0xff) - 0xff) * d);
		return (channel(16) << 16) | (channel(8) << 8) | channel(0);
	});

	const width = $derived(SYMBOL_SIZE * props.symbolInfo.sizeRatios.width);
	const height = $derived(SYMBOL_SIZE * props.symbolInfo.sizeRatios.height);
	const blur = $derived(Math.max(0, Math.min(1, props.blur ?? 0)));
	const focusScale = $derived(framedArt ? 1 : (props.focus?.scale ?? 1));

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
	// 2026-11-25 (user: the stopped cards jumped before turning gold, which reads as a win): while a
	// conversion is pending (stateGame.pendingTransfer, from the spin's reveal until the conversion is
	// done) no card on the board plays its idle act; the board holds still for the cast.
	const conversionPending = $derived(!!stateGame.pendingTransfer);
	const idling = $derived(!framedArt && !props.landing && blur <= 0.01 && !props.dim && dimAmount < 0.01 && !props.focus && !conversionPending);
	const idle = $derived(symbolIdleFrame(props.symbolName ?? '', idling ? idleClock.t : 0, idling && props.cell ? idlePhase(props.cell.reel, props.cell.row) : 0));
	const breath = $derived(
		idling && props.cell
			? idleScale(idleClock.t, idlePhase(props.cell.reel, props.cell.row))
			: 1,
	);

	// 12-25: a cell under a merged block has nothing to act for, the block does it (Blocks, WideReels)
	const underBlock = $derived(!!props.cell && isWideReel(props.cell.reel));

	// Stagger the portraits and reliefs across the full six-by-six board.
	const partIdling = $derived(framedArt && !underBlock && !props.landing && blur <= 0.01 && !props.dim && dimAmount < 0.01 && !props.focus && !!props.cell && !conversionPending);
	const partAct = $derived(
		partIdling && props.cell
			? framedIdleProgress(idleClock.t, props.cell.reel, props.cell.row, BOARD_DIMENSIONS.x, BOARD_DIMENSIONS.y)
			: -1,
	);
	$effect(() => {
		if (!(idling || partIdling) || !props.cell) return;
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
	const landing = $derived.by(()=>{if(landT<0)return null;const f=motion.frame(landT);return framedArt?{...f,dx:0,dy:0,rotation:0,scaleX:1,scaleY:1,overlays:[],bloomAlpha:0}:f;});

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
	//
	// 12-25: a framed card plays its skeleton's own `land` clip instead of the table — 600 ms, in step with the drop
	// the whole card makes (reelLand.landPose, which runs down the column). Nothing waits for it: a win or the next
	// spin takes the symbol over whenever it comes.
	let raf = 0;
	const runLanding = () => {
		cancelAnimationFrame(raf);
		const started = performance.now();
		const rate = framedArt ? landRate() : 1;
		// the run down the column belongs to a reel's stop; a card that answers on its own (the free-game trigger) starts at once
		// (untracked: this runs inside the landing effect, which must not start over when the next reel lands)
		const cell = props.cell;
		const stopping = !!cell && started - untrack(() => reelLand.at[cell.reel] ?? -Infinity) < 120;
		const lag = framedArt && stopping ? landLag(props.cell?.row ?? 0) : 0;
		const length = framedArt ? CARD_LAND_MS : LAND_MS;
		const tick = (now: number) => {
			const t = (now - started - lag) * rate;
			if (t >= length) {
				// Land exactly on rest before reporting done: ReelSymbol flips the
				// symbol to 'static' on this callback, and any residual transform
				// would snap away in the following frame.
				landT = -1;
				raf = 0;
				props.oncomplete?.();
				return;
			}
			landT = Math.max(0, t);
			raf = requestAnimationFrame(tick);
		};
		raf = requestAnimationFrame(tick);
	};

	$effect(() => {
		props.symbolInfo;
		if (props.landing && !(framedArt && underBlock)) {
			runLanding();
		} else {
			// Not landing (spinning, static): make sure nothing is left mid-motion
			// from a landing this symbol was interrupted out of.
			cancelAnimationFrame(raf);
			raf = 0;
			landT = -1;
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
		alpha={dimAlpha}
		tint={dimTint}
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
			symbolName={props.symbolName}
			mode={partAct >= 0 ? 'idle' : 'none'}
			t={partAct >= 0 ? partAct : 0}
			cell={blur > 0.01 ? undefined : props.cell}
			swayT={idling ? idleClock.t : undefined}
		/>
		{#if idling && props.cell}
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
