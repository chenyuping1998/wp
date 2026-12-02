<script lang="ts">
	import InkFinish from './InkFinish.svelte';
	import { symbolArtRole } from '../game/artFinish';
	import { Container, Sprite, Text } from 'pixi-svelte';
	import { GAME_FONT } from '../game/fonts';
	import { Tween } from 'svelte/motion';
	import { untrack } from 'svelte';
	import { everyFrame } from '../game/frameLoop';
	import { cubicOut } from 'svelte/easing';

	import { getSymbolInfo } from '../game/utils';
	import { SYMBOL_SIZE } from '../game/constants';
	import { stateGame } from '../game/stateGame.svelte';
	import { idleClock, useIdleClock } from '../game/idleClock.svelte';
	import { symbolIdleFrame } from '../game/symbolIdleMotion';
	import type { FrameCanvas } from '../game/symbolFrameAct';

	type Props = {
		x?: number;
		y?: number;
		symbolInfo: ReturnType<typeof getSymbolInfo>;
		// Moving-reel marker. ReelMotion owns the actual velocity-based blur.
		blur?: number;
		// symbol just landed: impact squash before settling to static
		landing?: boolean;
		// 0..1 — how heavily this symbol hits. Scatter and Wild land hardest, the
		// card royals barely at all, so weight reads as importance rather than
		// every tile bouncing identically.
		impact?: number;
		letter?: string;
		/** settled-board idle act (game/symbolIdleMotion.ts); needs the cell */
		symbolName?: string;
		cell?: { reel: number; row: number };
		idle?: boolean;
		oncomplete?: () => void;
		// Hand-drawn frame act (game/symbolFrameAct.ts): the drawing to show INSTEAD of the resting art, its canvas
		// on the resting sprite, any drawing of the act (what the hidden drawing sprite holds between acts; all six
		// share one size), and the act's extra whole-sprite scale. null / omitted = the resting art.
		actKey?: string | null;
		actCanvas?: FrameCanvas;
		actFirst?: string;
		actPop?: number;
	};

	const props: Props = $props();

	// One cell at a time performs its own act on a settled board; the rest hold
	// their source pose. Off while spinning, landing or presenting a win.
	const idling = $derived(!!props.idle && !!props.cell && !props.blur && !props.landing && !stateGame.winLitCells);
	$effect(() => {
		if (!idling) return;
		return useIdleClock();
	});
	const idleFrame = $derived(
		idling && props.cell ? symbolIdleFrame(props.symbolName ?? '', idleClock.t, props.cell.reel, props.cell.row) : null,
	);

	// the Scatter sits on its star plate and carries the SCATTER ribbon (house-rules C6, 2026-11-23): two layers
	// around the torii, so its drawn act (the scroll) plays between them untouched
	const isScatter = $derived(props.symbolInfo.assetKey === 'gbS');
	const width = $derived(SYMBOL_SIZE * props.symbolInfo.sizeRatios.width);
	const height = $derived(SYMBOL_SIZE * props.symbolInfo.sizeRatios.height);

	// landing squash: hammer down, rebound, settle (~240ms). Amplitude scales with
	// `impact`, timings do not — a lighter symbol should look lighter, not slower,
	// and keeping the duration fixed means every reel still settles together.
	const sx = new Tween(1);
	const sy = new Tween(1);
	let squashing = false;
	// Set when this sprite is torn down. The squash is an async chain of Tween
	// promises, and those promises still resolve after the component is gone —
	// so without this the chain reported "landing finished" from a presentation
	// that had already been replaced. See the guard at the end of runSquash.
	let destroyed = false;
	$effect(() => () => {
		destroyed = true;
	});
	const runSquash = async () => {
		if (squashing) return;
		squashing = true;
		// Ceiling is 1.5, not 1: the point of the tier is that Scatter and Wild hit
		// HARDER than a high-pay, and they are passed 1.25 / 1.2. Clamping at 1
		// would have flattened them back to the default and silently undone this.
		const k = Math.max(0, Math.min(1.5, props.impact ?? 1));
		const at = (v: number) => 1 + (v - 1) * k;
		sx.set(at(1.12), { duration: 70, easing: cubicOut });
		await sy.set(at(0.82), { duration: 70, easing: cubicOut });
		sx.set(at(0.97), { duration: 90, easing: cubicOut });
		await sy.set(at(1.06), { duration: 90, easing: cubicOut });
		sx.set(1, { duration: 80, easing: cubicOut });
		await sy.set(1, { duration: 80, easing: cubicOut });
		squashing = false;
		// THE completion that was lighting one reel and then killing it.
		//
		// 'win' renders a Spine, every other state renders this sprite, so a symbol
		// going land → win unmounts this component mid-squash. The chain above kept
		// running to its end and called oncomplete anyway; by then the symbol was in
		// 'win', so Board.boardWithAnimateSymbols took that call as "the win spine
		// finished", moved the symbol straight to postWinStatic, and the spine was
		// destroyed on roughly the frame it started. The symbol stayed dark while
		// the rest of the line lit up.
		//
		// It landed on reel 1 far more often than anywhere else because the grenade
		// reaches reel 1 first — a few frames into the volley, the one moment still
		// inside this 240ms window.
		//
		// ReelSymbol tried to guard this by comparing the current symbolState with a
		// {@const} snapshot, but {@const} is reactive: by the time the stale call
		// arrived, the snapshot had been recomputed to 'win' too and the comparison
		// always passed. Cancelling at the source is not subject to that.
		if (destroyed) return;
		props.oncomplete?.();
	};

	$effect(() => {
		props.symbolInfo;
		if (props.landing) {
			runSquash();
			if (isRoyal) untrack(startSwing);
		} else {
			props.oncomplete?.();
		}
	});

	// THE ROYALS SWING ON THEIR ROPE AS THEY LAND (review 2026-11-26, "Board/symbol animations could be improved"):
	// A K Q J 10 are plaques hung from a rope loop, and they used to land as stiff as cards. Each now swings a few
	// degrees about the top of its loop and settles in about a second. It runs beside the landing squash and does
	// not hold the landing's completion, so no reel waits on it; a new spin simply starts from whatever angle.
	const ROYALS = new Set(['L1', 'L2', 'L3', 'L4', 'L5']);
	const isRoyal = $derived(ROYALS.has(props.symbolName ?? ''));
	const SWING_MS = 1100;
	let swing = $state(0);
	let stopSwing: (() => void) | undefined;
	const startSwing = () => {
		stopSwing?.();
		const start = performance.now();
		// alternate the first direction by column so a reel's tags do not all lean the same way
		const dir = (props.cell?.reel ?? 0) % 2 ? -1 : 1;
		stopSwing = everyFrame(() => {
			const s = (performance.now() - start) / 1000;
			if (s * 1000 >= SWING_MS) {
				swing = 0;
				stopSwing?.();
				stopSwing = undefined;
				return;
			}
			const fade = s < 0.8 ? 1 : 1 - (s - 0.8) / 0.3;
			swing = ((dir * 6.5 * Math.exp(-s / 0.38) * Math.sin((2 * Math.PI * s) / 0.55)) * fade * Math.PI) / 180;
		});
	};
	$effect(() => () => stopSwing?.());
	const pivotY = $derived(isRoyal ? -SYMBOL_SIZE * props.symbolInfo.sizeRatios.height * 0.42 : 0);
</script>

<!-- ReelMotion owns the measured vertical smear for the entire strip.
     Keep each symbol's natural silhouette, opacity and proportions. -->

<Container y={pivotY} rotation={swing}>
<Container
	x={(props.x ?? 0) + (idleFrame ? idleFrame.dx * SYMBOL_SIZE : 0)}
	y={(props.y ?? 0) + (idleFrame ? idleFrame.dy * SYMBOL_SIZE : 0) - pivotY}
	rotation={idleFrame?.rotation ?? 0}
	scale={{
		x: sx.current * (idleFrame?.scaleX ?? 1) * (1 + (props.actPop ?? 0)),
		y: sy.current * (idleFrame?.scaleY ?? 1) * (1 + (props.actPop ?? 0)),
	}}
	alpha={idleFrame?.alpha ?? 1}
>
	<!-- Either the resting art or a frame-act drawing, never both: two sprites, exactly one visible. Two rather than
	     one sprite with a swapped key because pixi-svelte applies width before texture, so a swap between the 512
	     resting texture and a taller drawing would be drawn at the wrong scale for a frame (Pickle Panic). -->
	<!-- always mounted (a conditionally mounted child is appended last); the art and its act sit in their own
	     container so the ribbon after it stays on top whenever the act sprite mounts -->
	<InkFinish role={symbolArtRole(props.symbolName)}>
	<Sprite anchor={0.5} key="smSPlate" {width} {height} visible={isScatter} />
	<Container>
		<Sprite anchor={0.5} key={props.symbolInfo.assetKey} {width} {height} visible={!props.actKey} />
		{#if props.actCanvas && props.actFirst}
			<Sprite
				key={props.actKey ?? props.actFirst}
				anchor={{ x: props.actCanvas.ax, y: props.actCanvas.ay }}
				width={width * props.actCanvas.w}
				height={height * props.actCanvas.h}
				visible={!!props.actKey}
			/>
		{/if}
	</Container>
	<Sprite anchor={0.5} key="smSRibbon" {width} {height} visible={isScatter} />
	{#if props.letter}
		<Text anchor={0.5} text={props.letter} style={{ fontFamily: GAME_FONT, fontWeight: '400', fontSize: props.letter.length > 1 ? 51 : 62, fill: 0x282828 }} />
	{/if}
	</InkFinish>
</Container>
</Container>
