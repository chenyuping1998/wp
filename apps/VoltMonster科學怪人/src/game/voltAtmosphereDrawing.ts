/** Localised laboratory effects, in the same 1920×1080 registration as the artwork. */
import type {Graphics} from 'pixi.js';
import {VOLT_PROPS,propMotion,cableDisplacement,lampPoint,type VoltScene,type VoltProp} from './voltBackground';
type P=[number,number];
const clamp=(x:number)=>Math.max(0,Math.min(1,x));
const ease=(x:number)=>{const a=clamp(x);return a*a*(3-2*a)};
const hash=(x:number)=>{const a=Math.sin(x*127.17+13.4)*43758.5453;return a-Math.floor(a)};
export function discharge(t:number,seed:number,period=5200){
 const clock=t+seed*731,cycle=Math.floor(clock/period),wait=240+hash(cycle+seed)*720,duration=720+hash(cycle+seed+7)*560;
 const age=clock-cycle*period-wait,u=clamp(age/duration);
 const envelope=ease(age/95)*(1-ease((age-duration+260)/260));
 return{u,energy:envelope*(.84+.1*Math.sin(age/24)+.06*Math.sin(age/53)),cycle};
}
/** Endpoints are always on the metal, while the contour moves between them. */
export function filament(a:P,b:P,t:number,seed:number,bend=0,rough=4):P[]{
 const dx=b[0]-a[0],dy=b[1]-a[1],len=Math.hypot(dx,dy)||1,n=Math.max(8,Math.min(28,Math.ceil(len/8))),out:P[]=[];
 for(let i=0;i<=n;i++){
  const f=i/n,edge=Math.sin(Math.PI*f),jitter=(Math.sin(i*2.39+seed+t/47)*.65+Math.sin(i*5.13-seed-t/31)*.35)*rough;
  const offset=edge*(bend+jitter);out.push([a[0]+dx*f-dy/len*offset,a[1]+dy*f+dx/len*offset]);
 }
 out[0]=a;out[n]=b;return out;
}
const stroke=(g:Graphics,points:P[],color:number,alpha:number,width:number)=>{
 if(points.length>1&&alpha>.001)g.poly(points.flat(),false).stroke({width,color,alpha:clamp(alpha),cap:'round',join:'round'});
};
function arc(g:Graphics,points:P[],energy:number,thin=1){
 stroke(g,points,0x4ff0c8,energy*.07,9*thin);stroke(g,points,0x4ff0c8,energy*.30,3.1*thin);stroke(g,points,0xd9fff1,energy*.88,.95*thin);
}
function softLight(g:Graphics,x:number,y:number,r:number,color:number,alpha:number){
 for(let i=7;i>=1;i--)g.circle(x,y,r*i/7).fill({color,alpha:alpha*(1-i/9)/7});
}
export function stormLight(t:number){
 const phase=((t%29000)+29000)%29000;
 return .39*ease((phase-5040)/70)*(1-ease((phase-5170)/210))+.20*ease((phase-5480)/45)*(1-ease((phase-5550)/180));
}
function drawElectrical(g:Graphics,p:VoltProp,t:number,index:number){
 const pulse=discharge(t,index+1,p.motion==='arc'?4600:7100),power=pulse.energy;
 if(power<.008)return 0;
 if(p.texture==='voltElectrodes'){
  const v=.60-.45*ease(pulse.u),a:P=[p.x+p.w*(.12+.22*v),p.y+p.h*v],b:P=[p.x+p.w*(.88-.22*v),p.y+p.h*v];
  const points=filament(a,b,t,index,-6,4.8);arc(g,points,power);
  arc(g,filament(a,b,t+87,index+6,5,2.6),power*.44,.55);
  for(const point of [a,b])softLight(g,...point,9,0x4ff0c8,power*.30);
  return 2;
 }
 if(p.texture==='voltCoil'){
  const a:P=[p.x+p.w*.18,p.y+p.h*.075],b:P=[p.x+p.w*.82,p.y+p.h*.075];
  arc(g,filament(a,b,t,index,-p.h*(.045+.045*pulse.u),5),power,1.05);
  const tip:P=[p.x+p.w*.95,p.y+p.h*.18],ground:P=[p.x+p.w*.86,p.y+p.h*.75];
  arc(g,filament(tip,ground,t+41,index+3,-17,3.4),power*.44,.6);
  softLight(g,p.x+p.w*.5,p.y+p.h*.09,p.w*.28,0x4ff0c8,power*.13);return 2;
 }
 if(p.texture==='voltBattery'){
  const a:P=[p.x+p.w*.98,p.y+p.h*.45],b:P=[p.x+p.w*.91,p.y+p.h*.87];
  arc(g,filament(a,b,t,index,-6,2.5),power*.65,.8);return 1;
 }
 if(p.texture==='voltTubes'){
  // This exposed rack stays visible beside the reels, even with the large mascot.
  const a:P=[p.x+p.w*.91,p.y+p.h*.37],b:P=[p.x+p.w*.89,p.y+p.h*.82];
  arc(g,filament(a,b,t,index,-5,2.8),power*.72,.75);return 1;
 }
 if(p.id==='flywheel'){
  const a:P=[p.x+p.w*.56,p.y+p.h*.49],b:P=[p.x+p.w*.62,p.y+p.h*.57];
  arc(g,filament(a,b,t,index,-3,2.2),power*.7,.65);return 1;
 }
 if(p.texture==='voltCables'){
  // A short travelling packet follows the cable's sag, not a straight line across the room.
  const head=.13+.74*pulse.u,points:P[]=[];
  for(let i=0;i<15;i++){
   const u=Math.max(.13,head-.17)+Math.min(.17,head-.13)*i/14;
   points.push([p.x+p.w*u,p.y+p.h*(.22+.59*Math.sin(Math.PI*(u-.08)/.84))+cableDisplacement(p,t,u)+Math.sin(i*2.3+t/39)*1.2*Math.sin(Math.PI*i/14)]);
  }
  arc(g,points,power*.63,.65);return 1;
 }
 return 0;
}
export function drawVoltAtmosphere(g:Graphics,mode:VoltScene,t:number,win=0){
 g.clear();let filaments=0;
 for(const [index,p]of VOLT_PROPS[mode].entries()){
  const m=propMotion(p,t);filaments+=drawElectrical(g,p,t,index);
  if(p.texture==='voltLamp'){
   const [lx,ly]=lampPoint(p,t,p.w*.5,p.h*.93),cx=p.x+lx,cy=p.y+ly;
   softLight(g,cx,cy,29,0xffce87,.26+.04*m.light);
   stroke(g,[[cx-5,cy+2],[cx+5,cy+2]],0xffefd0,.28,1.2);
  }
  if(p.motion==='bubble'){
   for(let tube=0;tube<3;tube++)for(let k=0;k<3;k++){
    const u=((t/(3700+tube*710+k*420)+tube*.23+k*.33)%1),fade=Math.sin(Math.PI*u);
    const x=p.x+p.w*(.292+tube*.208)+Math.sin(u*5+tube+k)*1.9,y=p.y+p.h*(.70-u*.23);
    g.circle(x,y,1.1+u*.9).stroke({width:.85,color:[0xffbbdf,0xd3ffa3,0xbffff5][tube],alpha:fade*.62});
   }
   for(let tube=0;tube<3;tube++){
    const x=p.x+p.w*(.292+tube*.208),points:P[]=[];
    for(let i=0;i<=8;i++)points.push([x-12+3*i,p.y+p.h*.451+Math.sin(i*.7+t/690+tube)*.85]);
    stroke(g,points,[0xffadd9,0xccff98,0xb8fff5][tube],.30,.8);
   }
  }
  if(p.motion==='screen'){
   const x=p.x+p.w*.09,y=p.y+p.h*.29,w=p.w*.54,h=p.h*.49;
   for(let i=1;i<4;i++)stroke(g,[[x+w*i/4,y+2],[x+w*i/4,y+h-2]],0x4ff0c8,.07,.65);
   for(let i=1;i<3;i++)stroke(g,[[x+2,y+h*i/3],[x+w-2,y+h*i/3]],0x4ff0c8,.07,.65);
   const points:P[]=[];
   for(let i=0;i<=60;i++){const f=i/60,v=Math.sin(f*Math.PI*5-t/610)*.20+Math.sin(f*Math.PI*11-t/420)*.035;points.push([x+w*f,y+h*(.5+v)]);}
   stroke(g,points,0x4ff0c8,.12,4);stroke(g,points,0xa5ffe0,.77,1.1);
   const head=Math.floor(((t/2800)%1)*60);softLight(g,...points[head],3,0xe0fff3,.55);
  }
  if(p.motion==='needle'){
   const pressure=.75*Math.sin(t/4400)+.21*Math.sin(t/1900+.7),angle=-Math.PI*.65+pressure*.32+Math.sin(t/190)*.008+win*.055,cx=p.x+p.w*.5,cy=p.y+p.h*.5;
   const end:P=[cx+Math.cos(angle)*p.w*.32,cy+Math.sin(angle)*p.h*.32];
   stroke(g,[[cx+1,cy+2],[end[0]+1,end[1]+2]],0x081319,.65,3);stroke(g,[[cx,cy],end],0xe65b48,.98,2);
   g.circle(cx,cy,4).fill({color:0xc47a3a});g.circle(cx-1,cy-1,1.4).fill({color:0xf4c28e});
  }
  if(p.motion==='glow'){
   if(p.texture==='voltBeacon'){
    const cx=p.x+p.w*(.5+Math.sin(t/1200)*.17),cy=p.y+p.h*.36;
    softLight(g,cx,cy,p.w*.24,0xffbd5d,.3+.1*m.light);
    g.roundRect(cx-p.w*.025,cy-p.h*.12,p.w*.05,p.h*.22,2).fill({color:0xffe8a0,alpha:.18});
   }else if(p.texture==='voltIndicators')for(let k=0;k<3;k++){
    const a=.09+.20*(.5+.5*Math.sin(t/(1600+k*360)-k*1.7))+.08*win,x=p.x+p.w*(.204+k*.296),y=p.y+p.h*.5;
    softLight(g,x,y,p.h*.25,[0xe2483d,0xf5c518,0x4ff0c8][k],a);g.circle(x,y,p.h*.12).fill({color:[0xffb1a5,0xffe58b,0xbaffec][k],alpha:a});
   }else for(let k=0;k<3;k++){
    const charge=((t/2300+(p.phase??0))%4),on=charge>k+.25;
    g.roundRect(p.x+p.w*(.515+k*.073),p.y+p.h*.405,p.w*.049,p.h*.21,2).fill({color:on?0xa4ffe5:0x072e32,alpha:on?.20:.58});
   }
  }
 }
 // The window's lightning is the Blender sequence in VoltAtmosphere.svelte (game/voltStorm.ts) now.
 return{filaments};
}
