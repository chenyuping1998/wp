<script lang="ts">
 import type {Snippet} from 'svelte';
 import {onMount} from 'svelte';
 import {Container,Graphics,Sprite} from 'pixi-svelte';
 import type {Graphics as PixiGraphics} from 'pixi.js';
 import {MainContainer} from 'components-layout';
 import {stateBet} from 'state-shared';
 import {getContext} from '../game/context';
 import {clamp01} from '../game/symbolMotion';

 const {children}:{children:Snippet<[{sizes:{width:number;height:number}}]>}=$props();
 const context=getContext();
 const layout=$derived(context.stateLayoutDerived.mainLayout());
 const sizes=$derived({width:Math.min(layout.width*.83,880),height:320});
 let phase=$state(0);
 const arrival=$derived(1-(1-phase)**3);
 const latch=$derived(clamp01((phase-.25)/.57));
 const read=$derived(clamp01((phase-.18)/.57));

 onMount(()=>{
  const start=performance.now();
  const duration=stateBet.isTurbo?245:420;
  const reduced=window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  phase=reduced?1:0;
  if(reduced)return;
  let frame=requestAnimationFrame(function tick(now){
   const t=clamp01((now-start)/duration);
   phase=t;
   if(t<1)frame=requestAnimationFrame(tick);
  });
  return()=>cancelAnimationFrame(frame);
 });

 function paint(g:PixiGraphics,w:number,h:number,lock:number){
  g.clear();
  g.roundRect(-w*.5,-h*.5,w,h,21).fill(0x0b151d).stroke({color:0x050c13,width:7});
  g.roundRect(-w*.5+4,-h*.5+4,w-8,h-8,18).fill(0x30404b).stroke({color:0x9a875b,width:2});
  g.roundRect(-w*.5+13,-h*.5+13,w-26,h-26,13).fill(0x14232d).stroke({color:0x6b8191,width:1.4});
  g.roundRect(-w*.34,-56,w*.68,128,10).fill(0x0c1922).stroke({color:0x344c5d,width:1.4});
  for(const side of [-1,1]){
   const x=side*(w*.445+(1-lock)*w*.045);
   g.roundRect(x-10,-63,20,126,4).fill(0x172831).stroke({color:0x52656d,width:1.5});
   for(let i=0;i<3;i++)g.roundRect(x-4,-36+i*30,8,14,2)
    .fill({color:0x80e6ff,alpha:.25+.70*clamp01(lock*1.8-i*.27)});
   for(const y of [-h*.5+18,h*.5-18])g.circle(side*(w*.5-18),y,4)
    .fill(0x101a21).stroke({color:0xb3a479,width:1.3});
  }
 }
</script>
<MainContainer>
 <Container x={layout.width*.5} y={layout.height*.45+(1-arrival)*19} scale={.92+.08*arrival}>
  {@const w=sizes.width}
  {@const h=sizes.height}
  {@const lock=latch}
  <Graphics draw={g=>paint(g,w,h,lock)}/>
  <Sprite key="mgS" anchor={.5} y={-h*.59-(1-latch)*26} width={76} height={76} alpha={latch}/>
  <Container alpha={.78+.22*read} y={(1-read)*11}>
   {@render children({sizes})}
  </Container>
 </Container>
</MainContainer>
