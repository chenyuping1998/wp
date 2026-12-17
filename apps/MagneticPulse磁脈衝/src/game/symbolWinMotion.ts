import { clamp01, windowPulse } from './symbolMotion.ts';
import type { Position, SymbolName } from './types';

const pulse=(t:number,start:number,end:number)=>windowPulse((t-start)/(end-start));
const smooth=(t:number)=>{const x=clamp01(t);return x*x*(3-2*x);};
const stroke=(t:number,start:number,peak:number,hold:number,end:number)=>
 smooth((t-start)/(peak-start))*(1-smooth((t-hold)/(end-hold)));

type WinProfile={cue:string;color:number;duration:number;accent:number;echo?:{cue:string;accent:number}};
export const SYMBOL_WIN:Record<SymbolName,WinProfile> = {
 H1:{cue:'winCore',color:0xffc26a,duration:384,accent:.29},
 H2:{cue:'winLever',color:0x86eaff,duration:347,accent:.27,echo:{cue:'winLeverLatch',accent:.605}},
 H3:{cue:'winGyro',color:0xff91d4,duration:398,accent:.29},
 H4:{cue:'winRotor',color:0x7cf0ff,duration:379,accent:.27},
 L1:{cue:'winFuse',color:0xa8eeff,duration:305,accent:.32},
 L2:{cue:'winGear',color:0xc2e3ec,duration:310,accent:.27},
 L3:{cue:'winClamp',color:0xffaf62,duration:329,accent:.34},
 L4:{cue:'winCell',color:0xf4a2ff,duration:320,accent:.32,echo:{cue:'winCellArc',accent:.735}},
 S:{cue:'add',color:0xffdf7e,duration:390,accent:.28},
 P:{cue:'charge',color:0xa1fbff,duration:389,accent:.32},
};

export const AWARD_FLOW = {
 normal:{lead:18,spread:36,groupGap:28,amount:236,combine:380,clear:520,boostedClear:560,clipScale:1,
  columnGap:42,fall:284,settle:108},
 turbo:{lead:8,spread:16,groupGap:13,amount:110,combine:174,clear:246,boostedClear:263,clipScale:.47,
  columnGap:18,fall:137,settle:49},
} as const;

export const symbolWinDuration=(name:SymbolName,turbo:boolean)=>
 Math.round(SYMBOL_WIN[name].duration*(turbo?AWARD_FLOW.turbo.clipScale:1));

export function symbolWinDelay(cell:Position,turbo:boolean,group=0){
 const timing=turbo?AWARD_FLOW.turbo:AWARD_FLOW.normal;
 return timing.lead+Math.min(2,group)*timing.groupGap+Math.round(timing.spread*(cell.reel+(cell.row-1)*.5)/7);
}

export function symbolAwardLight(age:number){
 const keyed=smooth(age/25);
 const spark=stroke(age,0,25,42,132);
 const sweep=smooth(age/118);
 return {keyed,spark,sweep};
}

export type WinPose={x:number;y:number;sx:number;sy:number;turn:number;detail:number;energy:number};
const rest:WinPose={x:0,y:0,sx:1,sy:1,turn:0,detail:0,energy:0};
const pose=(value:Partial<WinPose>):WinPose=>({...rest,...value});

export function symbolWinPose(name:SymbolName,t:number):WinPose{
 if(t<=0||t>=1)return rest;
 const power=stroke(t,.09,.30,.51,.86);
 const focus=stroke(t,.16,.32,.47,.65);
 const recoil=pulse(t,.55,.92);
 switch(name){
  case 'H1':{
   const load=pulse(t,.015,.21);
   return pose({y:5*load-17*power+4*recoil,sx:1+.12*focus+.06*load,sy:1-.12*load+.07*power,
    detail:1.76*power,energy:Math.max(load*.27,power)});
  }
  case 'H2':{
   const throwLever=stroke(t,.035,.25,.37,.53),returnLever=stroke(t,.46,.60,.67,.87);
   return pose({x:6.8*throwLever-2.8*returnLever,y:5.5*throwLever-6.5*returnLever,sy:1-.07*throwLever+.046*returnLever,
    turn:.11*throwLever-.054*returnLever,detail:-.78*throwLever+.34*returnLever,energy:Math.max(throwLever*.92,returnLever*.72)});
  }
  case 'H3':
   return pose({x:3.4*recoil-4*focus,y:-12*power-4*focus,sx:1-.32*focus,sy:1+.14*focus,turn:-.31*focus+.085*recoil,
    detail:Math.PI*2*smooth((t-.028)/.92),energy:power*.91});
  case 'H4':
   return pose({y:4*pulse(t,0,.16)-7*power,turn:Math.PI*2*(smooth((t-.06)/.54)+smooth((t-.33)/.58))-.25*pulse(t,0,.17),
    sx:1+.14*focus,sy:1+.14*focus,detail:focus,energy:stroke(t,.06,.24,.53,.85)});
  case 'L1':{
   const discharge=stroke(t,.50,.62,.69,.84);
   const sweep=clamp01((t-.10)/.57);
   return pose({x:4.5*discharge-2*focus,y:-4.5*power+2*discharge,sx:1+.24*focus-.09*discharge,
    sy:1-.15*focus+.09*discharge,turn:.085*discharge,detail:sweep*(2-sweep),energy:power});
  }
  case 'L2':{
   const latch=stroke(t,.05,.23,.31,.43),notch=stroke(t,.37,.51,.61,.78);
   return pose({x:3*latch-3.2*notch,y:-6.6*notch,turn:.54*latch-.51*notch,
    sx:1+.08*latch,sy:1-.07*latch,detail:latch-notch,energy:Math.max(latch,notch)*.86});
  }
  case 'L3':{
   const pressure=stroke(t,.09,.33,.51,.81);
   return pose({x:-3*pressure+2*recoil,y:5.4*pressure-3.6*recoil,sx:1+.11*pressure,sy:1-.19*pressure,
    turn:-.12*pressure+.035*recoil,detail:1.66*pressure,energy:Math.max(focus,.51*recoil)});
  }
  case 'L4':{
   const arcReturn=stroke(t,.61,.72,.79,.94);
   return pose({x:3*(focus-arcReturn),y:-9*focus+3*arcReturn,sx:1-.15*focus+.14*arcReturn,
    sy:1+.21*focus-.09*arcReturn,turn:.16*pulse(t,.10,.43)-.14*arcReturn,energy:Math.max(focus,.86*arcReturn)});
  }
  case 'S':
   return pose({y:-11*power,sx:1+.14*focus,sy:1+.14*focus,energy:power});
  case 'P':
   return pose({y:-8*power,detail:.25*focus-.09*recoil,sx:1+.09*focus,sy:1+.09*focus,energy:power});
 }
}

// Published with the win state, so the symbol motion and the group's cue share an onset.
export type SymbolWinWindow={at:number;turbo?:boolean};
const starts=new WeakMap<object,SymbolWinWindow>();
export const recordSymbolWin=(symbol:object,at:number,turbo?:boolean)=>starts.set(symbol,{at,turbo});
export const symbolWinWindow=(symbol:object)=>starts.get(symbol);
