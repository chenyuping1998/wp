<script lang="ts">
 import { Container, Rectangle, Text } from 'pixi-svelte';
 import { onMount } from 'svelte';
 import { getContext } from '../game/context';
 import { symbolInfoOf } from '../game/constants';
 import SceneLife from '../components/SceneLife.svelte';
 import SymbolArt from '../components/SymbolArt.svelte';
 import Cast from '../components/Cast.svelte';
 const context=getContext();
 const params=new URLSearchParams(location.search);
 const scene=params.get('artScene')==='fg'?'fg':'mg';
 const fixed=params.has('artTime')?Number(params.get('artTime')):null;
 const ids=['H1','H2','H3','H4','S','L1','L2','L3','L4','W1','W2','W3','W4'];
 const canvas=$derived(context.stateLayoutDerived.canvasSizes());
 const scale=$derived(Math.min(canvas.width/1920,canvas.height/1080));
 let time=$state(0);
 onMount(()=>{
  context.stateGame.gameType=scene==='fg'?'freegame':'basegame';
  let raf=0;const start=performance.now();const tick=(now:number)=>{time=fixed??((now-start)%4000);raf=requestAnimationFrame(tick);};raf=requestAnimationFrame(tick);return()=>cancelAnimationFrame(raf);
 });
</script>
<Rectangle width={canvas.width} height={canvas.height} backgroundColor={0xcfc3ac}/>
<Container x={(canvas.width-1920*scale)/2} y={(canvas.height-1080*scale)/2} {scale}>
 <SceneLife {scene} orient="land" x={0} y={0} scale={1} active={true}/>
 <Text text={`ART REVIEW / ${scene.toUpperCase()} / 970ms motion + rest`} x={350} y={72} style={{fontSize:30,fill:0x4b2512,fontFamily:'Arial'}}/>
 {#each ids as id,i}
  {@const wild=id.startsWith('W')}
  {@const info=symbolInfoOf(wild?{name:'W',from:'H'+id[1]}:{name:id})}
  <Container x={420+(i%5)*205} y={290+Math.floor(i/5)*250}>
  <SymbolArt symbolInfo={info.win} symbolName={wild?'W':id} mode="win" t={Math.min(time,970)} scale={1.6}/>
   <Text text={id} anchor={0.5} y={115} style={{fontSize:24,fill:0x4b2512,fontFamily:'Arial'}}/>
  </Container>
 {/each}
</Container>
<Cast/>
