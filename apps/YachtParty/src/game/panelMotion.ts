/** Measured panel root motion. Coordinates are design pixels, seconds are unscaled. */
type Key = { t: number; v: number; c?: [number,number,number,number] };
const IN:Key[]=[
 {t:0,v:-1498.35,c:[0.037,-1332.75,0.164,-72.24]},
 {t:0.2667,v:81.61,c:[0.299,129.7,0.309,138.32]},
 {t:0.3333,v:125.38,c:[0.385,97.81,0.46,-23.1]},
 {t:0.5,v:-24.48,c:[0.583,-27.38,0.651,8.26]},
 {t:0.7333,v:8.26,c:[0.77,8.26,0.945,0]}, {t:1,v:0},
];
const cubic=(a:number,b:number,c:number,d:number,p:number)=>a*(1-p)**3+3*b*p*(1-p)**2+3*c*p*p*(1-p)+d*p**3;
const sample=(keys:Key[],time:number)=>{
 if(time<=keys[0].t)return keys[0].v;
 for(let i=1;i<keys.length;i++)if(time<keys[i].t){
  const a=keys[i-1],b=keys[i];if(!a.c)return a.v+(b.v-a.v)*(time-a.t)/(b.t-a.t);
  let lo=0,hi=1;for(let n=0;n<14;n++){const mid=(lo+hi)/2;if(cubic(a.t,a.c[0],a.c[2],b.t,mid)<time)lo=mid;else hi=mid;}
  return cubic(a.v,a.c[1],a.c[3],b.v,(lo+hi)/2);
 }
 return keys[keys.length-1].v;
};
export const panelInY=(seconds:number)=>-sample(IN,seconds)*0.64;
export const panelOutScale=(seconds:number)=>sample([{t:0,v:1},{t:0.1,v:1},{t:0.2667,v:1.094},{t:0.7,v:1.067},{t:0.8333,v:0.5}],seconds);
export const panelOutAlpha=(seconds:number)=>Math.max(0,Math.min(1,(0.9-seconds)/(0.9-0.7667)));
