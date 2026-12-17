import { clamp01, fallDuration } from './symbolMotion.ts';
import type { Position, RawSymbol } from './types';

export type ClearingCell = Position & { rawSymbol?: RawSymbol; wave?: number; delay?: number };
export const FRACTURE_SYMBOLS = ['H1','H2','H3','H4','L1','L2','L3','L4','P'] as const;
export const FRACTURE_FRAME_SIZE = 192;
export const FRACTURE_FRAMES = 12;

const RELEASE = .2241;
const WAVE = .255;
const FRACTURE_SPAN = 1-WAVE-RELEASE;
const DUST_START = .27;
const CLEAR_GATHER_START = .70;
export const CLEAR_FINISH_START = .86;

// Three paths share their edges in symbol space. The pieces keep the real symbol texture.
export const FISSURES = [
 [8,-58,4,-27,10,-15,-4,0],
 [-58,0,-25,7,-18,-2,-4,0],
 [-4,0,0,18,13,28,19,58],
];
export const TILE_PIECES = [
 {mask:[-58,-58,...FISSURES[0],-18,-2,-25,7,-58,0],x:-29,y:-13,turn:-.31},
 {mask:[...FISSURES[0],0,18,13,28,19,58,58,58,58,-58],x:34,y:-11,turn:.28},
 {mask:[...FISSURES[1],0,18,13,28,19,58,-58,58],x:-16,y:23,turn:-.22},
];

export const CLEAR_TIMING = {
 normal: { breakup:376, finish:{sweep:46,hold:38,decay:26}, empty:31, minLandGap:37 },
 turbo: { breakup:192, finish:{sweep:43,hold:38,decay:20}, empty:25, minLandGap:24 },
} as const;
type ClearTiming = (typeof CLEAR_TIMING)[keyof typeof CLEAR_TIMING];

export const clearCharge=(step:number)=>clamp01((step-1)/3);
const finishHold=(timing:ClearTiming,charge:number)=>timing.finish.hold+Math.round(12*charge**2);

export function clearFinishBeats(timing:ClearTiming,charge=0){
 const start=timing.breakup*CLEAR_FINISH_START;
 const contact=start+timing.finish.sweep;
 const end=contact+finishHold(timing,charge)+timing.finish.decay;
 return {start,contact,end,refill:end+timing.empty};
}

const diagonal = (cell:Position)=>(cell.reel+(cell.row-1)*.75)/8;
const offset = (cell:ClearingCell)=>cell.delay??diagonal(cell)*WAVE;
export const clearRelease = (cell:ClearingCell)=>offset(cell)+RELEASE;
export const clearDebrisRelease = (cell:ClearingCell)=>clearRelease(cell)+(DUST_START+.046)*FRACTURE_SPAN;

export function clearFieldPose(cell:ClearingCell,progress:number){
 const sinceRelease=progress-clearRelease(cell);
 const windup=clamp01((sinceRelease+RELEASE)/RELEASE);
 const recoil=clamp01(sinceRelease/.24);
 const spread=1-(1-recoil)**2.6;
 const glow=windup**1.45*(1-spread);
 const wake=clamp01((sinceRelease+.025)/.072)*(1-clamp01((sinceRelease-.06)/.30))**1.65;
 return {windup,spread,glow,wake};
}

export function clearGroupWaves(cells:ClearingCell[], groups:Position[][], from?:'right'|'top'){
 const distance=from==='right'?(cell:Position)=>(5-cell.reel+(5-cell.row)*.32)/6.28
  :from==='top'?(cell:Position)=>(cell.row-1+cell.reel*.40)/6:diagonal;
 if(groups.length<2)return from?cells.map(cell=>({...cell,delay:distance(cell)*WAVE})):cells;
 const key=({reel,row}:Position)=>`${reel}:${row}`;
 const cellGroups=new Map(groups.flatMap((group,wave)=>group.map(cell=>[key(cell),wave] as const)));
 if(cellGroups.size!==cells.length||cells.some(cell=>!cellGroups.has(key(cell))))return cells;
 const gap=(WAVE-.064)/(groups.length-1);
 return cells.map(cell=>{
  const wave=cellGroups.get(key(cell))!;
  return {...cell,wave,delay:wave*gap+distance(cell)*.064};
 });
}

export function clearSoundBeats(cells: ClearingCell[]) {
 const wave=[...cells].sort((a,b)=>clearRelease(a)-clearRelease(b));
 const first=wave[0];
 const second=wave.find(cell=>(cell.wave??0)>0);
 const echo=wave[Math.floor(wave.length*.78)];
 // A later crack accent is reserved for a group spread across the board.
 return {first,second,echo:wave.length>=8&&(clearRelease(echo)-clearRelease(first))/WAVE>=.425?echo:undefined};
}

export function refillBeats(distances: number[], fall: number, columnGap: number, landGap: number) {
 let lastLand = -landGap;
 return distances.map((distance, index) => {
  const duration = fallDuration(distance, fall);
  const start = Math.max(index * columnGap, lastLand + landGap - duration);
  const land = start + duration;
  lastLand = land;
  return { start, land, duration };
 });
}

export function clearPose(cell: ClearingCell, progress: number) {
 const delay=offset(cell);
 const release=clearRelease(cell);
 const pinch=clamp01((progress-delay)/RELEASE);
 const fracture=clamp01((progress-release)/FRACTURE_SPAN);
 const fade = 1 - fracture;
 const stress=pinch**2;
 const recoil=clamp01(fracture*34)*(1-clamp01(fracture/.28))**2;
 const snap=fracture>0?(1-clamp01((fracture-.074)/.213))**1.38:0;
 const dust=clamp01((fracture-DUST_START)*4.8)*(1-fracture)**1.74*(1-clamp01((fracture-.58)/.15));
 const scatter=1-(1-fracture)**2.45;
 // The Blender atlas already accelerates the fragments at release.
 const visibleBreak=clamp01(fracture/.80);
 const frameTime=visibleBreak*.83+(1-(1-visibleBreak)**2.45)*.17;
 const travelFlash=clamp01(fracture/.48);
 const shock=clamp01(fracture*30)*(1-travelFlash)**1.55;
 const stored=clamp01((pinch-.38)/.62)*(1-clamp01(fracture/.075));
 const shear=(cell.row+cell.reel)%2===0?1:-1;
 const tension=stress*(1-clamp01(fracture/.22));
 return {
  pinch,
  fracture,
  fade, snap, dust, scatter, frameTime, shock, stored,
  offsetX:shear*(6.5*recoil-4.2*tension),
  offsetY:-8*tension+4.5*recoil,
  turn:shear*(.098*recoil-.082*tension),
  flash: Math.sin(Math.PI * pinch * .55) * (1 - clamp01(fracture / .27)),
  shardAlpha: (1-clamp01((fracture-.36)/.37))**1.22,
  squashX: 1 - .24 * stress * (1-clamp01(fracture*14)) + .20 * recoil,
  squashY: 1 + .12 * stress * (1-clamp01(fracture*14)) - .095 * recoil,
 };
}

export function clearFinishPose(age:number,timing:ClearTiming,charge=0){
 const {sweep,decay}=timing.finish;
 const hold=finishHold(timing,charge);
 const t=clamp01(age/sweep);
 const spread=1-t**2.35;
 const current=age<sweep?clamp01(age/8)*(.66+.34*t):0;
 const lock=age>=sweep?1-clamp01((age-sweep-hold)/decay):0;
 const strike=age>=sweep?(1-clamp01((age-sweep)/34))**1.6:0;
 const wake=clamp01((age-sweep)/(hold+decay));
 const gather=clamp01(1+age/(timing.breakup*(CLEAR_FINISH_START-CLEAR_GATHER_START)));
 const residue=clamp01(gather/.42)*(1-clamp01(age/10));
 return {gather,residue,spread,current,lock,strike,wake,charge};
}
