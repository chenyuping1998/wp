import assert from 'node:assert/strict';
import fs from 'node:fs';
import {SYMBOL_IDLE_WRAP,SYMBOL_IDLE_SPECS,symbolIdleFrame,idleCellPhase} from '../src/game/symbolIdleMotion.ts';
import {FRAME_ACTS,frameActMs,frameActKey,frameActPace} from '../src/game/symbolFrameAct.ts';
import {tumbleTiming} from '../src/game/animationTimeline.ts';
const assetsSrc=fs.readFileSync(new URL('../src/game/assets.ts',import.meta.url),'utf8');
const names=['H1','H2','H3','H4','L1','L2','L3','L4','L5','M','S'];  // Dragon Tide symbol set (M = dragon pearl)
assert.deepEqual(Object.keys(SYMBOL_IDLE_SPECS).sort(),[...names].sort());
const signatures=new Set(),report={};
const bounds=JSON.parse(fs.readFileSync(new URL('./dragon-symbols-manifest.json',import.meta.url)));  // hulls of the shipped sprites
let maxEdge=0;
for(const name of names){
 const disabled=symbolIdleFrame(name,.7,17,false);assert.deepEqual(disabled,{x:0,y:0,rotation:0,sx:1,sy:1,act:0,u:-1,loop:0,actT:-1,pop:0});
 const s=SYMBOL_IDLE_SPECS[name];assert.equal(SYMBOL_IDLE_WRAP%s.loop,0);assert.equal(SYMBOL_IDLE_WRAP%s.cycle,0);
 assert.ok(s.cycle>=4&&s.cycle<=8&&s.duration>=.5&&s.duration<=1.6);
 // a drawn act (house rule C1b) must really have its drawings: six, each registered in assets.ts as a preloaded
 // literal URL whose file exists, the whole act inside the idle act window, and the table must hand it actT
 /** @type {string[]} */ let frameKeys=[];
 if(s.frames){
  const fa=FRAME_ACTS[name];
  assert.ok(fa&&fa.keys.length===6&&fa.holds.length===6,`${name}: frames act without six drawings`);
  for(const k of fa.keys){
   const m=assetsSrc.match(new RegExp(`\\t${k}: \\{\\s*type: 'sprite',\\s*src: new URL\\('([^']+)', import\\.meta\\.url\\)\\.href,\\s*preload: true,`));
   assert.ok(m,`${name}: frame ${k} is not a preloaded sprite in assets.ts`);
   assert.ok(fs.existsSync(new URL('../static/'+m[1].replace(/^(\.\.\/)+/,''),import.meta.url)),`${name}: ${m[1]} missing`);
  }
  assert.ok(frameActMs(name)<=s.duration*1000,`${name}: frame act ${frameActMs(name).toFixed(0)}ms is longer than its ${s.duration}s act window`);
  frameKeys=[...fa.keys];
  // a win plays the act inside the mark (SymbolWinAnim: 90 % of markMs), squeezed when the mark is shorter (turbo):
  // every drawing must still come up, in order, once, and the act must be over before the burst
  for(const {turbo,turboLevel} of [{turbo:false,turboLevel:1},{turbo:true,turboLevel:1},{turbo:true,turboLevel:2}]){
   /** @type {string[]} */ const seen=[];const win=tumbleTiming({turbo,turboLevel}).markMs*.9,pace=frameActPace(name,win);let end=-1;
   for(let ms=0;ms<=win+50;ms+=1000/60){const k=frameActKey(name,ms,pace);if(k&&seen.at(-1)!==k)seen.push(k);if(!k&&end<0&&seen.length)end=ms;}
   assert.deepEqual(seen,[...fa.keys],`${name}: win act (turbo ${turbo}/${turboLevel}) does not play 2..7 in order`);
   assert.ok(end>=0&&end<=win+1,`${name}: win act (turbo ${turbo}/${turboLevel}) runs past the mark`);
  }
 }else assert.ok(!FRAME_ACTS[name],`${name}: has drawings but its idle spec does not play them (frames: true)`);
 let visible=0,ambientRange=0;const drawnSeen=new Set();const first=symbolIdleFrame(name,0),ambient=[];let maxOffset=0,maxScale=0;
 const ratios=name==='S'?1.05:name.startsWith('L')||name==='M'?.84:.95;  // constants.ts HIGH/LOW/SPECIAL_SYMBOL_SIZE
 const hull=bounds[name].hull.map(point=>point.map(v=>v/512-.5));
 for(let k=0;k<=s.cycle*1000;k+=8){
  const t=k/1000,f=symbolIdleFrame(name,t);assert.ok(Object.values(f).every(Number.isFinite));
  maxOffset=Math.max(maxOffset,Math.abs(f.x),Math.abs(f.y));maxScale=Math.max(maxScale,f.sx,f.sy);
  if(s.frames&&f.u>=0){const key=frameActKey(name,f.actT);if(key)drawnSeen.add(key);}
  if(f.u>=0)visible=Math.max(visible,Math.abs(f.rotation)/(Math.PI/60),Math.abs(f.x)/.03,Math.abs(f.y)/.03,Math.abs(f.sx-1)/.04,Math.abs(f.sy-1)/.04);
  else ambient.push(f);
  for(const [x,y] of hull){
   const u=(x*f.sx*Math.cos(f.rotation)-y*f.sy*Math.sin(f.rotation)+f.x)*ratios;
   const v=(x*f.sx*Math.sin(f.rotation)+y*f.sy*Math.cos(f.rotation)+f.y)*ratios;
   maxEdge=Math.max(maxEdge,Math.abs(u),Math.abs(v));
   assert.ok(Math.abs(u)<=.505&&Math.abs(v)<=.505,`${name} painted bounds leave the cell: ${u},${v}`);
  }
 }
 for(const f of ambient)ambientRange=Math.max(ambientRange,Math.abs(f.rotation-ambient[0].rotation),Math.abs(f.sy-ambient[0].sy),Math.abs(f.y-ambient[0].y));
 // a drawn act is readable through its drawings: every one of the six must come up in the act window
 if(s.frames){assert.deepEqual([...drawnSeen].sort(),[...frameKeys].sort(),`${name}: not every drawing plays in the idle act`);
  // and the code-side pop must be back at exactly rest when the window closes (no step at the end of the act)
  const end=symbolIdleFrame(name,s.duration-1e-4),after=symbolIdleFrame(name,s.duration+1e-4);
  assert.ok(Math.abs(end.sx-after.sx)<2e-3&&Math.abs(end.sy-after.sy)<2e-3&&end.actT===-1,`${name}: the act ends on a step`);}
 else assert.ok(visible>=1,`${name} needs a readable act`);assert.ok(ambientRange>.003,`${name} ambient must stay alive`);
 assert.ok(maxScale<=1.12&&maxOffset<=.1);
 const a=symbolIdleFrame(name,0,.373),b=symbolIdleFrame(name,SYMBOL_IDLE_WRAP,.373);for(const key of Object.keys(a))assert.ok(Math.abs(a[key]-b[key])<1e-10);
 const signature=JSON.stringify(Array.from({length:15},(_,i)=>symbolIdleFrame(name,i*s.cycle/15)));assert.ok(!signatures.has(signature));signatures.add(signature);
 report[name]={description:s.description,cycle:s.cycle,actSeconds:s.duration,visibleAct:visible,ambientRange,maxScale,maxOffset,...(s.frames?{frameAct:{drawings:frameKeys,ms:Math.round(frameActMs(name))}}:{})};
}
const phases=new Set();for(let reel=0;reel<6;reel++)for(let row=1;row<=5;row++)phases.add(idleCellPhase(reel,row));assert.ok(phases.size>=25,'Cells must not pulse as one block');
const result={passed:true,scope:'Pure motion, actual painted bounds, wrap continuity; actual browser frames checked separately',clockWrap:SYMBOL_IDLE_WRAP,distinctCellPhases:phases.size,maxPaintedCellEdge:maxEdge,symbols:report};
fs.writeFileSync(new URL('./symbol-idle-validation.json',import.meta.url),JSON.stringify(result,null,2)+'\n');console.log(`Symbol idle PASS: eleven distinct ambient + act performances (${Object.keys(FRAME_ACTS).length} hand-drawn, six registered drawings each), ${phases.size} cell phases, no painted cell overflow, seamless 120s wrap.`);
