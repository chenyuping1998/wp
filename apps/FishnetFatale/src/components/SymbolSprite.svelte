<script lang="ts">
	import { Container, Sprite } from 'pixi-svelte';
	import { symbolIdleFrame, idleCellPhase } from '../game/symbolIdleMotion';
	import { symbolIdleClock, useSymbolIdleClock } from '../game/symbolIdleClock.svelte';
	import { untrack } from 'svelte';
	import { getSymbolInfo } from '../game/utils';
	import { SYMBOL_SIZE } from '../game/constants';
	import { stateBet } from 'state-shared';
	import { getContext } from '../game/context';
	import { tumbleTiming } from '../game/animationTimeline';
	import { landingPose } from '../game/symbolMotion';
	import { frameActKey, frameActMs, noteFrameActStart, clearFrameAct } from '../game/symbolFrameAct';
	import { stateXstateDerived } from '../game/stateXstate';
	import { cardKey } from '../game/symbolCards';
	type Props = { rawSymbol?: object; name?:string; cell?:{reel:number;row:number}; idle?:boolean; x?: number; y?: number; symbolInfo: ReturnType<typeof getSymbolInfo>; blur?: number; landing?: boolean; impact?: number; oncomplete?: () => void };
	const props: Props = $props(), context = getContext();
	const width = $derived(SYMBOL_SIZE * props.symbolInfo.sizeRatios.width);
	const height = $derived(SYMBOL_SIZE * props.symbolInfo.sizeRatios.height);
	const blur = $derived(Math.max(0, Math.min(1, props.blur ?? 0)));
	let progress = $state(1);
	const pose = $derived(landingPose(progress, props.impact ?? 1));
 const clockEnabled=$derived(!!props.idle&&!props.landing&&blur<=.01);
 const idling=$derived(clockEnabled&&!symbolIdleClock.reduced&&!symbolIdleClock.focusPaused&&!symbolIdleClock.bannerPaused);
 const idle=$derived(symbolIdleFrame(props.name??'',symbolIdleClock.seconds,idleCellPhase(props.cell?.reel??0,props.cell?.row??0),idling));
 $effect(()=>{if(clockEnabled)return useSymbolIdleClock();});
 // 12-15 (C7): the cell's painted card (game/symbolCards.ts) drops and squashes with the landing and stretches with the
 // spin, never sways or acts: the symbol idles and acts on it
 const card=$derived(cardKey(props.name));
	// ── hand-drawn act on landing (game/symbolFrameAct.ts) ──────────────────────────────────────────────
	// The neon-star Scatter is the symbol a player watches for: its points flare the moment it lands. The clock starts at
	// touchdown and runs on past the landing squash into the settled state (this component stays mounted across
	// land -> static), and is dropped if the reel moves again. Its start is noted per reel symbol so a trigger
	// win that begins while it is still running continues it instead of cutting back (SymbolWinAnim).
	const LAND_FRAME_ACT = ['S'];
	let landActT = $state(-1), landActRaf = 0;
	const stopLandAct = () => { cancelAnimationFrame(landActRaf); landActRaf = 0; landActT = -1; };
	$effect(() => {
		if (!props.landing || !LAND_FRAME_ACT.includes(props.name ?? '')) return;
		const name = props.name ?? '', total = frameActMs(name), started = performance.now();
		untrack(() => { cancelAnimationFrame(landActRaf); if (props.rawSymbol) noteFrameActStart(props.rawSymbol, started); });
		const tick = (now: number) => { const t = Math.max(0, now - started); if (t >= total) return stopLandAct(); landActT = t; landActRaf = requestAnimationFrame(tick); };
		landActRaf = requestAnimationFrame(tick);
		// no cleanup on purpose: `landing` going false is the landing ending, not the act
	});
	$effect(() => { if (blur > 0.01 && untrack(() => landActT) >= 0) { stopLandAct(); if (props.rawSymbol) clearFrameAct(props.rawSymbol); } });
	$effect(() => () => cancelAnimationFrame(landActRaf));
	// The idle clock is free-running: a cell that starts idling (the board just settled, a landing just ended)
	// inside its act window would cut from the resting art straight to drawing 5 or 7. The drawings (and their
	// pop) play only if this sprite saw the window open; otherwise it holds the resting art until the next one.
	let idleWindowPrev = -1, idleWindowOk = false;
	const idleActT = $derived.by(() => {
		const t = idle.actT;
		// ... and only when no round is in progress (Stone 2026-11-20): an act that starts between two free spins or
		// autoplay rounds is cut by the next spin after a few tenths of a second
		if (t >= 0 && idleWindowPrev < 0) idleWindowOk = t < 100 && untrack(() => stateXstateDerived.isIdle());
		idleWindowPrev = t;
		return t >= 0 && idleWindowOk ? t : -1;
	});
	const idlePop = $derived(idle.actT >= 0 && idleActT < 0 ? idle.pop : 0);
	// the landing's act wins over the idle clock's; the drawing replaces the art (whole tile, same geometry)
	const actKey = $derived(frameActKey(props.name ?? '', landActT >= 0 ? landActT : idleActT));
	const artKey = $derived(actKey ?? props.symbolInfo.assetKey);
	$effect(() => {
		props.symbolInfo.assetKey;
		if (!props.landing) { progress = 1; untrack(() => props.oncomplete?.()); return; }
		const duration = tumbleTiming({ chain: context.stateGame.tumbleChain, turbo: stateBet.isTurbo, turboLevel: stateBet.turboLevel }).settleMs;
		let raf = 0, done = false; const start = performance.now(); progress = 0;
		const finish = () => { if (done) return; done = true; progress = 1; untrack(() => props.oncomplete?.()); };
		const tick = (now: number) => { if (done) return; progress = Math.min(1, (now - start) / duration); if (progress < 1) raf = requestAnimationFrame(tick); else finish(); };
		raf = requestAnimationFrame(tick); const fallback = setTimeout(finish, duration + 80);
		return () => { done = true; cancelAnimationFrame(raf); clearTimeout(fallback); };
	});
</script>

<!-- 12-15: the card and the blur ghost sit in containers that are always mounted, so they stay UNDER the art. An
     {#if} that turns on later (a tumble hands this cell a symbol with a card after one without: Scatter, chip)
     appends its sprite last, on top: the card covered the symbol and the cell showed an empty card (FG, book 13267). -->
<Container>
	{#if card}
		<Sprite x={props.x} y={(props.y??0)+height*pose.y} anchor={0.5} key={card} width={width*pose.sx} height={height*pose.sy*(1+.15*blur)} alpha={1-.07*blur}/>
	{/if}
</Container>
<Container>
	{#if blur > 0.01}
		<Sprite x={props.x} y={(props.y ?? 0) - height * 0.21 * blur} anchor={0.5} key={props.symbolInfo.assetKey} width={width * 0.98} height={height * (1 + 0.16 * blur)} alpha={0.16 * blur} />
	{/if}
</Container>
<Container x={(props.x??0)+width*idle.x} y={(props.y??0)+height*(pose.y+idle.y)} rotation={idle.rotation} scale={{x:idle.sx-idlePop,y:idle.sy-idlePop}}>
 <Sprite anchor={0.5} key={artKey} width={width*pose.sx} height={height*pose.sy*(1+.15*blur)} alpha={1-.07*blur}/>
</Container>
