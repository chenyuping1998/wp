<script lang="ts">
	import { getContext, untrack } from 'svelte';
	import { Container } from 'pixi-svelte';
	import { stateBet } from 'state-shared';

	import SymbolArt from './SymbolArt.svelte';
	import SymbolCard from './SymbolCard.svelte';
	import { symbolIdleFrame, IDLE_SPECS } from '../game/symbolIdleMotion';
	import { ACTS, frameActMs, isDrawn, noteLandAct, stopActKind, stopClock, type ActKind } from '../game/symbolFrameAct';
	import { landPose, SETTLE_MS } from '../game/symbolLandMotion';
	import { REST_POSE } from '../game/symbolPose';
	import { cellKey, idleActOpened, landActStarted, liveActCells, LIFT_ON_LAND } from '../game/frameActLive.svelte';
	import { stateXstateDerived } from '../game/stateXstate';
	import { winReplay } from '../game/winReplayClock';

	import { getSymbolInfo } from '../game/utils';
	import { stateGame } from '../game/stateGame.svelte';
	import { BOARD_DIMENSIONS, SYMBOL_SIZE } from '../game/constants';
	import { DIM } from '../game/boardLook';
	import { REEL_RUN, type ReelRun } from '../game/reelRun';
	import { idlePhase } from '../game/idlePhase';
	import { idleClock, useIdleClock } from '../game/idleClock.svelte';

	/**
	 * A cell of the board that is not paying: on the moving strip, landing, standing, standing back while others pay.
	 *
	 * From touchdown it plays its landing act, about three beats (one in turbo): the drawings of symbolFrameAct.ts and
	 * the motion of symbolLandMotion.ts on one clock. That clock starts at touchdown and runs on through everything the
	 * reel does after it (the strip's bounce, 'land' turning into 'static'); only a new spin drops it, or the win.
	 */
	type Props = {
		x?: number;
		y?: number;
		symbolInfo: ReturnType<typeof getSymbolInfo>;
		/** which symbol this is: selects its drawings and its motion */
		symbolName?: string;
		/** the reel symbol itself: its landing act stays with it through every remount (frameActLive.svelte.ts) */
		id?: object;
		/** 1 on a spinning reel, 0.3 while its strip bounces back from the stop, 0 on a stopped one */
		blur?: number;
		/** the reel has just touched down (ReelSymbol settles it on `onsettled`) */
		landing?: boolean;
		/** its place on the board: its turn in the idle */
		cell?: { reel: number; row: number };
		/** another cell is paying and this one is not part of it: darker, eased rather than switched */
		dim?: boolean;
		onsettled?: () => void;
	};

	const props: Props = $props();
	const name = $derived(props.symbolName ?? '');
	const key = $derived(cellKey(props.cell));

	// How far into the dim we are, 0..1. 140ms is short enough to be part of the
	// win's own impact rather than a separate fade.
	const DIM_MS = 140;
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
	const dimAlpha = $derived(1 - (1 - DIM.alpha) * dimAmount);
	const dimTint = $derived.by(() => {
		const d = Math.max(0, Math.min(1, dimAmount));
		if (d < 0.01) return 0xffffff;
		const channel = (shift: number) => Math.round(0xff + (((DIM.tint >> shift) & 0xff) - 0xff) * d);
		return (channel(16) << 16) | (channel(8) << 8) | channel(0);
	});

	const blur = $derived(Math.max(0, Math.min(1, props.blur ?? 0)));
	/** the strip is at speed: the symbol is drawn falling, and its cell is the shaft behind the reel (ReelMotion) */
	const reelRun = getContext<ReelRun | undefined>(REEL_RUN);
	const run = $derived(reelRun?.level ?? 0);

	// ── the landing act ────────────────────────────────────────────────────────
	/** S, VS and KILL play their whole act, the others the landing cut of theirs */
	const landKindOf = (symbol: string): ActKind => (symbol in ACTS.act ? 'act' : stopActKind(stateBet.isTurbo));
	/** the running act: whose it is, and where it is (ms since touchdown) */
	let act = $state.raw<{ id: object; kind: ActKind; t: number }>();
	let landRaf = 0;
	const runLandAct = (id: object) => {
		cancelAnimationFrame(landRaf);
		const run = landActStarted.get(id);
		if (!run) return;
		const total = frameActMs(props.symbolName ?? '', run.kind);
		const tick = (now: number) => {
			const t = stopClock(Math.max(0, now - run.started), (props.cell?.row ?? 1) - 1, run.kind);
			act = t < total && landActStarted.get(id) === run ? { id, kind: run.kind, t } : undefined;
			if (act) landRaf = requestAnimationFrame(tick);
		};
		tick(performance.now());
	};
	// One that is already running: this instance has just been mounted for the symbol, in the board's other layer
	// (ReelSymbol lifted the cell out of the mask) or further down a strip that has begun to move. It carries on.
	untrack(() => props.id && runLandAct(props.id));
	/** the instance goes on to another symbol when the strip is rebuilt: the act does not go with it */
	const land = $derived(act && act.id === props.id ? act : undefined);
	$effect(() => {
		if (!props.landing) return;
		return untrack(() => {
			const { id, cell } = props;
			// only the visible rows: the padding symbols above and below the board are never seen
			if (id && !landActStarted.has(id) && cell && cell.row >= 1 && cell.row <= BOARD_DIMENSIONS.y) {
				const run = { kind: landKindOf(name), started: performance.now() };
				noteLandAct(name, run.started, run.kind); // autoplay / Space-hold / the win wait for it (symbolFrameAct.ts)
				landActStarted.set(id, run);
				runLandAct(id);
			}
			const settled = setTimeout(() => props.onsettled?.(), SETTLE_MS);
			// (`landing` going false is the landing ending, not the act)
			return () => clearTimeout(settled);
		});
	});
	$effect(() => {
		// only a reel at full speed drops the act (the strip's bounce after touchdown reads 0.3)
		if (blur >= 1 && props.id) landActStarted.delete(props.id);
	});
	$effect(() => () => cancelAnimationFrame(landRaf));

	// ── the idle act ───────────────────────────────────────────────────────────
	// The landed knight holds still while a round runs: CarRun takes it over at rest (drawing 00 at scale 1), and one
	// caught in the middle of a step jumped at that handover (brief 1123B).
	const carHeld = $derived(name === 'CAR' && !stateXstateDerived.isIdle());
	const idling = $derived(!props.landing && !land && blur <= 0.01 && !props.dim && dimAmount < 0.01 && !carHeld);
	// It only starts when no round is in progress and this sprite saw its window open (Stone 2026-11-20). Logged on
	// front v14: in one bonus about 40 of 118 acts were settled-board acts that started between two free spins and were
	// cut by the next spin after 0.2-0.4 s, and a cell that came to rest in the middle of its window flashed a mid-act
	// drawing for a frame. A press during a running act still ends it.
	// The decision is kept by cell (game/frameActLive.svelte.ts): an act that started here goes on in the unmasked
	// layer's instance (ReelSymbol lifts the cell), which sees the same window already open.
	let windowWasOpen = false;
	let mayPlay = false;
	const idle = $derived.by(() => {
		if (!idling || !props.cell) {
			windowWasOpen = false;
			return null;
		}
		const t = idleClock.t;
		const frame = symbolIdleFrame(name, t, idlePhase(props.cell.reel, props.cell.row));
		const open = frame.actT >= 0;
		if (open && !windowWasOpen) {
			const opened = t - frame.actT; // idle-clock time this window opened: the same in either layer's instance
			const decided = idleActOpened.get(key);
			const same = decided !== undefined && Math.abs(decided.opened - opened) < 1;
			mayPlay =
				(same && performance.now() - decided.at < 2000) ||
				(frame.actT < 50 &&
					untrack(() => stateXstateDerived.isIdle()) &&
					// and it must be over before the idle win-line replay next lights the board (game/winReplayClock.ts)
					performance.now() + IDLE_SPECS[name].actMs + 34 <= winReplay.nextShowAt);
			if (mayPlay && !same) idleActOpened.set(key, { opened, at: performance.now() });
		}
		windowWasOpen = open;
		return open && mayPlay ? frame : null;
	});
	$effect(() => {
		if (!idling || !props.cell) return;
		return useIdleClock();
	});

	// ── what is drawn ──────────────────────────────────────────────────────────
	const pose = $derived(land ? landPose(name, land.t, land.kind) : (idle?.pose ?? REST_POSE));
	const actT = $derived(land?.t ?? idle?.actT ?? -1);
	const actKind = $derived<ActKind>(land?.kind ?? 'idle');
	// While an act's drawings are up they leave the symbol's square, and ReelSymbol draws this cell over the board
	// instead of under its mask. Not removed on unmount: the unmount IS the move to the other layer, whose instance
	// removes it when the drawings end.
	// 12-19: not for the landing of an ordinary symbol (H/L): that runs on every stop, and moving every cell between
	// the board's layers on every stop left an empty cell (user screenshot). BoardMask opens above a stopped reel.
	const lifted = $derived(isDrawn(name) && actT >= 0 && (!land || LIFT_ON_LAND.has(name)));
	$effect(() => {
		const cell = key;
		if (!cell || !isDrawn(name)) return;
		const up = lifted;
		untrack(() => (up ? liveActCells.add(cell) : liveActCells.delete(cell)));
	});
</script>

<!-- the cell under the object (it stays put; dims with it) -->
<SymbolCard {name} x={props.x} y={props.y} alpha={dimAlpha} tint={dimTint} hidden={run > 0} />
<Container
	x={(props.x ?? 0) + pose.dx * SYMBOL_SIZE}
	y={(props.y ?? 0) + pose.dy * SYMBOL_SIZE}
	rotation={pose.rotation}
	scale={{ x: pose.scaleX, y: pose.scaleY }}
	alpha={dimAlpha}
	tint={dimTint}
>
	<SymbolArt symbolInfo={props.symbolInfo} symbolName={name} {actT} {actKind} {run} />
</Container>
