<script lang="ts">
	import { untrack } from 'svelte';
	import { Container, Sprite } from 'pixi-svelte';
	import { stateBet } from 'state-shared';

	import SymbolArt from './SymbolArt.svelte';
	import SymbolCard from './SymbolCard.svelte';
	import SymbolIdleFx from './SymbolIdleFx.svelte';
	import { symbolIdleFrame, IDLE_SPECS } from '../game/symbolIdleMotion';
	import { FRAME_ACTS, frameActMs, hasStopAct, noteLandAct, stopActKind, type ActKind } from '../game/symbolFrameAct';
	import { cellKey, idleActOpened, landActStarted, liveActCells, LIFT_ON_LAND } from '../game/frameActLive.svelte';
	import { stateXstateDerived } from '../game/stateXstate';
	import { winReplay } from '../game/winReplayClock';

	import { getSymbolInfo } from '../game/utils';
	import { stateGame } from '../game/stateGame.svelte';
	import { BOARD_DIMENSIONS, SYMBOL_SIZE } from '../game/constants';
	import { boardLook, DIM_LOOK } from '../game/boardLook';
	import { getSymbolLandMotion, LAND_MS } from '../game/symbolLandMotion';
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
		/** The strip has touched down and is still returning to its resting position. */
		reelSettling?: boolean;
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

	// How far into the dim we are, 0..1. 140ms is short enough to be part of the
	// win's own impact rather than a separate fade.
	const DIM_MS = 140;
	// v8: alpha 0.38 + a cool asphalt grey (1123C); 12-02 board-look trial in game/boardLook.ts
	const DIM_ALPHA = DIM_LOOK[boardLook].alpha;
	const DIM_TINT = DIM_LOOK[boardLook].tint;
	// A fresh instance starts AT its dim, not at 0: a cell lifted out of the board mask for its drawn act
	// (game/frameActLive.svelte.ts) is remounted in the other layer, and fading up from 0 there flashed it.
	let dimAmount = $state(untrack(() => (props.dim ? 1 : 0)));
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
	// The landed CAR holds still (exactly at rest) while a round runs: CarRun takes it over at rest
	// with the hand-drawn drawing 00 at scale 1, and a car caught mid-breath or mid-shiver jumped by
	// 1-3 px at that handover (brief 1123B). It idles again on a settled board between rounds.
	const carHeld = $derived(props.symbolName === 'CAR' && !stateXstateDerived.isIdle());
	const idling = $derived(!props.landing && blur <= 0.01 && !props.dim && dimAmount < 0.01 && !props.focus && !carHeld);
	// A DRAWN signature act (game/symbolFrameAct.ts) only starts when no round is in progress and this sprite saw
	// its window open (Stone 2026-11-20). Logged on front v14: in one bonus about 40 of 118 acts were settled-board
	// acts that started between two free spins and were cut by the next spin after 0.2-0.4 s, and a cell that came
	// to rest in the middle of its window flashed a mid-act drawing for a frame. Otherwise the symbol keeps its
	// ambient loop only until the next window. A press during a running act still ends it, as before.
	// The decision is kept by cell (game/frameActLive.svelte.ts): an act that started here goes on in the
	// unmasked layer's instance (ReelSymbol lifts the cell), which sees the same window already open.
	const actKey = $derived(cellKey(props.cell));
	let idleWindowPrev = false;
	let idleWindowOk = false;
	const idle = $derived.by(() => {
		const name = props.symbolName ?? '';
		const t = idling ? idleClock.t : 0;
		const phase = idling && props.cell ? idlePhase(props.cell.reel, props.cell.row) : 0;
		const frame = symbolIdleFrame(name, t, phase);
		if (!(name in FRAME_ACTS)) return frame;
		const inWindow = idling && frame.actT >= 0;
		if (inWindow && !idleWindowPrev) {
			const opened = t - frame.actT; // idle-clock time this window opened: the same in either layer's instance
			const decided = idleActOpened.get(actKey);
			idleWindowOk =
				(decided !== undefined && Math.abs(decided.opened - opened) < 1 && performance.now() - decided.at < 1000) ||
				// 50 ms, not 100: drawing 2 is up for 83 ms here (5 frames), so a cell that came back to idle 83-100 ms
				// into its window opened the act on drawing 3 (1124F actlog, idle after a win: 1 of 14)
				(frame.actT < 50 &&
					untrack(() => stateXstateDerived.isIdle()) &&
					// and it must be over before the idle win-line replay next lights the board (game/winReplayClock.ts)
					performance.now() + (IDLE_SPECS[name]?.actMs ?? 0) + 34 <= winReplay.nextShowAt);
			if (idleWindowOk && !(decided && Math.abs(decided.opened - opened) < 1)) idleActOpened.set(actKey, { opened, at: performance.now() });
		}
		idleWindowPrev = inWindow;
		return inWindow && !idleWindowOk ? symbolIdleFrame(name, t, phase, false) : frame;
	});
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

	// ── hand-drawn act on landing ──────────────────────────────────────────────
	//
	// The trophy is lifted high the moment it lands (game/symbolFrameAct.ts): the scatter is the symbol a
	// player is watching for, and its arrival is the beat; the two reel features (VS, KILL) act on landing
	// too — their cell lights for 0.6-0.75 s before the reel expands. The clock starts at touchdown and
	// runs on past the 240ms landing into the settled state, and is dropped if the reel moves again. On a
	// stopped reel the cell may then move to the unmasked layer (see runningLandAct below).
	const LAND_FRAME_ACT = ['S', 'VS', 'KILL'];
	// 12-18 (使用者：停輪後獎圖都要演動態，像英雄小隊那樣): every other symbol plays its stop act (STOP_ACTS, the
	// win act at 0.55 holds; turbo the short one) from touchdown on this same clock, so it is not held back until the
	// bounce ends, keeps playing once the reel is settled and is lifted out of the board mask like the feature acts.
	type LandKind = 'act' | 'stop' | 'stopFast';
	const landKindOf = (name: string): LandKind | null =>
		LAND_FRAME_ACT.includes(name) ? 'act' : hasStopAct(name) ? stopActKind(name, stateBet.isTurbo) : null;
	// A landing act already running for this cell — this instance is the one in the other board layer, mounted when
	// ReelSymbol lifted the cell out of the mask mid-act (game/frameActLive.svelte.ts): carry on from its touchdown.
	const runningLandAct = () => {
		const name = props.symbolName ?? '';
		const run = landActStarted.get(cellKey(props.cell));
		if (props.landing || !run || run.name !== name) return null;
		const t = performance.now() - run.started;
		return t >= 0 && t < frameActMs(name, run.kind) ? run : null;
	};
	const resumedFrom = untrack(runningLandAct);
	let landActT = $state(resumedFrom === null ? -1 : performance.now() - resumedFrom.started);
	let landKind = $state<LandKind>(resumedFrom?.kind ?? 'act');
	let landActRaf = 0;
	const stopLandAct = () => {
		cancelAnimationFrame(landActRaf);
		landActRaf = 0;
		landActT = -1;
	};
	const runLandAct = (started: number, kind: LandKind) => {
		landKind = kind;
		const total = frameActMs(props.symbolName ?? '', kind);
		cancelAnimationFrame(landActRaf);
		const tick = (now: number) => {
			const t = Math.max(0, now - started);
			if (t >= total) return stopLandAct();
			landActT = t;
			landActRaf = requestAnimationFrame(tick);
		};
		landActRaf = requestAnimationFrame(tick);
	};
	if (resumedFrom !== null) runLandAct(resumedFrom.started, resumedFrom.kind);
	$effect(() => {
		const name = props.symbolName ?? '';
		const row = props.cell?.row;
		// only the visible rows: the padding symbols above and below the board never show their act
		if (!props.landing || row === undefined || row < 1 || row > BOARD_DIMENSIONS.y) return;
		const kind = untrack(() => landKindOf(name));
		if (!kind) return;
		const started = performance.now();
		noteLandAct(name, started, kind); // autoplay / Space-hold / the win wait for it (symbolFrameAct.ts)
		untrack(() => landActStarted.set(cellKey(props.cell), { name, kind, started }));
		runLandAct(started, kind);
		// no cleanup on purpose: `landing` going false is the landing ending, not the act
	});
	$effect(() => {
		// 12-18: only a reel that spins again drops the act. The bounce after touchdown reads blur 0.3
		// (ReelSymbol), and the act starts AT touchdown, so `> 0.01` cancelled every landing act on its first frame.
		if (blur >= 1 && untrack(() => landActT) >= 0) {
			stopLandAct();
			untrack(() => landActStarted.delete(cellKey(props.cell)));
		}
	});
	$effect(() => () => cancelAnimationFrame(landActRaf));
	// the landing's own act wins over the idle clock's; neither while the cell is stood down
	const actT = $derived(landActT >= 0 ? landActT : idling ? idle.actT : -1);
	/** 12-12: the idle window plays the symbol's drawn idle (symbolFrameAct IDLE_ACTS), a landing its act */
	const actIdle = $derived(landActT < 0 && idling);
	const actKind = $derived<ActKind>(landActT >= 0 ? landKind : actIdle ? 'idle' : 'act');
	// While drawings 2..7 are up, ReelSymbol draws this cell over the board instead of under its mask (they leave
	// the symbol square). Not removed on unmount: the unmount IS the move to the other layer, whose instance
	// removes it when the drawings end; a spinning cell (actT -1) removes it as well.
	const drawingsUp = $derived(actT >= 0 && actT < frameActMs(props.symbolName ?? '', actKind));
	$effect(() => {
		const key = actKey;
		if (!key || !FRAME_ACTS[props.symbolName ?? '']) return;
		// 12-19: a landing act of an ordinary symbol (H/L, the small move since 12-18) is not lifted: it now runs on
		// every stop, and moving every cell between the board's layers on every stop left an empty cell (user screenshot)
		const up = drawingsUp && !(landActT >= 0 && !LIFT_ON_LAND.has(props.symbolName ?? ''));
		untrack(() => (up ? liveActCells.add(key) : liveActCells.delete(key)));
	});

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
		const started = performance.now();
		const tick = (now: number) => {
			const t = now - started;
			if (t >= LAND_MS) {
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
			props.oncomplete?.();
		}
		return () => cancelAnimationFrame(raf);
	});
</script>

<!-- the framed card under the object (static; dims with the cell) -->
<SymbolCard name={props.symbolName ?? ''} x={props.x} y={props.y} alpha={dimAlpha} tint={dimTint} />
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
				symbolName={props.symbolName}
				mode="land"
				t={landT}
				cell={props.cell}
				actT={landActT}
				actKind={landActT >= 0 ? landKind : undefined}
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
			mode="none"
			cell={blur > 0.01 ? undefined : props.cell}
			swayT={idling ? idleClock.t : undefined}
			{actT}
			{actKind}
			{actIdle}
		/>
		<!-- not over a drawn act: the glint is an additive copy of the RESTING art and would ghost the closed pose -->
		{#if idling && props.cell && !FRAME_ACTS[props.symbolName ?? '']}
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
