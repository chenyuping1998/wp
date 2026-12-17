<script lang="ts" module>
 import type { PulseData } from '../game/pulse';
 export type EmitterEventPulse = { type: 'pulsePlay'; data: PulseData };
</script>
<script lang="ts">
 import { Container, Graphics, Sprite, Text } from 'pixi-svelte';
 import type { Graphics as PixiGraphics } from 'pixi.js';
 import { onDestroy } from 'svelte';
 import { Tween } from 'svelte/motion';
 import { cubicOut, cubicInOut } from 'svelte/easing';
 import { stateBet, stateUrlDerived } from 'state-shared';
 import { BOARD_DIMENSIONS, BOARD_SIZES, SYMBOL_SIZE } from '../game/constants';
 import { ARC_CONTACT, ARC_RELEASE, arcPoint, impactPose, pulseCenter, pulseFronts, pulseJunctionPose, tracePulse, PULSE_RELEASE, PULSE_TIMING, type PulseFront, type PulsePath, type PulseAxis, type PulsePoint } from '../game/pulseMotion';
 import { getContext } from '../game/context';
 import { cellKey, punchTarget, PUNCH_NAMES, type Cell, type Modifier, type PulseHit, type PunchKind } from '../game/pulse';
 import { castPulseStages, type CastMove } from '../game/castMotion';
 import type { CastPoint } from '../game/castRig';
 import { clamp01 } from '../game/symbolMotion';
 import { getSymbolInfo } from '../game/utils';
 import { BAR_FONT } from '../game/fonts';
 import BoardContainer from './BoardContainer.svelte';
 import type { CueTiming } from './Sound.svelte';
 import { createVaporFill, vaporPuff } from '../game/vaporFx';

 const context = getContext();
 const WARM = 0xffaa37, COLD = 0x61ecff, DOUBLE = 0xf3aaff;
 const meterX = $derived(context.stateLayoutDerived.layoutType() === 'portrait' ? BOARD_SIZES.width - 64 : BOARD_SIZES.width + 118);
 const meterY = $derived(context.stateLayoutDerived.layoutType() === 'portrait' ? -66 : 41);
 const meterBounce = new Tween(1);
 const meterImpact = new Tween(1);
 const focus = new Tween(0);
 const motion = new Tween(0);
 let shotProgress = $state(0);
 let activeCells = $state<Cell[]>([]);
 let meterColor = $state(COLD);
 let chargeAxis = $state<PulseAxis>('warm');
 let marks = $state<(Cell & {modifier: Modifier})[]>([]);
 let impacts = $state<(PulseHit & {asset:string;size:number;at:number;angle:number;punch?:PunchKind})[]>([]);
 type MuzzlePath=(progress:number)=>CastPoint;
 let beam = $state<{axis:PulseAxis;path:PulsePath} | null>(null);
 let arc = $state<{from:PulsePoint;to:PulsePoint}>();
 let punch = $state<PunchKind>();
 const punchTint:Record<PunchKind,number> = {echo:0xf3aaff,arc:0x90ffe6,overload:0xffca84};
 const nameIndex = $derived(stateUrlDerived.lang()==='zh'&&!stateUrlDerived.social()?1:0);
 let shotController:AbortController|undefined;
 const beamGlow=createVaporFill();
 const fronts=$derived(beam?pulseFronts(beam.path,shotProgress):[]);
 const junction=$derived(pulseJunctionPose(shotProgress));
 onDestroy(()=>{
  shotController?.abort();
  beamGlow.destroy();
 });
 let chargeCell = $state<Cell | null>(null);
 const coreScale=(t:number)=>1+.045*Math.sin(Math.PI*t);
 type FlyingModifier = { from: Cell; modifier: Modifier; progress: Tween<number> };
 let flights = $state<FlyingModifier[]>([]);
 const foreground = $derived(new Set(activeCells.map(cellKey)));

 const x = (reel: number) => (reel + .5) * SYMBOL_SIZE;
 const y = (row: number) => (row - .5) * SYMBOL_SIZE;
 const color = (m: Modifier) => m.kind === 'add' ? WARM : COLD;
 const mixColor=(base:number,light:number,t:number)=>[16,8,0].reduce((rgb,shift)=>{
  const from=(base>>shift)&255,to=(light>>shift)&255;
  return rgb|(Math.round(from+(to-from)*t)<<shift);
 },0);
 const tag = (m: Modifier) => (m.kind === 'add' ? '+' : '×') + m.value;
 const sound = (cue:string,pan=0,rate=1,timing?:CueTiming) => context.eventEmitter.broadcast({type:'soundCue',cue,pan,rate,timing});
 const action = (name:string,move?:CastMove) => context.eventEmitter.broadcast({type:'castPlay',name,move});
 const paced = (duration:number) => stateBet.isTurbo ? Math.round(duration*.46) : duration;
 const wait = (duration:number) => new Promise<void>(resolve=>setTimeout(resolve,paced(duration)));
 const audioLead=()=>{
  let lead=0;
  context.eventEmitter.broadcast({type:'soundSyncLead',receive:value=>{lead=value;}});
  return lead;
 };
 async function charge(trigger:Cell,axis:PulseAxis,move:CastMove){
  await motion.set(0,{duration:0});
  const warm=axis==='warm';
  const duration=paced(warm?PULSE_TIMING.charge:PULSE_TIMING.recharge);
  const controller=new AbortController();
  shotController=controller;
  const start=performance.now()+audioLead();
  sound('coilCharge',warm?-.12:.12,530/(duration*(stateBet.isTurbo?1.28:1)),{at:start,signal:controller.signal});
  context.eventEmitter.broadcast({type:'castPlay',name:warm?'pulse_charge':'pulse_recharge',move,startedAt:start});
  chargeAxis=axis;
  chargeCell=trigger;
  await motion.set(1,{duration,delay:Math.max(0,start-performance.now()),easing:cubicOut});
  chargeCell=null;
  shotController=undefined;
  return !controller.signal.aborted;
 }

 function panel(g:PixiGraphics,w:number,h:number,tint:number,multiply=false) {
  g.clear();
  const cut=multiply?10:6;
  const surface=[cut,0,w-cut,0,w,cut,w,h-cut,w-cut,h,cut,h,0,h-cut,0,cut];
  g.poly(surface).fill(0x07131e).stroke({color:0x030911,width:5,alpha:.9});
  g.poly(surface).stroke({color:tint,width:1.7,alpha:.87,join:'round'});
  g.moveTo(cut+4,5).lineTo(w-cut-4,5).moveTo(cut+7,h-5).lineTo(w-cut-7,h-5)
   .stroke({color:tint,alpha:.36,width:1.25,cap:'round'});
  g.moveTo(4,h*.37).lineTo(4,h*.63).moveTo(w-4,h*.37).lineTo(w-4,h*.63)
   .stroke({color:0xe4f9ff,alpha:.45,width:1,cap:'round'});
 }
 const plate = (g:PixiGraphics,flash:number,tint:number) => {
  panel(g,122,80,0x63e8f4,true);
  if(flash>0){
   g.roundRect(-4-8*flash,-3-5*flash,130+16*flash,86+10*flash,12).stroke({color:tint,width:2+flash*3,alpha:flash*.85});
   g.roundRect(4,4,114,72,8).fill({color:tint,alpha:flash*.25});
   for(let i=0;i<8;i++){
    const sign=i<4?-1:1;
    const x=61+sign*(62+(1-flash)*(8+(i%4)*5));
    const y=16+(i%4)*15;
    g.moveTo(x,y).lineTo(x+sign*7,y-3).stroke({color:tint,width:1.5,alpha:flash*.68});
   }
  }
  g.circle(11,14,2.4).fill(0xffc361);
  g.circle(111,14,2.4).fill(0xffc361);
  g.moveTo(20,29).lineTo(102,29).stroke({color:0x497782,width:1});
 };
 // Log of every punch thrown this spin, so the punch type stays readable
 // after its name card has gone. Repeats stack as ×2, ×3.
 const LOG_NAMES:Record<string,readonly [string,string]>={warm:['Warm Punch','暖拳'],cold:['Cold Punch','冷拳'],...PUNCH_NAMES};
 const logTint=(kind:string)=>kind==='warm'?WARM:kind==='cold'?COLD:punchTint[kind as PunchKind];
 const logPop=new Tween(1);
 let logFresh=$state('');
 const punchRows=$derived.by(()=>{
  const rows:{kind:string;count:number}[]=[];
  for(const kind of context.stateGame.punchLog){
   const row=rows.find(entry=>entry.kind===kind);
   if(row)row.count++;else rows.push({kind,count:1});
  }
  return rows;
 });
 function logPunch(kind:string){
  context.stateGame.punchLog=[...context.stateGame.punchLog,kind];
  logFresh=kind;
  void logPop.set(0,{duration:0}).then(()=>logPop.set(1,{duration:paced(320),easing:cubicOut}));
 }
 function logPlate(g:PixiGraphics,w:number,h:number){
  panel(g,w,h,0x63e8f4,true);
  g.circle(11,12,2.2).fill(0xffc361);
  g.circle(w-11,12,2.2).fill(0xffc361);
  g.moveTo(18,25).lineTo(w-18,25).stroke({color:0x497782,width:1});
 }
 const valueStyle = (fill:number,size=39) => ({
  fontFamily:BAR_FONT,fontSize:size,fontWeight:'900' as const,fill,stroke:{color:0x08121b,width:4},
 });

 function drawPressureWake(g:PixiGraphics,front:PulseFront,tint:number){
  g.clear();
  const {samples,alpha,kind}=front;
  // The two edges shear apart behind the front, tapering with sample age.
  for(const side of [-1,1]){
   for(let i=1;i<samples.length;i++){
    const a=samples[i-1],b=samples[i];
    const dx=b.point.x-a.point.x,dy=b.point.y-a.point.y;
    const length=Math.hypot(dx,dy);
    if(length<.1||b.fresh<.03)continue;
    const separation=kind==='entry'?19:12;
    const left=side*(4+separation*Math.sin(Math.PI*a.fresh*.91))*(1-.13*a.fresh);
    const right=side*(4+separation*Math.sin(Math.PI*b.fresh*.91))*(1-.13*b.fresh);
    const tail={x:a.point.x-dy/length*left,y:a.point.y+dx/length*left};
    const head={x:b.point.x-dy/length*right,y:b.point.y+dx/length*right};
    const gain=alpha*b.fresh**1.65;
    g.moveTo(tail.x,tail.y).lineTo(head.x,head.y)
     .stroke({color:tint,width:1.1+4.2*b.fresh,alpha:.30*gain,cap:'round'});
    g.moveTo(tail.x,tail.y).lineTo(head.x,head.y)
     .stroke({color:0xf0fbff,width:.44+1.21*b.fresh,alpha:(kind==='entry'?.89:.64)*gain,cap:'round'});
   }
  }
 }

 function drawFrontHead(g:PixiGraphics,spread:number,alpha:number,tint:number,lane:boolean){
  const radius=(lane?10:15)+spread*(lane?5:10);
  vaporPuff(g,beamGlow,-3,0,13,radius,tint,alpha*.57);
  for(const side of [-1,1]){
   g.moveTo(-13,side*radius).quadraticCurveTo(-1,side*(radius*.74),2,side*radius*.22)
    .stroke({color:tint,width:3.4,alpha:alpha*.65,cap:'round'});
   g.moveTo(-7,side*radius*.85).quadraticCurveTo(0,side*(radius*.57),2,side*radius*.22)
    .stroke({color:0xf6fcff,width:1.35,alpha:alpha*.91,cap:'round'});
  }
 }

 function drawCellEdge(g:PixiGraphics,t:number,pass:PulseAxis,doubled:boolean,tint:number){
  const light=(1-clamp01(t/.75))**1.7;
  if(light<=0)return;
  const glow=doubled?DOUBLE:tint;
  for(const side of [-1,1]){
   const depth=side*(SYMBOL_SIZE*.45);
   const sweep=10+29*clamp01(t/.37);
   g.moveTo(pass==='warm'?-sweep:depth,pass==='warm'?depth:-sweep)
    .lineTo(pass==='warm'?sweep:depth,pass==='warm'?depth:sweep)
    .stroke({color:glow,width:2.25,alpha:light*.66,cap:'round'});
   g.circle(pass==='warm'?sweep:depth,pass==='warm'?depth:sweep,1.6)
    .fill({color:0xf6fbff,alpha:light*.90});
  }
 }

 function drawCoreHeat(g:PixiGraphics,c:Cell,t:number,axis:PulseAxis){
  const heat=clamp01((t-.16)/.72);
  const cx=x(c.reel),cy=y(c.row)-2;
  const tint=axis==='warm'?WARM:COLD;
  g.circle(cx,cy,13).fill({color:tint,alpha:heat*.24});
  g.circle(cx,cy,5+3*heat).fill({color:0xfffbea,alpha:heat*.65});
 }
 function drawContact(g:PixiGraphics,t:number,doubled:boolean,tint:number) {
  g.clear();
  if(t<=0||t>=1)return;
  const glow=doubled?DOUBLE:tint;
  const flash=(1-clamp01(t/.28))**1.6;
  const rise=clamp01((t-.08)/.56);
  const haze=clamp01(t*11)*(1-t)**2;
  vaporPuff(g,beamGlow,0,-rise*9,25+rise*10,13+rise*7,glow,haze*.59);
  vaporPuff(g,beamGlow,0,0,17,11,glow,flash*.74);
  vaporPuff(g,beamGlow,0,0,8,5,0xfff7e5,flash*.90);
  const pressure=clamp01((t-(doubled?.30:.06))/.53);
  const edge=clamp01(pressure*9)*(1-pressure)**2;
  const radius=17+(doubled?24:13)*pressure;
  for(const start of [-2.9,.23]){
   g.moveTo(radius*Math.cos(start),radius*Math.sin(start))
    .arc(0,0,radius,start,start+1.16)
    .stroke({color:glow,width:doubled?2.4:1.45,alpha:edge*.92,cap:'round'});
  }
  const spray=clamp01(t*40)*(1-rise)**2;
  for(const side of [-1,1]){
   const endX=15+rise*34,endY=side*(5+rise*17);
   g.moveTo(endX-12-flash*9,endY*.62).lineTo(endX,endY)
    .stroke({color:glow,width:3,alpha:spray*.38,cap:'round'});
   g.moveTo(endX-8-flash*7,endY*.74).lineTo(endX,endY)
    .stroke({color:0xfff4d6,width:1.2,alpha:spray*.95,cap:'round'});
  }
 }
 function drawFlip(g:PixiGraphics,flash:number){
  const reach=27+19*(1-flash);
  const height=17+13*(1-flash);
  for(const side of [-1,1]){
   g.moveTo(side*(reach-10),-height).lineTo(side*reach,-height).lineTo(side*reach,height).lineTo(side*(reach-10),height)
    .stroke({color:DOUBLE,width:4,alpha:flash*.35,cap:'round',join:'round'});
   g.moveTo(side*(reach-8),-height).lineTo(side*reach,-height).lineTo(side*reach,height).lineTo(side*(reach-8),height)
    .stroke({color:0xfff3ff,width:1.35,alpha:flash*.91,cap:'round',join:'round'});
  }
 }
 function drawArc(g:PixiGraphics,from:PulsePoint,to:PulsePoint,progress:number){
  const front=clamp01((progress-ARC_RELEASE)/(ARC_CONTACT-ARC_RELEASE));
  const intensity=(1-clamp01((progress-ARC_CONTACT)/.085))**2;
  let previous=arcPoint(from,to,0);
  for(let i=1;i<=10;i++){
   const t=i/10*front;
   const curve=arcPoint(from,to,t);
   const bend=Math.sin(Math.PI*t)*Math.sin(i*4.9+progress*23)*5.2;
   const next={x:curve.x+bend,y:curve.y-bend*.56};
   g.moveTo(previous.x,previous.y).lineTo(next.x,next.y)
    .stroke({color:punchTint.arc,width:5.5,alpha:intensity*.31,cap:'round'});
   g.moveTo(previous.x,previous.y).lineTo(next.x,next.y)
    .stroke({color:0xf6fff8,width:1.45,alpha:intensity*.95,cap:'round'});
   previous=next;
  }
  const head=arcPoint(from,to,front);
  vaporPuff(g,beamGlow,head.x,head.y,18,13,punchTint.arc,intensity*.62);
 }
 function drawPunchRim(g:PixiGraphics,t:number,kind:PunchKind){
  const tint=punchTint[kind];
  const rings=kind==='echo'?[0,.21,.39]:kind==='overload'?[0,.13]:[0];
  for(const lag of rings){
   const p=clamp01((t-lag)/.62);
   const a=Math.min(1,p*17)*(1-p)**1.6;
   if(a<.015)continue;
   const radius=18+34*p;
   g.ellipse(0,0,radius,kind==='overload'?radius:radius*.70)
    .stroke({color:tint,width:kind==='overload'?4:2.4,alpha:a*.86});
  }
 }
 function drawTrail(g:PixiGraphics,from:Cell,t:number,tint:number){
  g.clear();
  for(let i=8;i>0;i--){
   const at=Math.max(0,t-i*.034);
   const px=flightX(from,at),py=flightY(from,at);
   const next=Math.min(1,at+.037);
   const strength=(1-i/9)*Math.min(1,t*6);
   g.moveTo(px,py).lineTo(flightX(from,next),flightY(from,next))
    .stroke({color:tint,width:1.3+strength*3.2,alpha:strength*.58,cap:'round'});
   if(i<4)g.circle(px,py,.9+strength*.75).fill({color:0xfff6d6,alpha:strength*.90});
  }
 }
 const flightX=(p:Cell,t:number)=>x(p.reel)+(meterX-x(p.reel))*t;
 const flightY=(p:Cell,t:number)=>y(p.row)+(meterY-y(p.row))*t-Math.sin(Math.PI*t)*86;
 async function fire(data:PulseData,axis:PulseAxis,move:CastMove){
  const hits=data[axis];
  if(!hits.length)return true;
  const duration=paced(PULSE_TIMING.shot);
  const start=performance.now()+Math.max(0,audioLead()-(PULSE_RELEASE*duration+15));
  shotProgress=0;
  const origin:{sample?:MuzzlePath}={};
  context.eventEmitter.broadcast({type:'castPlay',name:axis==='warm'?'pulse_warm':'pulse_cold',startedAt:start,move,
   bindMuzzle:sample=>{origin.sample=sample;}});
  context.stateGame.pulseAxis=axis;
  logPunch(axis==='cold'?data.punch??'cold':'warm');
  const target=axis==='cold'?punchTarget(data):undefined;
  const branch=axis==='cold'&&data.punch==='arc'?hits.find(hit=>hit.reel!==data.intersection.reel):undefined;
  const {path,hits:timeline}=tracePulse(axis,branch?hits.filter(hit=>hit!==branch):hits,
   origin.sample?.(PULSE_RELEASE)??pulseCenter(data.trigger,SYMBOL_SIZE),SYMBOL_SIZE);
  if(branch){
   const from=pulseCenter(data.intersection,SYMBOL_SIZE),to=pulseCenter(branch,SYMBOL_SIZE);
   const tangent=arcPoint(from,to,.99);
   arc={from,to};
   timeline.push({hit:branch,at:ARC_CONTACT,angle:Math.atan2(to.y-tangent.y,to.x-tangent.x)});
  }
  beam={axis,path};
  impacts=timeline.map(({hit,at,angle})=>{
   const {rawSymbol}=context.stateGame.board[hit.reel].reelState.symbols[hit.row];
   const info=getSymbolInfo({rawSymbol,state:'static'});
   return {...hit,asset:info.assetKey,size:SYMBOL_SIZE*info.sizeRatios.width,at,angle,
    punch:target&&cellKey(hit)===cellKey(target)?data.punch:undefined};
  });
  const controller=new AbortController();
  shotController=controller;
  const at=(progress:number)=>({at:start+progress*duration+15,signal:controller.signal});
  sound(axis==='warm'?'beamWarm':'beamCold',0,stateBet.isTurbo?1.35:1,at(PULSE_RELEASE));
  if(branch)sound('charge',(branch.reel-2.5)*.16,1.24,at(ARC_RELEASE));
  const audible:typeof timeline=[];
  for(const strike of timeline){
   const last=audible.at(-1);
   if(!last||(strike.at-last.at)*duration>=24)audible.push(strike);
   else if(strike.hit.before&&!last.hit.before)audible[audible.length-1]=strike;
  }
  for(const {hit,at:contact} of audible){
   const special=target&&cellKey(hit)===cellKey(target)?data.punch:undefined;
   sound(hit.before||special==='overload'?'double':'hit',(hit.reel-2.5)*.19,
    special==='overload'?.82:special==='echo'?1.10:hit.before?1:1+(hit.reel+hit.row)*.025,at(contact));
  }
  let nextContact=0;
  await new Promise<void>(resolve=>{
   const tick=()=>{
    if(controller.signal.aborted){resolve();return;}
    shotProgress=clamp01((performance.now()-start)/duration);
    while(nextContact<timeline.length&&timeline[nextContact].at<=shotProgress){
     if(nextContact===0)context.eventEmitter.broadcast({type:'boardFrameImpact',axis,strength:axis==='warm'?.58:.82,
      line:axis==='warm'?data.intersection.row:data.intersection.reel});
     const {hit}=timeline[nextContact++];
     context.stateGame.board[hit.reel].reelState.symbols[hit.row].symbolState='explosion';
    }
    if(shotProgress<1)requestAnimationFrame(tick);
    else resolve();
   };
   requestAnimationFrame(tick);
  });
  if(controller.signal.aborted)return false;
  shotController=undefined;
  const next=new Map(marks.map(mark=>[cellKey(mark),mark]));
  for(const hit of hits) next.set(cellKey(hit),{reel:hit.reel,row:hit.row,modifier:hit.after});
  marks=[...next.values()];
  impacts=[];
  beam=null;
  arc=undefined;
  return true;
 }

 context.eventEmitter.subscribeOnMount({
  pulsePlay:async ({data})=>{
   const acting=castPulseStages(context.stateGame.gameType==='freegame'?'supervisor':'operator',data.deposits.length);
   context.eventEmitter.broadcast({type:'soundPulseFocus',on:true});
   context.stateGame.volume=data.before;
   activeCells=[data.trigger,...data.deposits];
   void focus.set(1,{duration:paced(170),easing:cubicOut});
   try {
    if(!await charge(data.trigger,'warm',acting.charge)||!await fire(data,'warm',acting.warm))return;
    punch=data.punch;
    const second=data.punch==='arc'?{charge:'sweepCharge',strike:'sweep'} as const
     :data.punch==='overload'?{charge:'hammerCharge',strike:'hammer'} as const
     :data.punch==='echo'?{charge:'recharge',strike:'cold'} as const:{charge:acting.recharge,strike:acting.cold};
    if(!await charge(data.trigger,'cold',second.charge)||!await fire(data,'cold',second.strike))return;
    await wait(PULSE_TIMING.read);
    action('idle');
    punch=undefined;
    context.stateGame.pulseAxis=null;
    for(const kind of ['add','multiply'] as const){
     let last=Promise.resolve();
     const group=data.deposits.filter(deposit=>deposit.modifier.kind===kind);
     for(const [i,deposit] of group.entries()){
      if(i>0)await wait(PULSE_TIMING.stagger);
      const prior=last;
      const progress=new Tween(0);
      flights=[...flights,{from:deposit,modifier:deposit.modifier,progress}];
      marks=marks.filter(mark=>cellKey(mark)!==cellKey(deposit));
      sound('fly',(deposit.reel-2.5)*.11);
      // Each group climbs in pitch as its values enter the multiplier meter.
      const rung=1+Math.min(7,i)*.05;
      last=(async()=>{
       await progress.set(1,{duration:paced(PULSE_TIMING.flight),easing:cubicInOut});
       await prior;
       context.stateGame.volume=deposit.after;
       meterColor=color(deposit.modifier);
       sound(kind,.35,rung);
       flights=flights.filter(inFlight=>inFlight.progress!==progress);
       void meterImpact.set(0,{duration:0}).then(()=>meterImpact.set(1,{duration:paced(215),easing:cubicOut}));
       void meterBounce.set(kind==='add'?1.10:1.19,{duration:0}).then(()=>meterBounce.set(1,{duration:paced(190),easing:cubicOut}));
      })();
     }
     await last;
     if(group.length)await wait(kind==='add'?PULSE_TIMING.switchGroup:PULSE_TIMING.release);
    }
    await focus.set(0,{duration:paced(155),easing:cubicOut});
   } finally {
    punch=undefined;
    chargeCell=null;
    activeCells=[];
    marks=[];
    impacts=[];
    beam=null;
    arc=undefined;
    context.stateGame.pulseAxis=null;
    context.eventEmitter.broadcast({type:'soundPulseFocus',on:false});
   }
  },
 });
</script>

<BoardContainer>
 {#if activeCells.length}
  {@const strength=focus.current}
  {@const lit=foreground}
  <Graphics draw={g=>{
   g.clear();
   for(let reel=0;reel<BOARD_DIMENSIONS.x;reel++)for(let row=1;row<=BOARD_DIMENSIONS.y;row++){
    if(lit.has(cellKey({reel,row})))continue;
    g.roundRect(reel*SYMBOL_SIZE+2,(row-1)*SYMBOL_SIZE+2,SYMBOL_SIZE-4,SYMBOL_SIZE-4,7)
     .fill({color:0x040b15,alpha:strength*.48});
   }
  }}/>
 {/if}
 {#if punch}
  {@const name=PUNCH_NAMES[punch][nameIndex]}
  {@const tint=punchTint[punch]}
  <Container label="pulsePunchName" x={BOARD_SIZES.width*.5} y={BOARD_SIZES.height+23}>
   <Graphics x={-133} y={-17} draw={g=>panel(g,266,34,tint,punch==='overload')}/>
   <Text text={name} anchor={.5} style={valueStyle(tint,22)}/>
  </Container>
 {/if}
 <Container x={meterX} y={meterY} scale={meterBounce.current}>
  {@const flash=1-meterImpact.current}
  {@const tint=meterColor}
  <Graphics x={-61} y={-40} draw={g=>plate(g,flash,tint)}/>
  <Text text="MULTIPLIER" anchor={.5} y={-24} style={{fontFamily:BAR_FONT,fontSize:11,fontWeight:'900',fill:0xb4e9ef,letterSpacing:1.4}}/>
  <Text text={'×'+context.stateGame.volume} anchor={.5} y={13} style={valueStyle(0x9cffff,38)}/>
 </Container>
 {@const portraitLog=context.stateLayoutDerived.layoutType()==='portrait'}
 {@const logRows=Math.max(1,punchRows.length)}
 {@const logH=34+logRows*24}
 <Container label="pulsePunchLog" x={portraitLog?70:-96} y={portraitLog?BOARD_SIZES.height+16:1}>
  <Graphics x={-61} draw={g=>logPlate(g,122,logH)}/>
  <Text text={nameIndex?'本轉拳型':'PUNCHES'} anchor={.5} y={13} style={{fontFamily:BAR_FONT,fontSize:11,fontWeight:'900',fill:0xb4e9ef,letterSpacing:1.4}}/>
  {#if !punchRows.length}
   <Text text="—" anchor={.5} y={44} alpha={.5} style={{fontFamily:BAR_FONT,fontSize:16,fontWeight:'900',fill:0x7d9aa6}}/>
  {/if}
  {#each punchRows as row,i (row.kind)}
   {@const tint=logTint(row.kind)}
   {@const pop=row.kind===logFresh?logPop.current:1}
   <Container y={44+i*24} scale={1+(1-pop)*.22}>
    <Graphics draw={g=>{g.clear();g.roundRect(-52,-9,6,18,3).fill({color:tint});g.roundRect(-55,-11,110,22,6).fill({color:tint,alpha:.10+(1-pop)*.35});}}/>
    <Text text={LOG_NAMES[row.kind]?.[nameIndex]??row.kind} anchor={{x:0,y:.5}} x={-40} style={{fontFamily:BAR_FONT,fontSize:13,fontWeight:'900',fill:tint,stroke:{color:0x08121b,width:3}}}/>
    {#if row.count>1}
     <Text text={'×'+row.count} anchor={{x:1,y:.5}} x={50} style={{fontFamily:BAR_FONT,fontSize:13,fontWeight:'900',fill:0xffffff,stroke:{color:0x08121b,width:3}}}/>
    {/if}
   </Container>
  {/each}
 </Container>
 {#if chargeCell}
  {@const source=chargeCell}
  {@const t=motion.current}
  {@const axis=chargeAxis}
  {@const scale=coreScale(t)}
  {@const size=SYMBOL_SIZE*1.1}
  {@const turn=t*(axis==='warm'?-.13:.13)}
  <Container x={x(source.reel)} y={y(source.row)} scale={scale}>
   <Sprite key="coilWarm" anchor={.5} width={size} height={size} rotation={axis==='warm'?turn:0}/>
   <Sprite key="coilCold" anchor={.5} width={size} height={size} rotation={axis==='cold'?turn:0}/>
   <Sprite key="coilLock" anchor={.5} width={size*.46} height={size*.46}/>
  </Container>
  <Graphics draw={g=>drawCoreHeat(g,source,t,axis)}/>
 {/if}
 {#if arc&&shotProgress>ARC_RELEASE&&shotProgress<ARC_CONTACT+.085}
  {@const {from,to}=arc}
  {@const progress=shotProgress}
  <Graphics label="pulseArcBranch" blendMode="add" draw={g=>drawArc(g,from,to,progress)}/>
 {/if}
 {#if beam}
  {@const tint=beam.axis==='warm'?0xffad46:0x63eaff}
  {#each fronts as front (front.kind)}
   {@const {head,angle,alpha,spread,kind}=front}
   {@const lane=kind==='lane'}
   <Graphics blendMode="add" draw={g=>drawPressureWake(g,front,tint)}/>
   <Container label={lane?"pulseConduct":"pulsePressure"} x={head.x} y={head.y} rotation={angle}>
    <Sprite key="windRibbon" x={-32*spread} width={61*spread} height={lane?16:22} anchor={.5}
     {tint} alpha={alpha*(lane?.38:.56)} blendMode="add"/>
    <Sprite key="pressureRing" x={-4} width={14+9*spread} height={lane?33+12*spread:39+21*spread} anchor={.5}
     {tint} alpha={alpha*.59} blendMode="add"/>
    <Graphics blendMode="add" draw={g=>drawFrontHead(g,spread,alpha,tint,lane)}/>
   </Container>
  {/each}
  {#if junction.impact||junction.afterglow}
   <Container label="pulseJunction" x={beam.path.first.x} y={beam.path.first.y}>
    <Sprite key="pulseImpactRim" anchor={.5} width={2*junction.radius} height={1.48*junction.radius}
     {tint} alpha={junction.afterglow*.80} blendMode="add"/>
    <Sprite key="pressureRing" anchor={.5} width={junction.radius*1.58} height={junction.radius*1.58}
     tint={0xfafdff} alpha={junction.impact*.56} blendMode="add"/>
   </Container>
  {/if}
 {/if}
 {#each marks as mark (cellKey(mark))}
  {#if !impacts.some(hit=>shotProgress>=hit.at&&cellKey(hit)===cellKey(mark))}
   <Container x={x(mark.reel)} y={y(mark.row)}>
    <Graphics x={-31} y={-25} draw={g=>panel(g,62,50,color(mark.modifier),mark.modifier.kind==='multiply')}/>
    <Text text={tag(mark.modifier)} anchor={.5} style={valueStyle(color(mark.modifier))}/>
   </Container>
  {/if}
 {/each}
 {#each impacts as hit (cellKey(hit))}
  {#if shotProgress>=hit.at}
  {@const t=clamp01((shotProgress-hit.at)/Math.min(.58,1-hit.at))}
  {@const spring=impactPose(t,Boolean(hit.before))}
  {@const shown=hit.before&&!spring.flip?hit.before:hit.after}
  {@const tint=mixColor(color(shown),DOUBLE,spring.flipFlash)}
  {@const driftX=Math.cos(hit.angle)*spring.recoil}
  {@const driftY=Math.sin(hit.angle)*spring.recoil}
  {@const contactGlow=(1-clamp01(t/.21))**1.6}
  <Container label={'pulseHit-'+hit.reel+'-'+hit.row} x={x(hit.reel)} y={y(hit.row)}>
   {#if !hit.before}
    <Sprite key={hit.asset} anchor={.5} x={12*driftX} y={-23*spring.lift+5*spring.press+10*driftY}
     width={hit.size*(1+.16*spring.press)} height={hit.size*(1-.22*spring.press)}
     rotation={.19*driftX} alpha={spring.symbolAlpha}/>
   {/if}
   <Graphics rotation={hit.angle} blendMode="add" draw={g=>drawContact(g,t,Boolean(hit.before),color(hit.after))}/>
   {#if hit.punch}
    {@const kind=hit.punch}
    <Graphics label="pulsePunchImpact" blendMode="add" draw={g=>drawPunchRim(g,t,kind)}/>
   {/if}
   {#if beam}
    {@const pass=beam.axis}
    <Graphics blendMode="add" draw={g=>drawCellEdge(g,t,pass,Boolean(hit.before),color(hit.after))}/>
   {/if}
   {#if contactGlow>.035}
    <Sprite key="contactSpark" anchor={.5} rotation={hit.angle} width={25+13*(1-contactGlow)}
     height={14+5*(1-contactGlow)} tint={color(hit.after)} alpha={contactGlow*.85} blendMode="add"/>
   {/if}
   <Container label={hit.before?"pulseDoublePlate":"pulseValuePlate"} x={6*driftX} y={-25*spring.lift+4*spring.press+5*driftY}
    scale={{x:spring.scaleX,y:spring.scaleY}} alpha={spring.numberAlpha}>
    <Graphics x={-31} y={-25} draw={g=>panel(g,62,50,tint,shown.kind==='multiply')}/>
    <Text text={tag(shown)} anchor={.5} style={valueStyle(tint,39+7*spring.flipFlash)}/>
   </Container>
   {#if spring.flipFlash>.02}
    <Graphics y={-25*spring.lift} blendMode="add" draw={g=>drawFlip(g,spring.flipFlash)}/>
   {/if}
  </Container>
  {/if}
 {/each}
 {#each flights as current (cellKey(current.from))}
  {@const progress=current.progress.current}
  <Graphics draw={g=>drawTrail(g,current.from,progress,color(current.modifier))}/>
  <Container x={flightX(current.from,progress)} y={flightY(current.from,progress)} scale={1-progress*.50}>
   <Graphics x={-31} y={-25} draw={g=>panel(g,62,50,color(current.modifier),current.modifier.kind==='multiply')}/>
   <Text text={tag(current.modifier)} anchor={.5} style={valueStyle(color(current.modifier))}/>
  </Container>
 {/each}
</BoardContainer>
