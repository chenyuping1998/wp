import type { SymbolName } from './types';

export const clamp01=(n:number)=>Math.max(0,Math.min(1,n));
export const windowPulse=(n:number)=>Math.sin(Math.PI*clamp01(n));
export const reelLandingLight = (t:number) => clamp01(t/.085)*(1-clamp01((t-.18)/.57))**1.65;
export const gravityProgress = (time: number) => { const t = clamp01(time); return t * t * (0.82 + 0.18 * t); };
export const fallDuration = (rows: number, budgetMs: number) => rows <= 0 ? 0 : budgetMs * (0.72 + 0.28 * Math.sqrt(Math.min(6, rows) / 6));
export const SYMBOL_IDLE_CLOCK = Symbol('symbolIdleClock');

const cycle = (ms:number,length:number)=>((ms%length)+length)%length/length;
const pulseFrom = (phase:number,start:number,end:number) =>
 phase>start&&phase<end ? windowPulse((phase-start)/(end-start)) : 0;

// Duration, weight and the first recoil. Small components settle before the heavy housings.
const landingProfile:Record<SymbolName,{ms:number;mass:number;lift:number;echo:number}> = {
 H1:{ms:328,mass:1.06,lift:9,echo:2.1},
 H2:{ms:309,mass:1.00,lift:7.5,echo:.8},
 H3:{ms:357,mass:.93,lift:12,echo:2.7},
 H4:{ms:346,mass:.90,lift:9.5,echo:2.3},
 L1:{ms:244,mass:.59,lift:5.4,echo:.4},
 L2:{ms:281,mass:.80,lift:7.2,echo:1.4},
 L3:{ms:285,mass:.74,lift:5.1,echo:.6},
 L4:{ms:254,mass:.62,lift:6.0,echo:1.1},
 S:{ms:337,mass:1.12,lift:13,echo:2.9},
 P:{ms:354,mass:1.10,lift:11,echo:2.4},
};

export const symbolLandTime = (turbo:boolean,name:SymbolName) =>
 Math.round(landingProfile[name].ms*(turbo?.54:1));

export type SymbolLandWindow={at:number;turbo:boolean;reel:boolean};

export const symbolLandProgress=(name:SymbolName,window:SymbolLandWindow,now:number)=>
 clamp01((now-window.at)/symbolLandTime(window.turbo,name));

export function symbolLandingPose(name:SymbolName,t:number,reelLanding=false){
 const { mass,lift,echo }=landingProfile[name];
 const impact=pulseFrom(t,0,.19+.07*mass);
 const rebound=pulseFrom(t,.13,.48+.20*mass);
 const settle=pulseFrom(t,.56+.08*mass,.92);
 const foot=pulseFrom(t,.79,.98);
 const roll=(name==='H3'||name==='H4')?1:name==='L2'||name==='L3'?.57:.32;
 // The reel carries the main rebound. The sprite contributes a small flex on top.
 const weight=reelLanding?.43:1;
 return {
  impact,
  x:weight*roll*(2.6*impact-5.4*rebound+2*settle-.70*foot),
  y:weight*(8.4*impact*mass-1.15*lift*rebound-echo*settle+echo*.50*foot),
  turn:weight*roll*(.078*impact-.132*rebound+.038*settle-.019*foot),
  scaleX:1+weight*mass*(.20*impact-.062*rebound+.034*settle),
  scaleY:1+weight*mass*(-.23*impact+.108*rebound-.041*settle),
 };
}

export function symbolMechanics(name:SymbolName,ms:number,seed:number,land:number){
 const age=ms+seed;
 const settle=pulseFrom(land,.27,1);
 const hit=pulseFrom(land,.10,.82);
 const bob=(length:number)=>Math.sin(cycle(age,length)*2*Math.PI);
 const charge=(length:number,start=.14,end=.53)=>pulseFrom(cycle(age,length),start,end);
 switch(name){
  case 'H1':{
   const valve=charge(3620,.16,.38);
   return {tilt:.085*settle+.018*bob(3020),detail:.34*valve+.86*settle,power:.31*valve+.63*hit};
  }
  case 'H2':{
   const shift=cycle(age,3320);
   const lever=charge(3320,.18,.39)-.30*pulseFrom(shift,.39,.49);
   const latch=pulseFrom(land,.32,.64)-.44*pulseFrom(land,.63,.92);
   return {tilt:-.028*hit,detail:-.31*lever-.35*latch,power:.23*Math.max(0,lever)+.42*hit};
  }
  case 'H3':return {tilt:0,detail:.29*bob(2570)+.48*settle,power:.18*charge(3330)+.35*hit};
  case 'H4':{
   const run=land>0&&land<1 ? 1-(1-clamp01((land-.05)/.95))**2.5 : 0;
   return {tilt:0,detail:(cycle(age,5150)+run)*Math.PI*2,power:.13*charge(2800)+.40*hit};
  }
  case 'L1':{
   const load=charge(2670,.12,.72);
   const kick=charge(2670,.64,.82);
   return {tilt:.043*settle+.053*load-.056*kick,detail:cycle(age,2670),power:.28*load+.50*hit};
  }
  case 'L2':return {tilt:.13*charge(2810,.16,.34)-.045*charge(2810,.34,.44)+.20*settle,detail:0,power:.17*charge(2810)+.23*hit};
  case 'L3':{
   const torque=charge(3820,.25,.49);
   return {tilt:-.045*torque-.092*settle,detail:.31*torque+.79*settle,power:.21*torque+.32*hit};
  }
  case 'L4':{
   const coil=charge(3160,.28,.59);
   const recoil=charge(3160,.59,.76);
   return {tilt:.034*bob(3160)+.10*coil-.072*recoil-.11*settle,detail:0,power:.33*coil+.29*hit};
  }
  case 'P':return {tilt:0,detail:.065*bob(2950)+.11*settle,power:.37*charge(2760)+.53*hit};
  case 'S':return {tilt:.029*bob(3280)-.082*settle,detail:0,power:.34*charge(2850,.20,.63)+.58*hit};
 }
}
const travels = new WeakMap<object, { from: number; to: number }>();
export const recordSymbolTravel = (carrier: object, from: number, to: number) => travels.set(carrier, { from, to });
export const symbolTravelBlur = (carrier: object, y: number) => {
	const move = travels.get(carrier);
	if (!move || move.to <= move.from) return 0;
	const progress = clamp01((y - move.from) / (move.to - move.from));
	const speed = Math.sqrt(progress) * clamp01((1 - progress) / .12);
	return Math.min(.64, (move.to - move.from) * .0015) * speed;
};

export type CascadeMove<T> = { carrier: number; from: number; to: number; rawSymbol: T; incoming: boolean };
/** Actual refill contract shared by the game and the motion review. Padding is
 * retained; the old top padding becomes the last incoming visible symbol. */
export const planCascadeColumn = <T>(column: T[], removed: number[], incoming: T[], visibleRows = 5) => {
	if (column.length !== visibleRows + 2) throw new Error('Unexpected padded column length');
	const rows = new Set(removed), vacant = [...rows].sort((a, b) => a - b);
	if (vacant.some((row) => row < 1 || row > visibleRows)) throw new Error('Cannot remove padding');
	if (!vacant.length) return { column: [...column], moves: [] as CascadeMove<T>[] };
	if (incoming.length !== vacant.length) throw new Error('Refill count does not match removed cells');
	const survivors = Array.from({ length: visibleRows }, (_, i) => i + 1).filter((row) => !rows.has(row));
	const falling = [...incoming.slice(1), column[0]];
	const moves: CascadeMove<T>[] = [
		...survivors.map((from, i) => ({ carrier: from, from, to: 1 + falling.length + i, rawSymbol: column[from], incoming: false })),
		...falling.map((rawSymbol, i) => ({ carrier: vacant[i], from: 1 - falling.length + i, to: 1 + i, rawSymbol, incoming: true })),
	];
	return { column: [incoming[0], ...falling, ...survivors.map((row) => column[row]), column[visibleRows + 1]], moves };
};

