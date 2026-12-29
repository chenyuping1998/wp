<script lang="ts">
	import { Container, Sprite } from 'pixi-svelte';
	import { symbolIdleFrame, idleCellPhase, FRAME_ACT_SYMBOLS } from '../game/symbolIdleMotion';
	import type { FrameCanvas } from '../game/symbolFrameAct';
	import { symbolIdleClock, useSymbolIdleClock } from '../game/symbolIdleClock.svelte';
	import SymbolIdleAccents from './SymbolIdleAccents.svelte';
	import { untrack } from 'svelte';
	import { getSymbolInfo } from '../game/utils';
	import { SYMBOL_SIZE } from '../game/constants';
	import { stateBet } from 'state-shared';
	import { getContext } from '../game/context';
	import { tumbleTiming } from '../game/animationTimeline';
	import { landingPose } from '../game/symbolMotion';
	import { cardKey, CARD_SIZE } from '../game/symbolCards';
	type Props = { name?:string; cell?:{reel:number;row:number}; idle?:boolean; x?: number; y?: number; symbolInfo: ReturnType<typeof getSymbolInfo>; blur?: number; landing?: boolean; impact?: number; oncomplete?: () => void;
		// Hand-drawn frame act (game/symbolFrameAct.ts): the drawing to show INSTEAD of the resting art, its canvas on the
		// resting sprite, any drawing of the same act (what the hidden drawing sprite holds between acts; all six share
		// one size) and the act's extra whole-sprite scale. null / omitted = the resting art.
		actKey?: string | null; actCanvas?: FrameCanvas; actFirst?: string; actPop?: number };
	const props: Props = $props(), context = getContext();
	const width = $derived(SYMBOL_SIZE * props.symbolInfo.sizeRatios.width);
	const height = $derived(SYMBOL_SIZE * props.symbolInfo.sizeRatios.height);
	const blur = $derived(Math.max(0, Math.min(1, props.blur ?? 0)));
	let progress = $state(1);
	const pose = $derived(landingPose(progress, props.impact ?? 1));
 const clockEnabled=$derived(!!props.idle&&!props.landing&&blur<=.01);
 const idling=$derived(clockEnabled&&!symbolIdleClock.reduced&&!symbolIdleClock.focusPaused&&!symbolIdleClock.bannerPaused);
 // the six with a drawn act keep only the ambient loop here; their act is the drawings, one cell at a time
 const ambientOnly=$derived((FRAME_ACT_SYMBOLS as readonly string[]).includes(props.name??''));
 const idle=$derived(symbolIdleFrame(props.name??'',symbolIdleClock.seconds,idleCellPhase(props.cell?.reel??0,props.cell?.row??0),idling,ambientOnly));
 const pop=$derived(1+(props.actPop??0));
 // the cell's card (game/symbolCards.ts): drops and squashes with the landing, stretches with the spin, never sways
 const card=$derived(cardKey(props.name));
 $effect(()=>{if(clockEnabled)return useSymbolIdleClock();});
	$effect(() => {
		props.symbolInfo.assetKey;
		if (!props.landing) { progress = 1; untrack(() => props.oncomplete?.()); return; }
		const duration = tumbleTiming({ chain: context.stateGame.tumbleChain, turbo: stateBet.isTurbo, turboLevel: stateBet.turboLevel }).settleMs;
		let raf = 0, done = false; const start = performance.now(); progress = 0;
		const finish = () => { if (done) return; done = true; progress = 1; untrack(() => props.oncomplete?.()); };
		const tick = (now: number) => { if (done) return; progress = Math.max(0, Math.min(1, (now - start) / duration)); if (progress < 1) raf = requestAnimationFrame(tick); else finish(); };
		raf = requestAnimationFrame(tick); const fallback = setTimeout(finish, duration + 80);
		return () => { done = true; cancelAnimationFrame(raf); clearTimeout(fallback); };
	});
</script>

<!-- 12-22: ALWAYS mounted, only hidden for a symbol without a card (Scatter). Under {#if card} the card was created
     late when a tumble re-pointed a Scatter's cell at a totem, so pixi added it ABOVE the art: a blank card, no hat. -->
<Sprite x={props.x} y={(props.y??0)+height*pose.y} anchor={0.5} key={card??'mgCardHigh'} width={CARD_SIZE*pose.sx} height={CARD_SIZE*pose.sy*(1+.15*blur)} alpha={1-.07*blur} visible={!!card}/>
{#if blur > 0.01}
	<Sprite x={props.x} y={(props.y ?? 0) - height * 0.21 * blur} anchor={0.5} key={props.symbolInfo.assetKey} width={width * 0.98} height={height * (1 + 0.16 * blur)} alpha={0.16 * blur} />
{/if}
<Container x={(props.x??0)+width*idle.x} y={(props.y??0)+height*(pose.y+idle.y)} rotation={idle.rotation} scale={{x:idle.sx*pop,y:idle.sy*pop}}>
 <!-- Either the resting art or a frame-act drawing, never both: two sprites, exactly one visible. Two rather than one
      sprite with a swapped key because pixi-svelte applies width before texture, so a swap between the 512 resting
      texture and a taller drawing would be drawn at the wrong scale for a frame (Pickle Panic). -->
 <Sprite anchor={0.5} key={props.symbolInfo.assetKey} width={width*pose.sx} height={height*pose.sy*(1+.15*blur)} alpha={1-.07*blur} visible={!props.actKey}/>
 {#if props.actCanvas&&props.actFirst}
  <Sprite key={props.actKey??props.actFirst} anchor={{x:props.actCanvas.ax,y:props.actCanvas.ay}} width={width*pose.sx*props.actCanvas.w} height={height*pose.sy*props.actCanvas.h} visible={!!props.actKey}/>
 {/if}
 <!-- the ink accents belong to the resting pose (H3's motes orbit the painted ball face): not over a drawing -->
 {#if idling&&!props.actKey}<SymbolIdleAccents name={props.name??''} frame={idle} {width} {height}/>{/if}
</Container>
