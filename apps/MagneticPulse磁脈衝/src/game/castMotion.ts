import { PULSE_RELEASE } from './pulseMotion.ts';

export type CastPose = {
 x:number;
 y:number;
 torso:number;
 head:number;
 shoulder:number;
 elbow:number;
 wrist:number;
 brace:number;
 crouch:number;
 energy:number;
 flash:number;
};
export type CastMove =
 'charge'|'sweepCharge'|'warm'|'sweep'|'recharge'|'hammerCharge'|'cold'|'hammer'|'clearJab'|'clearDrive'|'scan'|'react'|'claim'|'confirm'|'vent'|'follow'|'salute'|'celebrate'|'recover';
type Keyframe = {at:number;pose:CastPose};
export type CastRole = 'operator'|'supervisor';
export const CAST_AWARD_CONTACT=.28;
export const CAST_CLEAR_CONTACT=.42;

export const isCastStrike = (move:CastMove) => move==='warm'||move==='sweep'||move==='cold'||move==='hammer';
export const isCastCharge = (move:CastMove) =>
 move==='charge'||move==='sweepCharge'||move==='recharge'||move==='hammerCharge';
export const isCastClear = (move:CastMove) => move==='clearJab'||move==='clearDrive';

export function castPulseStages(role:CastRole,hitCount:number):Record<'charge'|'warm'|'recharge'|'cold',CastMove>{
 if(role==='supervisor')return {charge:'sweepCharge',warm:'sweep',recharge:'hammerCharge',cold:'hammer'};
 const wide=hitCount>=5;
 return {charge:wide?'sweepCharge':'charge',warm:wide?'sweep':'warm',recharge:'recharge',cold:'cold'};
}

const neutral:Record<CastRole,CastPose> = {
 operator:{x:0,y:0,torso:0,head:-.025,shoulder:.52,elbow:.83,wrist:.02,brace:0,crouch:0,energy:0,flash:0},
 supervisor:{x:0,y:0,torso:.018,head:-.03,shoulder:.34,elbow:1.14,wrist:.10,brace:0,crouch:0,energy:0,flash:0},
};
const patch = (pose:CastPose,value:Partial<CastPose>):CastPose => ({...pose,...value});
const clamp = (t:number) => Math.max(0,Math.min(1,t));

function frames(move:CastMove,role:CastRole):Keyframe[]{
 const idle=neutral[role];
 const tech=role==='operator';
 const power=(pose:Partial<CastPose>)=>patch(idle,pose);
 switch(move){
  case 'charge':return [
   {at:.35,pose:power({x:6,y:6,torso:.075,head:-.10,shoulder:.30,elbow:1.48,wrist:.05,brace:-.08,crouch:.25,energy:.44})},
   {at:.79,pose:power({x:16,y:tech?17:10,torso:.145,head:-.09,shoulder:.39,elbow:tech?1.99:1.72,wrist:.08,brace:-.20,crouch:.95,energy:.86})},
   {at:1,pose:power({x:15,y:tech?15:8,torso:.13,head:-.12,shoulder:.48,elbow:tech?1.88:1.58,wrist:.12,brace:-.25,crouch:.89,energy:1})},
  ];
  case 'sweepCharge':return [
   {at:.37,pose:power({x:14,y:6,torso:.085,head:-.10,shoulder:.31,elbow:.91,wrist:.15,crouch:.31,energy:.35})},
   {at:.83,pose:power({x:30,y:tech?24:16,torso:.171,head:-.16,shoulder:.13,elbow:.61,wrist:.10,brace:-.24,crouch:.98,energy:.81})},
   {at:1,pose:power({x:34,y:tech?25:18,torso:.176,head:-.15,shoulder:.19,elbow:.71,wrist:.12,brace:tech?-.265:-.30,crouch:.91,energy:1})},
  ];
  case 'warm':return [
   {at:PULSE_RELEASE,pose:power({x:-52,y:6,torso:-.223,head:.024,shoulder:tech?1.59:1.44,elbow:.16,wrist:.01,brace:.31,crouch:.14,energy:.97,flash:1})},
   {at:.255,pose:power({x:-62,y:3,torso:-.237,head:.025,shoulder:tech?1.62:1.46,elbow:.15,wrist:.02,brace:.37,energy:.72,flash:.32})},
   {at:.34,pose:power({x:-19,y:10,torso:-.067,head:.035,shoulder:1.43,elbow:.39,wrist:.11,brace:.20,energy:.54,flash:.12})},
   {at:.44,pose:power({x:15,y:9,torso:.11,head:-.067,shoulder:1.16,elbow:.65,wrist:.15,brace:-.15,energy:.37})},
   {at:.60,pose:power({x:3,y:2,torso:.038,head:-.04,shoulder:1.08,elbow:.57,wrist:.12,energy:.25})},
   {at:1,pose:power({x:0,y:1,torso:0,head:-.024,shoulder:.89,elbow:.72,wrist:.11,energy:.10})},
  ];
  case 'sweep':return [
   {at:PULSE_RELEASE,pose:power({x:-49,y:tech?21:15,torso:-.203,head:.062,shoulder:1.30,elbow:.31,wrist:.09,brace:.36,crouch:.23,energy:.96,flash:1})},
   {at:.24,pose:power({x:-70,y:tech?10:7,torso:-.244,head:.038,shoulder:1.57,elbow:.34,wrist:.17,brace:.42,energy:.68,flash:.21})},
   {at:.34,pose:power({x:-30,y:tech?6:4,torso:-.145,head:.046,shoulder:1.29,elbow:.54,wrist:.23,brace:.22,energy:.50,flash:.05})},
   {at:.44,pose:power({x:17,y:tech?14:9,torso:.087,head:-.065,shoulder:.80,elbow:.78,wrist:.16,brace:-.13,energy:.41,flash:.04})},
   {at:.69,pose:power({x:3,y:4,torso:.034,head:-.046,shoulder:.84,elbow:.74,wrist:.11,energy:.27})},
   {at:1,pose:power({x:0,y:1,torso:0,head:-.024,shoulder:.89,elbow:.72,wrist:.11,energy:.10})},
  ];
  case 'recharge':return [
   {at:.52,pose:power({x:11,y:7,torso:.10,head:-.09,shoulder:.55,elbow:1.53,wrist:.10,brace:-.09,crouch:.48,energy:.64})},
   {at:1,pose:power({x:16,y:tech?14:9,torso:.143,head:-.12,shoulder:.67,elbow:tech?1.71:1.54,wrist:.15,brace:-.22,crouch:.88,energy:1})},
  ];
  case 'hammerCharge':return [
   {at:.49,pose:power({x:13,y:8,torso:.095,head:-.095,shoulder:1.29,elbow:.68,wrist:.075,crouch:.59,energy:.62})},
   {at:.82,pose:power({x:6,y:1,torso:.023,head:-.13,shoulder:1.76,elbow:.63,wrist:.095,crouch:.67,energy:.87})},
   {at:1,pose:power({x:13,y:-10,torso:.036,head:-.13,shoulder:2.06,elbow:.49,wrist:.08,brace:-.27,crouch:.68,energy:1})},
  ];
  case 'cold':return [
   {at:PULSE_RELEASE,pose:power({x:-64,y:-7,torso:-.238,head:-.071,shoulder:1.57,elbow:.66,wrist:.11,brace:.29,crouch:.07,energy:1,flash:1})},
   {at:.27,pose:power({x:-75,y:-13,torso:-.249,head:-.077,shoulder:1.91,elbow:.70,wrist:.12,brace:.41,energy:.77,flash:.27})},
   {at:.35,pose:power({x:-21,y:-8,torso:-.13,head:-.121,shoulder:1.98,elbow:.48,wrist:.16,brace:.17,energy:.61,flash:.07})},
   {at:.43,pose:power({x:20,y:10,torso:.128,head:-.092,shoulder:tech?1.31:1.22,elbow:.72,wrist:.14,brace:-.14,energy:.44})},
   {at:.58,pose:power({x:4,y:4,torso:.06,head:-.055,shoulder:tech?1.12:1.02,elbow:tech?.88:.73,wrist:tech?.16:.10,energy:.27})},
   {at:1,pose:power({x:1,y:1,torso:.026,head:-.03,shoulder:.74,elbow:1.08,wrist:.07,energy:.11})},
  ];
  case 'hammer':return [
   {at:PULSE_RELEASE,pose:power({x:-66,y:18,torso:-.236,head:.076,shoulder:1.34,elbow:.25,wrist:.02,brace:.31,crouch:.23,energy:1,flash:1})},
   {at:.23,pose:power({x:-72,y:26,torso:-.245,head:.115,shoulder:1.09,elbow:.31,wrist:.07,brace:.41,energy:.74,flash:.24})},
   {at:.32,pose:power({x:-45,y:26,torso:-.145,head:.139,shoulder:1.02,elbow:.44,wrist:.10,brace:.24,energy:.59,flash:.07})},
   {at:.48,pose:power({x:21,y:14,torso:.115,head:-.07,shoulder:1.18,elbow:.74,wrist:.14,brace:-.13,energy:.39})},
   {at:.60,pose:power({x:3,y:4,torso:.048,head:-.056,shoulder:1.00,elbow:.80,wrist:.15,energy:.25})},
   {at:1,pose:power({x:1,y:1,torso:.026,head:-.03,shoulder:.74,elbow:1.08,wrist:.07,energy:.11})},
  ];
  case 'react':return [
   {at:.22,pose:power({x:-2,y:4,torso:-.025,head:.09,shoulder:.72,elbow:1.18,wrist:.15,energy:.25})},
   {at:.55,pose:power({x:1,y:0,torso:.032,head:-.095,shoulder:.56,elbow:1.35,wrist:.12,energy:.34})},
   {at:1,pose:idle},
  ];
  case 'scan':return [
   {at:.19,pose:power({x:4,y:3,torso:.025,head:-.095,shoulder:.52,elbow:1.00,wrist:.018,brace:-.082,energy:.12})},
   {at:.48,pose:power({x:-16,y:7,torso:-.086,head:.125,shoulder:.67,elbow:1.11,wrist:.12,brace:.18,energy:.19})},
   {at:.72,pose:power({x:-9,y:3,torso:-.049,head:.057,shoulder:.73,elbow:1.06,wrist:.054,brace:.105,energy:.14})},
   {at:1,pose:idle},
  ];
  case 'clearJab':
  case 'clearDrive':{
   const heavy=move==='clearDrive';
   return [
    {at:.20,pose:power({x:heavy?20:10,y:heavy?16:8,torso:heavy?.14:.075,head:-.07,
     shoulder:.34,elbow:heavy?1.52:1.28,wrist:.07,brace:heavy?-.22:-.08,crouch:heavy?.86:.61,energy:heavy?.78:.46})},
    {at:CAST_CLEAR_CONTACT,pose:power({x:heavy?-44:-25,y:heavy?5:3,torso:heavy?-.20:-.115,head:.05,
     shoulder:heavy?1.52:1.24,elbow:heavy?.32:.52,wrist:.06,brace:heavy?.33:.17,crouch:heavy?.17:.11,energy:heavy?1:.79,flash:heavy?1:.59})},
    {at:.57,pose:power({x:heavy?-23:-12,y:7,torso:heavy?-.09:-.062,head:.02,
     shoulder:heavy?1.47:1.02,elbow:.61,wrist:.10,brace:heavy?.17:.10,energy:.42,flash:.07})},
    {at:.77,pose:power({x:5,y:5,torso:.062,head:-.033,shoulder:.65,elbow:1.20,wrist:.10,brace:-.04,energy:.19})},
    {at:1,pose:idle},
   ];
  }
  case 'claim':return [
   {at:.16,pose:power({x:3,y:5,torso:.025,head:-.025,shoulder:.43,elbow:1.08,wrist:.07,brace:-.06,energy:.20})},
   {at:CAST_AWARD_CONTACT,pose:power({x:-8,y:1,torso:-.064,head:.068,shoulder:.77,elbow:1.20,wrist:.12,brace:.09,energy:.38})},
   {at:.64,pose:power({x:-3,y:1,torso:-.022,head:-.06,shoulder:.61,elbow:1.07,wrist:.10,brace:.04,energy:.17})},
   {at:1,pose:idle},
  ];
  case 'confirm':return [
   {at:.17,pose:power({x:7,y:6,torso:.08,head:-.085,shoulder:.40,elbow:1.64,wrist:.14,brace:-.12,energy:.56})},
   {at:CAST_AWARD_CONTACT,pose:power({x:-16,y:3,torso:-.103,head:.045,shoulder:1.07,elbow:.85,wrist:.09,brace:.16,energy:.75,flash:.41})},
   {at:.58,pose:power({x:-4,y:6,torso:-.04,head:.013,shoulder:.87,elbow:1.05,wrist:.10,brace:.08,energy:.32})},
   {at:1,pose:idle},
  ];
  case 'vent':return [
   {at:.24,pose:power({x:5,y:6,torso:.057,head:.063,shoulder:.33,elbow:1.20,wrist:-.20,brace:-.12,energy:.28})},
   {at:.53,pose:power({x:2,y:8,torso:.051,head:.096,shoulder:.37,elbow:.74,wrist:.19,brace:-.07,energy:.10})},
   {at:.78,pose:power({x:0,y:3,torso:.016,head:-.043,shoulder:.49,elbow:.79,wrist:.07,brace:-.02,energy:.045})},
   {at:1,pose:idle},
  ];
  case 'follow':return [
   {at:.29,pose:power({x:-13,y:7,torso:-.077,head:.10,shoulder:.67,elbow:1.11,wrist:.08,brace:.12,energy:.26})},
   {at:.57,pose:power({x:-11,y:3,torso:-.065,head:tech?.018:-.08,shoulder:.82,elbow:1.15,wrist:.12,brace:.08,energy:.34})},
   {at:1,pose:idle},
  ];
  case 'salute':return [
   {at:.23,pose:power({x:8,y:7,torso:.045,head:.081,shoulder:.48,elbow:1.42,wrist:.09,brace:-.14,energy:.29})},
   {at:.52,pose:power({x:-13,y:tech?-7:0,torso:-.112,head:tech?-.11:-.19,shoulder:tech?1.54:.99,elbow:tech?1.16:1.53,wrist:.05,brace:.22,energy:.66,flash:.19})},
   {at:.71,pose:power({x:-5,y:-1,torso:-.055,head:-.08,shoulder:tech?1.44:.91,elbow:1.24,wrist:.09,brace:.12,energy:.39})},
   {at:1,pose:idle},
  ];
  case 'celebrate':return [
   {at:.16,pose:power({x:4,y:tech?10:5,torso:.09,head:.08,shoulder:.38,elbow:tech?1.75:1.45,wrist:.13,energy:.22})},
   {at:.37,pose:power({x:-8,y:tech?-8:-4,torso:-.10,head:-.15,shoulder:2.91,elbow:.18,wrist:.03,brace:.26,energy:.78,flash:.48})},
   {at:.67,pose:power({x:-2,y:-2,torso:-.055,head:-.11,shoulder:2.41,elbow:.38,wrist:.10,brace:.16,energy:.50})},
   {at:1,pose:power({x:0,y:0,torso:.01,head:-.055,shoulder:tech?1.18:.94,elbow:tech?1.15:1.02,wrist:.12,energy:.22})},
  ];
  case 'recover':return [{at:1,pose:idle}];
 }
}

export function blendCastPose(from:CastPose,to:CastPose,t:number):CastPose{
 const lerp=(key:keyof CastPose)=>from[key]+(to[key]-from[key])*t;
 return {
  x:lerp('x'),y:lerp('y'),torso:lerp('torso'),head:lerp('head'),shoulder:lerp('shoulder'),
  elbow:lerp('elbow'),wrist:lerp('wrist'),brace:lerp('brace'),crouch:lerp('crouch'),energy:lerp('energy'),flash:lerp('flash'),
 };
}

const smooth=(t:number)=>{const c=clamp(t);return c*c*(3-2*c);};

export function castVisorLevel(move:CastMove,t:number){
 if(isCastCharge(move))return smooth((t-.06)/.70);
 if(isCastStrike(move))return 1-smooth((t-PULSE_RELEASE)/.23);
 if(isCastClear(move))return smooth((t-.04)/.24)*(1-smooth((t-.37)/.22));
 return 0;
}
const IDLE_BREATH=4600;
const IDLE_GLANCE=12400;
// 0 → 1 → 0 over one breath: a quicker inhale, a short hold and a long exhale.
function breathCurve(elapsed:number){
 const phase=((elapsed%IDLE_BREATH)+IDLE_BREATH)%IDLE_BREATH/IDLE_BREATH;
 return phase<.36?smooth(phase/.36):phase<.45?1:1-smooth((phase-.45)/.55);
}

// Chest rises from the planted feet first, then the shoulders, spare hand and helmet follow.
export function idleCast(role:CastRole,elapsed:number):CastPose{
 const idle=neutral[role];
 const chest=breathCurve(elapsed);
 const shoulders=breathCurve(elapsed-135);
 const hand=breathCurve(elapsed-255);
 const headLag=breathCurve(elapsed-340);
 const drift=Math.sin(elapsed/2950)*.6+Math.sin(elapsed/1730)*.4;
 const g=((elapsed%IDLE_GLANCE)+IDLE_GLANCE)%IDLE_GLANCE/IDLE_GLANCE;
 const glance=g<.68?0:g<.74?smooth((g-.68)/.06):g<.86?1:1-smooth((g-.86)/.08);
 return patch(idle,{
  x:drift*4.1-glance*3.8,
  y:1.25-chest*(role==='operator'?7.5:6.5),
  torso:idle.torso+chest*.032+drift*.010-glance*.022,
  head:idle.head-headLag*.041+drift*.010-glance*.064,
  shoulder:idle.shoulder-shoulders*.087,
  elbow:idle.elbow+hand*.062,
  wrist:idle.wrist-headLag*.030,
  brace:hand*.090-glance*.055,
  energy:.04+.048*chest+.045*glance,
 });
}

export function createCastMotion(move:CastMove,role:CastRole,start:CastPose){
 const keys=[{at:0,pose:start},...frames(move,role)];
 const strike=isCastStrike(move);
 const channels=Object.keys(start) as (keyof CastPose)[];
 const segments=keys.slice(1).map((to,i)=>{
  const from=keys[i],before=keys[i-1],after=keys[i+2];
  const length=to.at-from.at;
  const curves=channels.map(key=>{
   const a=from.pose[key],b=to.pose[key];
   const slope=(b-a)/length;
   // Monotone tangents carry velocity through intermediate poses and stop at reversals.
   const tangent=(adjacent:number)=>adjacent*slope>0?2*adjacent*slope/(adjacent+slope):0;
   const initial=before?tangent((a-before.pose[key])/(from.at-before.at)):strike?slope*1.14:0;
   const final=after?tangent((after.pose[key]-b)/(after.at-to.at)):0;
   return {key,a,b,initial:initial*length,final:final*length};
  });
  return {from:from.at,to:to.at,length,curves};
 });
 return (progress:number):CastPose=>{
  const t=clamp(progress);
  const segment=segments.find(({to})=>t<=to)!;
  const p=(t-segment.from)/segment.length;
  const p2=p*p,p3=p2*p;
  const position=p2*(3-2*p);
  const pose={...start};
  for(const {key,a,b,initial,final} of segment.curves){
   const value=a+(b-a)*position+initial*(p3-2*p2+p)+final*(p3-p2);
   pose[key]=Math.max(Math.min(a,b),Math.min(Math.max(a,b),value));
  }
  return pose;
 };
}
