/** Milliseconds of the shared 1.5 s win; each instrument has its own gesture. */
import { smoothstep } from './meshRig';
export type MotionKey = readonly [number, number];
export function motion(t: number, keys: readonly MotionKey[], delay = 0) {
 const u=t-delay;
 if(u<=keys[0][0])return keys[0][1];
 for(let i=1;i<keys.length;i++)if(u<=keys[i][0]){
  const [a,x]=keys[i-1],[b,y]=keys[i];return x+(y-x)*smoothstep((u-a)/(b-a));
 }
 return keys[keys.length-1][1];
}
export const GESTURES:Record<string,readonly MotionKey[]>={
 // Pressure builds, the brain levitates, then one softer pulse releases it.
 H1:[[0,0],[133,-.20],[367,1],[600,.55],[800,.85],[1100,.2],[1400,0],[1500,0]],
 // A heavy switch closes, recoils, closes once more and releases.
 H2:[[0,0],[167,-.25],[333,1],[467,.82],[600,1],[733,-.15],[967,.5],[1233,0],[1500,0]],
 // Cork pops before the delayed liquid and bubbles catch up.
 H3:[[0,0],[167,-.22],[333,.95],[500,1],[767,.25],[1000,.55],[1300,0],[1500,0]],
 // Three charging steps followed by a short overcurrent recoil.
 H4:[[0,0],[133,-.15],[333,.35],[500,.35],[667,.7],[833,1],[1000,-.22],[1200,.25],[1400,0],[1500,0]],
 // The monster looks aside, laughs twice and nods home.
 W:[[0,0],[200,-.30],[433,.8],[633,1],[833,-.28],[1067,.45],[1400,0],[1500,0]],
 // Energy gathers in the globe and discharges twice; the glass stays rigid.
 S:[[0,0],[200,.2],[400,1],[600,.45],[900,.9],[1133,.35],[1400,0],[1500,0]],
};
export const gesture=(symbol:string,t:number,delay=0)=>motion(t,GESTURES[symbol],delay);
export const winEnvelope=(t:number,duration=1500)=>t<=0||t>=duration?0:Math.sin(Math.PI*t/duration)**2;
