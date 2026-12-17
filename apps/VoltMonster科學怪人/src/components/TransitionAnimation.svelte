<script lang="ts">
 import {onMount} from 'svelte';
 import {Container,Graphics} from 'pixi-svelte';
 import type {Graphics as PixiGraphics} from 'pixi.js';
 import {getContext} from '../game/context';
 import {drawLightningTransition,LAB_TRANSITION} from '../game/voltPresentation';
 const props:{oncomplete:()=>void;oncover?:()=>void}=$props();
 const context=getContext();
 let age=$state(0),covered=false,done=false;
 const size=$derived(context.stateLayoutDerived.canvasSizes());
 function cover(){if(!covered){age=LAB_TRANSITION.cover;covered=true;props.oncover?.();}}
 function complete(){if(done)return;cover();done=true;props.oncomplete();}
 onMount(()=>{
  context.eventEmitter.broadcast({type:'soundLabPower',cue:'charge'});
  const start=performance.now();let raf=0;
  function frame(now:number){const elapsed=now-start;age=Math.min(LAB_TRANSITION.duration,elapsed);if(elapsed>=LAB_TRANSITION.cover)cover();if(elapsed>=LAB_TRANSITION.duration)complete();else raf=requestAnimationFrame(frame);}
  raf=requestAnimationFrame(frame);
  const timers=[setTimeout(()=>context.eventEmitter.broadcast({type:'soundLabPower',cue:'discharge'}),LAB_TRANSITION.discharge),setTimeout(cover,LAB_TRANSITION.cover),setTimeout(complete,LAB_TRANSITION.duration)];
  return()=>{cancelAnimationFrame(raf);for(const timer of timers)clearTimeout(timer);};
 });
</script>
<Container label="Volt laboratory power transition" zIndex={1000}>
 <Graphics draw={(g:PixiGraphics)=>drawLightningTransition(g,size.width,size.height,age)}/>
</Container>
