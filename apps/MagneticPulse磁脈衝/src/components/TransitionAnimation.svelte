<script lang="ts">
 import { onMount } from 'svelte';
 import { Container, Graphics, Sprite } from 'pixi-svelte';
 import type { Graphics as PixiGraphics } from 'pixi.js';
 import { stateBet } from 'state-shared';
 import { getContext } from '../game/context';
 import type { GameType } from '../game/types';
 import { diamondIrisEdge, transitionPose, transitionTiming } from '../game/transitionMotion';
 import { drawSpark } from '../game/sparkFx';
 import { LOCK_SPARKS } from '../game/sparkMotion';

 const {target,oncomplete,oncover}:{target:GameType;oncomplete:()=>void;oncover:()=>void}=$props();
 const context=getContext();
 const canvas=$derived(context.stateLayoutDerived.canvasSizes());
 const cold=$derived(target==='freegame');
 const tint=$derived(cold?0x78e6f8:0xffcd79);
 const unit=$derived(Math.min(canvas.width,canvas.height));
 let elapsed=$state(0);
 let reduced=$state(false);
 const turbo=stateBet.isTurbo;
 const timing=$derived(transitionTiming(cold,turbo,reduced));
 const pose=$derived(transitionPose(elapsed,timing));
 const sparkProgress=$derived((elapsed-timing.close)/(timing.hold+timing.open*.46));

 onMount(()=>{
  reduced=window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  const {close,hold,open}=timing;
  const duration=close+hold+open;
  const controller=new AbortController();
  let covered=false,frame=0;
  let start=performance.now();
  if(!reduced)context.eventEmitter.broadcast({
   type:'soundCue',cue:'irisLock',rate:cold?1:.93,level:.66,turbo,
   timing:{at:start+close+6,signal:controller.signal},
  });
  const advance=(now:number)=>{
   elapsed=Math.min(duration,now-start);
   if(!covered&&elapsed>=close){
    covered=true;
    // Keep the full hold even if a slow frame crossed the closing boundary.
    start=now-close;
    elapsed=close;
    oncover();
   }
   if(elapsed<duration)frame=requestAnimationFrame(advance);
   else oncomplete();
  };
  frame=requestAnimationFrame(advance);
  return()=>{cancelAnimationFrame(frame);controller.abort();};
 });

 function paint(g:PixiGraphics,w:number,h:number,part:number,light:number,color:number,quiet:boolean){
  g.clear();
  if(part>=1)return;
  if(quiet){
   g.rect(0,0,w,h).fill({color:0x07141d,alpha:1-part});
   return;
  }
  const cx=w/2,cy=h/2;
  const {innerX,innerY,outerX,outerY}=diamondIrisEdge(cx,cy,part);
  const unit=Math.min(w,h);
  const rim=Math.max(1.4,unit*.0035);
  const brightness=light*Math.min(1,part*23,(1-part)*12);
  if(part===0)g.rect(0,0,w,h).fill(0x121e28);
  for(const horizontal of [-1,1]){
   const farX=cx+horizontal*cx;
   for(const vertical of [-1,1]){
    const farY=cy+vertical*cy;
    const ax=cx+horizontal*innerX,ay=cy+vertical*outerY;
    const bx=cx+horizontal*outerX,by=cy+vertical*innerY;
    if(part>0){
     const inner=[
      ...(outerY<cy?[cx,farY]:[]),
      ax,ay,bx,by,
      ...(outerX<cx?[farX,cy]:[]),
     ];
     g.poly([farX,farY,...inner]).fill(0x121e28);
     g.moveTo(ax,ay).lineTo(bx,by).stroke({color:0x090f17,width:rim*4});
     g.moveTo(ax,ay).lineTo(bx,by).stroke({color,alpha:brightness*.19,width:rim*3});
     g.moveTo(ax,ay).lineTo(bx,by).stroke({color,alpha:brightness,width:rim});
    }
    const inset=Math.min(1,part+unit*.057/(cx+cy));
    if(inset===1)continue;
    const rail=diamondIrisEdge(cx,cy,inset);
    const x1=cx+horizontal*rail.innerX,y1=cy+vertical*rail.outerY;
    const x2=cx+horizontal*rail.outerX,y2=cy+vertical*rail.innerY;
    g.moveTo(x1,y1).lineTo(x2,y2).stroke({color:0x43606a,alpha:.66,width:rim*.67});
   }
  }
 }

 function drawLockSparks(g:PixiGraphics,w:number,h:number,progress:number,color:number){
  const scale=Math.max(.96,Math.min(w,h)/570);
  for(const side of [-1,1]){
   const source=w*.5+side*Math.min(w,h)*.12;
   const contact=1-Math.min(1,progress/.40);
   g.ellipse(source,h*.5,8*scale,2.6*scale).fill({color,alpha:contact*.68});
   for(const spark of LOCK_SPARKS)drawSpark(g,source,h*.5,
    {...spark,vx:spark.vx*side},progress,color,scale,1.12);
  }
 }
</script>

{#snippet doors()}
 {@const frame=pose}
 {@const width=canvas.width}
 {@const height=canvas.height}
 {@const color=tint}
 {@const quiet=reduced}
 <Graphics draw={g=>paint(g,width,height,frame.aperture,frame.edgeLight,color,quiet)}/>
{/snippet}
{@render doors()}
{#if !reduced&&sparkProgress>0&&sparkProgress<1}
 {@const w=canvas.width}
 {@const h=canvas.height}
 {@const t=sparkProgress}
 {@const color=tint}
 <Graphics blendMode="add" draw={g=>drawLockSparks(g,w,h,t,color)}/>
{/if}
{#if !reduced&&pose.lock>0}
 <Container x={canvas.width*.5} y={canvas.height*.5} alpha={pose.lock} scale={.80+.20*pose.seat-.15*pose.unlock}>
  {@const radius=unit*.116}
  {@const color=tint}
  <Graphics draw={g=>{
   g.circle(0,0,radius).fill(0x0d1820).stroke({color:0x77664a,width:5});
   g.circle(0,0,radius*.92).stroke({color,width:2,alpha:.83});
  }}/>
  <Sprite key="coilWarm" anchor={.5} width={radius*1.68} height={radius*1.68} rotation={.74*(1-pose.seat)+.32*pose.unlock}/>
  <Sprite key="coilCold" anchor={.5} width={radius*1.68} height={radius*1.68} rotation={-.74*(1-pose.seat)-.32*pose.unlock}/>
  <Sprite key="coilLock" anchor={.5} width={radius*.81} height={radius*.81}/>
 </Container>
{/if}
