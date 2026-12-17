/** Rigid painted parts. Coordinates are measured on the 256 px Volt art. */
import {motion,winEnvelope} from './voltMotion';
export type ObjectPart={name:string;pivot:[number,number];outline:number[];well?:'glass'|'copper'|'potion'|'plasma';clip?:number[]};
export const OBJECT_PARTS:Record<string,ObjectPart[]>={
 H1:[{name:'brain',pivot:[128,156],well:'glass',outline:[91,148,98,136,110,128,124,125,140,127,152,135,160,146,163,159,158,170,146,178,136,188,125,186,113,179,100,177,91,168,89,158]}],
 H2:[{name:'switch',pivot:[86,164],outline:[68,154,80,131,98,115,119,95,129,75,139,62,153,60,174,34,184,21,198,17,214,20,222,30,221,45,205,70,191,89,177,106,165,115,149,135,112,162,91,172]}],
 H3:[
  {name:'liquid',pivot:[128,194],well:'potion',outline:[79,158,89,152,103,147,119,146,137,151,153,147,169,149,176,158,178,179,172,201,158,220,140,229,120,228,102,219,87,202,79,181],clip:[78,155,94,143,114,139,140,140,160,145,177,155,182,175,178,196,167,217,147,231,122,234,101,225,85,208,76,184]},
  {name:'cork',pivot:[128,55],outline:[100,31,111,24,137,20,151,23,155,30,150,52,144,58,116,61,110,54]},
  {name:'dropHigh',pivot:[132,66],outline:[124,60,132,58,140,62,142,69,137,73,128,73,124,69]},
  {name:'dropLow',pivot:[125,83],outline:[115,77,122,72,131,73,138,79,139,86,133,93,124,95,117,91,114,85]},
 ],
 H4:[{name:'terminal',pivot:[200,128],well:'copper',outline:[199,97,218,97,228,100,234,110,235,143,231,153,221,159,200,158]}],
 S:[{name:'nucleus',pivot:[128,101],well:'plasma',outline:[109,96,112,88,120,82,130,81,140,85,146,92,148,103,144,113,136,119,125,121,115,117,109,109,107,102]}],
};
export function objectPartPose(symbol:string,name:string,t:number,duration=1500){
 // A shortened scatter landing also returns home; no animated part has a scale track.
 const end=1-Math.max(0,Math.min(1,(t-(duration-180))/180));
 const home=end*end*(3-2*end),e=winEnvelope(t,duration);
 let x=0,y=0,rot=0;
 if(symbol==='H1'){
  const rise=motion(t,[[0,0],[167,-.12],[400,1],[667,.72],[967,.9],[1267,0],[1500,0]]);
  y=-11*rise; x=Math.sin(t/175)*e*4;
  rot=motion(t,[[0,0],[200,-5],[433,11],[700,-9],[967,6],[1300,0],[1500,0]]);
 }
 if(symbol==='H2')rot=motion(t,[[0,0],[167,-8],[367,36],[467,32],[600,36],[767,10],[1000,28],[1333,0],[1500,0]]);
 if(symbol==='H3'){
  if(name==='liquid'){
   rot=motion(t,[[0,0],[200,-3],[467,5],[733,-4],[1000,2.5],[1300,0],[1500,0]]);
   y=Math.sin(t/130)*e*1.5;
  }else if(name==='cork'){
   y=motion(t,[[0,0],[167,3],[367,-22],[533,-25],[767,-10],[967,-17],[1300,0],[1500,0]]);
   x=motion(t,[[0,0],[167,0],[433,8],[733,-4],[1000,3],[1333,0],[1500,0]]);
   rot=motion(t,[[0,0],[167,-4],[400,22],[733,-14],[1000,8],[1333,0],[1500,0]]);
  }else{
   const lag=name==='dropHigh'?67:133;
   y=motion(t,[[0,0],[167,2],[433,-17],[700,-7],[967,-12],[1300,0],[1500,0]],lag);
   x=Math.sin((t-lag)/150)*e*(name==='dropHigh'?3:-4);
   rot=Math.sin(t/170)*e*12;
  }
 }
 if(symbol==='H4'){
  x=motion(t,[[0,0],[167,-2],[367,4],[533,4],[700,8],[867,11],[1033,-2],[1200,3],[1367,0],[1500,0]]);
  rot=Math.sin(t/60)*e*(t>850&&t<1100?2.2:.45);
 }
 if(symbol==='S'){
  x=Math.sin(t/150)*e*4;y=Math.sin(t/240)*e*3;
  rot=motion(t,[[0,0],[233,-8],[500,14],[800,-10],[1100,6],[1367,0],[1500,0]]);
 }
 return{x:x*home,y:y*home,rot:rot*home};
}
