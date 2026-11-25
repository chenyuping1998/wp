<script lang="ts">
	import { Container } from 'pixi-svelte';
	import SackBadge from './SackBadge.svelte';

	import SymbolSprite from './SymbolSprite.svelte';
import RadioSymbolArt from './RadioSymbolArt.svelte';
	import SymbolWinAnim from './SymbolWinAnim.svelte';
	import SymbolMeshWin from './SymbolMeshWin.svelte';
	import { MESH_LANDS } from '../game/meshWin';
	import { getSymbolInfo } from '../game/utils';
	import type { SymbolState, RawSymbol } from '../game/types';
	import { SYMBOL_SIZE } from '../game/constants';
	import { symbolIdleFrame, idlePhase, IDLE_SPECS } from '../game/symbolIdleMotion';
	import { idleClock, useIdleClock } from '../game/idleClock.svelte';
	import { SYMBOL_LAYERS } from '../game/symbolLayers';
	import { frameActMs, frameActPop, noteLandAct } from '../game/symbolFrameAct';
	import { untrack } from 'svelte';
	import { stateGame } from '../game/stateGame.svelte';
	import { stateXstateDerived } from '../game/stateXstate';
	import { winReplay } from '../game/winReplayClock';

	type Props = {
		x?: number;
		y?: number;
		reelIndex?: number;
		state: SymbolState;
		rawSymbol: RawSymbol;
		oncomplete?: () => void;
		loop?: boolean;
		// forwarded to SymbolSprite: reel speed 0..1, and how hard this symbol
		// lands (see ReelSymbol, which knows both the reel motion and the tier)
		blur?: number;
		impact?: number;
		// board row of this cell, for the idle stagger (ReelSymbol)
		row?: number;
	};

	const props: Props = $props();
	const symbolInfo = $derived(getSymbolInfo({ rawSymbol: props.rawSymbol, state: props.state }));
	const isSprite = $derived(symbolInfo.type === 'sprite');
	const isWin = $derived(props.state === 'win');

	// Legacy mining meshes stay disabled; radio symbols use RadioSymbolArt.
	const isMeshWin = $derived(false);
	const lowLetter = undefined;
	// The dynamite's landing is a mesh too (meshWin/landB.ts): the bundle hits
	// and squashes, the fuse whips and fizzes. SymbolMeshWin plays any spec;
	// this one reports the land complete instead of a win.
	const isMeshLand = $derived(props.state === 'land' && props.rawSymbol.name in MESH_LANDS);

	// Settled board: each symbol's own idle loop + signature act
	// (game/symbolIdleMotion.ts). Only while resting, so spin/land/win own the
	// transform; the Pack badge stays put so its value is always readable.
	const idling = $derived(props.state === 'static' || props.state === 'postWinStatic');
	$effect(() => {
		if (idling || isWin) return useIdleClock();
	});
	// A DRAWN signature act (game/symbolFrameAct.ts; actT >= 0 only for those) starts only when no round is in
	// progress and this symbol saw its window open (Stone 2026-11-20). Logged on front v19: about 11 acts per bonus
	// started between two free spins and were cut by the next spin after 0.3 s. Otherwise it keeps its ambient loop
	// until the next window. A press during a running act still ends it, as before.
	let idleWindowPrev = false;
	let idleWindowOk = false;
	const idle = $derived.by(() => {
		if (!idling) {
			idleWindowPrev = false;
			return undefined;
		}
		const name = props.rawSymbol.name;
		const phase = idlePhase(props.reelIndex ?? 0, props.row ?? 0);
		const frame = symbolIdleFrame(name, idleClock.t, phase);
		const inWindow = frame.actT >= 0;
		if (inWindow && !idleWindowPrev)
			idleWindowOk =
				frame.actT < 100 &&
				untrack(() => stateXstateDerived.isIdle()) &&
				// and it must be over before the idle win-line replay next lights the board (game/winReplayClock.ts)
				performance.now() + (IDLE_SPECS[name]?.actMs ?? 0) + 34 <= winReplay.nextShowAt;
		idleWindowPrev = inWindow;
		return inWindow && !idleWindowOk ? symbolIdleFrame(name, idleClock.t, phase, false) : frame;
	});
	// A framed card (review 2026-11-13) keeps its frame still: the idle move goes
	// to the figure inside it (RadioSymbolArt), not to the card.
	const layered = $derived(props.rawSymbol.name in SYMBOL_LAYERS);
	const cardIdle = $derived(layered ? undefined : idle);

	// The Wild, the Scatter and the Pack play their hand-drawn act (game/symbolFrameAct.ts) once as they land.
	// 'land' is drawn by SymbolSprite as the flat card for its ~165 ms squash, so the act starts on the first
	// settled frame after it, here where it survives that swap. One-shot, own clock; dropped the moment the reel
	// moves again. It never holds up the land completion (that is SymbolSprite's, untouched).
	const LAND_FRAME_ACT = ['W', 'S', 'P'];
	let landActT = $state(-1);
	let landRaf = 0;
	let lastState: SymbolState | undefined;
	const stopLandAct = () => {
		cancelAnimationFrame(landRaf);
		landRaf = 0;
		landActT = -1;
	};
	$effect(() => {
		const state = props.state;
		const name = props.rawSymbol.name;
		const was = lastState;
		lastState = state;
		// the Pack does not play it in the free game: the collection lifts every Pack right after the reels stop
		// (22 of 63 were cut mid-act in one logged bonus); there it keeps its landing squash only
		const plays = LAND_FRAME_ACT.includes(name) && !(name === 'P' && stateGame.gameType === 'freegame');
		// touched down: tell the handlers that would cut the act how long to wait (symbolFrameAct.ts)
		if (state === 'land' && was !== 'land' && plays) untrack(() => noteLandAct(name));
		if (state !== 'static' && state !== 'postWinStatic') return stopLandAct();
		if (state !== 'static' || was !== 'land' || !plays) return;
		const total = frameActMs(name);
		const t0 = performance.now();
		cancelAnimationFrame(landRaf);
		const tick = (now: number) => {
			const t = Math.max(0, now - t0);
			if (t >= total) return stopLandAct();
			landActT = t;
			landRaf = requestAnimationFrame(tick);
		};
		landActT = 0;
		landRaf = requestAnimationFrame(tick);
	});
	$effect(() => () => cancelAnimationFrame(landRaf));
	// what the subject shows: the landing act while it runs, else the idle clock's signature act
	const actT = $derived(landActT >= 0 ? landActT : (idle?.actT ?? -1));
	const shownIdle = $derived.by(() => {
		if (!layered || !idle) return undefined;
		if (landActT < 0) return idle;
		const pop = frameActPop(props.rawSymbol.name, landActT);
		return { ...idle, scaleX: idle.scaleX + pop, scaleY: idle.scaleY + pop };
	});
</script>

{#snippet body(oncomplete: (() => void) | undefined)}
	{#if isMeshLand}
		<SymbolMeshWin
			{symbolInfo}
			symbolName={props.rawSymbol.name}
			spec={MESH_LANDS[props.rawSymbol.name]}
			showWinFrame={false}
			x={0}
			y={0}
			{oncomplete}
		/>
	{:else if isMeshWin}
		<SymbolMeshWin
			{symbolInfo}
			symbolName={props.rawSymbol.name}
			reel={props.reelIndex}
			showWinFrame={props.rawSymbol.name !== 'S'}
			x={0}
			y={0}
			{oncomplete}
		/>
	{:else if isSprite && isWin}
  <SymbolWinAnim {symbolInfo} symbolName={props.rawSymbol.name} x={0} y={0} {oncomplete} />
 {:else if isSprite && idling}
  {#key symbolInfo.assetKey}
  <RadioSymbolArt assetKey={symbolInfo.assetKey} name={props.rawSymbol.name}
   width={SYMBOL_SIZE*symbolInfo.sizeRatios.width} height={SYMBOL_SIZE*symbolInfo.sizeRatios.height}
   ms={idleClock.t} reelMs={idleClock.t} actU={idle?.actU??-1} idle={shownIdle} {actT} />
  {/key}
	{:else if isSprite}
		<SymbolSprite
			{symbolInfo}
			x={0}
			y={0}
			blur={props.state === 'spin' ? (props.blur ?? 1) : 0}
			landing={props.state === 'land'}
			impact={props.impact}
			letter={lowLetter}
			{oncomplete}
		/>

	{/if}
{/snippet}

<Container
	x={(props.x ?? 0) + (cardIdle ? cardIdle.dx * SYMBOL_SIZE : 0)}
	y={(props.y ?? 0) + (cardIdle ? cardIdle.dy * SYMBOL_SIZE : 0)}
	rotation={cardIdle?.rotation ?? 0}
	scale={{ x: cardIdle?.scaleX ?? 1, y: cardIdle?.scaleY ?? 1 }}
	alpha={idle?.alpha ?? 1}
>
	{@render body(props.oncomplete)}
</Container>

{#if props.rawSymbol.prize}
	<!-- Signal Pack value, in BET MULTIPLES as the maths sends it (5 = 5x bet).
	     The user asked for it to read at a glance (袋子的倍數太不明顯), so it is a
	     stamp, not loose type — see SackBadge. -->
	<SackBadge prize={props.rawSymbol.prize} x={props.x ?? 0} y={(props.y ?? 0) - SYMBOL_SIZE * 0.1} />
{/if}
