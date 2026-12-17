import { clamp01 } from './symbolMotion.ts';

export type SceneBeat = { at:number; power:number };
export type SceneCharge = { at:number; duration:number };
export type SceneChannel = { shot?:SceneBeat; charge?:SceneCharge };

export function sceneDrive(now:number,channel:SceneChannel,landing?:SceneBeat,turbo=false){
 const charge=channel.charge;
 const phase=charge?clamp01((now-charge.at)/charge.duration):0;
 const held=charge?1-clamp01((now-charge.at-charge.duration)/.14):0;
 const winding=phase*phase*(3-2*phase)*held;
 const age=channel.shot?now-channel.shot.at:-1;
 const strike=channel.shot&&age>=0?channel.shot.power*(1-clamp01(age/.59))**2:0;
 const impactAge=age/(turbo?.62:1);
 const impact=impactAge>=0?channel.shot?.power??0:0;
 const flash=impact*(1-clamp01(impactAge/.105))**2;
 const bloom=impact*clamp01(impactAge/.065)*(1-clamp01((impactAge-.065)/.28))**1.5;
 const elapsed=landing?now-landing.at:-1;
 const exhaust=landing&&elapsed>=0?landing.power*clamp01(elapsed/.065)*(1-clamp01(elapsed/.47))**1.5:0;
 const release=clamp01(Math.max(0,elapsed)/.47);
 return {winding,strike,exhaust,release,flash,bloom};
}
