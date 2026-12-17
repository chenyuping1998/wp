import { CAP } from './round.js';

export function awardTimeline(total, quick=false) {
  const tiers=total<600
    ? [[0,total,'TOTAL HAUL','scale',5]]
    : [[600,Math.min(total,1499),'BIG WIN','scale',9],
      [1500,Math.min(total,CAP-1),'MEGA WIN','creel',total===CAP?18:12],
      [CAP,Math.min(total,CAP),'MAX WIN','creel',1]];
  return tiers.filter(([first,last])=>first<=last).map(([first,last,title,image,count])=>{
    const steps=first===last?1:quick?Math.ceil(count*.45):count;
    const values=Array.from({length:steps},(_,i)=>{
      if (steps===1) return last;
      const p=i/(steps-1);
      const progress=p*p*(3-2*p);
      return Math.round(first+(last-first)*progress);
    });
    return {title,image,values:[...new Set(values)]};
  });
}
