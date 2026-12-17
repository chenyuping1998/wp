/** Lightning in each scene's window or opening: three strikes rendered in Blender from the painted sky
(wp/tools/blender-fx/render_bglight.py volt_storm <scene>; packed by pack_bglight.py). Each is 24 frames at 24 fps.
`room` is how much light each frame throws into the hall (1 = the brightest frame in that scene). It drives `light`:
the floor patch under the base window, or the painting relit round the opening (volt_floor / volt_roomflash). */
import type {VoltScene} from './voltBackground';
export type StrikeName='near'|'far'|'sheet';
export const STRIKES:StrikeName[]=['near','far','sheet'];
export const STORM_FPS=24,STORM_FRAMES=24,STORM_COLS=6;
export type StormScene={window:[number,number,number,number];frame:[number,number];keys:[string,string,string];light:string;lightBox:[number,number,number,number];lightStrength:number;room:Record<StrikeName,number[]>};
/** Boxes are [x, y, w, h] in the painting's 1920x1080 space. */
export const STORM_SCENES:Record<VoltScene,StormScene>={
 base:{window:[28,44,220,536],frame:[165,402],keys:['voltStormNear', 'voltStormFar', 'voltStormSheet'],light:'voltStormFloor',lightBox:[96,922,414,156],lightStrength:0.62,
  room:{near:[0.269,0.465,1.0,0.859,0.627,0.933,0.8,0.66,0.554,0.452,0.365,0.291,0.221,0.165,0.348,0.465,0.269,0.134,0.067,0.03,0.001,0.001,0.001,0.001],far:[0.091,0.242,0.596,0.471,0.285,0.161,0.51,0.401,0.285,0.19,0.11,0.046,0.004,0.001,0.001,0.001,0.001,0.001,0.001,0.001,0.001,0.001,0.001,0.001],sheet:[0.021,0.205,0.435,0.589,0.485,0.347,0.534,0.637,0.504,0.377,0.265,0.17,0.357,0.265,0.132,0.043,0.001,0.001,0.001,0.001,0.001,0.001,0.001,0.001]}},
 feature:{window:[40,0,380,230],frame:[285,173],keys:['voltStormFeatureNear', 'voltStormFeatureFar', 'voltStormFeatureSheet'],light:'voltStormFeatureRoom',lightBox:[0,0,1112,1080],lightStrength:0.5,
  room:{near:[0.329,0.511,1.0,0.888,0.666,0.95,0.834,0.698,0.595,0.499,0.417,0.349,0.283,0.228,0.402,0.511,0.329,0.194,0.111,0.06,0.0,0.0,0.0,0.0],far:[0.13,0.29,0.628,0.508,0.331,0.209,0.545,0.442,0.331,0.239,0.153,0.077,0.015,0.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0],sheet:[0.076,0.288,0.489,0.636,0.535,0.41,0.583,0.683,0.554,0.436,0.34,0.257,0.419,0.34,0.22,0.114,0.004,0.0,0.0,0.0,0.0,0.0,0.0,0.0]}},
 hold:{window:[30,30,210,390],frame:[158,293],keys:['voltStormHoldNear', 'voltStormHoldFar', 'voltStormHoldSheet'],light:'voltStormHoldRoom',lightBox:[0,0,858,1080],lightStrength:0.5,
  room:{near:[0.303,0.487,1.0,0.867,0.642,0.938,0.809,0.674,0.572,0.475,0.393,0.323,0.255,0.196,0.377,0.487,0.303,0.162,0.083,0.04,0.0,0.0,0.0,0.0],far:[0.117,0.269,0.609,0.489,0.31,0.19,0.526,0.422,0.31,0.219,0.137,0.069,0.01,0.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0],sheet:[0.039,0.242,0.448,0.59,0.493,0.369,0.539,0.636,0.511,0.395,0.297,0.208,0.378,0.297,0.168,0.067,0.002,0.0,0.0,0.0,0.0,0.0,0.0,0.0]}},
};
const hash=(x:number)=>{const a=Math.sin(x*91.7+4.1)*43758.5453;return a-Math.floor(a);};
const ORDER:StrikeName[]=['near','sheet','far','near','far','sheet','near'];
/** The strike playing at `ms` of scene time, if any. Strikes are 9-16 s apart (the first at 3.5 s), never on a
 beat, so the storm reads as weather and not as a loop. */
export function stormAt(ms:number):{name:StrikeName;frame:number}|null{
 let start=3500;
 for(let i=0;i<10000;i++){
  const end=start+STORM_FRAMES/STORM_FPS*1000;
  if(ms<start)return null;
  if(ms<end)return{name:ORDER[i%ORDER.length],frame:Math.min(STORM_FRAMES-1,Math.floor((ms-start)/1000*STORM_FPS))};
  start+=9000+hash(i)*7000;
 }
 return null;
}
