<script lang="ts" module>
 import type { PulseAxis } from '../game/pulseMotion';
 export type EmitterEventBoardFrame =
  | {type:'boardFrameGlowShow'}
  | {type:'boardFrameGlowHide'}
  | {type:'boardFrameImpact';strength?:number;axis?:PulseAxis;line?:number};
</script>
<script lang="ts">
 import { Graphics } from 'pixi-svelte';
 import type { Graphics as PixiGraphics } from 'pixi.js';
 import { Tween } from 'svelte/motion';
 import { cubicOut } from 'svelte/easing';
 import { stateBet } from 'state-shared';
 import { BOARD_SIZES, SYMBOL_SIZE } from '../game/constants';
 import { getContext } from '../game/context';
 import BoardFrameArt from './BoardFrameArt.svelte';
 import BoardContainer from './BoardContainer.svelte';

 const context=getContext();
 const flash=new Tween(0);
 let axis=$state<PulseAxis|undefined>();
 let line=$state(0);
 let powered=$state(false);

 context.eventEmitter.subscribeOnMount({
  boardFrameGlowShow:()=>powered=true,
  boardFrameGlowHide:()=>powered=false,
  boardFrameImpact:event=>{
   axis=event.axis;
   line=event.line??0;
   const duration=axis?(stateBet.isTurbo?132:318):(stateBet.isTurbo?85:154);
   void flash.set(event.strength??.25,{duration:0}).then(()=>flash.set(0,{duration,easing:cubicOut}));
  },
 });

 function paint(g:PixiGraphics,power:number,kind:PulseAxis|undefined,at:number,held:boolean){
  g.clear();
  const {width:w,height:h}=BOARD_SIZES;
  if(power<=0&&!held)return;
  const color=kind==='warm'?0xffa641:kind==='cold'?0x69eaff:0xb8d4e2;
  if(held)g.roundRect(-8,-8,w+16,h+16,10).stroke({color,alpha:.28,width:2});
  if(power<=0)return;
  if(!kind){
   g.moveTo(10,h+8).lineTo(w-10,h+8).stroke({color,width:1.7,alpha:power*.72});
   return;
  }
  const warm=kind==='warm';
  const center=warm?(at-.5)*SYMBOL_SIZE:(at+.5)*SYMBOL_SIZE;
  const half=32+48*(1-power);
  const limit=warm?h:w;
  const from=Math.max(-6,center-half);
  const to=Math.min(limit+6,center+half);
  for(const edge of [-7,warm?w+7:h+7]){
   for(const [thick,alpha] of [[16,.17],[7,.41],[2,.96]]){
    g.moveTo(warm?edge:from,warm?from:edge).lineTo(warm?edge:to,warm?to:edge)
     .stroke({color:thick===2?0xfaffff:color,width:thick,alpha:alpha*power,cap:'round'});
   }
   for(let i=0;i<3;i++){
    const p=center+(i-1)*(12+20*(1-power));
    g.circle(warm?edge:p,warm?p:edge,3.2).fill({color,alpha:power*.86});
   }
  }
 }
</script>
<BoardContainer>
 <BoardFrameArt/>
 {#if flash.current>0||powered}
  {@const strength=flash.current}
  {@const currentAxis=axis}
  {@const sourceLine=line}
  {@const isPowered=powered}
  <Graphics draw={g=>paint(g,strength,currentAxis,sourceLine,isPowered)}/>
 {/if}
</BoardContainer>
