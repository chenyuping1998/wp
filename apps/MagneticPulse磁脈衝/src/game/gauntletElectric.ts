import type { CastPoint } from './castRig';
import { clamp01 } from './symbolMotion.ts';

const strands=[
 {root:[-7,-4],length:105,angle:-2.72,delay:0,phase:.36},
 {root:[4,6],length:81,angle:3.11,delay:.11,phase:1.48},
 {root:[-9,1],length:29,angle:2.24,delay:.26,phase:2.92},
] as const;
const joints=[0,.11,.23,.37,.48,.59,.73,.86,1];
const jog=[0,-.39,.12,-.26,.43,-.31,.24,-.19,.07];

function trace(points:CastPoint[],amount:number){
 const head=clamp01(amount)*(points.length-1);
 const visible=points.slice(0,Math.floor(head)+1);
 const tip=points[Math.ceil(head)];
 const last=visible.at(-1)!;
 if(tip&&tip!==last){
  const progress=head-Math.floor(head);
  visible.push({x:last.x+(tip.x-last.x)*progress,y:last.y+(tip.y-last.y)*progress});
 }
 return visible;
}

export function gauntletArcFrame(intensity:number,extent:number,clock:number,handAngle:number){
 const sin=Math.sin(handAngle),cos=Math.cos(handAngle);
 return strands.flatMap(({root,length,angle,delay,phase},index)=>{
  const lit=clamp01((intensity-delay)/(1-delay));
  if(lit<=.025)return [];
  const start={x:root[0]*cos-root[1]*sin,y:root[0]*sin+root[1]*cos};
  const aim=angle+Math.sin(clock*9+phase)*.09;
  const dx=Math.cos(aim),dy=Math.sin(aim);
  const span=length*extent;
  const flash=.85+.15*Math.sin(clock*26+phase);
  const visible=.18+.82*lit**.57;
  const points=joints.map((step,i)=>{
   const offset=jog[i]*span*.14*(.90+.10*Math.sin(clock*21+i*1.73+phase));
   return {x:start.x+dx*span*step-dy*offset,y:start.y+dy*span*step+dx*offset};
  });
  const forks=(index<2?[4,6]:[4]).flatMap((joint,i)=>{
   const progress=clamp01((visible-joint/(joints.length-1))/.30);
   if(progress===0)return [];
   const p=points[joint];
   const side=(i+index)%2?-1:1;
   const reach=span*(i===0?.26:.21);
   const along=[0,.26,.55,.76,1];
   const across=[0,.20,.36,.56,.67];
   return [trace(along.map((distance,segment)=>({
    x:p.x+dx*reach*distance-dy*reach*across[segment]*side,
    y:p.y+dy*reach*distance+dx*reach*across[segment]*side,
   })),progress)];
  });
  return [{spine:trace(points,visible),forks,alpha:lit*flash,minor:index===2}];
 });
}
