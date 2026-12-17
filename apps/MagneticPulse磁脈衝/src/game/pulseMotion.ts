import type { Cell } from './pulse';

export type PulseAxis = 'warm' | 'cold';

export const PULSE_TIMING = {
 charge: 560,
 recharge: 315,
 shot: 552,
 read: 430,
 flight: 375,
 stagger: 85,
 switchGroup: 150,
 release: 115,
} as const;

const clamp = (value: number) => Math.max(0, Math.min(1, value));
export const PULSE_RELEASE = .17;
export const PULSE_JUNCTION = .31;
export const PULSE_LANE_RELEASE = .376;
const lastContact = .655;

export type PulsePoint = {x:number;y:number};
export type PulsePath = {from:PulsePoint;first:PulsePoint;last:PulsePoint;end:number};
export const pulseCenter = (cell:Cell,size:number):PulsePoint => ({x:(cell.reel+.5)*size,y:(cell.row-.5)*size});
export const ARC_RELEASE = .665;
export const ARC_CONTACT = .795;

export function arcPoint(from: PulsePoint, to: PulsePoint, t: number): PulsePoint {
 const dx = to.x - from.x, dy = to.y - from.y;
 const length = Math.hypot(dx, dy) || 1;
 const bow = Math.sin(Math.PI*t)*Math.min(34, length*.19);
 return {x:from.x+dx*t-dy/length*bow,y:from.y+dy*t+dx/length*bow};
}

export function tracePulse<T extends Cell>(axis:PulseAxis,hits:readonly T[],from:PulsePoint,size:number){
 const along=axis==='warm'?'x':'y';
 const stations=hits.map(hit=>({hit,point:pulseCenter(hit,size)})).sort((a,b)=>a.point[along]-b.point[along]);
 const near=stations[0].point,far=stations[stations.length-1].point;
 if(Math.hypot(from.x-far.x,from.y-far.y)<Math.hypot(from.x-near.x,from.y-near.y))stations.reverse();
 const first=stations[0].point,last=stations[stations.length-1].point;
 const distance=last[along]-first[along];
 const path:PulsePath={from,first,last,end:distance?lastContact:PULSE_JUNCTION};
 return {path,hits:stations.map(({hit,point},index)=>{
  const previous=index?stations[index-1].point:from;
  return {
   hit,
   angle:Math.atan2(point.y-previous.y,point.x-previous.x),
   at:index>0?PULSE_LANE_RELEASE+(lastContact-PULSE_LANE_RELEASE)*(point[along]-first[along])/distance:PULSE_JUNCTION,
  };
 })};
}

export function pulsePointAt(path:PulsePath,progress:number):PulsePoint{
 const {from,first,last,end}=path;
 const entry=progress<PULSE_JUNCTION;
 const t=entry?clamp((progress-PULSE_RELEASE)/(PULSE_JUNCTION-PULSE_RELEASE)):
  end===PULSE_JUNCTION?1:clamp((progress-PULSE_LANE_RELEASE)/(end-PULSE_LANE_RELEASE));
 const a=entry?from:first,b=entry?first:last;
 const bow=entry?Math.min(28,Math.hypot(b.x-a.x,b.y-a.y)*.14)*16*t*t*(1-t)**2:0;
 return {x:a.x+(b.x-a.x)*t,y:a.y+(b.y-a.y)*t-bow};
}

export type PulseFront={
 kind:'entry'|'lane'; head:PulsePoint; angle:number; alpha:number; spread:number;
 samples:{point:PulsePoint;fresh:number}[];
};

export function pulseFronts(path:PulsePath,progress:number):PulseFront[]{
 const phases=[
  {kind:'entry',start:PULSE_RELEASE,end:PULSE_JUNCTION,maxWake:104,decay:.072,from:path.from,to:path.first},
  {kind:'lane',start:PULSE_LANE_RELEASE,end:path.end,maxWake:89,decay:.084,from:path.first,to:path.last},
 ] as const;
 return phases.flatMap(({kind,start,end,maxWake,decay,from,to})=>{
  if(start>=end||progress<=start||progress>=end+decay)return [];
  const length=Math.hypot(to.x-from.x,to.y-from.y);
  const lifetime=(end-start)*Math.min(1,maxWake/Math.max(1,length));
  const headAt=Math.min(progress,end);
  const tailAt=Math.min(headAt,Math.max(start,progress-lifetime));
  const head=pulsePointAt(path,headAt);
  const tangent=pulsePointAt(path,Math.max(start,headAt-.0025));
  const angle=head.x===tangent.x&&head.y===tangent.y?Math.atan2(to.y-from.y,to.x-from.x):
   Math.atan2(head.y-tangent.y,head.x-tangent.x);
  const alpha=clamp((progress-start)/.014)*(1-clamp((progress-end)/decay))**1.52;
  const samples=Array.from({length:8},(_,i)=>{
   const at=tailAt+(headAt-tailAt)*i/7;
   return {point:pulsePointAt(path,at),fresh:clamp(1-(progress-at)/lifetime)};
  });
  return [{kind,head,angle,alpha,spread:clamp((headAt-start)/.046),samples}];
 });
}

export function pulseJunctionPose(progress:number){
 const age=(progress-PULSE_JUNCTION)/.127;
 if(age<0||age>=1)return {radius:0,impact:0,afterglow:0};
 const impact=(1-age)**2;
 return {radius:19+32*(1-(1-age)**2.2),impact,afterglow:Math.sin(Math.PI*age)*(1-age*.52)};
}

export function impactPose(elapsed: number, doubled: boolean) {
 const t = clamp(elapsed);
 const squeeze = Math.sin(Math.PI * clamp(t / .19));
 const rise = Math.sin(Math.PI * clamp((t - .10) / .69));
 const returnBounce = Math.sin(Math.PI * clamp((t - .68) / .32)) * .19;
 const lift = Math.max(0, rise) + returnBounce;
 const turnPlate = doubled ? Math.max(0,1-Math.abs(t-.37)/.13)**1.4 : 0;
 const recoil = Math.sin(Math.PI*clamp(t/.52))**2;
 const flipFlash = doubled && t>=.37 ? (1-clamp((t-.37)/.23))**2 : 0;
 return {
  press: squeeze,
  lift,
  recoil,
  flipFlash,
  flip: t >= (doubled ? .37 : .26),
  symbolAlpha: 1 - clamp((t - .19) / .62),
  numberAlpha: doubled ? 1 : clamp((t - .21) / .23),
  scaleX: (1 + lift * (doubled ? .43 : .25) - .16 * squeeze) * (1-.41*turnPlate),
  scaleY: 1 + lift * (doubled ? .52 : .34) - .26 * squeeze,
 };
}
