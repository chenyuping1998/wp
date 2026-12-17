import type { Graphics } from 'pixi.js';
import { SYMBOL_WIN, type WinPose } from './symbolWinMotion';
import { clamp01 } from './symbolMotion';
import type { SymbolName } from './types';

function arc(g:Graphics,x:number,y:number,r:number,start:number,sweep:number,color:number,alpha:number,width:number){
 g.moveTo(x+Math.cos(start)*r,y+Math.sin(start)*r)
  .arc(x,y,r,start,start+sweep).stroke({color,alpha,width,cap:'round'});
}

export function drawSymbolWin(g:Graphics,name:SymbolName,size:number,t:number,pose:WinPose){
 const energy=pose.energy;
 if(energy<.015)return;
 const c=SYMBOL_WIN[name].color;
 const u=size*.01;
 switch(name){
  case 'H1':
   g.circle(0,3*u,(9+energy*7)*u).fill({color:c,alpha:energy*.33});
   g.circle(0,3*u,(11+pose.detail*5)*u).stroke({color:0xffedd0,alpha:energy*.86,width:1.55*u});
   for(const a of [-Math.PI/2,Math.PI/6,5*Math.PI/6]){
    const x=Math.cos(a),y=Math.sin(a);
    g.moveTo(x*18*u,(y*18+3)*u).lineTo(x*(31+energy*6)*u,(y*(31+energy*6)+3)*u)
     .stroke({color:c,alpha:energy*.62,width:3.9*u,cap:'round'});
    g.circle(x*27*u,(y*27+3)*u,1.65*u).fill({color:0xfff5e0,alpha:energy*.98});
    arc(g,0,3*u,(21+pose.detail*8)*u,a-.21,.42,c,energy*.71,2.6*u);
   }
   break;
  case 'H2':
   g.roundRect(-7*u,21*u,14*u,4*u,1.6*u).fill({color:c,alpha:energy*.95});
   if(pose.detail<0){
    arc(g,-3*u,4*u,38*u,-1.27+pose.detail,.53,c,energy*.74,2.4*u);
    arc(g,-3*u,4*u,34*u,-1.30+pose.detail,.42,0xecfdff,energy*.82,1.2*u);
   }else{
    g.moveTo(-11*u,16*u).lineTo(-17*u,21*u).lineTo(-20*u,17*u).stroke({color:c,alpha:energy*.86,width:1.55*u});
    g.moveTo(11*u,16*u).lineTo(17*u,21*u).lineTo(20*u,17*u).stroke({color:c,alpha:energy*.86,width:1.55*u});
    const latch=clamp01((t-.50)/.105);
    const returnGlint=Math.sin(Math.PI*latch)*energy;
    for(const side of [-1,1]){
     const x=side*(17+9*latch)*u;
     g.moveTo(x,21*u).lineTo(x+side*5*u,(18-3*latch)*u)
      .stroke({color:0xeaffff,width:1.5*u,alpha:returnGlint,cap:'round'});
    }
   }
   break;
  case 'H3':
   for(const side of [0,Math.PI]){
    arc(g,0,0,34*u,side-pose.detail,.84,c,energy*.74,2.9*u);
    const a=side-pose.detail+.84;
    g.circle(Math.cos(a)*34*u,Math.sin(a)*34*u,2.8*u).fill({color:0xffeaf9,alpha:energy*.8});
   }
   g.circle(0,0,9*u).stroke({color:c,alpha:energy*.86,width:2*u});
   g.ellipse(0,0,19*u,6*u).stroke({color:0xffe5f4,alpha:energy*.61,width:1.55*u});
   break;
  case 'H4':
   for(let i=0;i<3;i++){
    const a=pose.turn+i*Math.PI*2/3;
    arc(g,0,0,(34+i*2)*u,a,.63+energy*.60,c,energy*.48,3.6*u);
    arc(g,0,0,(34+i*2)*u,a+.28,.55,0xf1ffff,energy*.8,1.4*u);
   }
   break;
  case 'L1':{
   const x=(-27+54*pose.detail)*u;
   g.roundRect(x-9*u,-6*u,18*u,12*u,5*u).fill({color:c,alpha:energy*.66});
   g.moveTo(Math.max(-27*u,x-19*u),0).lineTo(x+7*u,0).stroke({color:0xf1ffff,alpha:energy*.90,width:2.8*u,cap:'round'});
   const end=pose.detail<.50?-27:27;
   g.ellipse(end*u,0,4*u,10*u).stroke({color:c,alpha:energy*.82,width:1.65*u});
   break;
  }
  case 'L2':
   for(const side of [-1,1]){
    const light=energy*(Math.sign(pose.detail)===side?1:.40);
    const x=side*26*u,y=(2-side*6)*u;
    g.moveTo(x-side*6*u,y).lineTo(x,y).lineTo(x+side*6*u,y-5*u)
     .stroke({color:c,alpha:light*.94,width:2.3*u});
    g.circle(x,y,2.1*u).fill({color:0xeaffff,alpha:light*.93});
    const detent=side===1?.23:.51;
    const slide=clamp01((t-detent+.065)/.18);
    if(slide>0&&slide<1){
     for(let tooth=0;tooth<3;tooth++){
      const angle=side===1?-.55+tooth*.32:2.64+tooth*.32;
      const inner=(25+slide*9)*u;
      const outer=inner+(7-3*slide)*u;
      g.moveTo(Math.cos(angle)*inner,Math.sin(angle)*inner)
       .lineTo(Math.cos(angle)*outer,Math.sin(angle)*outer)
       .stroke({color:0xeafaff,alpha:light*Math.sin(Math.PI*slide)*.88,width:1.45*u,cap:'round'});
     }
    }
   }
   break;
  case 'L3':
   g.moveTo(23*u,-12*u).lineTo(23*u,(7+pose.detail*5)*u)
    .stroke({color:c,alpha:energy*.53,width:5*u,cap:'round'});
   for(const dir of [-1,1]){
    g.moveTo(24*u,16*u).lineTo((24+dir*(7+t*6))*u,(15-t*9)*u)
     .stroke({color:0xffe7b6,alpha:energy*.92,width:1.7*u});
   }
   g.ellipse(23*u,(9+pose.detail*3)*u,8*u,3*u).stroke({color:0xffedc2,alpha:energy*.85,width:1.4*u});
   break;
  case 'L4':{
   for(const side of [-1,1]){
    const x=side*(17+energy*3)*u;
    g.moveTo(x,-12*u).lineTo(x+side*3*u,0).lineTo(x,12*u)
     .stroke({color:c,alpha:energy*.76,width:3.1*u,cap:'round'});
   }
   const polarity=1-2*clamp01((t-.44)/.24);
   const spark=energy*(.8+.2*Math.sin(t*36));
   const arcY=(y:number)=>(y*polarity+Math.sin(t*24+y)*1.12)*u;
   for(const [color,alpha,width] of [[c,.42,4.5],[0xffe7ff,.94,1.55]] as const){
    g.moveTo(-15*u,arcY(4)).lineTo(-9*u,arcY(0)).lineTo(-4*u,arcY(-3))
     .lineTo(4*u,arcY(5)).lineTo(8*u,arcY(2)).lineTo(15*u,arcY(-4))
     .stroke({color,alpha:spark*alpha,width:width*u,cap:'round',join:'round'});
   }
   g.moveTo(4*u,arcY(5)).lineTo(6*u,arcY(5)+5*u).lineTo(10*u,arcY(5)+7*u)
    .stroke({color:0xf4baff,alpha:spark*.66,width:.92*u,cap:'round'});
   break;
  }
  case 'S':
   for(const a of [-.65,Math.PI-.65])arc(g,0,4*u,(21+t*19)*u,a,1.26,c,energy*.80,2.1*u);
   break;
  case 'P':
   arc(g,0,0,31*u,-t*7,1.51,0xffbc69,energy,2.9*u);
   arc(g,0,0,31*u,Math.PI-t*7,1.51,c,energy,2.9*u);
   break;
 }
}
