<script lang="ts">
 import {Container,Graphics} from 'pixi-svelte';import type {Graphics as PixiGraphics} from 'pixi.js';import {getContext} from '../game/context';import {fangTransitionPose} from '../game/fangPresentation';import {easePose} from '../game/fangActing';import FangBatActor from './FangBatActor.svelte';import FangCapeCloth from './FangCapeCloth.svelte';
 const props:{progress:number;reduced?:boolean}=$props(),context=getContext(),flock=[0,1,2,3,4];
 const size=$derived(context.stateLayoutDerived.canvasSizes()),progress=$derived(Math.max(0,Math.min(1,props.progress))),pose=$derived(fangTransitionPose(progress,size.width)),age=$derived(progress*1400),reduced=$derived(props.reduced??false);
 function outline(g:PixiGraphics,color:number){
  const w=size.width,h=size.height,edge=pose.edge,rear=pose.rear;g.clear();
  g.moveTo(rear-w*.2,-1).lineTo(edge,-1).bezierCurveTo(edge-w*.16,h*.3,edge+w*.1,h*.7,edge-w*.1,h+1).lineTo(rear,h+1).bezierCurveTo(rear-w*.16,h*.7,rear+w*.08,h*.3,rear-w*.2,-1).closePath().fill({color});
 }
</script>
<Container zIndex={1000}>
 {#if reduced}
  <Graphics draw={g=>{g.clear();g.rect(0,0,size.width,size.height).fill({color:0x231a3a,alpha:pose.fade});}}/>
 {:else}
  <!-- Bats fly behind the cloth; it occludes them instead of switching alpha. -->
  {#each flock as i (i)}
   {@const entering=progress<.56}
   {@const x=entering?size.width*(-.24+1.62*easePose(Math.min(1,Math.max(0,(progress-i*.012)/.43)))):pose.rear-size.width*(.12+i*.047)}
   <Container {x} y={size.height*(.15+i*.145)+Math.sin(age/1000*4+i*.8)*size.height*.025} rotation={Math.sin(age/1000*3+i)*.12}>
    <FangBatActor width={size.height*(.105+i*.009)} height={size.height*(.105+i*.009)} time={age/1000+i*.12}/>
   </Container>
  {/each}
  <Graphics draw={g=>outline(g,0x291124)}/>
  <Container>
   <Graphics isMask draw={g=>outline(g,0xffffff)}/>
   <FangCapeCloth width={size.width} height={size.height} edge={pose.edge} time={age/1000} {progress}/>
  </Container>
  <Graphics draw={g=>{
   g.clear();const w=size.width,h=size.height,edge=pose.edge;
   g.moveTo(edge,-1).bezierCurveTo(edge-w*.16,h*.3,edge+w*.1,h*.7,edge-w*.1,h+1).stroke({color:0x190d23,width:w*.012});
   g.moveTo(edge-w*.004,-1).bezierCurveTo(edge-w*.164,h*.3,edge+w*.096,h*.7,edge-w*.104,h+1).stroke({color:0xb3203a,width:w*.005});
   for(const shift of [.055,.14,.25])g.moveTo(edge-w*shift,-1).bezierCurveTo(edge-w*(shift+.12),h*.32,edge+w*(.065-shift),h*.7,edge-w*(shift+.09),h+1).stroke({color:0xdf7190,width:Math.max(2,w*.004),alpha:.065});
  }}/>
 {/if}
</Container>
