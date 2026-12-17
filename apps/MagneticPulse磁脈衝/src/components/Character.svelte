<script lang="ts" module>
 import type { CastMove } from '../game/castMotion';
 import type { CastPoint } from '../game/castRig';
 export type EmitterEventCast =
  | {type:'castPlay';name:string;rate?:number;hold?:boolean;startedAt?:number;move?:CastMove;
    bindMuzzle?:(sample:(progress:number)=>CastPoint)=>void}
  | {type:'gauntletCharge';rise:number}
  | {type:'gauntletResolve';won:boolean;turbo:boolean;cancelled:boolean}
  | {type:'castAward';accentAt:number;turbo:boolean}
  | {type:'castClear';startedAt:number;contactAt:number;turbo:boolean;heavy:boolean;cold:boolean}
  | {type:'castInspect';name:string;time:number};
</script>
<script lang="ts">
 import { Container, Graphics, Sprite, Text } from 'pixi-svelte';
 import type { Graphics as PixiGraphics } from 'pixi.js';
 import { onDestroy, onMount } from 'svelte';
 import { stateBet } from 'state-shared';
 import { getContext } from '../game/context';
 import { PULSE_RELEASE, PULSE_TIMING, type PulseAxis } from '../game/pulseMotion';
 import { blendCastPose, CAST_AWARD_CONTACT, CAST_CLEAR_CONTACT, castVisorLevel, createCastMotion, idleCast, isCastCharge, isCastClear, isCastStrike, type CastPose } from '../game/castMotion';
 import { castCrouchPoint, castRig, type Layer } from '../game/castRig';
 import { BAR_FONT } from '../game/fonts';
 import { MAGNETIC_TITLE, magneticTitleAnchor, TITLE_LETTER_SPACING } from '../game/startupMotion';
 import CharacterBody from './CharacterBody.svelte';
 import { clamp01 } from '../game/symbolMotion';
 import { createVaporFill, vaporPuff } from '../game/vaporFx';
 import { drawSpark } from '../game/sparkFx';
 import { gauntletChargePose } from '../game/gauntletAnticipation';
 import { gauntletArcFrame } from '../game/gauntletElectric';

 const context=getContext();
 const {entryBoard,entryTitle}:{entryBoard?:number;entryTitle?:number}=$props();
 const layout=$derived(context.stateLayoutDerived.mainLayout());
 const portrait=$derived(context.stateLayoutDerived.layoutType()==='portrait');
 const board=$derived(context.stateGameDerived.boardLayout());
 const title=$derived(magneticTitleAnchor(layout.width,board,portrait));
 const role=$derived(context.stateGame.gameType==='freegame'?'supervisor':'operator');
 const rigScale=$derived((portrait?220:Math.min(375,layout.width*.254))/418);
 const px=$derived(portrait?layout.width*.28:Math.min(layout.width-28,board.x+board.width*board.scale*.5+164));
 const py=$derived(portrait?board.y-board.height*board.scale*.5-17:board.y+board.height*.44+23);
 const pace=(duration:number)=>stateBet.isTurbo?Math.round(duration*.46):duration;
 const pulseMoves:Record<string,{move:CastMove;duration:number;axis:PulseAxis}>={
  pulse_charge:{move:'charge',duration:PULSE_TIMING.charge,axis:'warm'},
  pulse_warm:{move:'warm',duration:PULSE_TIMING.shot,axis:'warm'},
  pulse_recharge:{move:'recharge',duration:PULSE_TIMING.recharge,axis:'cold'},
  pulse_cold:{move:'cold',duration:PULSE_TIMING.shot,axis:'cold'},
 };
 type Clip={start:number;length:number;sample:(time:number)=>CastPose;hold:boolean;move:CastMove;visorTone?:number;finished?:boolean};
 type VisorSignal={tone:number;level:number};
 const visorTones=[0x38ddff,0xffa339,0xe88aff];
 let lastVisorTone=-1;
 let visorSignal=$state.raw<VisorSignal>();
 let clip:Clip|null=null;
 let idleFrom:{pose:CastPose;at:number}|null=null;
 let inspected=false;
 let pose=$state(idleCast('operator',0));
 let axis=$state<PulseAxis>('warm');
 let gather=$state(-1), wind=$state(-1), reduceEffects=$state(false);
 let tease:{start:number;rise:number;finish?:{at:number;length:number;won:boolean;vent:boolean}}|undefined;
 let gauntletLight=$state.raw<ReturnType<typeof gauntletChargePose>>();
 let wake=$state<CastPoint[]>([]);
 const vapor=createVaporFill();
 onDestroy(()=>vapor.destroy());
 // In-game title: still most of the time, an electric sweep with a small lift every ~7 s,
 // a flash in the pulse colour when a beam fires, and a held bounce during big wins.
 let logoNow=$state(0), logoHitAt=$state(-1e9), logoAxis=$state<PulseAxis>('warm'), cheering=$state(false);
 const LOGO_PERIOD=7200, LOGO_SWEEP=900;
 // 12-12 overlays on top of whatever clip or idle is playing:
 // watch — lean toward the board with rising gauntlet charge while a reel teases a feature;
 // beat — a held big-win celebration keeps pumping on a ~104 BPM beat instead of freezing.
 let watch=$state(0), beat=$state(0);
 const teasing=$derived(context.stateGame.board.some(({reelState})=>reelState.anticipating&&reelState.motion!=='stopped'));
 $effect(()=>{
  if(teasing)context.eventEmitter.broadcast({type:'soundCue',cue:'tension'});
 });
 const shown=$derived(watch<.002&&beat<.002?pose:{
  ...pose,
  x:pose.x-11*watch,
  y:pose.y+5*watch-6*beat,
  torso:pose.torso-.07*watch-.03*beat,
  head:pose.head-.06*watch-.05*beat,
  shoulder:pose.shoulder+.08*watch+.22*beat,
  elbow:pose.elbow+.10*watch-.12*beat,
  energy:Math.min(1,pose.energy+.32*watch+.18*beat),
 });
 const rig=$derived(castRig(role,shown));
 const tint=$derived(axis==='warm'?0xffb253:0x70eaff);
 const equipmentLight=$derived(Math.min(1,.07+shown.energy*.68+shown.flash*.28+(axis==='cold'?.06:0)));
 const electric=$derived.by(()=>{
  if(gauntletLight)return gauntletLight;
  if(gather>=0){
   const base=gauntletChargePose(gather,1);
   return {...base,clock:logoNow/1000};
  }
  if(pose.flash<=.04)return;
  return {energy:pose.flash,contact:pose.flash,filament:pose.flash**.66,extent:1.1,escape:0,clock:logoNow/1000};
 });

 $effect(()=>{
  pose=idleCast(role,0);
  clip=null;
  idleFrom=null;
  inspected=false;
  gather=-1;
  wind=-1;
  wake=[];
  tease=undefined;
  gauntletLight=undefined;
  visorSignal=undefined;
 });

 function begin(move:CastMove,length:number,hold=false,start=performance.now()){
  const sample=createCastMotion(move,role,pose);
  let visorTone:number|undefined;
  if(isCastCharge(move)||isCastClear(move)||(isCastStrike(move)&&clip?.visorTone===undefined)){
   lastVisorTone=lastVisorTone<0?Math.floor(Math.random()*visorTones.length)
    :(lastVisorTone+1+Math.floor(Math.random()*(visorTones.length-1)))%visorTones.length;
   visorTone=visorTones[lastVisorTone];
  }else if(isCastStrike(move))visorTone=clip?.visorTone;
  clip={start,length,sample,hold,move,visorTone};
  visorSignal=visorTone===undefined?undefined:{tone:visorTone,level:castVisorLevel(move,0)};
  wake=isCastStrike(move)?Array.from({length:9},(_,i)=>castRig(role,sample(PULSE_RELEASE*i/8)).muzzle):[];
 }

 function play(name:string,rate=1,hold=false,startedAt?:number,move?:CastMove){
  if(reduceEffects&&(name==='react_chain'||name==='react_boost'))return;
  inspected=false;
  const wasCheering=cheering;
  cheering=hold&&name.startsWith('win_');
  if(cheering&&!wasCheering)context.eventEmitter.broadcast({type:'soundCue',cue:'castCheer'});
  const pulse=pulseMoves[name];
  if(pulse){
   axis=pulse.axis;
   begin(move??pulse.move,pace(pulse.duration),true,startedAt);
  }else if(name.startsWith('win_')||name==='fg_end'){
   axis=role==='supervisor'?'cold':'warm';
   begin('celebrate',pace(1080)/Math.max(1,rate),hold);
  }else if(name==='scan'){
   if(!reduceEffects)begin('scan',stateBet.isTurbo?410:790);
  }else if(name==='react_chain'||name==='react_boost'){
   axis=role==='supervisor'?'cold':'warm';
   begin(name==='react_boost'?'salute':'follow',pace(name==='react_boost'?720:590),false,startedAt);
  }else if(name.startsWith('react_')||name==='fg_trigger'){
   begin('react',pace(620)/Math.max(1,rate));
  }else{
   begin('recover',pace(280));
  }
 }

 onMount(()=>{
  let frame=0,lastIdle=-Infinity;
  const reduce=window.matchMedia('(prefers-reduced-motion: reduce)');
  const preference=()=>{reduceEffects=reduce.matches;};
  preference();
  reduce.addEventListener('change',preference);
  const tick=()=>{
   const now=performance.now();
   if(tease){
    const {start,rise,finish}=tease;
    const fade=finish?clamp01((now-finish.at)/finish.length):0;
    if(fade>=1){
     tease=undefined;
     gauntletLight=undefined;
    }else{
     gauntletLight=gauntletChargePose(now-start,rise,fade,finish?.won,finish?.vent);
    }
   }
   if(!reduce.matches&&now-logoNow>=33)logoNow=now;
   if(!reduce.matches){
    const want=teasing?.85+.06*Math.sin(now/65):0;
    watch+=(want-watch)*Math.min(1,16/(want>watch?150:280));
    const held=cheering&&clip?.move==='celebrate'&&clip.finished;
    beat=held?.5-.5*Math.cos(2*Math.PI*((now-clip!.start-clip!.length)/577)):beat*.85;
   }else{watch=0;beat=0;}
   if(!inspected){
    if(clip){
     const current=clip;
     const t=clamp01((now-current.start)/current.length);
     if(!current.finished){
      pose=current.sample(t);
      const strike=isCastStrike(current.move);
      const charging=isCastCharge(current.move);
      if(current.visorTone!==undefined){
       const level=castVisorLevel(current.move,t);
       visorSignal=level>.01?{tone:current.visorTone,level}:undefined;
      }
      gather=charging?t:strike&&t<PULSE_RELEASE?1:-1;
      wind=strike&&t>=PULSE_RELEASE&&t<.59?(t-PULSE_RELEASE)/.49:-1;
     }
     if(t===1){
      current.finished=true;
      if(!current.hold){
       clip=null;
       idleFrom={pose,at:now};
       if(current.move==='celebrate')begin('recover',pace(310));
      }
     }
    }else if(now-lastIdle>=12){
     lastIdle=now;
     const target=idleCast(role,reduce.matches?0:now);
     // Ease out of the last clip pose instead of snapping onto the breath cycle.
     const blend=idleFrom?Math.min(1,(now-idleFrom.at)/460):1;
     if(idleFrom&&blend<1){
      pose=blendCastPose(idleFrom.pose,target,blend*blend*(3-2*blend));
     }else{
      idleFrom=null;
      pose=target;
     }
    }
   }
   frame=requestAnimationFrame(tick);
  };
  frame=requestAnimationFrame(tick);
  return()=>{cancelAnimationFrame(frame);reduce.removeEventListener('change',preference);};
 });

 context.eventEmitter.subscribeOnMount({
  gauntletCharge:({rise})=>{
   tease={start:performance.now(),rise};
   visorSignal=undefined;
   if(!reduceEffects){
    const drawBack=createCastMotion('charge',role,pose);
    clip={start:tease.start,length:rise,sample:t=>drawBack(t*.57),hold:true,move:'recover'};
   }
  },
  gauntletResolve:({won,turbo,cancelled})=>{
   if(!tease)return;
   const vent=!won&&!cancelled;
   tease.finish={at:performance.now(),length:turbo?128:206,won,vent};
   if(!reduceEffects)begin(vent?'vent':'recover',vent?(turbo?221:354):(turbo?170:270));
  },
  castAward:({accentAt,turbo})=>{
   if(reduceEffects)return;
   const confirmed=tease?.finish?.won;
   axis=confirmed||role==='supervisor'?'cold':'warm';
   const length=turbo?194:388;
   begin(confirmed?'confirm':'claim',length,false,accentAt-length*CAST_AWARD_CONTACT);
  },
  castClear:({startedAt,contactAt,heavy,cold})=>{
   if(reduceEffects)return;
   axis=cold?'cold':'warm';
   begin(heavy?'clearDrive':'clearJab',(contactAt-startedAt)/CAST_CLEAR_CONTACT,false,startedAt);
  },
  castPlay:e=>{
   play(e.name,e.rate,e.hold,e.startedAt,e.move);
   const current=clip;
   const caster=role;
   if(e.bindMuzzle&&current&&isCastStrike(current.move)){
    e.bindMuzzle(progress=>{
     const {muzzle}=castRig(caster,current.sample(progress));
     return {
      x:board.pivot.x+(px+muzzle.x*rigScale-board.x)/board.scale,
      y:board.pivot.y+(py+muzzle.y*rigScale-board.y)/board.scale,
     };
    });
   }
  },
  boardFrameImpact:e=>{if(e.axis){logoAxis=e.axis;logoHitAt=performance.now();}},
  castInspect:e=>{
   play(e.name);
   if(clip){
    const progress=clamp01(e.time*1000/clip.length);
    pose=clip.sample(progress);
    if(clip.visorTone!==undefined)visorSignal={tone:clip.visorTone,level:castVisorLevel(clip.move,progress)};
    inspected=true;
   }
  },
 });

 function traceCoil(g:PixiGraphics,x:number,y:number,rx:number,ry:number,a:number,b:number){
  g.moveTo(x+Math.cos(a)*rx,y+Math.sin(a)*ry);
  for(let i=1;i<=15;i++){
   const angle=a+(b-a)*i/15;
   g.lineTo(x+Math.cos(angle)*rx,y+Math.sin(angle)*ry);
  }
  return g;
 }

 function drawPack(g:PixiGraphics,layer:Layer,light:number,flash:number,color:number,tech:boolean,crouch:number){
  g.clear();
  const x=(fraction:number)=>(fraction-layer.anchor.x)*layer.width;
  const y=(fraction:number)=>(fraction-layer.anchor.y)*layer.height;
  const cyan=0x80eeff;
  if(tech){
   const mount=castCrouchPoint('operator',.917,.188,crouch);
   const cx=x(mount.x),cy=y(mount.y),glow=light*.72;
   g.ellipse(cx,cy,13,24).fill({color,alpha:glow*.13});
   g.roundRect(cx-3,cy-11,6,22,2).fill({color:cyan,alpha:glow*.51});
   g.roundRect(cx-1,cy-8,2,16,1).fill({color:0xe9fdff,alpha:glow});
   g.ellipse(cx-5,cy+3,7,14).fill({color,alpha:flash*.11});
   return;
  }
  const rx=layer.width*.095,ry=layer.height*.087;
  for(let i=0;i<2;i++){
   const cx=x(i===0?.798:.825),cy=y(i===0?.132:.335);
   const sweep=light*(i===0?1:.78)+flash*(i===1?.2:0);
   traceCoil(g,cx,cy,rx,ry,-2.95,.47).stroke({width:11,color:cyan,alpha:sweep*.12});
   const angle=-2.93+sweep*1.6;
   traceCoil(g,cx,cy,rx,ry,angle,angle+.46+sweep*.83)
    .stroke({width:3.6,color,alpha:sweep*.72});
   traceCoil(g,cx,cy,rx,ry,angle+.075,angle+.39+sweep*.72)
    .stroke({width:1.4,color:0xeaffff,alpha:sweep*.91});
  }
 }

 // Lens outlines traced in head-texture coordinates keep the reflection inside the glass.
 const visors={
  operator:{base:0xa4f6ff,points:[[.075,.432],[.452,.352],[.482,.54],[.108,.645]]},
  supervisor:{base:0xe4b4ff,points:[[.19,.432],[.51,.332],[.712,.402],[.702,.448],[.497,.52],[.232,.578]]},
 } as const;
 function drawVisor(g:PixiGraphics,layer:Layer,tech:boolean,light:number,energy:number,flash:number,color:number,signal?:VisorSignal){
  g.clear();
  const visor=visors[tech?'operator':'supervisor'];
  const pts=visor.points.map(([fx,fy])=>[(fx-layer.anchor.x)*layer.width,(fy-layer.anchor.y)*layer.height] as const);
  const flat=pts.flat();
  const top=[pts[0],pts[tech?1:2]];
  const bottom=[pts.at(-1)!,pts[tech?2:3]];
  const lerp=(a:readonly number[],b:readonly number[],t:number)=>
   [a[0]+(b[0]-a[0])*t,a[1]+(b[1]-a[1])*t] as const;
  g.poly(flat).fill({color:visor.base,alpha:Math.min(.5,.05+light*.3)});
  if(signal&&signal.level>.01){
   g.poly(flat).fill({color:signal.tone,alpha:signal.level*.62});
   const corner=lerp(top[0],top[1],.58);
   const reflection=lerp(lerp(top[0],bottom[0],.30),lerp(top[1],bottom[1],.30),.47);
   g.poly([...top[0],...corner,...reflection,...lerp(top[0],bottom[0],.44)])
    .fill({color:0xf5fdff,alpha:signal.level*.22});
  }
  if(flash>.02)g.poly(flat).fill({color:0xfffbf1,alpha:flash*.28});
  if(energy>.18&&energy<.97){
   const s=(energy-.18)/.79;
   const [tx,ty]=lerp(top[0],top[1],s),[bx,by]=lerp(bottom[0],bottom[1],s);
   g.moveTo(tx,ty).lineTo(bx,by).stroke({color:signal?.tone??color,width:4.6,alpha:Math.sin(Math.PI*s)*.38});
   g.moveTo(tx,ty).lineTo(bx,by).stroke({color:0xffffff,width:1.6,alpha:Math.sin(Math.PI*s)*.67});
  }
 }

 function drawCuff(g:PixiGraphics,energy:number,flash:number,color:number){
  g.clear();
  const spread=10+energy*9+flash*3;
  for(let i=0;i<4;i++){
   g.ellipse(0,0,spread-i*2.4,(spread-i*2.4)*.65)
    .fill({color,alpha:energy*(.042+.032*i)});
  }
  g.moveTo(-5,-3).lineTo(-1,0).lineTo(5,-1).stroke({color,width:3,alpha:energy*.88});
  g.moveTo(-3,-3).lineTo(-1,-1).lineTo(3,-2)
   .stroke({color:0xfffbf2,width:1.4,alpha:energy*.42+flash*.51});
  if(energy<.29)return;
  for(let i=0;i<3;i++){
   const angle=i*2.1+energy*2.7;
   traceCoil(g,0,0,spread,spread*.72,angle,angle+.20+flash*.13)
    .stroke({color,width:1.6,alpha:(energy-.24)*.67});
  }
 }

 function drawChargeVapor(g:PixiGraphics,t:number,color:number){
  const fog=color===0xffb253?0xe2bd94:0xb1dce7;
  const gatherStrength=clamp01(t*4.8)*(1-.44*clamp01((t-.76)/.24));
  for(let i=0;i<7;i++){
   const a=i*2.399+t*1.22;
   const r=(72-48*t*t)+(i%3)*7;
   const px=Math.cos(a)*r,py=Math.sin(a)*r*.64-5;
   const spread=17+(i%3)*4-6*t;
   vaporPuff(g,vapor,px,py,spread*1.55,spread,fog,gatherStrength*(.29+(i%3)*.042));
   vaporPuff(g,vapor,px-5,py+3,spread*1.1,spread*.73,color,gatherStrength*.13);
  }
 }

 function drawWind(g:PixiGraphics,path:CastPoint[],t:number,color:number){
  if(path.length<3)return;
  const gust=(1-t)**2.2;
  const fog=color===0xffb253?0xe1c6a8:0xc0dce8;
  const origin=path[path.length-1];
  const trajectory=path[path.length-3];
  const direction=Math.atan2(origin.y-trajectory.y,origin.x-trajectory.x);
  for(let i=0;i<3;i++){
   const angle=direction+(i-1)*.36;
   const speed=62+i*13;
   drawSpark(g,origin.x,origin.y,{
    delay:i*.06,life:.65,vx:Math.cos(angle)*speed,vy:Math.sin(angle)*speed,gravity:19,
   },t,color,1.10,.96);
  }
  for(const [index,point] of path.entries()){
   if(!index)continue;
   const previous=path[index-1];
   const dx=point.x-previous.x,dy=point.y-previous.y;
   const length=Math.hypot(dx,dy);
   if(length<1)continue;
   const spread=12+t*25;
   const phase=index/(path.length-1);
   const weight=gust*Math.sin(phase*Math.PI*.90);
   for(const side of [-1,1]){
    const ox=-dy/length*spread*side,oy=dx/length*spread*side;
    const drift=oy-t*19;
    g.moveTo(previous.x+ox,previous.y+drift)
     .quadraticCurveTo(point.x+ox*1.12-dx*.5,point.y+drift-dy*.5,point.x+ox,point.y+drift)
     .stroke({color,width:1.2+phase*2.5,alpha:weight*.72,cap:'round'});
    if(index%2===0)vaporPuff(g,vapor,point.x+ox,point.y+drift,19+23*t,8+11*t,fog,weight*.58);
   }
  }
 }

 function drawMuzzle(g:PixiGraphics,flash:number,color:number){
  vaporPuff(g,vapor,0,2,23,17,color,flash*.60);
  g.ellipse(0,2,8+4*flash,4+3*flash).fill({color,alpha:flash*.47});
  g.circle(0,1,2+3*flash).fill({color:0xfff8e4,alpha:flash*.86});
 }

 const knuckleEdges={
  operator:[
   [.13,.822,.25,.822,.43,.780,.61,.717],
   [.17,.901,.31,.898,.52,.854,.68,.802],
   [.29,.950,.46,.946,.66,.909,.74,.857],
   [.277,.621,.433,.588,.617,.573,.797,.600],
  ],
  supervisor:[
   [.116,.833,.273,.840,.465,.845,.667,.854],
   [.107,.899,.273,.906,.431,.913,.602,.913],
   [.207,.943,.336,.953,.451,.946,.581,.943],
   [.304,.657,.399,.643,.539,.642,.669,.659],
  ],
 } as const;

 function drawKnuckles(g:PixiGraphics,layer:Layer,kind:typeof role,energy:number){
  for(const [index,edge] of knuckleEdges[kind].entries()){
   const live=clamp01((energy-index*.085)*1.32);
   if(live<=.02)continue;
   const x=(u:number)=>(u-layer.anchor.x)*layer.width;
   const y=(v:number)=>(v-layer.anchor.y)*layer.height;
   for(const [color,width,alpha] of [[0x39ccfa,4.2,.25],[0xd8faff,1.45,.77]] as const){
    g.moveTo(x(edge[0]),y(edge[1]));
    for(let i=2;i<edge.length;i+=2)g.lineTo(x(edge[i]),y(edge[i+1]));
    g.stroke({color,width,alpha:live*alpha,cap:'round',join:'round'});
   }
  }
 }

 function drawGauntletCharge(g:PixiGraphics,{energy,contact,filament,escape,clock,extent}:ReturnType<typeof gauntletChargePose>,
  angle:number,quiet:boolean,compact:boolean){
  g.clear();
  const blue=0x43d6ff,core=0xf7feff;
  const light=Math.min(1,energy+contact*.52);
  vaporPuff(g,vapor,-2,0,24,17,blue,light*.62);
  g.ellipse(-3,0,3.7+contact*3,2.2+contact*1.6).fill({color:core,alpha:light*.75});
  if(quiet)return;
  if(escape>0){
   for(let i=0;i<3;i++){
    const age=clamp01((escape-i*.11)/.68);
    if(age===0||age===1)continue;
    const alpha=Math.sin(Math.PI*age)*(1-age)*.81;
    const x=-5-(13+i*6)*age,y=3+(11-i*7)*age+16*age*age;
    g.moveTo(x+4*(1-age),y-2).lineTo(x,y)
     .stroke({color:i===0?core:blue,width:1.75-age,alpha,cap:'round'});
   }
  }
  if(filament<=.025)return;
  const scale=compact?1.28:1;
  for(const {spine,forks,alpha,minor} of gauntletArcFrame(filament,extent,clock,angle)){
   const glow=(minor?.66:1)*scale;
   g.moveTo(spine[0].x,spine[0].y);
   for(const p of spine.slice(1))g.lineTo(p.x,p.y);
   g.stroke({color:blue,width:4.4*glow,alpha:alpha*.30,cap:'round',join:'round'});
   for(let i=1;i<spine.length;i++){
    const from=spine[i-1],to=spine[i];
    const taper=1-(i-1)*.10;
    g.moveTo(from.x,from.y).lineTo(to.x,to.y)
     .stroke({color:i<6?core:0xa5efff,width:2.05*taper*glow,alpha:alpha*(.99-i*.046),cap:'round'});
   }
   for(const fork of forks){
    g.moveTo(fork[0].x,fork[0].y);
    for(const p of fork.slice(1))g.lineTo(p.x,p.y);
    g.stroke({color:0xa5efff,width:1.08*scale,alpha:alpha*.77,cap:'round',join:'round'});
   }
  }
 }

 // A short zig-zag of current that runs across the letters during the title sweep.
 function drawTitleArc(g:PixiGraphics,progress:number,size:number,color:number){
  g.clear();
  if(progress<0||progress>=1)return;
  const half=size*5.3;
  const head=-half+progress*half*2.25;
  const fade=Math.sin(Math.PI*progress);
  for(const [width,alpha,tone] of [[7,.22,color],[2.2,.95,0xffffff]] as const){
   g.moveTo(head-size*1.6,0);
   for(let i=1;i<=8;i++){
    const x=head-size*1.6+i*size*.2;
    const y=(i%2?-1:1)*size*(.12+.1*Math.sin(progress*40+i));
    g.lineTo(x,y);
   }
   g.stroke({color:tone,width,alpha:alpha*fade,cap:'round',join:'round'});
  }
  g.circle(head,0,size*.16).fill({color,alpha:.35*fade});
  g.circle(head,0,size*.06).fill({color:0xffffff,alpha:.9*fade});
 }
</script>

<Container x={px} y={py} scale={rigScale} alpha={entryBoard??1}>
 {@const footShift=shown.x*.35}
 {@const spread=role==='operator'?46:59}
 {@const ledge=!portrait}
 <Graphics draw={g=>{
  g.clear();
  if(ledge){
   const edge=spread+47;
   g.poly([-edge-6,2,-edge+10,-7,edge-9,-7,edge+7,3,edge+7,9,-edge-6,9])
    .fill(0x233943).stroke({color:0x0e202a,width:2});
   g.moveTo(-edge+2,3).lineTo(edge+4,3).stroke({color:0xa4b9bb,width:1.5,alpha:.63});
   g.poly([-edge+11,9,-edge+35,9,-edge+49,21,-edge+27,21]).fill(0x111c28);
   g.poly([edge-35,9,edge-10,9,edge-28,21,edge-49,21]).fill(0x111c28);
   g.moveTo(-edge+5,7).lineTo(-edge+31,7).stroke({color:0xffb362,width:1.8,alpha:.64});
   g.moveTo(edge-31,7).lineTo(edge+1,7).stroke({color:0x65dbf1,width:1.8,alpha:.61});
  }else{
   g.poly([-63,1,-54,-5,54,-5,63,1,56,5,-56,5]).fill({color:0x233945,alpha:.72});
   g.moveTo(-46,3).lineTo(46,3).stroke({color:0x73929b,width:1.3,alpha:.64});
  }
  g.ellipse(footShift+6,1,spread+35,5.3).fill({color:0x03080e,alpha:.44});
  for(const side of [-1,1])g.ellipse(footShift+side*spread,-1,25,3.4).fill({color:0x03070b,alpha:.49});
 }}/>
 {#if !reduceEffects&&wind>=0&&wake.length>2}
  {@const path=wake}
  {@const release=wind}
  {@const color=tint}
  {@const from=path[0]}
  {@const to=path[path.length-1]}
  <Sprite key="windRibbon" x={(to.x+from.x)*.5} y={(to.y+from.y)*.5-10*release}
   width={Math.hypot(to.x-from.x,to.y-from.y)*(.88+release*.30)}
   height={25+release*19} anchor={.5} rotation={Math.atan2(to.y-from.y,to.x-from.x)}
   tint={color} alpha={.48*(1-release)**2.2} blendMode="add"/>
  <Graphics draw={g=>drawWind(g,path,release,color)}/>
 {/if}
 {#if !reduceEffects&&gather>=0}
  {@const charge=gather}
  {@const color=tint}
  <Graphics x={rig.muzzle.x} y={rig.muzzle.y} rotation={rig.angle}
   draw={g=>drawChargeVapor(g,charge,color)}/>
 {/if}
 {#each rig.layers as layer (layer.name)}
  {#if layer.name==='body'}
   <CharacterBody {role} {layer} brace={pose.brace} crouch={pose.crouch}/>
  {:else}
  <Sprite key={'cast-'+role+'-'+layer.name} x={layer.x} y={layer.y}
   anchor={layer.anchor} width={layer.width} height={layer.height}
   rotation={layer.angle} skew={{x:layer.skew,y:0}}/>
  {/if}
  {#if layer.name==='body'}
   {@const light=equipmentLight}
   {@const flash=pose.flash}
   {@const color=tint}
   {@const tech=role==='operator'}
   {@const crouch=pose.crouch}
   <Graphics x={layer.x} y={layer.y} skew={{x:layer.skew,y:0}}
    draw={g=>drawPack(g,layer,light,flash,color,tech,crouch)}/>
  {:else if layer.name==='head'}
   {@const light=equipmentLight}
   {@const energy=shown.energy}
   {@const flash=pose.flash}
   {@const color=tint}
   {@const tech=role==='operator'}
   {@const signal=visorSignal}
   <Graphics x={layer.x} y={layer.y} rotation={layer.angle}
    draw={g=>drawVisor(g,layer,tech,light,energy,flash,color,signal)}/>
  {/if}
 {/each}
 {#if equipmentLight>.08}
  {@const light=equipmentLight}
  {@const flash=pose.flash}
  {@const color=tint}
  <Container x={rig.emitter.x} y={rig.emitter.y} rotation={rig.angle}>
   <Graphics draw={g=>drawCuff(g,light,flash,color)}/>
  </Container>
 {/if}
 {#if pose.flash>.02}
  {@const flash=pose.flash}
  {@const color=tint}
  <Container label="castMuzzleFlash" x={rig.muzzle.x} y={rig.muzzle.y} rotation={rig.angle}>
   <Graphics draw={g=>drawMuzzle(g,flash,color)}/>
  </Container>
 {/if}
 {#if electric}
  {@const current=electric}
  {@const quiet=reduceEffects}
  {@const compact=portrait}
  {@const angle=rig.angle}
  {@const hand=rig.gauntlet}
  {@const kind=role}
  <Graphics x={hand.x} y={hand.y} rotation={angle} blendMode="add"
   draw={g=>drawKnuckles(g,hand,kind,current.energy)}/>
  <Graphics label={gauntletLight?"gauntletAnticipation":"gauntletDischarge"} x={rig.muzzle.x} y={rig.muzzle.y}
   blendMode="add" draw={g=>drawGauntletCharge(g,current,angle,quiet,compact)}/>
 {/if}
</Container>
<Container>
{@const titleSize=title.fontSize}
{@const sweepAge=logoNow%LOGO_PERIOD}
{@const sweep=entryTitle===undefined&&gather<0&&wind<0&&sweepAge<LOGO_SWEEP?sweepAge/LOGO_SWEEP:-1}
{@const hit=Math.max(0,1-(logoNow-logoHitAt)/420)}
{@const cheer=cheering?Math.abs(Math.sin(logoNow/577*Math.PI)):0}
{@const lift=sweep>=0?Math.sin(Math.PI*Math.min(1,sweep/.55)):0}
{@const titleColor=role==='supervisor'?0xa6f5ff:0xffcb6b}
{@const arcProgress=sweep}
{@const arcSize=titleSize}
{@const sparkColor=logoHitAt>0&&hit>0?(logoAxis==='warm'?0xffb253:0x70eaff):(role==='supervisor'?0x70eaff:0xffb253)}
{@const arcColor=sparkColor}
<Container x={title.x} y={title.y-lift*4-cheer*5} alpha={entryTitle??1} scale={1+lift*.035+hit*.05+cheer*.04}>
 <Text text={MAGNETIC_TITLE} anchor={.5} style={{fontFamily:BAR_FONT,fontSize:titleSize,fontWeight:'1000',fontStyle:'italic',
  fill:titleColor,letterSpacing:TITLE_LETTER_SPACING,stroke:{color:0x111924,width:9},
  dropShadow:{color:0x070e19,blur:7,distance:4,alpha:.95}}}/>
 <Text text={MAGNETIC_TITLE} anchor={.5} alpha={Math.max(hit*.75,cheer*.25)} style={{fontFamily:BAR_FONT,fontSize:titleSize,fontWeight:'1000',fontStyle:'italic',
  fill:sparkColor,letterSpacing:TITLE_LETTER_SPACING,stroke:{color:0x111924,width:9}}}/>
 <Graphics draw={g=>drawTitleArc(g,arcProgress,arcSize,arcColor)}/>
</Container>
</Container>
