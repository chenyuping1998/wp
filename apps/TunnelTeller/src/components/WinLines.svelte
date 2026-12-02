<script lang="ts">
 import { Container,Graphics,Sprite,Text } from 'pixi-svelte';
 import type {Graphics as PixiGraphics} from 'pixi.js';
 import {bookEventAmountToCurrencyString} from 'utils-shared/amount';
 import {fx} from '../game/stateFx.svelte';
 import {clock,progress} from '../game/clock.svelte';
 import {SYMBOL_SIZE,BOARD_SIZES,GREY} from '../game/constants';
 import {NUMBER_FONT} from '../game/fonts';
 import config from '../game/config';
 const now=$derived(clock.now);
 const paths=$derived((fx.lines?.wins??[]).map(w=>{
  const rows=(config.paylines as Record<string,number[]>)[String(w.lineIndex)]??[1,1,1,1,1];
  return rows.map((row,reel)=>({x:(reel+0.5)*SYMBOL_SIZE,y:(row+0.5)*SYMBOL_SIZE}));
 }));
 const draw=(g:PixiGraphics)=>{
  g.clear();const reveal=fx.lines?progress(now,fx.lines.start,fx.lines.start+180):0;
  for(const pts of paths){
   for(const [width,color,alpha] of [[9,GREY.ink,0.75],[4,GREY.glow,0.95]] as const){
    g.moveTo(0,pts[0].y);
    for(let i=0;i<pts.length;i++){
     const portion=Math.max(0,Math.min(1,reveal*5-i));if(portion===0)break;
     const from=i===0?{x:0,y:pts[0].y}:pts[i-1];g.lineTo(from.x+(pts[i].x-from.x)*portion,from.y+(pts[i].y-from.y)*portion);
    }
    g.stroke({width,color,alpha});
   }
  }
 };
 const prize=$derived(fx.orePrize??fx.winAmount);
 const age=$derived(prize?(now-prize.start)/1000:0);
 const pop=$derived(age<0.18?0.72+0.28*Math.sin(Math.min(1,age/0.18)*Math.PI/2):1+0.045*Math.sin((age-0.18)*17)*Math.max(0,1-age));
 let textWidth=$state(1);
</script>
{#if fx.lines}<Graphics draw={draw} />{/if}
{#if prize}
 <Container x={BOARD_SIZES.width/2} y={BOARD_SIZES.height/2} scale={pop} zIndex={36}>
  {#if fx.orePrize}
   <Sprite key="ttFxSparkle" anchor={0.5} width={450} height={180} alpha={0.75} rotation={Math.sin(age*5)*0.05} />
  {/if}
  <Sprite key="ttPanelButton" anchor={0.5} width={360} height={112} />
  <Container scale={Math.min(1,300/textWidth)}>
   <Text anchor={0.5} text={bookEventAmountToCurrencyString(prize.amount)} onresize={({width})=>textWidth=Math.max(1,width)} style={{fontFamily:NUMBER_FONT,fontSize:64,fill:GREY.paper,stroke:{color:GREY.ink,width:3,join:'round'}}} />
  </Container>
 </Container>
{/if}
