/** Electrical/liquid detail follows the actual skinned drawing, never its plate. */
import type { Graphics } from 'pixi.js';
import type { Point } from './meshRig';
import { gesture, winEnvelope } from './voltMotion';
import {objectPartPose} from './voltObjectActing';

export function drawVoltWinDetail(g:Graphics,symbol:string,t:number,duration:number,point:(x:number,y:number)=>Point){
 g.clear();
 const e=winEnvelope(t,duration);
 if(e<.001)return;
 const line=(points:Point[],color:number,alpha:number,width=1.5)=>{
  g.poly(points.map(([x,y])=>point(x,y)).flat(),false).stroke({color,alpha:Math.min(.95,e*alpha*1.3),width:width*1.45,cap:'round',join:'round'});
 };
 const bubble=(x:number,y:number,r:number,color:number,alpha:number)=>{
  const [px,py]=point(x,y);g.circle(px,py,r*1.2).stroke({color,alpha:Math.min(.9,e*alpha*1.2),width:1.35});
 };
 if(symbol==='H1'){
  // Oxygen rises around the levitating brain; the lid's two contacts converse.
  for(let i=0;i<5;i++){
   const u=((t/1000+i*.193)%1);bubble(99+(i%2)*54+Math.sin(t/230+i)*2,198-u*81,1.7+i%2,0x9efbe8,Math.sin(u*Math.PI)*.65);
  }
  const a=Math.max(0,gesture('H1',t));
  line([[106,45],[114,40+Math.sin(t/40)*3],[123,46],[133,39],[144,44]],0xcaffee,a*.75);
  return;
 }
 if(symbol==='H2'){
  // Two contact strikes, with short copper sparks falling from the switch.
  for(const strike of [333,600]){
   const age=(t-strike)/330;if(age<0||age>1)continue;
   for(let i=0;i<9;i++){
    const angle=-2.8+i*.32,v=32+i*5;
    const x=141+Math.cos(angle)*v*age,y=162+Math.sin(angle)*v*age+29*age*age;
    line([[x,y],[x+Math.cos(angle)*6*(1-age),y+Math.sin(angle)*6*(1-age)]],i%2?0xf5c518:0xcaffee,(1-age)*.9,1.7);
   }
  }
  return;
 }
 if(symbol==='H3'){
  // Swirling bubbles inside the liquid, then a tiny escaping vapour curl.
  for(let i=0;i<8;i++){
   const u=((t/850+i*.137)%1),x=107+(i%4)*13+Math.sin(t/170+i)*3;
   bubble(x,197-u*65,1.5+(i%3)*.65,0xb2ff9a,Math.sin(u*Math.PI)*.72);
  }
  const puff=Math.max(0,gesture('H3',t)),cork=objectPartPose('H3','cork',t,duration);
  line([[128,94],[124+Math.sin(t/180)*3,84],[131+Math.sin(t/200)*3,75],[128+cork.x*.25,65+cork.y*.15]],0xcaffdf,puff*.24,1.1);
  return;
 }
 if(symbol==='H4'){
  // The three painted cells fill in order. A short overload leaves the terminal.
  for(let bar=0;bar<3;bar++){
   const x=130+bar*15.5,y=115,charge=Math.max(0,Math.min(1,(t-200-bar*200)/150));
   g.poly([point(x,y),point(x+12,y),point(x+12,y+28),point(x,y+28)].flat()).fill({color:charge>0?0x9affee:0x12292d,alpha:e*(charge>0?.42:.74)});
  }
  if(t>700&&t<1150){
   const a=Math.sin((t-700)/450*Math.PI);
   const offset=objectPartPose('H4','terminal',t,duration).x;
   line([[234+offset,129],[240+offset,124+Math.sin(t/35)*3],[244+offset,132],[250+offset,126]],0xcaffee,a*.7,1.25);
  }
  return;
 }
 if(symbol==='W'){
  // Neck bolts short out and the hair stands charged while he laughs.
  for(const [cx,side]of [[84,-1],[172,1]]){
   const points:Point[]=[[cx,99]];
   for(let k=1;k<=4;k++)points.push([cx+side*k*4,99+Math.sin(k*2.6+t/70)*4]);
   line(points,0xcaffee,.65);
  }
  if(t>300&&t<900)for(let i=0;i<3;i++){
   const x=113+i*15;line([[x,30],[x-3,24],[x+2,18-(i%2)*4]],0xf5c518,.45);
  }
  return;
 }
 if(symbol==='S'){
  // Filaments grow from the charged nucleus and crawl across the glass.
  const charge=Math.max(0,gesture('S',t)),core=objectPartPose('S','nucleus',t,duration);
  for(let arc=0;arc<5;arc++){
   const a=arc*Math.PI*2/5+t/620,points:Point[]=[[128+core.x,101+core.y]];
   for(let k=1;k<=7;k++){
    const r=k*(7.7+charge*1.6),angle=a+Math.sin(k*2.7+t/100)*.13;
    points.push([128+Math.cos(angle)*r+core.x*(1-k/7),101+Math.sin(angle)*r+core.y*(1-k/7)]);
   }
   line(points,arc%2?0xe6b9ff:0xc9edff,.35+charge*.32,1.2+charge*.5);
  }
  return;
 }
 const paths:Record<string,Point[]>={
  L1:[[94,181],[128,74],[164,181]],
  L2:[[105,76],[105,181],[105,128],[158,78],[113,128],[162,181]],
  L3:[[154,175],[166,140],[156,91],[127,78],[101,94],[93,143],[107,175],[145,181],[167,193]],
  L4:[[106,82],[156,82],[146,158],[131,181],[108,174],[99,157]],
  L5:[[86,99],[102,82],[102,179],[150,180],[134,163],[134,100],[151,80],[170,101],[170,160],[151,181]],
 };
 const path=paths[symbol];if(!path)return;
 // A brief reflected current follows each letter's own silhouette.
 const f=Math.min(.999,Math.max(0,(t-200)/950))*(path.length-1),i=Math.floor(f),u=f-i;
 if(t>200&&t<1150){
  const [ax,ay]=path[i],[bx,by]=path[i+1];
  const x=ax+(bx-ax)*u,y=ay+(by-ay)*u,len=Math.hypot(bx-ax,by-ay);
  line([[x,y],[x+(bx-ax)/len*7,y+(by-ay)/len*7]],0xa6dcd8,.4,1.5);
 }
}
