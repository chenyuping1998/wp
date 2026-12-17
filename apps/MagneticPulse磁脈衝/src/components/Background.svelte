<script lang="ts">
 import { onMount, onDestroy } from 'svelte';
 import { Container, Graphics, Sprite } from 'pixi-svelte';
 import type { Graphics as PixiGraphics } from 'pixi.js';
 import { MainContainer } from 'components-layout';
 import { stateBet } from 'state-shared';
 import { getContext } from '../game/context';
 import { PULSE_TIMING } from '../game/pulseMotion';
 import { sceneDrive, type SceneBeat, type SceneChannel } from '../game/sceneMotion';
 import { createVaporFill, vaporPuff } from '../game/vaporFx';
 const context = getContext();
 const vapor=createVaporFill();
 onDestroy(()=>vapor.destroy());
 const canvas = $derived(context.stateLayoutDerived.canvasSizes());
 const layout = $derived(context.stateLayoutDerived.mainLayout());
 const board = $derived(context.stateGameDerived.boardLayout());
 const free = $derived(context.stateGame.gameType==='freegame');
 const width = $derived(Math.max(canvas.width,canvas.height*16/9));
 const compact=$derived(layout.width/layout.height<1.36 || canvas.width/canvas.height<1.41);
 let t=$state(0), reduced=$state(false);
 let channels=$state<Record<'warm'|'cold',SceneChannel>>({warm:{},cold:{}});
 let landing=$state<(SceneBeat&{reel:number})>();
 const idleDrive=sceneDrive(0,{});
 const left=$derived(reduced?idleDrive:sceneDrive(t,channels.warm,landing&&{at:landing.at,power:landing.power*(landing.reel<3?1:.48)},stateBet.isTurbo));
 const right=$derived(reduced?idleDrive:sceneDrive(t,channels.cold,landing&&{at:landing.at,power:landing.power*(landing.reel>=3?1:.48)},stateBet.isTurbo));
 type Drive=ReturnType<typeof sceneDrive>;
 const stamp=()=>performance.now()/1000;
 context.eventEmitter.subscribeOnMount({
  castPlay:e=>{
   const axis=e.name==='pulse_charge'?'warm':e.name==='pulse_recharge'?'cold':null;
   if(!axis)return;
   const duration=(axis==='warm'?PULSE_TIMING.charge:PULSE_TIMING.recharge)*(stateBet.isTurbo?.46:1)/1000;
   channels[axis].charge={at:e.startedAt===undefined?stamp():e.startedAt/1000,duration};
  },
  boardFrameImpact:e=>{
   if(!e.axis)return;
   channels[e.axis]={shot:{at:stamp(),power:e.strength??.6}};
  },
  sceneRefill:e=>landing={at:stamp(),power:e.strength,reel:e.reel},
  soundReset:()=>{channels={warm:{},cold:{}};landing=undefined;},
 });
 onMount(()=>{
  const media=matchMedia('(prefers-reduced-motion: reduce)');
  const change=()=>{reduced=media.matches;};
  change();
  media.addEventListener('change',change);
  let raf=0;
  const tick=(now:number)=>{
   const time=now/1000;
   const active=Object.values(channels).some(({shot,charge})=>time-(shot?.at??-10)<.59||time-(charge?.at??-10)<(charge?.duration??0)+.14)
    ||time-(landing?.at??-10)<.47;
   if(!reduced&&time-t>=(active ? .015 : .032))t=time;
   raf=requestAnimationFrame(tick);
  };
  raf=requestAnimationFrame(tick);
  return()=>{cancelAnimationFrame(raf);media.removeEventListener('change',change);};
 });

 // Repeating 0..1 phase with a per-element offset.
 const cycle=(time:number,period:number,offset=0)=>(((time/period+offset)%1)+1)%1;

 function glow(g:PixiGraphics,x:number,y:number,w:number,h:number,color:number,power:number){
  for(let level=4;level>=1;level--){
   const radius=.48+level*.19;
   g.ellipse(x,y,w*radius,h*radius).fill({color,alpha:power*(.018+.009*(4-level))});
  }
 }

 // Ink Studio Beacon halation composition, adapted to local emissive art in Pixi.
 function beaconHalo(g:PixiGraphics,x:number,y:number,w:number,h:number,tint:number,base:number,drive:Drive,landingResponse=0){
  const {winding,flash,bloom,exhaust}=drive;
  const spread=1+.24*bloom;
  const glow=base*.20+winding*.13+bloom*.23+exhaust*landingResponse;
  const core=base*.11+winding*.19+flash*.40;
  vaporPuff(g,vapor,x,y,w*spread,h*spread,tint,Math.min(.44,glow));
  vaporPuff(g,vapor,x,y,w*.39,h*.42,tint,Math.min(.42,core));
  vaporPuff(g,vapor,x,y,w*.23,h*.26,0xf6fbff,flash*.25);
 }

 function blowOff(g:PixiGraphics,cx:number,cy:number,size:number,direction:number,color:number,drive:Drive){
  if(drive.exhaust<.03)return;
  const p=drive.release;
  for(let i=0;i<3;i++){
   const x=cx+direction*size*p*(.85+i*.23);
   const y=cy-size*p*(.55+i*.18)+size*(i-1)*.10;
   vaporPuff(g,vapor,x,y,size*(.23+p*.39),size*(.10+p*.21),0xc3d6da,drive.exhaust*(.42-i*.09));
   g.moveTo(x-direction*size*.18,y+size*.045).quadraticCurveTo(x,y,x+direction*size*.23,y-size*.043)
    .stroke({color,width:1.8,alpha:drive.exhaust*(1-p)*.46,cap:'round'});
  }
 }

 // Portrait: the side machinery is cropped away, so a pair of vents under the board answers the pulses.
 function vents(g:PixiGraphics,x:number,y:number,size:number,color:number,age:number,drive:Drive,side:number){
  const kick=drive.strike+drive.exhaust*.85;
  g.roundRect(x-size*.66,y-size*.23,size*1.32,size*.46,size*.07)
   .fill({color:0x0f2733,alpha:.90}).stroke({color:0x425467,width:2,alpha:.84});
  beaconHalo(g,x,y,size*.86,size*.41,color,.34,drive,.075);
  for(let i=0;i<4;i++){
   const px=x+(i-1.5)*size*.26;
   const light=.28+.24*Math.cos(age*2.4-i*.9)+kick*.45+drive.winding*.28;
   g.roundRect(px-size*.064,y-size*.11,size*.128,size*.22,3).fill({color,alpha:light});
   glow(g,px,y,size*.26,size*.31,color,light*.67);
  }
  const lift=(.16+.30*drive.winding+.54*kick)*size;
  const shutterY=y-size*.09-lift;
  g.moveTo(x-size*.59,shutterY).lineTo(x+size*.59,shutterY)
   .stroke({color:0x476270,width:size*.086,alpha:.84,cap:'round'});
  g.moveTo(x-size*.54,shutterY-size*.027).lineTo(x+size*.54,shutterY-size*.027)
   .stroke({color,width:size*.025,alpha:.22+kick*.59,cap:'round'});
  if(reduced)return;
  blowOff(g,x,y-size*.12,size,-side,color,drive);
  for(let i=0;i<5;i++){
   const p=cycle(age,2.8,i*.20);
   const dx=(i-2)*size*.17-side*p*size*(.81+kick*.46)+Math.sin(age*1.8+i)*size*.13;
   const py=y-p*size*.88;
   const density=Math.sin(p*Math.PI)*(.30+kick*.22);
   vaporPuff(g,vapor,x+dx,py,size*(.23+p*.42),size*(.13+.20*p),0xc7dce8,density);
   vaporPuff(g,vapor,x+dx-side*size*.10,py-3,size*(.18+p*.38),size*(.12+.16*p),color,density*.60);
  }
 }

 function drawPortrait(g:PixiGraphics,age:number,west:Drive,east:Drive,cool:boolean){
  g.clear();
  const {width:w,height:h}=layout;
  const clock=reduced?0:age;
  const warm=cool?0x67ebff:0xffae58;
  const cold=cool?0xf067cc:0x63e6ff;
  const y=board.y+board.height*board.scale*.5+h*.066;
  vents(g,w*.12,y,w*.085,warm,clock,west,1);
  vents(g,w*.88,y,w*.085,cold,clock+1.3,east,-1);
  for(const side of [-1,1]){
   const x=side<0?w*.057:w*.943;
   const tint=side<0?warm:cold;
   const top=board.y+board.height*board.scale*.5+h*.020;
   const span=h*.050;
   for(let i=0;i<3;i++){
    const p=cycle(clock,2.25,i*.33+(side<0?0:.47));
    const py=top+p*span;
    g.moveTo(x,py).lineTo(x+side*7,py+7).lineTo(x+side*7,py+14)
     .stroke({color:tint,width:2.1,alpha:Math.sin(p*Math.PI)*.37,cap:'round'});
   }
  }
 }

 // Landscape: everything is placed in fractions of the painting, measured from its light sources,
 // so the motion sits on the reactor, coils and lamps that are actually drawn there.
 type Art={x:(f:number)=>number;y:(f:number)=>number;w:number;h:number};
 function steam(g:PixiGraphics,a:Art,fx:number,fy:number,clock:number,color:number,power:number,offset:number){
  for(let i=0;i<6;i++){
   const p=cycle(clock,4.4,offset+i/6);
   const lean=fx<.5?-1:1;
   const x=a.x(fx)+Math.sin(clock*.76+i*1.9)*a.w*.009+lean*p*a.w*.027;
   const y=a.y(fy)-p*a.h*.19;
   const opacity=Math.sin(p*Math.PI)*power;
   vaporPuff(g,vapor,x,y,a.w*(.020+.027*p),a.h*(.021+.047*p),0xc5d5de,opacity*.39);
   vaporPuff(g,vapor,x-lean*a.w*.007,y+a.h*.009,a.w*(.019+.029*p),a.h*(.014+.030*p),color,opacity*.24);
  }
 }

 function machineFlow(g:PixiGraphics,a:Art,fx:number,fy:number,radius:number,clock:number,color:number,boost:number){
  const cx=a.x(fx),cy=a.y(fy),r=a.h*radius;
  for(let i=0;i<3;i++){
   const first=clock*.71+i*Math.PI*2/3;
   g.moveTo(cx+Math.cos(first)*r,cy+Math.sin(first)*r);
   for(let step=1;step<=7;step++){
    const angle=first+step*.073;
    g.lineTo(cx+Math.cos(angle)*r,cy+Math.sin(angle)*r);
   }
   g.stroke({color,width:2.5,alpha:.25+boost*.35,cap:'round'});
  }
 }

 function hydraulicLift(g:PixiGraphics,a:Art,fx:number,fy:number,drive:Drive,clock:number,tint:number){
  const x=a.x(fx),base=a.y(fy),unit=a.h;
  const rest=(.018+.004*Math.sin(clock*2.3))*unit;
  const length=rest+unit*(.036*drive.winding+.018*drive.strike+.024*drive.exhaust);
  const tip=base-length;
  const cylinder=unit*.0125;
  g.roundRect(x-cylinder*.48,tip,cylinder*.96,length+unit*.016,3)
   .fill(0x27404b).stroke({color:0x081822,width:2});
  g.moveTo(x-cylinder*.21,tip+3).lineTo(x-cylinder*.21,base+3)
   .stroke({color:0x95a5a2,width:unit*.0024,alpha:.80});
  g.roundRect(x-cylinder*.9,base,cylinder*1.8,unit*.022,3)
   .fill(0x162831).stroke({color:0x50636b,width:1.6});
  g.roundRect(x-cylinder*.71,tip-4,cylinder*1.42,7,2)
   .fill(0x355663).stroke({color:tint,width:1.4,alpha:.47+drive.strike*.43});
  glow(g,x,tip,cylinder*1.4,unit*.012,tint,drive.strike+drive.exhaust*.7);
 }

 function drawReactorDeck(g:PixiGraphics,a:Art,clock:number,west:Drive,east:Drive){
  const warm=0xffae58,cold=0x63e6ff;
  const warmKick=west.strike+west.winding*.54;
  const coldKick=east.strike+east.winding*.54;
  // Reactor core: a slow breath with light spokes turning over the disc.
  const cx=a.x(.087),cy=a.y(.458);
  const breath=.49+.10*Math.sin(clock*1.3);
  beaconHalo(g,cx,cy,a.w*.065,a.h*.13,warm,breath,west);
  for(let i=0;i<3;i++){
   const angle=clock*.42+i*Math.PI*2/3;
   const r=a.h*.085;
   g.moveTo(cx,cy).lineTo(cx+Math.cos(angle-.12)*r,cy+Math.sin(angle-.12)*r)
    .lineTo(cx+Math.cos(angle+.12)*r,cy+Math.sin(angle+.12)*r).closePath()
    .fill({color:0xffe2a8,alpha:.07+warmKick*.12});
  }
  machineFlow(g,a,.087,.458,.094,clock,0xffe1a7,warmKick);
  // Energy runs down the rod and sparks off the tip now and then.
  const rodA=a.x(.105),rodB=a.x(.162),rodY=a.y(.462);
  const collarX=rodA+(rodB-rodA)*(.17+.57*west.winding+.14*west.strike);
  g.roundRect(collarX-6,rodY-a.h*.014,12,a.h*.028,3)
   .fill(0x885e32).stroke({color:0x382721,width:1.3});
  g.moveTo(collarX-2.3,rodY-a.h*.010).lineTo(collarX-2.3,rodY+a.h*.010)
   .stroke({color:0xffd698,width:1.8,alpha:.56+west.winding*.36});
  for(let i=0;i<4;i++){
   const p=cycle(clock,1.15,i*.25);
   const x=rodA+(rodB-rodA)*p;
   g.circle(x,rodY,a.h*.004*(1+warmKick)).fill({color:0xfff2cf,alpha:Math.sin(p*Math.PI)*(.55+warmKick*.4)});
  }
  const spark=cycle(clock,4.6,.3);
  if(spark<.16||warmKick>.2){
   const p=warmKick>.2?1-warmKick:spark/.16;
   for(let i=0;i<5;i++){
    const angle=-.9+i*.45+Math.sin(i*3.1)*.2;
    const d=a.h*(.01+.05*p);
    const sx=rodB+Math.cos(angle)*d,sy=rodY+Math.sin(angle)*d+a.h*.03*p*p;
    g.moveTo(sx-Math.cos(angle)*a.h*.012,sy-Math.sin(angle)*a.h*.012).lineTo(sx,sy)
     .stroke({color:i%2?0xffd27b:0xfff6dd,width:1.6,alpha:(1-p)*.9});
   }
   glow(g,rodB,rodY,a.w*.014,a.h*.026,warm,(1-p)*.9);
  }
  // Ceiling lamp: light cone that flickers, with dust drifting through it.
  const flicker=.7+.12*Math.sin(clock*7.3)*Math.sin(clock*2.1)+(cycle(clock,6.4)<.03?-.35:0);
  const lx=a.x(.06),ly=a.y(.06);
  g.moveTo(lx-a.w*.01,ly).lineTo(lx+a.w*.01,ly).lineTo(lx+a.w*.075,a.y(.34)).lineTo(lx-a.w*.045,a.y(.34)).closePath()
   .fill({color:0xffd895,alpha:.045*flicker});
  for(let i=0;i<9;i++){
   const p=cycle(clock,11+i*1.3,i*.13);
   const x=lx+(Math.sin(i*2.7)*.5+.2)*a.w*.05+Math.sin(clock*.5+i)*a.w*.004;
   const y=ly+a.h*(.04+p*.28);
   g.circle(x,y,1.4+(i%3)*.5).fill({color:0xfff0cc,alpha:Math.sin(p*Math.PI)*.42*flicker});
  }
  // Coils on the right: rings of charge climb each coil.
  for(const [fy,offset] of [[.316,0],[.61,.45]] as const){
   const x=a.x(.944),top=a.y(fy-.06),bottom=a.y(fy+.06);
   beaconHalo(g,x,(top+bottom)/2,a.w*.031,a.h*.09,cold,.35+.08*Math.sin(clock*1.8+offset*6),east);
   for(let i=0;i<2;i++){
    const p=cycle(clock,1.9,offset+i*.5);
    const y=bottom+(top-bottom)*p;
    g.ellipse(x,y,a.w*.03,a.h*.009).stroke({color:0xc9fbff,width:2,alpha:Math.sin(p*Math.PI)*(.55+coldKick*.4)});
   }
   const lift=cycle(clock,2.7,offset+.24);
   const y=bottom+(top-bottom)*lift;
   vaporPuff(g,vapor,x,y,a.w*.034,a.h*.024,cold,Math.sin(lift*Math.PI)*(.37+coldKick*.31));
   g.moveTo(x-a.w*.021,y+2).quadraticCurveTo(x,y+a.h*.015,x+a.w*.021,y)
    .stroke({color:cold,width:2.5,alpha:Math.sin(lift*Math.PI)*.65,cap:'round'});
  }
  // Floor grates at the sides breathe a little steam.
  hydraulicLift(g,a,.958,.784,east,clock,cold);
  steam(g,a,.15,.93,clock,warm,.55+warmKick*.45+west.exhaust*1.05,0);
  steam(g,a,.86,.93,clock,cold,.5+coldKick*.45+east.exhaust*1.05,.4);
  blowOff(g,a.x(.15),a.y(.93),a.h*.081,-1,warm,west);
  blowOff(g,a.x(.86),a.y(.93),a.h*.081,1,cold,east);
 }

 function drawCoolantDeck(g:PixiGraphics,a:Art,clock:number,west:Drive,east:Drive){
  const cyan=0x67ebff,pink=0xf067cc;
  const warmKick=west.strike+west.winding*.54;
  const coldKick=east.strike+east.winding*.54;
  // Toroid coils: a bright band runs around each ring.
  for(const [fy,offset] of [[.36,0],[.58,.37]] as const){
   const x=a.x(.07),y=a.y(fy)-a.h*.012*west.winding,rx=a.w*.062,ry=a.h*.05;
   beaconHalo(g,x,y,rx*1.2,ry*2.2,cyan,.4+.08*Math.sin(clock*1.5+offset*5),west);
   const angle=cycle(clock,2.6,offset)*Math.PI*2;
   const front=Math.sin(angle)>0;
   g.moveTo(x+Math.cos(angle-.35)*rx,y+Math.sin(angle-.35)*ry);
   for(let k=1;k<=8;k++){
    const t2=angle-.35+.7*k/8;
    g.lineTo(x+Math.cos(t2)*rx,y+Math.sin(t2)*ry);
   }
   g.stroke({color:0xe2feff,width:front?3:2,alpha:front?.75:.3});
  }
  // Coolant tubes: bubbles rise inside the glass.
  const tubes=[[.161,.08,.18],[.201,.165,.298],[.972,.29,.474],[.928,.338,.506]] as const;
  tubes.forEach(([fx,ft,fb],index)=>{
   for(let i=0;i<5;i++){
    const p=cycle(clock,2.4+index*.3,i*.2+index*.13);
    const x=a.x(fx)+Math.sin(clock*2+i*2.1)*a.w*.003;
    const y=a.y(fb)+(a.y(ft)-a.y(fb))*p;
    g.circle(x,y,1.5+(i%3)*.7).stroke({color:0xeaffff,width:1,alpha:Math.sin(p*Math.PI)*.8});
   }
  });
  // Warning lamps on the right turn like beacons.
  for(const [fx,fy,size,offset] of [[.969,.08,.03,0],[.866,.27,.045,.5]] as const){
   const sweep=.5+.5*Math.cos(cycle(clock,1.7,offset)*Math.PI*2);
   beaconHalo(g,a.x(fx),a.y(fy),a.w*size,a.h*size*1.6,pink,.24+sweep*.30,east);
  }
  // Coolant vapour rolling off the bottom-left machinery.
  hydraulicLift(g,a,.947,.775,east,clock,pink);
  steam(g,a,.18,.74,clock,cyan,.6+warmKick*.5+west.exhaust*.94,0);
  steam(g,a,.03,.69,clock,cyan,.45,.5);
  steam(g,a,.91,.81,clock,pink,.54+coldKick*.38+east.exhaust*.94,.62);
  blowOff(g,a.x(.18),a.y(.74),a.h*.081,-1,cyan,west);
  blowOff(g,a.x(.91),a.y(.81),a.h*.081,1,pink,east);
 }

 function drawScene(g:PixiGraphics,age:number,west:Drive,east:Drive,cool:boolean,
  cw:number,ch:number,artW:number){
  g.clear();
  const artH=artW*9/16;
  const a:Art={x:f=>cw*.5+(f-.5)*artW,y:f=>ch*.5+(f-.5)*artH,w:artW,h:artH};
  const clock=reduced?0:age;
  if(cool)drawCoolantDeck(g,a,clock,west,east);
  else drawReactorDeck(g,a,clock,west,east);
 }
</script>
<Sprite key={free?'mgBgFree':'mgBgBase'} x={canvas.width*.5} y={canvas.height*.5} anchor={.5} {width} height={width*9/16}/>
<!-- Both layers stay mounted (a late-mounted {#if} child would render above the board); the unused one clears. -->
<MainContainer>
 {@const frame=t}
 {@const west=left}
 {@const east=right}
 {@const blue=free}
 {@const on=compact}
 <Graphics draw={g=>{if(on)drawPortrait(g,frame,west,east,blue);else g.clear();}}/>
</MainContainer>
<Container>
 {@const frame=t}
 {@const west=left}
 {@const east=right}
 {@const blue=free}
 {@const on=!compact}
 {@const cw=canvas.width}
 {@const ch=canvas.height}
 {@const artW=width}
 <Graphics draw={g=>{if(on)drawScene(g,frame,west,east,blue,cw,ch,artW);else g.clear();}}/>
</Container>
