/** Settled-board acting: two layers (ambient loop + a short act), authored per symbol (Dragon Tide timings; Fishnet Fatale art and drawn acts 12-13).
 * H1–H4 are framed tiles that fill the cell, so their acts lift and pulse rather than swing:
 * a tile corner must never leave the cell (design/check_symbol_idle.mjs).
 * H1–H4 and S act in DRAWINGS (`frames: true`, symbolFrameAct.ts): the act window plays the hand-drawn frame act
 * (`actT`, ms into it) and this table only adds the ambient loop and a small pop that lands on the peak drawing. */
import { frameActHit, frameActMs } from './symbolFrameAct.ts'; // .ts: design/check_symbol_idle.mjs loads this file in node
export const SYMBOL_IDLE_WRAP = 120;
const TAU=Math.PI*2;
const bell=(u:number)=>u<0?0:Math.sin(Math.PI*u)**2;
const ring=(u:number,n=3)=>u<0?0:Math.sin(Math.PI*n*u)*Math.sin(Math.PI*u);
export const SYMBOL_IDLE_SPECS = {
 H1:{loop:3,cycle:6,duration:.8,pivotX:0,pivot:0,frames:true,description:'Rhinestone stiletto: swivels on its toe (drawn)'},
 H2:{loop:2.5,cycle:5,duration:.8,pivotX:0,pivot:0,frames:true,description:'Diamond choker: rises out of its velvet box (drawn)'},
 H3:{loop:4,cycle:8,duration:.8,pivotX:0,pivot:0,frames:true,description:'Perfume atomizer: the bulb is squeezed, the tassel swings (drawn)'},
 H4:{loop:1,cycle:4,duration:.8,pivotX:0,pivot:0,frames:true,description:'Stage spotlight: the lamp head swivels to face us (drawn)'},
 L1:{loop:4,cycle:6,duration:1,pivotX:0,pivot:0,description:'Spade tile drifts and flicks upward'},
 L2:{loop:5,cycle:5,duration:1.2,pivotX:0,pivot:-.24,description:'Heart tile narrows then opens'},
 L3:{loop:2.5,cycle:8,duration:1.1,pivotX:0,pivot:-.34,description:'Diamond tile pendulum kick'},
 L4:{loop:3,cycle:7.5,duration:.9,pivotX:0,pivot:0,description:'Club tile double beat'},
 L5:{loop:3,cycle:7.5,duration:.9,pivotX:0,pivot:0,description:'Horseshoe tile pulses'},
 M:{loop:2,cycle:4,duration:1,pivotX:0,pivot:0,description:'Multiplier chip breathes'},
 S:{loop:2,cycle:4,duration:.8,pivotX:0,pivot:.3,frames:true,description:'Neon starburst: the points stretch and the star turns (drawn)'},
} as const;
/** actT: ms into the hand-drawn frame act (symbolFrameAct.ts), -1 outside it or for a symbol without one;
 * pop: the part of sx/sy that is the code-side pop on the act's peak drawing (SymbolSprite drops it with the act) */
export type IdleFrame={x:number;y:number;rotation:number;sx:number;sy:number;act:number;u:number;loop:number;actT:number;pop:number};
export const idleCellPhase=(reel:number,row:number)=>((reel*37+row*61+reel*row*13)%127)/127*119;
export function symbolIdleFrame(name:string,seconds:number,phase=0,enabled=true):IdleFrame {
 const spec=SYMBOL_IDLE_SPECS[name as keyof typeof SYMBOL_IDLE_SPECS];
 const f:IdleFrame={x:0,y:0,rotation:0,sx:1,sy:1,act:0,u:-1,loop:0,actT:-1,pop:0};if(!spec||!enabled)return f;
 const t=((seconds+phase)%SYMBOL_IDLE_WRAP+SYMBOL_IDLE_WRAP)%SYMBOL_IDLE_WRAP;
 const within=t%spec.cycle,u=within<spec.duration?within/spec.duration:-1;
 const l=t/spec.loop*TAU,a=bell(u);f.act=a;f.u=u;f.loop=l;
 // drawn acts: the drawings carry the act; the pop (scale on the peak drawing, decaying) is all the code adds
 // (the pop is eased to exactly 0 over the last 20 % of the window so the act cannot end on a step)
 const ms=u<0?-1:within*1000,hit='frames' in spec&&spec.frames?frameActHit(name,ms)*Math.min(1,(1-u)*5):0;
 // a drawn act has no whole-symbol act: `act` stays 0 (the code-drawn accents that keyed on it, SymbolIdleAccents,
 // were removed 12-13 under house-rules A21; every Fishnet act is drawn), or anything keyed on it would
 // flash in over the resting art for the rest of the window after the last drawing
 if('frames' in spec&&spec.frames){f.actT=ms<frameActMs(name)?ms:-1;f.act=0;}
 switch(name){
 case 'H1':f.pop=.04*hit;f.rotation=.006*Math.sin(l);f.sx=1+f.pop;f.sy=1+.01*Math.sin(l)+f.pop;break;
 case 'H2':f.pop=.04*hit;f.rotation=.008*Math.sin(l);f.sx=f.sy=1+.004*Math.sin(l)+f.pop;break;
 case 'H3':f.pop=.045*hit;f.sy=1+.012*Math.sin(l)+f.pop;f.sx=1-.012*Math.sin(l)+f.pop;break;
 case 'H4':f.pop=.035*hit;f.sx=1+f.pop;f.sy=1+.012*Math.sin(l)+f.pop;break;
 case 'L1':f.y=.009*Math.sin(l)-.05*a;f.rotation=.012*Math.cos(l)+.08*ring(u,2);break;
 case 'L2':f.rotation=.014*Math.sin(l);f.sx=1-.10*a;f.sy=1+.015*Math.cos(l)+.03*a;break;
 case 'L3':f.rotation=.02*Math.sin(l)+.13*ring(u,3);f.x=.012*Math.cos(l);break;
 case 'L4':{const p=u<0?0:Math.max(0,Math.sin(u*TAU*2))*Math.sin(Math.PI*u);f.sx=1+.06*p;f.sy=1+.012*Math.sin(l)+.065*p;break;}
 case 'L5':f.rotation=.012*Math.sin(l)+.04*ring(u,2);f.sx=f.sy=1+.05*a;break;
 case 'M':f.sy=1+.01*Math.sin(l);f.y=-.035*a;f.sx=1+.02*a;break;
 case 'S':f.pop=.05*hit;f.rotation=.022*Math.sin(l);f.sx=f.sy=1+.015*Math.sin(l)+f.pop;break;
 }
 // Rotate around the object's actual base / hanging point, not canvas center.
 f.x+=spec.pivotX*(1-Math.cos(f.rotation))+spec.pivot*Math.sin(f.rotation);f.y+=spec.pivot*(1-Math.cos(f.rotation))-spec.pivotX*Math.sin(f.rotation);
 return f;
}
