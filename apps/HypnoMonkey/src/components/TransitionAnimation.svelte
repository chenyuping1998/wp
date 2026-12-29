<script lang="ts">
 import {onMount} from 'svelte';
 import {Container,Graphics,Sprite} from 'pixi-svelte';
 import type {Graphics as PixiGraphics} from 'pixi.js';
 import {MainContainer} from 'components-layout';
 import {getContext} from '../game/context';
 type Props={oncomplete:()=>void;oncover?:()=>void;onreveal?:()=>void;kind?:'curtain'|'portal';tone?:'violet'|'gold'};
 const props:Props=$props(),context=getContext();
 let elapsed=$state(0);
 const portal=$derived(props.kind==='portal');
 // ATG 戰神賽特 FG entry (research ATG-Seth-Capture §6-1), 1.5 s: the curtain
 // sweeps shut by 0.45 s, a white flash peaks at 0.9 s (the scene swaps under
 // it), then the curtain opens on the free game by 1.5 s.
 //
 // Portal on Dragon Tide's clock (天使奧丁 FG_Board_Start Out, research/xinstar-angelodin §5.1):
 // the plaque's Out runs 2.33 s and the scene swaps 1.5 s in. The hypno spiral opens in the
 // middle of the feature plaque, light welling from its eye, grows to fill the screen by 1.4 s,
 // the white flash peaks at 1.5 s and the scene swaps under it, then the flash fades on the
 // new scene. (Was 1.6 s with the swap at 0.9 s until 11-18.)
 const DONE=$derived(portal?2330:1500);
 const COVER_MS=$derived(portal?1500:450);
 const REVEAL_MS=$derived(portal?1650:900);
 const GROW_MS=1400;
 // the painted curtain hides the scene swap in both kinds (12-21: the flat cream flash at the peak is gone). Curtain kind:
 // shut by 0.45 s, open from 1.0 s. Portal kind: the spiral grows first, the curtain sweeps shut over it 1.1-1.5 s
 // (the swap is at 1.5-1.65 s), then opens on the new scene by 2.33 s.
 const cover=$derived(portal
  ?(elapsed<1100?0:elapsed<1500?1-(1-(elapsed-1100)/400)**3:elapsed<1700?1:(1-Math.min(1,(elapsed-1700)/630))**3)
  :(elapsed<450?1-(1-elapsed/450)**3:elapsed<1000?1:(1-Math.min(1,(elapsed-1000)/500))**3));
 const sizes=$derived(context.stateLayoutDerived.canvasSizes());
 const board=$derived(context.stateGameDerived.boardLayout());
 const main=$derived(context.stateLayoutDerived.mainLayout());
 // portal radius in main-container units: from nothing to past every canvas corner
 const reach=$derived(Math.hypot(sizes.width,sizes.height)/Math.max(.01,main.scale));
 const grow=$derived(Math.min(1,elapsed/GROW_MS));
 const radius=$derived(reach*(grow<.35?.12*(grow/.35)**.7:.12+.88*((grow-.35)/.65)**2.2));
 const palette=$derived(props.tone==='gold'?{arm:0xf2b632,gap:0xfff3d6,ink:0x5a3208,core:0xfff8e8}:{arm:0x9b3df5,gap:0xf5e3c3,ink:0x2a1f24,core:0xfff8e8});
 const ARMS=6,STEPS=28,TWIST=Math.PI*2.4;
 const drawPortal=(g:PixiGraphics)=>{
  g.clear();
  if(!portal||elapsed>=COVER_MS+100||radius<=0)return;
  // the spiral turns faster as it opens
  const spin=elapsed*.006+(elapsed/1000)**2*1.6;
  g.circle(0,0,radius).fill(palette.gap);
  for(let k=0;k<ARMS;k++){
   const base=spin+k*Math.PI*2/ARMS,points:number[]=[];
   for(let i=0;i<=STEPS;i++){const r=radius*i/STEPS,a=base+TWIST*i/STEPS;points.push(Math.cos(a)*r,Math.sin(a)*r);}
   for(let i=STEPS;i>=0;i--){const r=radius*i/STEPS,a=base+Math.PI/ARMS+TWIST*i/STEPS;points.push(Math.cos(a)*r,Math.sin(a)*r);}
   g.poly(points).fill(palette.arm).stroke({color:palette.ink,width:3,alpha:.55});
  }
  g.circle(0,0,radius).stroke({color:palette.ink,width:6});
  // Pearl Storm's gate has depth and a turning rim. Keep the hypnotic spiral
  // as the subject, with concentric light travelling around its dark lip.
  g.circle(0,0,radius*.94).stroke({color:palette.core,width:Math.max(2,radius*.018),alpha:.65});
  g.circle(0,0,radius*.72).stroke({color:palette.core,width:Math.max(1,radius*.008),alpha:.28});
  // the eye of the spiral flares as it opens
  g.circle(0,0,Math.min(radius*.22,60+radius*.05)).fill({color:palette.core,alpha:.9});
 };
 onMount(()=>{
  let raf=0,last=performance.now(),done=false,covered=false,revealed=false;
  const markCover=()=>{if(!covered){covered=true;props.oncover?.();}};
  const markReveal=()=>{if(!revealed){revealed=true;props.onreveal?.();}};
  const finish=()=>{if(done)return;done=true;markCover();markReveal();props.oncomplete();};
  context.eventEmitter.broadcast({type:'soundTransitionBlast'});
  const tick=(now:number)=>{
   elapsed=Math.min(DONE,elapsed+Math.min(100,Math.max(0,now-last)));last=now;
   if(elapsed>=COVER_MS)markCover();if(elapsed>=REVEAL_MS)markReveal();
   if(elapsed>=DONE)finish();else raf=requestAnimationFrame(tick);
  };
  raf=requestAnimationFrame(tick);
  const visibility=()=>{last=performance.now();if(document.hidden)finish();};
  document.addEventListener('visibilitychange',visibility);
  return()=>{cancelAnimationFrame(raf);document.removeEventListener('visibilitychange',visibility);};
 });
</script>
<Container>
 {#if portal}
  <MainContainer>
   <Graphics x={board.x} y={board.y} draw={drawPortal}/>
    <!-- light welling up from the spiral's eye (Dragon Tide review 11-12: the gate was flat stripes) -->
    <Sprite key="fxGlow" anchor={0.5} x={board.x} y={board.y} width={radius*2.1} height={radius*2.1} tint={props.tone==='gold'?0xffd36b:0xc9a2ff} blendMode="add" alpha={.55} visible={elapsed<COVER_MS+100&&radius>0}/>
    <Sprite key="fxGlow" anchor={0.5} x={board.x} y={board.y} width={radius*.8} height={radius*.8} tint={0xfff8e8} blendMode="add" alpha={.85} visible={elapsed<COVER_MS+100&&radius>0}/>
  </MainContainer>
 {/if}
 {#if cover>0}
  <Sprite key="mgTransitionCurtain" x={-(sizes.width/2+8)*(1-cover)} y={-2} width={sizes.width/2+8} height={sizes.height+4}/>
  <Sprite key="mgTransitionCurtain" x={sizes.width-(sizes.width/2+8)*cover} y={-2} width={sizes.width/2+8} height={sizes.height+4}/>
 {/if}
</Container>
