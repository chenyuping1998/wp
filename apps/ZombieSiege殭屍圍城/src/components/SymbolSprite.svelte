<script lang="ts">
	import { untrack } from 'svelte';
	import { Container, Sprite } from 'pixi-svelte';
	import { stateBet } from 'state-shared';

	import SymbolBits from './SymbolBits.svelte';
	import SymbolArt from './SymbolArt.svelte';
	import SymbolCard from './SymbolCard.svelte';
	import { symbolIdleFrame, idleActMs } from '../game/symbolIdleMotion';
	import { FRAME_ACTS, frameActMs, actPace, landingFrameAct, LAND_ROW_MS, noteLandAct } from '../game/symbolFrameAct';
	import { cellKey, idleActOpened, landActStarted, liveActCells } from '../game/frameActLive.svelte';
	import { stateXstateDerived } from '../game/stateXstate';
	import { winReplay } from '../game/winReplayClock';

	import { getSymbolInfo } from '../game/utils';
	import { landingAt, stateGame } from '../game/stateGame.svelte';
	import { BOARD_DIMENSIONS, SYMBOL_SIZE } from '../game/constants';
	import { boardLook, DIM_LOOK } from '../game/boardLook';
	import { cellKicks, kickPose, KICK_MS } from '../game/cellKick.svelte';
	import { idlePhase } from '../game/idleBreathe';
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
		/** false: ReelSymbol draws the card under the board's objects */
		card?: boolean;
		oncomplete?: () => void;
	};

	const props: Props = $props();

	// How far into the dim we are, 0..1. 140ms is short enough to be part of the
	// win's own impact rather than a separate fade.
	const DIM_MS = 140;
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

	const idling = $derived(!props.landing && blur <= 0.01 && !props.dim && dimAmount < 0.01 && !props.focus);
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
		if (!FRAME_ACTS[`${name}_idle`]) return frame;
		const inWindow = idling && frame.actT >= 0;
		if (inWindow && !idleWindowPrev) {
			const opened = t - frame.actT; // idle-clock time this window opened: the same in either layer's instance
			const decided = idleActOpened.get(actKey);
			idleWindowOk =
				(decided !== undefined && Math.abs(decided.opened - opened) < 1 && performance.now() - decided.at < 1000) ||
				(frame.actT < 50 &&
					untrack(() => stateXstateDerived.isIdle()) &&
					// and it must be over before the idle win-line replay next lights the board (game/winReplayClock.ts)
					performance.now() + idleActMs(name) + 34 <= winReplay.nextShowAt);
			if (idleWindowOk && !(decided && Math.abs(decided.opened - opened) < 1)) idleActOpened.set(actKey, { opened, at: performance.now() });
		}
		idleWindowPrev = inWindow;
		return inWindow && !idleWindowOk ? symbolIdleFrame(name, t, phase, false) : frame;
	});
	$effect(() => {
		if (!idling || !props.cell) return;
		return useIdleClock();
	});
	const focusBloom = $derived(props.focus?.bloom ?? 0);

	// ── hand-drawn act on landing ──────────────────────────────────────────────
	//
	// Every authored symbol plays once at touchdown, including a zero-win reveal.
	// A landing act already running for this cell — this instance is the one in the other board layer, mounted when
	// ReelSymbol lifted the cell out of the mask mid-act (game/frameActLive.svelte.ts): carry on from its touchdown.
	const runningLandAct = () => {
		const name = props.symbolName ?? '';
		const run = landActStarted.get(cellKey(props.cell));
		if (props.landing || !run || run.name !== name) return null;
		const t = (performance.now() - run.started) / run.pace;
		return t < frameActMs(run.act) ? run : null;
	};
	const resumedFrom = untrack(runningLandAct);
	let landActT = $state(resumedFrom === null ? -1 : Math.max(0, (performance.now() - resumedFrom.started) / resumedFrom.pace));
	let landActName = $state(resumedFrom?.act ?? '');
	let landActRaf = 0;
	const stopLandAct = () => {
		cancelAnimationFrame(landActRaf);
		landActRaf = 0;
		landActT = -1;
	};
	const runLandAct = (act: string, started: number, pace: number) => {
		const total = frameActMs(act);
		landActName = act;
		cancelAnimationFrame(landActRaf);
		const tick = (now: number) => {
			const t = (now - started) / pace;
			if (t < 0) {
				landActRaf = requestAnimationFrame(tick);
				return;
			}
			if (t >= total) return stopLandAct();
			landActT = t;
			landActRaf = requestAnimationFrame(tick);
		};
		landActRaf = requestAnimationFrame(tick);
	};
	if (resumedFrom !== null) runLandAct(resumedFrom.act, resumedFrom.started, resumedFrom.pace);
	$effect(() => {
		const name = props.symbolName ?? '';
		const row = props.cell?.row;
		if (!props.landing || row === undefined || row < 1 || row > BOARD_DIMENSIONS.y || !FRAME_ACTS[`${name}_land`]) return;
		const act = untrack(() => landingFrameAct(name, stateBet.isTurbo));
		// from the beat the reel was aimed at, not from the frame that happened to see it
		const down = landingAt(props.cell!.reel) ?? performance.now();
		const started = down + (stateBet.isTurbo ? 0 : (BOARD_DIMENSIONS.y - row) * LAND_ROW_MS);
		const pace = actPace();
		noteLandAct(act, started);
		untrack(() => {
			landActStarted.set(cellKey(props.cell), { name, act, started, pace });
		});
		runLandAct(act, started, pace);
		// no cleanup on purpose: `landing` going false is the landing ending, not the act
	});
	$effect(() => {
		// only a reel that spins again: it still counts as moving (0.3) while it springs back after a stop
		if (blur > 0.99 && untrack(() => landActT) >= 0) {
			stopLandAct();
			untrack(() => landActStarted.delete(cellKey(props.cell)));
		}
	});
	$effect(() => () => cancelAnimationFrame(landActRaf));
	// ── knocked by what goes on over it (game/cellKick.svelte.ts) ──────────────
	const GROUNDED = /^(SV|Z|W)/;
	const knock = $derived(blur < 0.01 && !props.landing ? cellKicks.get(actKey) : undefined);
	let knockT = $state(-1);
	$effect(() => {
		const kick = knock;
		if (!kick) {
			knockT = -1;
			return;
		}
		let raf = 0;
		const tick = () => {
			const t = performance.now() - kick.at;
			knockT = t < KICK_MS ? t : -1;
			if (t < KICK_MS) raf = requestAnimationFrame(tick);
			else untrack(() => cellKicks.get(actKey) === kick && cellKicks.delete(actKey));
		};
		tick();
		return () => cancelAnimationFrame(raf);
	});
	const knocked = $derived(knock && knockT >= 0 && landActT < 0 ? kickPose(knockT, knock, GROUNDED.test(props.symbolName ?? '')) : null);
	// the landing's own act wins over the idle clock's; neither while the cell is stood down
	const actT = $derived(landActT >= 0 ? landActT : knocked ? knocked.act : idling ? idle.actT : -1);
	const actName = $derived(landActT >= 0 ? landActName : knocked ? `${props.symbolName ?? ''}_land` : `${props.symbolName ?? ''}_idle`);
	// While an act is up, ReelSymbol draws this cell over the board instead of under its mask (they leave
	// the symbol square). Not removed on unmount: the unmount IS the move to the other layer, whose instance
	// removes it when the drawings end; a spinning cell (actT -1) removes it as well.
	const drawingsUp = $derived(knocked ? dimAmount < 0.01 : actT >= 0 && actT < frameActMs(actName));
	$effect(() => {
		const key = actKey;
		if (!key || !FRAME_ACTS[`${props.symbolName ?? ''}_idle`]) return;
		const up = drawingsUp;
		untrack(() => (up ? liveActCells.add(key) : liveActCells.delete(key)));
	});

	// The landing's movement is drawn (the act above); the reel engine's bounce carries the cell. This only times
	// the 'land' state: ReelSymbol flips the symbol to 'static' when it is over.
	// It has to be over before the leap of the act (330 ms, in Turbo 165): only a settled cell is lifted over its neighbours.
	const LAND_MS = stateBet.isTurbo ? 130 : 240;
	$effect(() => {
		props.symbolInfo;
		if (!props.landing) {
			props.oncomplete?.();
			return;
		}
		const timer = setTimeout(() => props.oncomplete?.(), LAND_MS);
		return () => clearTimeout(timer);
	});
</script>

<!-- the card under the object (static; dims with the cell) -->
{#if props.card !== false}
	<SymbolCard name={props.symbolName ?? ''} x={props.x} y={props.y} alpha={dimAlpha} tint={dimTint} />
{/if}
<!-- The strip is blurred by ReelMotion from its real velocity: no ghosts here. -->
<Container x={props.x ?? 0} y={props.y ?? 0} alpha={dimAlpha} tint={dimTint}>
	<SymbolArt symbolInfo={props.symbolInfo} symbolName={props.symbolName} {actT} {actName} shiftX={knocked?.x ?? 0} shiftY={knocked?.y ?? 0} />
	{#if landActT >= 0 && !stateBet.isTurbo}
		<SymbolBits name={props.symbolName ?? ''} phase="land" t={landActT} />
	{/if}
</Container>
<!-- the teased reel reads as lit: an additive copy of the same art, same size -->
{#if focusBloom > 0.01}
	<Sprite x={props.x} y={props.y} anchor={0.5} key={props.symbolInfo.assetKey} {width} {height} tint={0xfde5b9} alpha={focusBloom} blendMode="add" />
{/if}
