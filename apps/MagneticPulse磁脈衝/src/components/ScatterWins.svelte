<script lang="ts" module>
 import type { ScatterWinDatum } from '../game/bookEventHandlerMap';
 export type EmitterEventScatterWins =
  | {type:'scatterWinsShow';wins:ScatterWinDatum[];turbo:boolean;chain:number}
  | {type:'scatterWinsHide'};
</script>

<script lang="ts">
 import { onDestroy } from 'svelte';
 import { Container, Graphics, Sprite, Text } from 'pixi-svelte';
 import type { Graphics as PixiGraphics } from 'pixi.js';
 import { backOut } from 'svelte/easing';
 import { bookEventAmountToCurrencyString } from 'utils-shared/amount';
 import { getContext } from '../game/context';
 import { BOARD_DIMENSIONS, BOARD_SIZES, SYMBOL_SIZE } from '../game/constants';
 import { BAR_FONT } from '../game/fonts';
 import { gameText } from '../game/i18nText';
 import { cellKey } from '../game/pulse';
 import { getSymbolInfo } from '../game/utils';
 import { clamp01 } from '../game/symbolMotion';
 import { AWARD_FLOW, SYMBOL_WIN, recordSymbolWin, symbolAwardLight, symbolWinDelay, symbolWinDuration } from '../game/symbolWinMotion';
 import BoardContainer from './BoardContainer.svelte';

 type Cue={at:number;name:string;pan:number;rate:number;level?:number};
 const groupColors=[0xffbd68,0x66e4fa,0xff9ac8];
 const context=getContext();
 let wins=$state<ScatterWinDatum[]>([]);
 let elapsed=$state(0);
 let chain=$state(1);
 let beats=$state<(typeof AWARD_FLOW)[keyof typeof AWARD_FLOW]>(AWARD_FLOW.normal);
 let unmount=()=>{};
 const before=$derived(wins.reduce((sum,win)=>sum+win.unmultiplied,0));
 const total=$derived(wins.reduce((sum,win)=>sum+win.win,0));
 const mult=$derived(wins.some(win=>win.capped)?1:wins[0]?.multiplier??1);
 const finishAt=$derived(mult>1?beats.boostedClear:beats.clear);
 const combined=$derived(mult>1&&elapsed>=beats.combine);
 const totalLabel=$derived(bookEventAmountToCurrencyString(total));
 const baseLabel=$derived(mult>1?bookEventAmountToCurrencyString(before)+' × '+mult:totalLabel);
 const amount=$derived(combined?totalLabel:baseLabel);
 const halfWidth=$derived(Math.max(81,Math.max(baseLabel.length,totalLabel.length)*10+17.5));
 const groups=$derived(wins.map((win,index)=>({
  ...win,
  tint:wins.length>1?groupColors[index%groupColors.length]:SYMBOL_WIN[win.symbol].color,
  mark:wins.length>1?index+1:0,
  asset:getSymbolInfo({rawSymbol:{name:win.symbol},state:'static'}).assetKey,
 })));
 const accents=$derived(new Map(groups.flatMap((win,group)=>win.positions.map(cell=>[
  cellKey(cell),{tint:win.tint,mark:win.mark,at:symbolWinDelay(cell,beats.clipScale<1,group)},
 ] as const))));
 const tint=$derived(combined||context.stateGame.encored?0xffc468:0xa9f2ff);
 const scorePhase=$derived(clamp01((elapsed-(combined?beats.combine:beats.amount))/(beats.clipScale*142)));
 const pop=$derived(.88+.12*backOut(clamp01(scorePhase*1.7)));
 const opacity=$derived(clamp01((finishAt-elapsed)/(beats.clipScale*54)));

 function animate(start:number,end:number,controller:AbortController){
  return new Promise<void>(resolve=>{
   let raf=0;
   const stop=()=>{cancelAnimationFrame(raf);resolve();};
   unmount=()=>{controller.abort();stop();};
   const tick=()=>{
    elapsed=Math.max(0,Math.min(end,performance.now()-start));
    if(elapsed<end)raf=requestAnimationFrame(tick);
    else{unmount=()=>{};stop();}
   };
   raf=requestAnimationFrame(tick);
  });
 }

 context.eventEmitter.subscribeOnMount({
  scatterWinsHide:()=>{unmount();wins=[];elapsed=0;},
  scatterWinsShow:async e=>{
   unmount();
   wins=e.wins;
   elapsed=0;
   chain=e.chain;
   beats=e.turbo?AWARD_FLOW.turbo:AWARD_FLOW.normal;
   if(!e.wins.length)return;
   const cues:Cue[]=[];
   const ladder=1+Math.min(5,Math.max(0,e.chain-1))*.045;
   for(const [group,win] of e.wins.entries()){
    if(!win.positions.length)continue;
    const profile=SYMBOL_WIN[win.symbol];
    const first=Math.min(...win.positions.map(cell=>symbolWinDelay(cell,e.turbo,group)));
    const spread=e.wins.length>1 ? .16*(2*group/(e.wins.length-1)-1) : 0;
    const pan=(win.positions.reduce((sum,p)=>sum+p.reel,0)/win.positions.length-2.5)*.19+spread;
    const level=Math.min(1,.76+(win.positions.length-8)*.025)/Math.sqrt(1+(e.wins.length-1)*.30);
    const duration=symbolWinDuration(win.symbol,e.turbo);
    cues.push({at:first+duration*profile.accent,name:profile.cue,pan,rate:ladder,level});
    if(profile.echo)cues.push({at:first+duration*profile.echo.accent,name:profile.echo.cue,pan,rate:ladder,level:level*.74});
   }
   const raised=e.wins[0].multiplier>1&&!e.wins.some(win=>win.capped);
   cues.push({at:beats.amount,name:'awardRead',pan:0,rate:ladder,level:raised?.68:.91});
   if(raised)cues.push({at:beats.combine,name:'awardTotal',pan:0,rate:ladder});
   let lead=0;
   context.eventEmitter.broadcast({type:'soundSyncLead',receive:value=>{lead=value;}});
   const firstCue=Math.min(...cues.map(cue=>cue.at));
   const start=performance.now()+Math.max(0,lead-firstCue);
   if(e.chain>1||raised){
    const accent=raised?beats.combine:beats.amount;
    context.eventEmitter.broadcast({
     type:'castPlay',
     name:raised||e.chain>=3?'react_boost':'react_chain',
     startedAt:start+accent-132*beats.clipScale,
    });
   }else{
    context.eventEmitter.broadcast({type:'castAward',accentAt:start+firstCue,turbo:e.turbo});
   }
   const controller=new AbortController();
   for(const [group,win] of e.wins.entries())for(const p of win.positions){
    const cell=context.stateGame.board[p.reel]?.reelState.symbols[p.row];
    if(!cell)continue;
    recordSymbolWin(cell,start+symbolWinDelay(p,e.turbo,group),e.turbo);
    cell.symbolState='win';
   }
   for(const {at,name,pan,rate,level} of cues){
    context.eventEmitter.broadcast({type:'soundCue',cue:name,pan,rate,turbo:e.turbo,level,
     timing:{at:start+at+15,signal:controller.signal}});
   }
   await animate(start,raised?beats.boostedClear:beats.clear,controller);
  },
 });
 onDestroy(()=>unmount());

 function paintGroupMark(g:PixiGraphics,x:number,y:number,mark:number,color:number,alpha:number){
  for(let index=0;index<mark;index++){
   const offset=(index-(mark-1)/2)*8;
   g.roundRect(x+offset-3,y-1.9,6,3.8,1).fill({color,alpha});
  }
 }

 function paintCells(g:PixiGraphics,lit:typeof accents,t:number,alpha:number){
  if(alpha<=0)return;
  for(let reel=0;reel<BOARD_DIMENSIONS.x;reel++)for(let row=1;row<=BOARD_DIMENSIONS.y;row++){
   const x=reel*SYMBOL_SIZE+4,y=(row-1)*SYMBOL_SIZE+4;
   const span=SYMBOL_SIZE-8;
   const style=lit.get(cellKey({reel,row}));
   if(!style){
    g.roundRect(x,y,span,span,8).fill({color:0x030b16,alpha:.55*alpha*clamp01(t/(beats.clipScale*35))});
    continue;
   }
   const age=(t-style.at)/beats.clipScale;
   const {keyed,spark,sweep}=symbolAwardLight(age);
   if(keyed<=0)continue;
   g.roundRect(x,y,span,span,8)
    .fill({color:style.tint,alpha:spark*.068*alpha})
    .stroke({color:style.tint,width:style.mark?1.85:1.5,alpha:(.65*keyed+spark*.17)*alpha});
   for(const axis of [0,1,2,3]){
    const xx=x+(axis%2?span:0),yy=y+(axis>=2?span:0);
    const dx=axis%2?-1:1,dy=axis>=2?-1:1;
    const step=7+10*spark;
    g.moveTo(xx+dx*2,yy+dy*step).lineTo(xx+dx*2,yy+dy*2).lineTo(xx+dx*step,yy+dy*2)
     .stroke({color:style.tint,width:2.5,alpha:(.36*keyed+.48*spark)*alpha,join:'round'});
   }
   if(spark>.05){
    const head=10+(span-20)*sweep;
    for(const side of [-1,1]){
     const xx=side===1?x:x+span,yy=side===1?y+2:y+span-2;
     const tip=xx+head*side;
     g.moveTo(tip-side*Math.min(head-7,21),yy).lineTo(tip,yy)
      .stroke({color:style.tint,width:3.7,alpha:.48*spark*alpha,cap:'round'});
     g.moveTo(tip-side*4,yy).lineTo(tip,yy)
      .stroke({color:0xf7fdff,width:1.3,alpha:.84*spark*alpha,cap:'round'});
    }
   }
   if(style.mark)paintGroupMark(g,x+span*.5,y+span-5,style.mark,style.tint,.96*keyed*alpha);
  }
 }

 function paintGroupBadge(g:PixiGraphics,color:number,mark:number){
  g.roundRect(-28,-15,56,30,5).fill({color:0x0c1a26,alpha:.98})
   .stroke({color,width:1.55,alpha:.87});
  paintGroupMark(g,0,11,mark,color,.94);
 }

 function paintScore(g:PixiGraphics,half:number,accent:number,phase:number,multiplied:boolean){
  const sweep=phase*(2-phase);
  const intensity=(1-phase)**1.6;
  g.roundRect(-half-5,-31,2*half+10,62,12).fill({color:0x030a14,alpha:.78});
  g.roundRect(-half,-27,2*half,54,9).fill({color:0x071624,alpha:.96}).stroke({width:1.65,color:accent,alpha:.86});
  g.roundRect(-half-3,-30,2*half+6,60,10).stroke({width:multiplied?5:3,color:accent,alpha:intensity*.40});
  g.moveTo(-half+13,22).lineTo(half-13,22).stroke({width:1,color:accent,alpha:.31});
  const shift=(half-13)*(.25+.75*sweep);
  for(const side of [-1,1]){
   g.moveTo(side*shift,22).lineTo(side*Math.max(0,shift-23),22)
    .stroke({width:2,color:accent,alpha:intensity*.98,cap:'round'});
   if(multiplied){
    g.moveTo(side*shift,-22).lineTo(side*Math.max(0,shift-19),-22)
     .stroke({width:1.7,color:0xffefb8,alpha:intensity*.82,cap:'round'});
   }
  }
 }

 function paintChain(g:PixiGraphics,step:number,phase:number,color:number){
  g.roundRect(-47,-27,94,54,8).fill(0x122430).stroke({color:0x8c7857,width:1.6});
  g.moveTo(-38,-20).lineTo(38,-20).stroke({color,alpha:.31,width:1});
  for(let i=0;i<5;i++){
   const lit=i<step;
   const fresh=i===Math.min(step,5)-1;
   g.roundRect(-36+i*15,16,11,4,1.5)
    .fill({color:lit?color:0x304151,alpha:fresh?.65+.35*Math.sin(phase*Math.PI):.80});
  }
 }
</script>

<BoardContainer>
 {#if wins.length}
  {@const lit=accents}
  {@const t=elapsed}
  {@const alpha=opacity}
  <Graphics label="awardCellLighting" draw={g=>paintCells(g,lit,t,alpha)}/>
 {/if}
 {#if wins.length&&elapsed>=beats.amount&&opacity>0}
  {@const inside=tint}
  {@const label=amount}
  {@const phase=scorePhase}
  {@const multiplied=combined}
  {@const streak=chain}
  {@const half=halfWidth}
  <Container x={BOARD_SIZES.width*.5+(streak>1?54:0)} y={BOARD_SIZES.height+48} scale={pop} alpha={opacity}>
   {#if streak>1}
    <Container x={-half-59}>
     <Graphics draw={g=>paintChain(g,streak,phase,inside)}/>
     <Text text={gameText('chain')+' '+streak} y={-4} anchor={.5}
      style={{fontFamily:BAR_FONT,fontSize:20,fontWeight:'900',fill:inside}}/>
    </Container>
   {/if}
   <Graphics draw={g=>paintScore(g,half,inside,phase,multiplied)}/>
   {#if groups.length>1}
    {#each groups as group,index (group.symbol)}
     {@const color=group.tint}
     {@const mark=group.mark}
     <Container x={(index-(groups.length-1)*.5)*60} y={-36+3*(1-phase)}>
      <Graphics draw={g=>paintGroupBadge(g,color,mark)}/>
      <Sprite key={group.asset} x={-12} y={-3} anchor={.5} width={23} height={23}/>
      <Text text={String(group.positions.length)} x={11} y={-3} anchor={.5}
       style={{fontFamily:BAR_FONT,fontSize:18,fontWeight:'900',fill:color}}/>
     </Container>
    {/each}
   {/if}
   <Text text={label} anchor={.5} style={{fontFamily:BAR_FONT,fontSize:34,fontWeight:'1000',fill:inside,stroke:{color:0x091323,width:3}}}/>
  </Container>
 {/if}
</BoardContainer>
