/** Eight painted poses: original rest, six registered drawings, original rest.
 * Art and exact prompts: design/qa/review_1127/art-generation.json.
 * Every file includes 128 art-pixels of breathing room around the 512px rest.
 */
export const FRAME_NAMES=['H1','H2','H3','H4','H5','W','S','SW'] as const;
export const FRAME_ACTS=Object.fromEntries(FRAME_NAMES.map(name=>[name,{
 keys:[2,3,4,5,6,7].map(n=>`ht${name}Frame${n}`),
 canvas:1.5,
}])) as Record<string,{keys:string[];canvas:number}>;
export const LAND_ACTS=new Set(['W','S','SW']);
export const FRAME_ACT_MS=620;
// Original at both ends, quick through-poses and a longer readable peak.
const STOPS=[0,55,120,190,275,390,475,555,620];
export const frameActAt=(name:string,ms:number)=>{
 const spec=FRAME_ACTS[name];if(!spec||ms<0||ms>=FRAME_ACT_MS)return null;
 const pose=STOPS.findIndex((t,i)=>i<8&&ms>=t&&ms<STOPS[i+1]);
 return pose>=1&&pose<=6?spec.keys[pose-1]:null;
};
type Run={raw:unknown;name:string;start:number;scale:number;kind:'idle'|'land'|'win'};
let runs=new WeakMap<object,Run>();
let idleCycles=new WeakMap<object,{raw:unknown;cycle:number}>();let busyUntil=0;
export const runAt=(cell:object,raw:unknown,now:number)=>{
 const run=runs.get(cell);if(!run||run.raw!==raw)return null;
 const ms=(now-run.start)*run.scale;
 return ms>=0&&ms<FRAME_ACT_MS?{run,ms}:null;
};
export const beginFrameRun=(cell:object,raw:unknown,name:string,now:number,scale=1,kind:Run['kind']='win')=>{
 const active=runAt(cell,raw,now);
 if(!FRAME_ACTS[name]||(active&&(active.run.kind!=='idle'||kind==='idle')))return false;
 runs.set(cell,{raw,name,start:now,scale,kind});
 if(kind!=='idle')busyUntil=Math.max(busyUntil,now+FRAME_ACT_MS/scale);
 return true;
};
export const beginIdleRun=(cell:object,raw:unknown,name:string,cycle:number,now:number)=>{
 const last=idleCycles.get(cell);if(last&&last.raw===raw&&last.cycle===cycle)return false;
 if(!beginFrameRun(cell,raw,name,now,1,'idle'))return false;
 idleCycles.set(cell,{raw,cycle});return true;
};
export const clearFrameRun=(cell:object)=>runs.delete(cell);
export const clearFrameRuns=()=>{runs=new WeakMap();idleCycles=new WeakMap();busyUntil=0;};
export const actsRemainingMs=(now=performance.now())=>Math.max(0,Math.ceil(busyUntil-now));
