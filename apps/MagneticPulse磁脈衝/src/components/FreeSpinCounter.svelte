<script lang="ts" module>
 export type EmitterEventFreeSpinCounter =
  | {type:'freeSpinCounterShow'}
  | {type:'freeSpinCounterHide'}
  | {type:'freeSpinCounterUpdate';current?:number;total?:number}
  | {type:'freeSpinCounterAward';extra:number};
</script>
<script lang="ts">
 import { Container, Graphics, Text } from 'pixi-svelte';
 import type { Graphics as PixiGraphics } from 'pixi.js';
 import { Tween } from 'svelte/motion';
 import { cubicInOut } from 'svelte/easing';
 import { waitForTimeout } from 'utils-shared/wait';
 import { stateBet } from 'state-shared';
 import { getContext } from '../game/context';
 import { BOARD_SIZES } from '../game/constants';
 import { BAR_FONT } from '../game/fonts';
 import { gameText } from '../game/i18nText';
 import BoardContainer from './BoardContainer.svelte';

 const context=getContext();
 const track=new Tween(1);
 let show=$state(false),current=$state(1),total=$state(0),extra=$state(0);
 const px=BOARD_SIZES.width*.5;
 const py=BOARD_SIZES.height+38;
 const labelStyle=(fill:number,size:number)=>({fontFamily:BAR_FONT,fontSize:size,fontWeight:'900' as const,
  fill,stroke:{color:0x121c2b,width:3}});

 function drawReadout(g:PixiGraphics,flash:number){
  g.clear();
  g.roundRect(-111,-19,222,38,8).fill({color:0x0e1930,alpha:.96}).stroke({color:0x7389bf,width:2});
  g.roundRect(-107,-15,214,30,5).stroke({color:0x82dbef,width:1,alpha:.32});
  if(flash>0){
   g.roundRect(-113,-21,226,42,11).stroke({color:0x98fcff,width:4,alpha:flash});
   g.roundRect(-108,-16,216,32,7).fill({color:0x64b2d6,alpha:flash*.32});
  }
 }

 context.eventEmitter.subscribeOnMount({
  freeSpinCounterShow:()=>show=true,
  freeSpinCounterHide:()=>{show=false;extra=0;},
  freeSpinCounterUpdate:({current:index,total:count})=>{
   if(index!==undefined)current=index;
   if(count!==undefined)total=count;
  },
  freeSpinCounterAward:async ({extra:count})=>{
   const fast=stateBet.isTurbo;
   await track.set(0,{duration:0});
   extra=count;
   await waitForTimeout(fast?95:245);
   await track.set(1,{duration:fast?165:340,easing:cubicInOut});
   context.eventEmitter.broadcast({type:'soundCue',cue:'add',pan:.15});
   extra=0;
  },
 });
</script>

{#if show}
 <BoardContainer>
  {@const p=track.current}
  {@const glow=extra?Math.sin(Math.PI*p)*.68:0}
  <Container x={px} y={py}>
   <Graphics draw={g=>drawReadout(g,glow)}/>
   <Text anchor={.5} text={gameText('freeSpins')+' '+current+'/'+total} style={labelStyle(0xbaf4ff,22)}/>
  </Container>
  {#if extra}
   <Text anchor={.5} x={px} y={py-124+118*p} scale={1.06+.19*Math.sin(Math.PI*p)-.36*p}
    text={'+'+extra} style={labelStyle(0xffc56e,47)}/>
  {/if}
 </BoardContainer>
{/if}
