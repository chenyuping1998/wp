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
 // a frame for each tick, scattered (hash), never the same frame twice in a row
 const boltFrame=(tick:number)=>{const h=(n:number)=>Math.floor(Math.abs(Math.sin(n*12.9898)*43758.5453)%1*24);const f=h(tick);return f===h(tick-1)?(f+7)%24:f;};
 onMount(()=>{const start=performance.now();const timer=setInterval(()=>clock=(performance.now()-start)/1000,16);return()=>clearInterval(timer);});
</script>
<Container x={props.x??0} y={props.y??0}>
 <Sprite key="mummyRays" anchor={.5} width={radius*4.8} height={radius*2.7} rotation={clock*Math.PI/20} alpha={.2} tint={0x2ec4b6} blendMode="add" />
 <Sprite key="fxGlow" anchor={.5} width={radius*1.8} height={radius*1.2} tint={0xf2e8d0} alpha={.14+Math.min(2,props.intensity??1)*.04} blendMode="add" />
 <!-- The bolts re-strike every frame, so the 24 frames are played in a shuffled order that never repeats a cycle
      (in order, the same run of strikes came round every 1.2 s and read as the clip restarting). -->
 {#if frames.length}<BaseSprite texture={frames[boltFrame(Math.floor(clock*20))]} anchor={.5} width={radius*2.6} height={radius*2.6} alpha={Math.min(1,.5+.25*(props.intensity??1))} blendMode="add" />{/if}
</Container>
