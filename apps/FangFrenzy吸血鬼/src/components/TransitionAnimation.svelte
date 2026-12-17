<script lang="ts">
 import {onMount} from 'svelte';
 import {getContext} from '../game/context';
 import FangTransitionActor from './FangTransitionActor.svelte';
 const props:{oncomplete:()=>void;oncover?:()=>void}=$props(),context=getContext();
 const TOTAL_MS=1400,COVER_MS=700;let age=$state(0),reduced=$state(false),covered=false,done=false;
 const progress=$derived(age/TOTAL_MS);
 function cover(){if(!covered){covered=true;props.oncover?.();}}
 function complete(){if(done)return;cover();done=true;props.oncomplete();}
 onMount(()=>{
  reduced=matchMedia('(prefers-reduced-motion: reduce)').matches;context.eventEmitter.broadcast({type:'soundWheel',cue:'bandageSweep'});
  const start=performance.now(),speed=reduced?TOTAL_MS/220:1;
  const id=setInterval(()=>{age=Math.min(TOTAL_MS,(performance.now()-start)*speed);if(age>=COVER_MS)cover();if(age>=TOTAL_MS){clearInterval(id);complete();}},16);
  return()=>clearInterval(id);
 });
</script>
<FangTransitionActor {progress} {reduced}/>
