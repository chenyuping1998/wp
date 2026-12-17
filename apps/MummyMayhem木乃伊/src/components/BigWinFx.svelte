<script lang="ts">
 import { BaseSprite, Container, Sprite, getContextApp } from 'pixi-svelte';
 import { Rectangle, Texture } from 'pixi.js';
 import { onMount } from 'svelte';
 const props:{x?:number;y?:number;radius?:number;intensity?:number}=$props();
 const radius=$derived(props.radius??520);let clock=$state(0);
 // the themed layer behind the plaque, rendered in Blender (render_feature_fx.py bigwin): electric bolts bursting /
 // a sand vortex / a crimson swirl, 24 looping frames
 const pixiApp=getContextApp();
 const frames=$derived.by(()=>{const sheet=pixiApp.stateApp.loadedAssets?.fxBigWin as Texture|undefined;if(!sheet)return [] as Texture[];
  return Array.from({length:24},(_,i)=>new Texture({source:sheet.source,frame:new Rectangle((i%6)*320,Math.floor(i/6)*320,320,320)}));});
 onMount(()=>{const start=performance.now();const timer=setInterval(()=>clock=(performance.now()-start)/1000,16);return()=>clearInterval(timer);});
</script>
<Container x={props.x??0} y={props.y??0}>
 <Sprite key="mummyRays" anchor={.5} width={radius*4.8} height={radius*2.7} rotation={clock*Math.PI/20} alpha={.2} tint={0x2ec4b6} blendMode="add" />
 <Sprite key="fxGlow" anchor={.5} width={radius*1.8} height={radius*1.2} tint={0xf2e8d0} alpha={.14+Math.min(2,props.intensity??1)*.04} blendMode="add" />
 <!-- The 24 frames turn the swirl by 120 deg; each time they come round, the whole layer is turned on by that much, so
      loop n+1 starts exactly where loop n ended and the swirl keeps turning (it used to snap back every 1.2 s). -->
 {#if frames.length}
  {@const tick=clock*20}{@const fi=Math.floor(tick)}{@const frac=tick-fi}{@const a=Math.min(1,.5+.25*(props.intensity??1))}
  <!-- this frame, and the next laid over it by the fraction of the way there (in-between: smooth on a 60 Hz screen) -->
  <BaseSprite texture={frames[fi%24]} anchor={.5} width={radius*2.6} height={radius*2.6} rotation={-Math.floor(fi/24)*(Math.PI*2/3)} alpha={a*(1-frac*.5)} blendMode="add" />
  <BaseSprite texture={frames[(fi+1)%24]} anchor={.5} width={radius*2.6} height={radius*2.6} rotation={-Math.floor((fi+1)/24)*(Math.PI*2/3)} alpha={a*frac*.5} blendMode="add" />
 {/if}
</Container>
