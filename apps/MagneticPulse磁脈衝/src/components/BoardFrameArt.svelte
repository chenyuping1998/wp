<script lang="ts">
 import { Graphics } from 'pixi-svelte';
 import { FillGradient, type Graphics as PixiGraphics } from 'pixi.js';
 import { onDestroy } from 'svelte';
 import { BOARD_SIZES, BOARD_DIMENSIONS, SYMBOL_SIZE } from '../game/constants';
 import { getContext } from '../game/context';
 const context=getContext();
 const free=$derived(context.stateGame.gameType==='freegame');
 const warmRail=new FillGradient({start:{x:0,y:0},end:{x:0,y:1},colorStops:[
  {offset:0,color:0x526169},{offset:.16,color:0x2b4048},{offset:.70,color:0x1b2c35},{offset:1,color:0x0a141d},
 ]});
 const coldRail=new FillGradient({start:{x:0,y:0},end:{x:0,y:1},colorStops:[
  {offset:0,color:0x5c678b},{offset:.19,color:0x333d58},{offset:.70,color:0x24304a},{offset:1,color:0x121a2c},
 ]});
 const slot=new FillGradient({start:{x:0,y:0},end:{x:0,y:1},colorStops:[
  {offset:0,color:0x253c48},{offset:.48,color:0x1a303d},{offset:1,color:0x132531},
 ]});
 onDestroy(()=>{warmRail.destroy();coldRail.destroy();slot.destroy();});
 const outline=(w:number,h:number,e:number,c:number)=>[
  -e+c,-e,w+e-c,-e,w+e,-e+c,w+e,h+e-c,w+e-c,h+e,-e+c,h+e,-e,h+e-c,-e,-e+c,
 ];
 const draw=(g:PixiGraphics,feature:boolean)=>{
  const {width:w,height:h}=BOARD_SIZES;
  const edge=feature?0x8c9fd5:0x9c855b;
  g.clear();
  g.poly(outline(w,h+7,22,21)).fill({color:0x02060d,alpha:.74});
  g.poly(outline(w,h,18,14)).fill(feature?coldRail:warmRail).stroke({width:2.4,color:edge});
  g.poly(outline(w,h,11,9)).stroke({width:2,color:0x08141d});
  g.poly(outline(w,h,6,5)).fill(0x0c1a22).stroke({width:1.2,color:0x769098,alpha:.76});
  for(let i=0;i<BOARD_DIMENSIONS.x;i++){
   for(let j=0;j<BOARD_DIMENSIONS.y;j++){
    const x=i*SYMBOL_SIZE+2,y=j*SYMBOL_SIZE+2,d=SYMBOL_SIZE-4;
    g.poly([x+8,y,x+d-8,y,x+d,y+8,x+d,y+d-8,x+d-8,y+d,x+8,y+d,x,y+d-8,x,y+8])
     .fill(slot).stroke({width:1,color:0x46616b,alpha:.66});
    g.moveTo(x+10,y+3).lineTo(x+d-10,y+3).stroke({width:1.2,color:0x9aafb1,alpha:.32});
    g.moveTo(x+10,y+d-2).lineTo(x+d-10,y+d-2).stroke({width:1.6,color:0x070e15,alpha:.80});
   }
  }
  for(const side of [-1,1]){
   const x=side<0?-13:w+13;
   const tint=side<0?0xffbd6d:0x71e5f7;
   g.moveTo(x,25).lineTo(x,87).moveTo(x,h-87).lineTo(x,h-25)
    .stroke({width:2.35,color:tint,alpha:.65,cap:'round'});
   for(const y of [0,h]){
    g.circle(x,y,5.15).fill(0x0a141b).stroke({width:1.2,color:edge});
    g.moveTo(x-2,y+2).lineTo(x+2,y-2).stroke({width:1.35,color:0x96a5a3});
   }
  }
  g.moveTo(28,-12).lineTo(w-28,-12).stroke({width:1.35,color:0xd2d8cf,alpha:.39,cap:'round'});
  g.moveTo(30,h+12).lineTo(w-30,h+12).stroke({width:1.3,color:0x050b12,alpha:.77,cap:'round'});
 };
</script>
<Graphics draw={g=>draw(g,free)}/>
