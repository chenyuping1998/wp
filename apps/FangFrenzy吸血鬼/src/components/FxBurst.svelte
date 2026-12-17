<script lang="ts">
 import {onMount} from 'svelte';import {Container,Sprite} from 'pixi-svelte';import FangBatActor from './FangBatActor.svelte';
 const props:{x?:number;y?:number;scale?:number;delay?:number;flavour?:'gold'|'jungle';oncomplete?:()=>void}=$props();
 let t=$state(-1),reduced=$state(false);const scale=$derived(props.scale??1);
 onMount(()=>{reduced=matchMedia('(prefers-reduced-motion: reduce)').matches;const start=performance.now()+(props.delay??0);const timer=setInterval(()=>{t=Math.min(1,(performance.now()-start)/850);if(t>=1){clearInterval(timer);props.oncomplete?.();}},24);return()=>clearInterval(timer);});
</script>
<Container x={props.x??0} y={props.y??0}>
 {#if t>=0&&t<1}
  <Sprite key="fxGlow" anchor={.5} width={190*scale} height={120*scale} tint={0x7fe0d8} alpha={.26*Math.sin(Math.PI*t)} blendMode="add"/>
  {#if !reduced}
   {#each [-1,1] as side (side)}
    <Container x={side*(15+170*t)*scale} y={(-20-95*t+Math.sin(t*Math.PI)*24)*scale} rotation={side*.18} alpha={Math.sin(Math.PI*t)}>
     <FangBatActor width={64*scale} height={64*scale} time={t*2+side*.12}/>
    </Container>
   {/each}
  {/if}
 {/if}
</Container>
