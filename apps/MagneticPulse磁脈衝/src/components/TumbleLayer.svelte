<script lang="ts" module>
 import type { Position, RawSymbol } from '../game/types';
 export type EmitterEventTumble =
  | {type:'tumbleRun';explodingSymbols:Position[];newSymbols:RawSymbol[][]}
  | {type:'sceneRefill';reel:number;strength:number};
</script>
<script lang="ts">
 import { onDestroy } from 'svelte';
 import { stateBet } from 'state-shared';
 import { Graphics } from 'pixi-svelte';
 import type { Graphics as PixiGraphics, Texture } from 'pixi.js';
 import { getSymbolX } from '../game/utils';
 import { getContext } from '../game/context';
 import { clamp01, planCascadeColumn, gravityProgress, recordSymbolTravel } from '../game/symbolMotion';
 import { BOARD_DIMENSIONS, SYMBOL_SIZE } from '../game/constants';
 import { CLEAR_FINISH_START, CLEAR_TIMING, clearCharge, clearDebrisRelease, clearFinishBeats, clearFinishPose, clearGroupWaves, clearRelease, clearSoundBeats, refillBeats, type ClearingCell } from '../game/clearMotion';
 import { AWARD_FLOW, SYMBOL_WIN } from '../game/symbolWinMotion';
 import { drawClearCurl, drawClearDebris, drawClearFinish, drawClearLight, drawRefillRail } from '../game/clearFx';
 import { clearChips, type ClearChip } from '../game/clearCurl';
 import { SYMBOL_SURFACE } from '../game/symbolSurface';
 import { createVaporFill } from '../game/vaporFx';
 import BoardContainer from './BoardContainer.svelte';
 import ClearField from './ClearField.svelte';
 import FractureSymbol from './FractureSymbol.svelte';
 import type { CueTiming } from './Sound.svelte';

 const context=getContext();
 const y=(row:number)=>(row-.5)*SYMBOL_SIZE;
 const sound=(cue:string,turbo:boolean,pan:number,rate:number,level:number,timing:CueTiming)=>
  context.eventEmitter.broadcast({type:'soundCue',cue,pan,rate,turbo,level,timing});
 let active:AbortController|undefined;
 const vapor=createVaporFill();
 onDestroy(()=>{active?.abort();vapor.destroy();});
 let disintegrate=$state(1);
 let clearAge=$state(0);
 let curlMemory=$state(0);
 type CurlCell={x:number;y:number;tint:number;chips:ClearChip[]};
 let curlCells=$state.raw<CurlCell[]>([]);
 const chipTextures=$derived(context.stateApp.loadedAssets.clearChips as Texture[]|undefined);
 let finish=$state.raw(clearFinishPose(-Infinity,CLEAR_TIMING.normal));
 let details=$state(true);
 let clearing=$state<ClearingCell[]>([]);
 let awardGroups:Position[][]=[];
 let fallClock=$state(0);
 type RefillRail={x:number;from:number;to:number;start:number;land:number;settle:number;
  tint:number;weight:number;final:boolean};
 let rails=$state.raw<RefillRail[]>([]);
 const railFrames=$derived(rails.filter(rail=>fallClock>=rail.start&&fallClock<rail.land+rail.settle).map(rail=>{
  const fall=clamp01((fallClock-rail.start)/(rail.land-rail.start));
  return {...rail,fall,current:rail.from+(rail.to-rail.from)*gravityProgress(fall),
   contact:fall===1?Math.max(.005,(fallClock-rail.land)/rail.settle):0};
 }));

 function runFrames(end:number,signal:AbortSignal,tick:(now:number)=>void){
  return new Promise<void>(resolve=>{
   const advance=()=>{
    if(signal.aborted){resolve();return;}
    const now=performance.now();
    tick(now);
    if(now<end)requestAnimationFrame(advance);
    else resolve();
   };
   requestAnimationFrame(advance);
  });
 }

 context.eventEmitter.subscribeOnMount({
  scatterWinsShow: e=>{awardGroups=e.wins.map(win=>win.positions);},
  scatterWinsHide: ()=>{awardGroups=[];},
  tumbleRun:async e=>{
   const turbo=stateBet.isTurbo;
   const pace=turbo?'turbo':'normal';
   const timing=CLEAR_TIMING[pace];
   const refill=AWARD_FLOW[pace];
   details=!window.matchMedia('(prefers-reduced-motion: reduce)').matches;
   const removed=new Map<number,number[]>();
   const cells:ClearingCell[]=[];
   for(const cell of e.explodingSymbols){
    const rows=removed.get(cell.reel)??[];
    if(rows.includes(cell.row))continue;
    rows.push(cell.row);
    removed.set(cell.reel,rows);
    const symbol=context.stateGame.board[cell.reel].reelState.symbols[cell.row];
    cells.push({...cell,rawSymbol:symbol.symbolState==='explosion'?undefined:symbol.rawSymbol});
   }
   if(!cells.length){
    context.eventEmitter.broadcast({type:'scatterWinsHide'});
    return;
   }

   const controller=new AbortController();
   active=controller;
   const {signal}=controller;
   let lead=0;
   context.eventEmitter.broadcast({type:'soundSyncLead',receive:value=>{lead=value;}});
   const clearAt=performance.now()+lead;
   const charge=clearCharge(context.stateGame.tumbleClearStep);
   const fullCharge=charge===1;
   const finishBeats=clearFinishBeats(timing,charge);
   const clearEnd=clearAt+finishBeats.end;
   const refillAt=clearAt+finishBeats.refill;
   const columns=context.stateGame.board.flatMap((reel,index)=>{
    const rows=removed.get(index);
    return rows?.length?[{reel,index,rows}]:[];
   }).map(({reel,index,rows})=>{
    const symbols=reel.reelState.symbols;
    const plan=planCascadeColumn(symbols.map(symbol=>symbol.rawSymbol),rows,e.newSymbols[index]??[],BOARD_DIMENSIONS.y);
    const moving=plan.moves.filter(move=>move.incoming||move.from!==move.to);
    const distance=Math.max(...moving.map(move=>move.to-move.from));
    const foot=moving.reduce((lowest,move)=>move.to>lowest.to?move:lowest);
    const weight=.45+moving.length*.105;
    return {reel,index,symbols,plan,moving,distance,foot,weight,started:false,landed:false};
   });
   const beats=refillBeats(columns.map(column=>column.distance),refill.fall,refill.columnGap,timing.minLandGap);
   const cueAt=(at:number)=>({at:at+9,signal});
   const direction=context.stateLayoutDerived.layoutType()==='portrait'?'top':'right';
   const staged=clearGroupWaves(cells,awardGroups,awardGroups.length?direction:undefined);
   const curling=details&&chipTextures?.length===4;
   const curls=curling?staged.map(cell=>({
    x:getSymbolX(cell.reel),y:y(cell.row),tint:cell.rawSymbol?SYMBOL_SURFACE[cell.rawSymbol.name].tone:0x9ceaff,
    chips:clearChips(cell,timing.breakup,finishBeats.contact,charge),
   })):[];
   const {first,second,echo}=clearSoundBeats(staged);
   const releaseAt=(cell:ClearingCell)=>clearAt+clearRelease(cell)*timing.breakup;
   const snapAt=releaseAt(first);
   const tailCell=echo??second??first;
   const tailAt=clearAt+clearDebrisRelease(tailCell)*timing.breakup;
   const seatAt=clearAt+finishBeats.contact;
   if(awardGroups.length){
    const startedAt=Math.min(clearAt,Math.max(performance.now(),snapAt-(turbo?72:110)));
    context.eventEmitter.broadcast({
     type:'castClear',startedAt,contactAt:snapAt,turbo,heavy:fullCharge,cold:context.stateGame.tumbleClearStep%2===0,
    });
   }
   sound('clearWind',turbo,0,92/((snapAt-clearAt)*(turbo?1.28:1)),turbo?.35:.49,cueAt(clearAt));
   sound(fullCharge?'clearFoleyHeavy':'clearFoley',turbo,(first.reel-2.5)*.075,1-.07*charge,
    Math.min(1.11,.82+cells.length*.015+.13*charge),cueAt(snapAt));
   if(second)sound('clearCrackEcho',turbo,(second.reel-2.5)*.11,1,turbo?.79:.86,cueAt(releaseAt(second)));
   const tailRate=Math.max(1,78/Math.max(42,seatAt-tailAt-18)/(turbo?1.28:1));
   if(cells.length>1) sound('clearFoleyTail',turbo,(tailCell.reel-2.5)*.11,tailRate,
    Math.min(.63,.33+cells.length*.017+.09*charge),cueAt(tailAt));
   sound(fullCharge?'clearSeatHeavy':'clearSeat',turbo,0,1+.04*charge,
    Math.min(1.06,.61+cells.length*.013+.23*charge),cueAt(seatAt));
   sound('refill',turbo,(columns[0].index-2.5)*.10,1,.41,cueAt(refillAt));
   for(const [order,{index,distance,weight}] of columns.entries()){
    const last=order===columns.length-1;
    const cue=last?'refillFoleySeat':order%2?'refillFoleyAlt':'refillFoley';
    const rate=1.025-Math.min(.065,distance*.013);
    sound(cue,turbo,(index-2.5)*.145,rate,weight*(last?1.17+.08*charge:.83),cueAt(refillAt+beats[order].land));
   }

   let started=false,seated=false;
   await runFrames(clearEnd,signal,now=>{
    if(now<clearAt)return;
    if(!started){
     started=true;
     context.eventEmitter.broadcast({type:'scatterWinsHide'});
     for(const {reel,row} of cells)context.stateGame.board[reel].reelState.symbols[row].symbolState='explosion';
     clearing=staged;
     curlCells=curls;
     curlMemory=16+timing.breakup*.033+8*charge;
    }
    clearAge=now-clearAt;
    disintegrate=clamp01(clearAge/timing.breakup);
    finish=clearFinishPose(clearAge-finishBeats.start,timing,charge);
    if(fullCharge&&!seated&&now>=seatAt){
     seated=true;
     context.eventEmitter.broadcast({type:'boardFrameImpact',strength:.85});
    }
   });
   if(signal.aborted)return;
   clearing=[];
   curlCells=[];
   fallClock=-1;
   if(details)rails=columns.map(({index,foot,weight},order)=>({
    ...beats[order],settle:refill.settle,weight,x:getSymbolX(index),from:y(foot.from),to:y(foot.to),
    tint:SYMBOL_WIN[foot.rawSymbol.name].color,final:order===columns.length-1,
   }));
   // Movement, contact light, and the pre-scheduled cue share the same score of absolute times.
   await runFrames(refillAt+beats.at(-1)!.land+refill.settle,signal,now=>{
    fallClock=now-refillAt;
    for(const [order,column] of columns.entries()){
     const {start,land,duration}=beats[order];
     if(column.landed||fallClock<start)continue;
     const {reel,symbols,plan,moving}=column;
     if(!column.started){
      column.started=true;
      for(const move of moving){
       const symbol=symbols[move.carrier];
       if(move.incoming)symbol.rawSymbol=move.rawSymbol;
       recordSymbolTravel(symbol,y(move.from),y(move.to));
       symbol.symbolState='spin';
      }
     }
     if(fallClock<land){
      const fall=gravityProgress((fallClock-start)/duration);
      for(const move of moving)void symbols[move.carrier].symbolY.set(y(move.from)+(y(move.to)-y(move.from))*fall,{duration:0});
      continue;
     }
     column.landed=true;
     if(order===columns.length-1)context.eventEmitter.broadcast({
      type:'sceneRefill',reel:column.index,strength:Math.min(1,column.weight),
     });
     const arrived=new Set(moving.map(move=>move.to));
     reel.setSymbolsWithRawSymbols(plan.column);
     for(const [row,symbol] of reel.reelState.symbols.entries()){
      void symbol.symbolY.set(y(row),{duration:0});
      symbol.symbolState=arrived.has(row)?'land':'static';
     }
    }
   });
   if(signal.aborted)return;
   rails=[];
   active=undefined;
  },
 });

 function drawFocus(g:PixiGraphics,cells:ClearingCell[],progress:number){
  g.clear();
  const lock=.18+.14*clamp01(progress/.15);
  const alpha=lock*(1-clamp01((progress-.18)/.70))**1.9;
  for(let reel=0;reel<BOARD_DIMENSIONS.x;reel++)for(let row=1;row<=BOARD_DIMENSIONS.y;row++){
   if(cells.some(cell=>cell.reel===reel&&cell.row===row))continue;
   g.roundRect(getSymbolX(reel)-46,y(row)-46,92,92,5).fill({color:0x040b16,alpha});
  }
 }
</script>
<BoardContainer>
 {#if clearing.length}
  {@const cells=clearing}
  {@const progress=disintegrate}
  {@const closure=finish}
  {@const textured=curlCells.length>0}
  {#if progress<CLEAR_FINISH_START}
   <Graphics draw={g=>drawFocus(g,cells,progress)}/>
   {#if details}
    <Graphics blendMode="add" draw={g=>{
     for(const cell of cells)drawClearLight(g,vapor,cell,getSymbolX(cell.reel),y(cell.row),progress);
    }}/>
    {#each cells as cell (cell.reel+':'+cell.row)}
     <ClearField {cell} {progress} charge={closure.charge} x={getSymbolX(cell.reel)} y={y(cell.row)}/>
    {/each}
   {/if}
   {#each cells as cell (cell.reel+':'+cell.row)}
    {#if cell.rawSymbol}
     <FractureSymbol {cell} rawSymbol={cell.rawSymbol} {progress} {details} charge={closure.charge} x={getSymbolX(cell.reel)} y={y(cell.row)}/>
    {/if}
   {/each}
   {#if details}
    <Graphics draw={g=>{
     for(const cell of cells)drawClearDebris(g,vapor,cell,getSymbolX(cell.reel),y(cell.row),progress,closure.charge,textured);
    }}/>
   {/if}
  {/if}
  {#if closure.current||(!textured&&closure.residue)}
   <Graphics label="clearReturn" draw={g=>{
    for(const cell of cells)
     drawClearFinish(g,vapor,getSymbolX(cell.reel),y(cell.row),closure,details,textured);
   }}/>
  {/if}
  {#if textured&&chipTextures&&!closure.lock}
   {@const tracks=curlCells}
   {@const textures=chipTextures}
   {@const age=clearAge}
   {@const memory=curlMemory}
   <Graphics draw={g=>{
    for(const {x,y,tint,chips} of tracks)drawClearCurl(g,vapor,chips,textures,x,y,tint,age,closure.charge,memory);
   }}/>
  {/if}
  {#if closure.lock}
   <Graphics label={closure.charge===1?"clearFinalLock":"clearLock"} draw={g=>{
    for(const cell of cells)
     drawClearFinish(g,vapor,getSymbolX(cell.reel),y(cell.row),closure,details,textured);
   }}/>
  {/if}
 {/if}
 {#if railFrames.length}
  {@const frames=railFrames}
  <Graphics draw={g=>{
   for(const rail of frames)drawRefillRail(g,vapor,rail.x,rail.current,rail.to,rail.fall,rail.contact,rail.tint,rail.weight,rail.final);
  }}/>
 {/if}
</BoardContainer>
