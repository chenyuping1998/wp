<script lang="ts">
 import { Container, Graphics, Sprite } from 'pixi-svelte';
 import type { Graphics as PixiGraphics } from 'pixi.js';

 const {size,opening,energy}:{size:number;opening:number;energy:number}=$props();
 const ports=[-Math.PI/2,Math.PI/6,5*Math.PI/6];
 const hubY=$derived(size*.095);
 const span=$derived(size*.069*opening);

 function maskPort(g:PixiGraphics,a:number,width:number,y:number){
  g.moveTo(0,y);
  for(const edge of [-Math.PI/3,0,Math.PI/3]){
   g.lineTo(Math.cos(a+edge)*width*.80,y+Math.sin(a+edge)*width*.80);
  }
  g.closePath().fill(0xffffff);
 }

 function drawLinks(g:PixiGraphics,width:number,y:number,open:number,power:number){
  for(const angle of ports){
   const x=Math.cos(angle),dy=Math.sin(angle);
   g.moveTo(x*width*.13,y+dy*width*.13).lineTo(x*width*(.32+open*.05),y+dy*width*(.32+open*.05))
    .stroke({color:0xd67431,width:width*.080,alpha:.8});
   g.moveTo(x*width*.16,y+dy*width*.16).lineTo(x*width*(.32+open*.05),y+dy*width*(.32+open*.05))
    .stroke({color:0xffd08b,width:width*.025,alpha:power*.79});
  }
 }
</script>

<Graphics draw={g=>drawLinks(g,size,hubY,opening,energy)}/>
{#each ports as angle}
 <Container x={Math.cos(angle)*span} y={Math.sin(angle)*span}>
  <Graphics isMask draw={g=>maskPort(g,angle,size,hubY)}/>
  <Sprite key="mgH1" anchor={.5} width={size} height={size}/>
 </Container>
{/each}
<Container>
 <Graphics isMask draw={g=>g.circle(0,hubY,size*.147).fill(0xffffff)}/>
 <Sprite key="mgH1" anchor={.5} width={size} height={size}/>
</Container>
